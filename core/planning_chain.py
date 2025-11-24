import os
import re
import json
from typing import List, Dict
from pydantic import BaseModel
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from storage.db import load_tasks, search_tasks
from dotenv import load_dotenv
load_dotenv()
GROQ_API_KEY = os.getenv("GROQ_API_KEY")


# Models
class DayPlan(BaseModel):
    """pydantic model for day plan"""
    morning: str
    afternoon: str
    evening: str

class TaskAnalysis(BaseModel):
    """pydantic model for task analysis output"""
    urgent: List[str]
    normal: List[str]
    optional: List[str]
    estimated_time: str = ""
    difficulty: str = ""
    suggested_priority: str = ""
    tips: List[str]
    day_plan: DayPlan
    summary: str
    similar_tasks: List[str]

# Chat Model
model = ChatGroq(
    groq_api_key=GROQ_API_KEY,
    model_name="llama-3.3-70b-versatile",
    temperature=0
)

prompt = ChatPromptTemplate.from_messages([
    ("system",
     """
You are an AI Task Manager.

Analyze the user's tasks and return a valid JSON with EXACTLY the following structure:

{{
  "urgent": [],
  "normal": [],
  "optional": [],
  "estimated_time": "",
  "difficulty": "",
  "suggested_priority": "",
  "tips": [],
  "day_plan": {{
      "morning": "",
      "afternoon": "",
      "evening": ""
  }},
  "summary": "",
  "similar_tasks": []
}}

Rules:
- Fill all fields with actual content.
- Do not include placeholders.
- Suggest priority and estimated time for new tasks.
- Group similar tasks in "similar_tasks".
- Provide a daily plan and summary based on task priorities.
"""),
    ("user", "{tasks}")
])

# Clean Text
def clean_output(text: str) -> str:
    """Remove ```json or ``` from text."""
    text = re.sub(r"^```(?:json)?", "", text)
    text = re.sub(r"```$", "", text)
    return text.strip()

def clean_model_output(output_text: str) -> str:
    """
    Remove ```json or ``` or other extra formatting from model output.
    """
    cleaned = re.sub(r"^```(?:json)?", "", output_text)
    cleaned = re.sub(r"```$", "", cleaned)
    return cleaned.strip()

# Main analysis
def analyze_tasks() -> Dict:
    """
    Load tasks, analyze them with the AI GROQ model, and return results.
    """
    tasks = load_tasks() # from storage/db.py

    #add similar tasks
    for t in tasks:
        query_text = f"{t['name']} {t.get('description','')}"
        similar = search_tasks(tasks, query_text, top_k=5)
        t['similar_tasks'] = [s['name'] for s in similar if s['name'] != t['name']]

    

    #import model and prompt
    user_input = {"tasks": tasks}
    model_output = (prompt | model).invoke(user_input)


    #get text content from model output
    if hasattr(model_output, "content"):
        model_output_text = model_output.content
    else:
        model_output_text = str(model_output)

    #clean output
    cleaned_output = clean_model_output(model_output_text)

    #convert to JSON
    try:
        parsed_json = json.loads(cleaned_output)
    except json.JSONDecodeError:
        raise ValueError(f"Failed to parse JSON:\n{cleaned_output}")

    # Ensure lists contain strings only <solve issue of pydantic validation GROQ need text strings not objects>
    for key in ["urgent", "normal", "optional", "similar_tasks"]:
        if key in parsed_json:
            parsed_json[key] = [
                t["name"] if isinstance(t, dict) and "name" in t else str(t)
                for t in parsed_json[key]
            ]

    # Convert to pydantic model and return as dict
    result = TaskAnalysis(**parsed_json)
    return result.dict()
