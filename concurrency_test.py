"""10 students try to grab 1 seat at the same moment.  Run: python concurrency_test.py"""
import threading
import time
from db import query, execute, get_connection
from registration import register_student


def unsafe_register(student_id, event_id):
    """WRONG on purpose: checks the seats without locking."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM registrations WHERE event_id=%s AND status='Confirmed'",
                (event_id,))
    booked = cur.fetchone()[0]
    time.sleep(0.5)                      # widens the gap so the bug shows up
    if booked < 1:
        cur.execute("INSERT INTO registrations (student_id, event_id) VALUES (%s,%s)",
                    (student_id, event_id))
        conn.commit()
    conn.close()


def run(label, function, event_id, students):
    execute("DELETE FROM registrations WHERE event_id=%s", (event_id,))
    threads = [threading.Thread(target=function, args=(s, event_id)) for s in students]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    n = query("SELECT COUNT(*) AS n FROM registrations WHERE event_id=%s", (event_id,), one=True)["n"]
    print(f"{label}: seats = 1, bookings made = {n}")


students = []
event_id = None
try:
    for i in range(10):
        students.append(execute(
            "INSERT INTO students (roll_no, full_name, email, password_hash, department_id, study_year) "
            "VALUES (%s,'Test Student',%s,'x',1,1)", (f"TEST{i}", f"test{i}@test.local")))
    event_id = execute(
        "INSERT INTO events (title, description, category_id, venue_id, event_date, start_time, max_seats, created_by) "
        "VALUES ('Concurrency Test','temp',1,1,CURDATE() + INTERVAL 99 DAY,'03:00',1,1)")
    run("WITHOUT locking", unsafe_register, event_id, students)
    run("WITH FOR UPDATE", register_student, event_id, students)
finally:
    # remove the temporary data
    if event_id:
        execute("DELETE FROM events WHERE event_id=%s", (event_id,))
    for s in students:
        execute("DELETE FROM students WHERE student_id=%s", (s,))
