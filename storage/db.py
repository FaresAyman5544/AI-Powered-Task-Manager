import json
import datetime
import os

DB_FILE = "tasks.json"

def _load_db():
    if not os.path.exists(DB_FILE):
        return {}
    with open(DB_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def _save_db(data):
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

def load_tasks():
    """Load the tasks for the current day."""
    db = _load_db()
    today = str(datetime.date.today())
    if today not in db:
        db[today] = []
    tasks = db[today]
    # Ensure all tasks have required fields
    for t in tasks:
        t.setdefault('tags', [])
        t.setdefault('priority', 3)
        t.setdefault('status', 'To do')
        t.setdefault('created_date', today)
        t.setdefault('due_date', '')
        t.setdefault('estimated_time', '')
    return tasks

def save_tasks(tasks):
    """Save the tasks for the current day."""
    db = _load_db()
    today = str(datetime.date.today())
    db[today] = tasks
    _save_db(db)

def search_tasks(tasks, query, top_k=5):
    """Search for similar tasks based on a query."""
    from storage.embeddings import search_similar
    return search_similar(tasks, query, k=top_k)
