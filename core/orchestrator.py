from .planning_chain import analyze_tasks
from .tips_chain import run_tips

def run_full_pipeline(tasks):
    planning = analyze_tasks()
    tips = run_tips(tasks)
    return {
        "planning": planning,
        "tips": tips
    }