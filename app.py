import streamlit as st
from storage.db import load_tasks, save_tasks, search_tasks
import datetime
import pandas as pd
from collections import Counter
import matplotlib.pyplot as plt
import seaborn as sns
from core.planning_chain import analyze_tasks 

# ---------------------------
# Streamlit Config
# ---------------------------
st.set_page_config(page_title="AI-Powered Task Manager", page_icon="💡", layout="wide")

# Sidebar Settings
st.sidebar.title("⚙️ Settings")
theme = st.sidebar.selectbox("Choose Theme:", ["Light", "Dark"])
search_query = st.sidebar.text_input("Search tasks by name or keyword:")
tag_filter = st.sidebar.text_input("Filter by tag (comma-separated):")
status_filter = st.sidebar.selectbox("Filter by status:", ["All","To do","In progress","Done"])
sort_by = st.sidebar.selectbox("Sort by:", [
    "Priority (high->low)", "Priority (low->high)",
    "Created Date (new->old)", "Created Date (old->new)",
    "Due Date (soon->later)", "Name A->Z"
])

# Dark theme styling
if theme == "Dark":
    st.markdown("""
    <style>
    .stApp {background-color:#1e1e1e; color:white;}
    .stButton>button {background-color:#333; color:white;}
    </style>
    """, unsafe_allow_html=True)

# ---------------------------
# Load Tasks
# ---------------------------
tasks = load_tasks()
for t in tasks:
    t.setdefault('tags', [])
    t.setdefault('created_date', str(datetime.date.today()))
    t.setdefault('due_date', '')
    t.setdefault('status', 'To do')
    t.setdefault('estimated_time', '')

# Emoji icons for tags
ICON_MAP = {"work":"💼","study":"📚","health":"🏋️","urgent":"⚠️"}
def get_icons(tags):
    return " ".join([ICON_MAP.get(tag.lower(),"") for tag in tags])

# Search & filter function
def matches_search(t, q):
    q = q.strip().lower()
    if not q: return True
    return q in t.get('name','').lower() or q in t.get('description','').lower() or any(q in tag.lower() for tag in t.get('tags',[]))

# ---------------------------
# Tabs
# ---------------------------
tab_add, tab_kanban, tab_calendar, tab_ai, tab_tracker = st.tabs(
    ["🎯 New Task", "📋 Workflow Board", "📅 Agenda View", "🧠 AI Insights", "📈 Analytics"]
)

# ---------------------------
# Add Task Tab
# ---------------------------
with tab_add:
    st.subheader("🎯 Add a New Task")
    col_a, col_b = st.columns([3,1])
    with col_a:
        task_name = st.text_input("Task Name:")
        task_desc = st.text_area("Task Description:")
        tags_input = st.text_input("Tags (comma-separated)")
    with col_b:
        priority = st.slider("Priority",1,5,3)
        due_date = st.date_input("Due Date (optional)", value=None)
        status = st.selectbox("Status", ["To do","In progress","Done"])
        est_time = st.text_input("⏱ Estimated Time (e.g. 30 min)")

    if st.button("Add Task"):
        if task_name.strip():
            tags = [t.strip() for t in tags_input.split(',') if t.strip()]
            due_str = due_date.isoformat() if isinstance(due_date, datetime.date) else ''
            new_task = {
                "name": task_name,
                "description": task_desc,
                "tags": tags,
                "priority": priority,
                "created_date": str(datetime.date.today()),
                "due_date": due_str,
                "status": status,
                "estimated_time": est_time
            }
            tasks.append(new_task)
            save_tasks(tasks)
            st.success(f"Task '{task_name}' added successfully! 🎉")
        else:
            st.error("Task name cannot be empty.")

# ---------------------------
# Priority Conversion
# ---------------------------
PRIORITY_MAP = {
    "Low": 1,
    "Medium": 3,
    "High": 5
}

def get_numeric_priority(p):
    """
    Convert priority to numeric.
    Supports integers or strings like 'Low', 'Medium', 'High'.
    Defaults to 3 if unknown.
    """
    if isinstance(p, int):
        return p
    if isinstance(p, str):
        try:
            return int(p)
        except ValueError:
            return PRIORITY_MAP.get(p, 3)
    return 3

# ---------------------------
# Filtering
# ---------------------------
filtered = [t for t in tasks if matches_search(t, search_query)]

if tag_filter.strip():
    wanted = [x.strip().lower() for x in tag_filter.split(',') if x.strip()]
    filtered = [
        t for t in filtered 
        if any(tag.lower() in [tk.lower() for tk in t.get('tags', [])] for tag in wanted)
    ]

if status_filter != 'All':
    filtered = [t for t in filtered if t.get('status') == status_filter]

# ---------------------------
# Sorting
# ---------------------------
if sort_by == "Priority (high->low)":
    filtered.sort(key=lambda x: -get_numeric_priority(x.get('priority', 3)))
elif sort_by == "Priority (low->high)":
    filtered.sort(key=lambda x: get_numeric_priority(x.get('priority', 3)))
elif sort_by == "Created Date (new->old)":
    filtered.sort(key=lambda x: x.get('created_date', ''), reverse=True)
elif sort_by == "Created Date (old->new)":
    filtered.sort(key=lambda x: x.get('created_date', ''))
elif sort_by == "Due Date (soon->later)":
    filtered.sort(key=lambda x: x.get('due_date', ''))
elif sort_by == "Name A->Z":
    filtered.sort(key=lambda x: x.get('name', '').lower())

# ---------------------------
# Kanban Tab
# ---------------------------
with tab_kanban:
    st.subheader("📋 Workflow Board")
    statuses = ["To do","In progress","Done"]
    kanban_cols = st.columns(3)
    for idx, st_status in enumerate(statuses):
        with kanban_cols[idx]:
            st.markdown(f"### {st_status}")
            for i, task in enumerate([t for t in filtered if t.get('status')==st_status]):
                icons = get_icons(task.get('tags',[]))
                with st.expander(f"{icons} {task['name']} (Priority {task['priority']})"):
                    new_status = st.selectbox("Move Task", ["No Change"]+statuses, key=f"move_{i}_{st_status}")
                    if new_status != "No Change":
                        task['status'] = new_status
                        save_tasks(tasks)
                        st.success(f"Task status updated to {new_status}")
                    if st.button("❌ Delete", key=f"del_{i}_{st_status}"):
                        tasks.remove(task)
                        save_tasks(tasks)
                        st.success("Task deleted successfully!")

# ---------------------------
# Calendar Tab
# ---------------------------
with tab_calendar:
    st.subheader("📅 Calendar View")
    df_tasks = pd.DataFrame([{
        "Task": t["name"],
        "Due Date": t.get("due_date",""),
        "Priority": t.get("priority",3),
        "Status": t.get("status","")
    } for t in tasks if t.get("due_date")])
    if not df_tasks.empty:
        df_tasks['Due Date'] = pd.to_datetime(df_tasks['Due Date'], errors='coerce')
        df_tasks = df_tasks.sort_values("Due Date")
        st.dataframe(df_tasks)
    else:
        st.info("No tasks with due dates yet.")

# ---------------------------
# AI Analysis Tab
# ---------------------------
with tab_ai:
    st.subheader("🧠 AI Insights")
    st.info("AI analysis will generate suggested plans, priorities, and tips.")

    if st.button("Run AI Analysis"):
        with st.spinner("🧠 Running AI analysis..."):
            try:
                result = analyze_tasks()  # استدعاء دالة التحليل
                st.success("✅ Analysis completed!")

                # عرض المهام حسب الأولوية
                for group, emoji in [("urgent","🔥"),("normal","📌"),("optional","✨")]:
                    st.markdown(f"### {emoji} {group.capitalize()} Tasks")
                    for t in result.get(group, []):
                        st.write(f"- {t}")

                # خطة اليوم
                st.markdown("### 🕒 Day Plan")
                day_plan = result.get("day_plan", {})
                st.write(f"**Morning:** {day_plan.get('morning','')}")
                st.write(f"**Afternoon:** {day_plan.get('afternoon','')}")
                st.write(f"**Evening:** {day_plan.get('evening','')}")

                # نصائح
                st.markdown("### 💡 Tips")
                for tip in result.get("tips", []):
                    st.write(f"- {tip}")

                # الملخص
                st.markdown("### 📝 Summary")
                st.write(result.get("summary",""))

                # المهام المشابهة
                st.markdown("### 🔗 Similar Tasks")
                for t in result.get("similar_tasks", []):
                    st.write(f"- {t}")

            except Exception as e:
                st.error(f"❌ Error occurred: {e}")

# ---------------------------
# Tracker Tab
# ---------------------------
with tab_tracker:
    st.subheader("📈 Task Tracker & Insights")

    tasks = load_tasks()
    for t in tasks:
        t.setdefault('created_date', str(datetime.date.today()))
        t.setdefault('due_date', '')
        t.setdefault('status', 'To do')
        t.setdefault('tags', [])

    # اختيار نطاق التاريخ
    col1, col2 = st.columns(2)
    with col1:
        start_date = st.date_input("Start Date", value=datetime.date.today() - datetime.timedelta(days=7))
    with col2:
        end_date = st.date_input("End Date", value=datetime.date.today())

    # فلترة المهام
    filtered = [
        t for t in tasks
        if pd.to_datetime(t.get('created_date', ''), errors='coerce') >= pd.to_datetime(start_date)
    ]
    filtered = [
        t for t in filtered
        if pd.to_datetime(t.get('created_date', ''), errors='coerce') <= pd.to_datetime(end_date)
    ]

    st.markdown(f"**Showing {len(filtered)} tasks from {start_date} to {end_date}**")

    if filtered:
        df = pd.DataFrame(filtered)
        df['created_date'] = pd.to_datetime(df['created_date'], errors='coerce')
        df['due_date'] = pd.to_datetime(df['due_date'], errors='coerce')

        # تقسيم الرسومات إلى صفّين
        row1_col1, row1_col2 = st.columns(2)
        row2 = st.container()

        # =====================================
        # 1) حالة المهام — Pie Chart
        # =====================================
        with row1_col1:
            st.markdown("### 🟢 Task Status")
            status_counts = df['status'].value_counts()

            fig1, ax1 = plt.subplots(figsize=(3, 3))
            ax1.pie(status_counts, labels=status_counts.index, autopct='%1.1f%%')
            ax1.set_title("")
            plt.tight_layout()
            st.pyplot(fig1)

        # =====================================
        # 2) المهام حسب الوسوم — Bar Chart
        # =====================================
        with row1_col2:
            st.markdown("### 🏷 Tasks by Tags")

            all_tags = [tag for sublist in df['tags'] for tag in sublist]
            tag_counts = Counter(all_tags)

            if tag_counts:
                fig2, ax2 = plt.subplots(figsize=(3, 2.3))
                sns.barplot(x=list(tag_counts.keys()), y=list(tag_counts.values()), ax=ax2)
                ax2.set_ylabel("Count")
                ax2.set_xlabel("")
                ax2.tick_params(axis='x', rotation=35, labelsize=8)
                plt.tight_layout()
                st.pyplot(fig2)

        # =====================================
        # 3) المهام المكتملة عبر الزمن — Line Chart
        # =====================================
        with row2:
            st.markdown("### 📅 Tasks Completed Over Time")

            df_done = (
                df[df['status'] == 'Done']
                .groupby('created_date')
                .size()
                .reset_index(name='completed')
            )

            if not df_done.empty:
                fig3, ax3 = plt.subplots(figsize=(6, 2.3))
                sns.lineplot(data=df_done, x='created_date', y='completed', marker='o', ax=ax3)
                ax3.set_ylabel("Completed")
                ax3.set_xlabel("Date")
                ax3.tick_params(axis='x', rotation=30, labelsize=8)
                plt.tight_layout()
                st.pyplot(fig3)


        # التغذية الراجعة
        done_tasks = df[df['status']=='Done']['name'].tolist()
        to_do_tasks = df[df['status']=='To do']['name'].tolist()
        st.markdown("### 💬 Feedback & Suggestions")
        if done_tasks:
            st.success(f"🎉 Great job! You completed {len(done_tasks)} task(s): {', '.join(done_tasks)}")
        if to_do_tasks:
            example_task = to_do_tasks[0]
            st.info(f"💡 You still have {len(to_do_tasks)} task(s) pending. Try tackling '{example_task}' next—it’s similar to tasks you’ve already completed. Keep it up!")
