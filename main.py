from fastapi import FastAPI
from datetime import datetime
import uuid
import pandas as pd
from sklearn.linear_model import LinearRegression
from fastapi.middleware.cors import CORSMiddleware

from fastapi import UploadFile, File,Form
from datetime import datetime, timedelta
import random


app = FastAPI()

@app.post("/upload")
async def upload_tasks(file: UploadFile = File(...), user: str = Form(...)):
    df = pd.read_csv(file.file)

    for _, row in df.iterrows():
        task = {
            "id": str(uuid.uuid4()),
           "user": row.get("user") or user,

           "title": str(row.iloc[1]),     
            "deadline": (datetime.now() + timedelta(days=random.randint(1, 10))).strftime("%Y-%m-%d"),

            "effort": int(row.get("Effort_Hours", 5)),
            "impact": 7,
            "workload": 5,

            "status": "pending"
        }

        if not task["title"] or not task["deadline"]:
            continue

        urgency, days_left = calculate_urgency(task["deadline"])

        task["priority"] = predict_priority_ml(task)
        task["explanation"] = generate_explanation(task, urgency, days_left)
        task["is_urgent"] = days_left <= 2

        tasks.append(task)

    return {"message": "Tasks uploaded successfully"}


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

df = pd.read_csv("TS-PS13.csv") 

df = pd.read_csv("TS-PS13.csv")

X = df[["effort", "impact", "workload", "deadline_days"]]
y = df["priority_score"]

model = LinearRegression()
model.fit(X, y)




tasks = []

# -------------------------------
# CORE LOGIC
# -------------------------------

def calculate_urgency(deadline):
    days_left = (datetime.strptime(deadline, "%Y-%m-%d") - datetime.now()).days
    return max(1, 10 - days_left), days_left

def calculate_priority(task):
    days_left = (datetime.strptime(task["deadline"], "%Y-%m-%d") - datetime.now()).days

    score = (
        (task["impact"] * 0.4) +
        ((10 - days_left) * 0.3) +
        (task.get("workload",5) * 0.2) -
        (task["effort"] * 0.1)
    )

    return round(score, 2)

def generate_explanation(task, urgency, days_left):
    reasons = []

    if task["impact"] >= 7:
        reasons.append("High Impact")

    if urgency >= 7:
        reasons.append("Urgent Deadline")

    if days_left <= 2:
        reasons.append("Due Soon")

    if task["effort"] >= 7:
        reasons.append("High Effort")

    return ", ".join(reasons)

def get_urgency_label(days_left):
    if days_left <= 1:
        return "Critical"
    elif days_left <= 3:
        return "High"
    else:
        return "Normal"

def predict_priority_ml(task): #ml 
    days_left = (datetime.strptime(task["deadline"], "%Y-%m-%d") - datetime.now()).days

    workload = task.get("workload", 5)

    prediction = model.predict([[task["effort"], task["impact"], workload, days_left]])

    return round(float(prediction[0]), 2)

# -------------------------------
# TASK APIs
# -------------------------------

@app.post("/task")
def add_task(task: dict):
    task["id"] = str(uuid.uuid4())

    urgency, days_left = calculate_urgency(task["deadline"])

    task["priority"] = predict_priority_ml(task)
    task["status"] = "pending"
    
    task["created_at"] = str(datetime.now())

    task["explanation"] = generate_explanation(task, urgency, days_left)
    task["is_urgent"] = True if days_left <= 2 or urgency >= 8 else False
    task["days_left"] = days_left
    task["urgency_label"] = get_urgency_label(days_left)
    tasks.append(task)

    return {"task": task}


@app.get("/tasks/{user}")
def get_tasks(user: str):
    user_tasks = [t for t in tasks if t["user"] == user]
    return sorted(user_tasks, key=lambda x: x["priority"], reverse=True)


@app.get("/all-tasks")
def get_all_tasks():
    return sorted(tasks, key=lambda x: x["priority"], reverse=True)


@app.put("/complete/{task_id}")
def complete_task(task_id: str):
    for task in tasks:
        if task["id"] == task_id:
            task["status"] = "completed"
            return {"message": "Task completed"}
    return {"error": "Not found"}


@app.delete("/task/{task_id}")
def delete_task(task_id: str):
    global tasks
    tasks = [t for t in tasks if t["id"] != task_id]
    return {"message": "Deleted"}



@app.get("/urgent/{user}")
def get_urgent_tasks(user: str):
    urgent_tasks = [
        t for t in tasks 
        if t["user"] == user and t["is_urgent"] and t["status"] == "pending"
    ]

    return sorted(urgent_tasks, key=lambda x: x["priority"], reverse=True)


# -------------------------------
# AI SUGGESTION (PER USER)
# -------------------------------

@app.get("/suggest/{user}")
def suggest(user: str):
    user_tasks = [t for t in tasks if t["user"] == user and t["status"] == "pending"]
    
    if not user_tasks:
        return {"message": "No pending tasks"}

    best = sorted(user_tasks, key=lambda x: x["priority"], reverse=True)[0]

    return {
        "suggestion": f"{user}, you should do '{best['title']}' next",
        "task": best
    }


# -------------------------------
# PRODUCTIVITY (PER USER)
# -------------------------------

@app.get("/productivity/{user}")
def productivity(user: str):
    user_tasks = [t for t in tasks if t["user"] == user]
    total = len(user_tasks)
    completed = len([t for t in user_tasks if t["status"] == "completed"])

    score = (completed / total * 100) if total > 0 else 0

    return {
        "user": user,
        "total": total,
        "completed": completed,
        "score": round(score, 2)
    }


# -------------------------------
# TEAM DASHBOARD (MANAGER VIEW)
# -------------------------------

@app.get("/team-dashboard")
def team_dashboard():
    users = list(set([t["user"] for t in tasks]))

    team_data = []

    for user in users:
        user_tasks = [t for t in tasks if t["user"] == user]
        completed = len([t for t in user_tasks if t["status"] == "completed"])
        total = len(user_tasks)

        score = (completed / total * 100) if total > 0 else 0

        team_data.append({
            "user": user,
            "total_tasks": total,
            "completed": completed,
            "productivity": round(score, 2)
        })

    return team_data