import datetime
from storage.db import load_tasks, save_tasks, search_tasks
from core.planning_chain import analyze_tasks
from collections import Counter


def load_and_prepare_tasks():
    tasks = load_tasks()
    for t in tasks:
        t.setdefault('tags', [])
        t.setdefault('created_date', str(datetime.date.today()))
        t.setdefault('due_date', '')
        t.setdefault('status', 'To do')
        t.setdefault('estimated_time', '')
    return tasks


def matches_search(task, query):
    query = query.strip().lower()
    if not query: 
        return True
    return (query in task.get('name','').lower() or
            query in task.get('description','').lower() or
            any(query in tag.lower() for tag in task.get('tags',[])))

def filter_tasks(tasks, search_query="", tag_filter="", status_filter="All"):
    filtered = [t for t in tasks if matches_search(t, search_query)]
    if tag_filter.strip():
        wanted = [x.strip().lower() for x in tag_filter.split(',') if x.strip()]
        filtered = [
            t for t in filtered
            if any(tag.lower() in [tk.lower() for tk in t.get('tags', [])] for tag in wanted)
        ]
    if status_filter != 'All':
        filtered = [t for t in filtered if t.get('status') == status_filter]
    return filtered


PRIORITY_MAP = {"Low":1, "Medium":3, "High":5}

def get_numeric_priority(priority):
    """Convert priority to numeric. Supports int or string."""
    if isinstance(priority, int):
        return priority
    if isinstance(priority, str):
        try:
            return int(priority)
        except ValueError:
            return PRIORITY_MAP.get(priority, 3)
    return 3

def sort_tasks(tasks, sort_by="Priority (high->low)"):
    if sort_by == "Priority (high->low)":
        tasks.sort(key=lambda x: -get_numeric_priority(x.get('priority', 3)))
    elif sort_by == "Priority (low->high)":
        tasks.sort(key=lambda x: get_numeric_priority(x.get('priority', 3)))
    elif sort_by == "Created Date (new->old)":
        tasks.sort(key=lambda x: x.get('created_date', ''), reverse=True)
    elif sort_by == "Created Date (old->new)":
        tasks.sort(key=lambda x: x.get('created_date', ''))
    elif sort_by == "Due Date (soon->later)":
        tasks.sort(key=lambda x: x.get('due_date', ''))
    elif sort_by == "Name A->Z":
        tasks.sort(key=lambda x: x.get('name', '').lower())
    return tasks


def analyze_all_tasks():
    """
    Load tasks, add similar tasks info, and run AI analysis.
    Returns a dictionary with results.
    """
    tasks = load_and_prepare_tasks()
    
    # Add similar tasks for each task
    for t in tasks:
        query_text = f"{t['name']} {t.get('description','')}"
        similar = search_tasks(tasks, query_text, top_k=5)
        t['similar_tasks'] = [s['name'] for s in similar if s['name'] != t['name']]
    
    # Run AI analysis
    result = analyze_tasks()
    return result

import streamlit as st
from pyngrok import ngrok
import os

# Setup ngrok
NGROK_AUTH = os.getenv("NGROK_AUTH")
if NGROK_AUTH:
    ngrok.set_auth_token(NGROK_AUTH)

# Start ngrok tunnel
public_url = ngrok.connect(8501)
st.sidebar.markdown(f"### 🌍 Public URL:")
st.sidebar.success(public_url)


