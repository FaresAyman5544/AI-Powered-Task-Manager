import json
from langchain_core.prompts import ChatPromptTemplate
from .model import load_model

tips_prompt = ChatPromptTemplate.from_messages([
    ("system", """
You are a productivity expert.
Return JSON containing actionable tips.

Format:

{
  "general_tips": [],
  "task_specific_tips": {}
}
"""),
    ("user", "{tasks}")
])

def run_tips(tasks):
    model = load_model()
    chain = tips_prompt | model #simple pipeline
    result = chain.invoke({"tasks": tasks}).content
    result = result.replace("```json", "").replace("```", "").strip()
    return json.loads(result)
