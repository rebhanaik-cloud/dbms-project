"""Seat booking as ONE transaction. This is the heart of the DBMS project."""
from db import get_connection


def register_student(student_id, event_id):
    """Return (success, message)."""
    conn = get_connection()
    try:
        conn.start_transaction(isolation_level="READ COMMITTED")
        cur = conn.cursor(dictionary=True)

        # 1. Lock this event's row. Other people booking the same event wait here.
        cur.execute("""SELECT max_seats, status, event_date >= CURDATE() AS upcoming
                       FROM events WHERE event_id = %s FOR UPDATE""", (event_id,))
        event = cur.fetchone()
        if not event or event["status"] != "Open" or not event["upcoming"]:
            conn.rollback()
            return False, "Registration is not open for this event."

        # 2. Already registered?
        cur.execute("""SELECT registration_id, status FROM registrations
                       WHERE student_id = %s AND event_id = %s""", (student_id, event_id))
        existing = cur.fetchone()
        if existing and existing["status"] == "Confirmed":
            conn.rollback()
            return False, "You are already registered."

        # 3. Any seat left?
        cur.execute("""SELECT COUNT(*) AS booked FROM registrations
                       WHERE event_id = %s AND status = 'Confirmed'""", (event_id,))
        if cur.fetchone()["booked"] >= event["max_seats"]:
            conn.rollback()
            return False, "Sorry, this event is full."

        # 4. Book it (or revive a cancelled booking)
        if existing:
            cur.execute("""UPDATE registrations SET status = 'Confirmed',
                           registered_at = CURRENT_TIMESTAMP
                           WHERE registration_id = %s""", (existing["registration_id"],))
        else:
            cur.execute("INSERT INTO registrations (student_id, event_id) VALUES (%s, %s)",
                        (student_id, event_id))

        conn.commit()     # makes it permanent and releases the lock
        return True, "Registration confirmed."
    except Exception:
        conn.rollback()   # any error: undo everything
        return False, "Something went wrong. Please try again."
    finally:
        conn.close()
