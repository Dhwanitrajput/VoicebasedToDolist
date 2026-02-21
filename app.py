from flask import Flask, render_template, request, redirect, session, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from models import create_tables, connect, add_task, get_tasks, delete_task, complete_task
from nlp import extract_details, parse_intent
import os

app = Flask(__name__)
app.secret_key = os.urandom(24)

create_tables()

# ---------------- HOME ----------------
@app.route("/")
def home():
    if "user_id" in session:
        return redirect("/dashboard")
    return redirect("/login")

# ---------------- REGISTER ----------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = generate_password_hash(request.form["password"])

        conn = connect()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO users (username, password) VALUES (?, ?)",
                       (username, password))
        conn.commit()
        conn.close()

        return redirect("/login")

    return render_template("register.html")

# ---------------- LOGIN ----------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = connect()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
        user = cursor.fetchone()
        conn.close()

        if user and check_password_hash(user[2], password):
            session["user_id"] = user[0]
            return redirect("/dashboard")

    return render_template("login.html")

# ---------------- LOGOUT ----------------
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

# ---------------- DASHBOARD ----------------
@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect("/login")
    return render_template("dashboard.html")

# ---------------- GET TASKS ----------------
@app.route("/tasks")
def tasks():
    if "user_id" not in session:
        return jsonify([])
    tasks = get_tasks(session["user_id"])
    return jsonify(tasks)

# ---------------- ADD TASK ----------------
@app.route("/add_task", methods=["POST"])
def create_task():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"})

    data = request.json
    task_text = data["task"]

    priority, due_date = extract_details(task_text)
    add_task(session["user_id"], task_text, priority, due_date)

    return jsonify({"message": "Task added"})

# ---------------- DELETE TASK ----------------
@app.route("/delete/<int:task_id>")
def delete(task_id):
    delete_task(task_id)
    return jsonify({"message": "Deleted"})

# ---------------- COMPLETE TASK ----------------
@app.route("/complete/<int:task_id>")
def complete(task_id):
    complete_task(task_id)
    return jsonify({"message": "Completed"})

# ---------------- ANALYTICS ----------------
@app.route("/analytics")
def analytics():
    if "user_id" not in session:
        return jsonify({})

    tasks = get_tasks(session["user_id"])

    total = len(tasks)
    completed = len([t for t in tasks if t[5] == "Completed"])
    pending = total - completed
    high_priority = len([t for t in tasks if t[3] == "High"])

    return jsonify({
        "total": total,
        "completed": completed,
        "pending": pending,
        "high_priority": high_priority
    })

# ---------------- VOICE COMMAND ----------------
@app.route("/voice", methods=["POST"])
def voice():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"})

    data = request.json
    text = data.get("text", "")
    command, task_text = parse_intent(text)

    if command == "add":
        priority, due_date = extract_details(task_text)
        add_task(session["user_id"], task_text, priority, due_date)
        return jsonify({"message": "Task added"})
    
    tasks = get_tasks(session["user_id"])
    target_task = next((t for t in tasks if task_text.lower() in t[2].lower()), None)

    if target_task:
        if command == "delete":
            delete_task(target_task[0])
            return jsonify({"message": "Task deleted"})
        elif command == "complete":
            complete_task(target_task[0])
            return jsonify({"message": "Task completed"})
            
    return jsonify({"message": "Command not understood or task not found"})

if __name__ == "__main__":
    app.run(debug=True)
