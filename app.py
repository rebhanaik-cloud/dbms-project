"""EVENTORA - main Flask application. Run: python app.py"""
import secrets
from datetime import date
from functools import wraps

import mysql.connector
from flask import Flask, render_template, request, redirect, url_for, session, flash, abort
from werkzeug.security import generate_password_hash, check_password_hash

from config import SECRET_KEY
from db import query, execute
from registration import register_student

app = Flask(__name__)
app.secret_key = SECRET_KEY


# ---------- security helpers ----------
@app.before_request
def check_csrf():
    """Every POST form must carry the secret token (stops forged requests)."""
    if request.method == "POST":
        token = session.get("csrf")
        if not token or token != request.form.get("csrf"):
            abort(400)


@app.context_processor
def add_csrf():
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    return {"csrf": session["csrf"]}


def login_required(role):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if session.get("role") != role:
                flash("Please log in first.", "error")
                return redirect(url_for("admin_login" if role == "admin" else "login"))
            return view(*args, **kwargs)
        return wrapped
    return decorator


def log_in(role, user_id, name):
    session.clear()
    session.update(role=role, user_id=user_id, name=name)


# ---------- public pages ----------
@app.route("/")
def home():
    events = query("""SELECT * FROM event_summary WHERE status='Open' AND event_date >= CURDATE()
                      ORDER BY event_date LIMIT 3""")
    return render_template("home.html", events=events)


@app.route("/events")
def events():
    search = request.args.get("q", "").strip()
    category = request.args.get("category", "")
    sql = "SELECT * FROM event_summary WHERE status <> 'Cancelled' AND event_date >= CURDATE()"
    params = []
    if search:
        sql += " AND title LIKE %s"
        params.append(f"%{search}%")
    if category:
        sql += " AND category_id = %s"
        params.append(category)
    return render_template("events.html", events=query(sql + " ORDER BY event_date", params),
                           categories=query("SELECT * FROM categories"),
                           search=search, category=category)


@app.route("/events/<int:event_id>")
def event_detail(event_id):
    event = query("SELECT * FROM event_summary WHERE event_id=%s", (event_id,), one=True)
    if not event:
        abort(404)
    mine = None
    if session.get("role") == "student":
        mine = query("""SELECT * FROM registrations WHERE student_id=%s AND event_id=%s
                        AND status='Confirmed'""", (session["user_id"], event_id), one=True)
    return render_template("event_detail.html", event=event, mine=mine,
                           past=event["event_date"] < date.today())


# ---------- student portal ----------
@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        f = request.form
        if len(f["password"]) < 6:
            flash("Password must be at least 6 characters.", "error")
        else:
            try:
                new_id = execute(
                    """INSERT INTO students (roll_no, full_name, email, password_hash,
                       department_id, study_year) VALUES (%s,%s,%s,%s,%s,%s)""",
                    (f["roll_no"].strip(), f["full_name"].strip(), f["email"].strip().lower(),
                     generate_password_hash(f["password"], method="pbkdf2:sha256"),
                     f["department_id"], f["study_year"]))
                log_in("student", new_id, f["full_name"].strip())
                flash("Welcome to Eventora!", "success")
                return redirect(url_for("events"))
            except mysql.connector.IntegrityError:
                flash("That email or roll number is already registered.", "error")
    return render_template("signup.html", departments=query("SELECT * FROM departments"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = query("SELECT * FROM students WHERE email=%s",
                     (request.form["email"].strip().lower(),), one=True)
        if user and check_password_hash(user["password_hash"], request.form["password"]):
            log_in("student", user["student_id"], user["full_name"])
            return redirect(url_for("events"))
        flash("Wrong email or password.", "error")
    return render_template("login.html", admin=False)


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("home"))


@app.route("/events/<int:event_id>/register", methods=["POST"])
@login_required("student")
def register(event_id):
    ok, message = register_student(session["user_id"], event_id)
    flash(message, "success" if ok else "error")
    return redirect(url_for("event_detail", event_id=event_id))


@app.route("/my-registrations")
@login_required("student")
def my_registrations():
    rows = query("""SELECT r.registration_id, r.status, r.registered_at,
                           e.event_id, e.title, e.event_date, e.start_time, v.venue_name,
                           e.status AS event_status, e.event_date >= CURDATE() AS upcoming
                    FROM registrations r
                    JOIN events e ON e.event_id = r.event_id
                    JOIN venues v ON v.venue_id = e.venue_id
                    WHERE r.student_id = %s ORDER BY e.event_date""", (session["user_id"],))
    return render_template("my_registrations.html", rows=rows)


@app.route("/registrations/<int:reg_id>/cancel", methods=["POST"])
@login_required("student")
def cancel_registration(reg_id):
    # student_id in the WHERE clause stops anyone cancelling someone else's booking
    execute("UPDATE registrations SET status='Cancelled' WHERE registration_id=%s AND student_id=%s",
            (reg_id, session["user_id"]))
    flash("Registration cancelled.", "success")
    return redirect(url_for("my_registrations"))


# ---------- admin portal ----------
@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        user = query("SELECT * FROM admins WHERE username=%s", (request.form["username"],), one=True)
        if user and check_password_hash(user["password_hash"], request.form["password"]):
            log_in("admin", user["admin_id"], user["username"])
            return redirect(url_for("dashboard"))
        flash("Wrong username or password.", "error")
    return render_template("login.html", admin=True)


@app.route("/admin")
@login_required("admin")
def dashboard():
    stats = query("""SELECT (SELECT COUNT(*) FROM students) AS students,
                            (SELECT COUNT(*) FROM events) AS events,
                            (SELECT COUNT(*) FROM registrations WHERE status='Confirmed') AS bookings""",
                  one=True)
    by_category = query("""SELECT c.category_name, COUNT(r.registration_id) AS total
                           FROM categories c
                           LEFT JOIN events e ON e.category_id = c.category_id
                           LEFT JOIN registrations r ON r.event_id = e.event_id AND r.status='Confirmed'
                           GROUP BY c.category_id, c.category_name ORDER BY total DESC""")
    events = query("SELECT * FROM event_summary ORDER BY event_date")
    return render_template("admin/dashboard.html", stats=stats, by_category=by_category, events=events)


@app.route("/admin/events/new", methods=["GET", "POST"])
@app.route("/admin/events/<int:event_id>/edit", methods=["GET", "POST"])
@login_required("admin")
def event_form(event_id=None):
    event = None
    if event_id:
        event = query("SELECT * FROM event_summary WHERE event_id=%s", (event_id,), one=True)
        if not event:
            abort(404)

    if request.method == "POST":
        f = request.form
        venue = query("SELECT capacity FROM venues WHERE venue_id=%s", (f["venue_id"],), one=True)
        seats = int(f["max_seats"] or 0)
        if not venue or seats < 1 or seats > venue["capacity"]:
            flash("Seats must be at least 1 and within the venue capacity.", "error")
        elif event and seats < event["booked"]:
            flash("Seats cannot be fewer than the bookings already made.", "error")
        else:
            values = [f["title"].strip(), f["description"].strip(), f["category_id"], f["venue_id"],
                      f["event_date"], f["start_time"], seats, f["status"]]
            try:
                if event:
                    execute("""UPDATE events SET title=%s, description=%s, category_id=%s, venue_id=%s,
                               event_date=%s, start_time=%s, max_seats=%s, status=%s
                               WHERE event_id=%s""", values + [event_id])
                else:
                    execute("""INSERT INTO events (title, description, category_id, venue_id,
                               event_date, start_time, max_seats, status, created_by)
                               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)""", values + [session["user_id"]])
                flash("Event saved.", "success")
                return redirect(url_for("dashboard"))
            except mysql.connector.IntegrityError:
                flash("That venue is already booked at that date and time.", "error")

    start = ""
    if event:   # MySQL returns TIME as a duration; turn it into HH:MM
        minutes = int(event["start_time"].total_seconds()) // 60
        start = f"{minutes // 60:02d}:{minutes % 60:02d}"
    return render_template("admin/event_form.html", event=event, start=start,
                           categories=query("SELECT * FROM categories"),
                           venues=query("SELECT * FROM venues"))


@app.route("/admin/events/<int:event_id>/delete", methods=["POST"])
@login_required("admin")
def delete_event(event_id):
    execute("DELETE FROM events WHERE event_id=%s", (event_id,))   # registrations cascade
    flash("Event deleted.", "success")
    return redirect(url_for("dashboard"))


@app.route("/admin/events/<int:event_id>/participants")
@login_required("admin")
def participants(event_id):
    event = query("SELECT * FROM event_summary WHERE event_id=%s", (event_id,), one=True)
    if not event:
        abort(404)
    rows = query("""SELECT s.roll_no, s.full_name, s.email, d.department_name, r.registered_at
                    FROM registrations r
                    JOIN students s ON s.student_id = r.student_id
                    JOIN departments d ON d.department_id = s.department_id
                    WHERE r.event_id=%s AND r.status='Confirmed'
                    ORDER BY r.registered_at""", (event_id,))
    return render_template("admin/participants.html", event=event, rows=rows)


if __name__ == "__main__":
    app.run(debug=True)   # debug=True is for your own laptop only
