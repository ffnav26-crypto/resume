
from flask import Flask, render_template, request, redirect, session, send_file
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3, json, os, io
from datetime import datetime
import pdfkit

app = Flask(__name__)
app.secret_key = "supersecretkey"

DB = "database.db"
DATA_FILE = "resumes/data.json"

def connect_db():
    return sqlite3.connect(DB)

def init_db():
    con = connect_db()
    cur = con.cursor()
    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        email TEXT UNIQUE,
        password TEXT,
        is_admin INTEGER DEFAULT 0
    )
    """)
    con.commit()
    con.close()

init_db()

@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]
        db = connect_db()
        cur = db.cursor()
        cur.execute("SELECT * FROM users WHERE email=?", (email,))
        user = cur.fetchone()
        if user and check_password_hash(user[3], password):
            session["user"] = user[1]
            session["admin"] = user[4]
            return redirect("/dashboard")
    return render_template("auth/login.html")

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        db = connect_db()
        cur = db.cursor()
        cur.execute("INSERT INTO users (name,email,password) VALUES (?,?,?)",
        (request.form["name"], request.form["email"], generate_password_hash(request.form["password"])))
        db.commit()
        return redirect("/")
    return render_template("auth/register.html")

@app.route("/dashboard")
def dashboard():
    return render_template("dashboard.html")

@app.route("/resume", methods=["GET","POST"])
def resume():
    if request.method == "POST":
        data = dict(request.form)
        photo = request.files["photo"]
        path = f"static/uploads/{photo.filename}"
        photo.save(path)
        data["photo"] = path

        if not os.path.exists(DATA_FILE):
            with open(DATA_FILE, "w") as f:
                json.dump([], f)

        with open(DATA_FILE, "r+") as f:
            old = json.load(f)
            old.append(data)
            f.seek(0)
            json.dump(old, f, indent=4)

        session["resume"] = data
        return redirect("/preview")

    return render_template("resume_form.html")

@app.route("/preview")
def preview():
    return render_template("template1.html", data=session.get("resume"))

@app.route("/download")
def download():
    html = render_template("template1.html", data=session["resume"])
    pdf = pdfkit.from_string(html, False)
    return send_file(io.BytesIO(pdf), download_name="resume.pdf", as_attachment=True)

@app.route("/admin")
def admin():
    with open(DATA_FILE) as f:
        data = json.load(f)
    return render_template("admin.html", users=data)

if __name__ == "__main__":
    app.run(debug=True)
