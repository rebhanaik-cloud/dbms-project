# EVENTORA: build and run guide
*Discover. Register. Experience.*

Do the phases in order. Do not move on until the **Check** passes.

## Phase 1: Install (about 20 min)
1. Python 3.10 or newer from python.org (tick **Add Python to PATH** on Windows).
2. MySQL Community Server 8 and MySQL Workbench. Write down the root password.
3. VS Code.

**Check:** `python --version` works and Workbench connects.

## Phase 2: Open the project (5 min)
Unzip, open the `eventora` folder in VS Code, open a terminal:

    python -m venv venv
    venv\Scripts\activate          (Mac/Linux: source venv/bin/activate)
    pip install -r requirements.txt

**Check:** pip finishes without errors.

| File | Purpose |
|---|---|
| database/*.sql | Tables, sample data, demo queries |
| config.py | MySQL password |
| db.py | Connection and query helpers |
| registration.py | The booking transaction |
| app.py | All web pages (routes) |
| templates/ | HTML |
| static/ | CSS and JavaScript |
| concurrency_test.py | Locking demonstration |

## Phase 3: Create the database (10 min)
In Workbench: File > Open SQL Script > `01_schema.sql`, run all (lightning icon). Then do the same with `02_sample_data.sql`.

**Check:** `SELECT * FROM eventora.event_summary;` shows 5 events.

## Phase 4: Understand the design (20 min)
Relationships:

    departments 1---N students 1---N registrations N---1 events N---1 categories
                                                          events N---1 venues
                                                          events N---1 admins

`registration_log` is filled by triggers.

**Normalization**
- Unnormalized: one sheet with student name, department, "events joined: A, B, C", venue, venue capacity.
- **1NF:** one value per cell, so each student-event pair gets its own row.
- **2NF:** no column depends on only part of the key (student, event). Student details move to `students`, event details to `events`.
- **3NF:** no non-key column depends on another non-key column. Venue capacity depends on the venue, so it moves to `venues`. Department and category names get their own tables.
- Seats left is not stored. The `event_summary` view calculates it.

## Phase 5: Run the website (10 min)
Put your MySQL password in `config.py`, then:

    python app.py

Open http://127.0.0.1:5000

- Admin: `admin` / `admin123` (use the Admin link)
- Student: `aarav@college.edu` / `student123`

**Check:** Log in as a student, register for an event, cancel it. Log in as admin, create an event.

## Phase 6: How the code works (20 min)
1. The browser asks for a URL, for example `/events`.
2. Flask finds the function marked `@app.route("/events")` in `app.py`.
3. That function runs SQL through `db.py`.
4. `render_template` puts the rows into an HTML file and sends it back.

Security to mention: passwords are hashed; `%s` placeholders stop SQL injection; a CSRF token protects forms; `login_required` separates student and admin pages.

## Phase 7: DBMS demonstrations (30 min)
Run `database/03_queries.sql` one statement at a time and take screenshots. Then:

    python concurrency_test.py

Expected: without locking, more than 1 booking for 1 seat; with `FOR UPDATE`, exactly 1.

**ACID in `registration.py`**
| Property | Meaning | In this project |
|---|---|---|
| Atomicity | All or nothing | `commit()` or `rollback()` |
| Consistency | Rules always hold | Keys, CHECK, UNIQUE, seat check |
| Isolation | Users do not disturb each other | `FOR UPDATE` row lock, READ COMMITTED |
| Durability | Saved data survives a crash | InnoDB redo log after commit |

**Concurrency:** two students see the last seat. Without a lock both read "0 booked" and both insert. `SELECT ... FOR UPDATE` makes the second wait until the first commits, so it then sees the seat is taken. This is pessimistic locking. The lock is per event, so other events are not slowed.

## Phase 8: Report and viva (30 min)
Report order: Abstract, Problem statement, Objectives, Technology, ER diagram, Schema, Normalization, Queries with output, Transactions and concurrency, Screenshots, Conclusion, Future scope (email alerts, waiting list, QR attendance).

1. **Primary vs foreign key?** Primary identifies a row; foreign points to another table's primary key.
2. **Why a registrations table?** Students and events are many-to-many.
3. **What is a view?** A saved query that behaves like a table.
4. **What is a trigger?** Code that runs automatically on insert, update or delete.
5. **WHERE vs HAVING?** WHERE filters rows; HAVING filters groups.
6. **Why indexes?** Faster searches, at the cost of extra space and slower writes.
7. **What is a deadlock?** Two transactions each waiting for the other's lock; MySQL rolls one back.
8. **DELETE vs TRUNCATE vs DROP?** Rows with conditions; all rows; the whole table.
9. **What does ON DELETE CASCADE do?** Deleting an event also deletes its registrations.
10. **Why READ COMMITTED?** After waiting for the lock, each query reads the latest committed data.

## Common errors
| Error | Fix |
|---|---|
| Access denied for user 'root' | Wrong password in config.py |
| Unknown database 'eventora' | Run Phase 3 |
| No module named flask / mysql | Activate venv, run pip install again |
| Can't connect to MySQL server | Start the MySQL service |
