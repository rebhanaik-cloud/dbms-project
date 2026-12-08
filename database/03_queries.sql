-- Run these one at a time in MySQL Workbench and show the output in your report.
USE eventora;

-- 1. SELECT with WHERE and ORDER BY
SELECT title, event_date FROM events WHERE status = 'Open' ORDER BY event_date;

-- 2. INNER JOIN of three tables
SELECT s.full_name, e.title, r.registered_at
FROM registrations r
JOIN students s ON s.student_id = r.student_id
JOIN events e   ON e.event_id   = r.event_id
WHERE r.status = 'Confirmed';

-- 3. LEFT JOIN: students with no registrations are still listed
SELECT s.full_name, COUNT(r.registration_id) AS total
FROM students s
LEFT JOIN registrations r ON r.student_id = s.student_id AND r.status = 'Confirmed'
GROUP BY s.student_id, s.full_name;

-- 4. GROUP BY with HAVING
SELECT event_id, COUNT(*) AS booked FROM registrations
WHERE status = 'Confirmed' GROUP BY event_id HAVING COUNT(*) >= 2;

-- 5. Subquery: events with above-average bookings
SELECT title, booked FROM event_summary
WHERE booked > (SELECT AVG(booked) FROM event_summary);

-- 6. NOT EXISTS: students who never registered
SELECT full_name FROM students s
WHERE NOT EXISTS (SELECT 1 FROM registrations r WHERE r.student_id = s.student_id);

-- 7. View
SELECT title, booked, seats_left FROM event_summary;

-- 8. Stored procedure
CALL event_participants(1);

-- 9. Trigger output
UPDATE registrations SET status = 'Cancelled' WHERE registration_id = 1;
SELECT * FROM registration_log ORDER BY log_id DESC LIMIT 3;
UPDATE registrations SET status = 'Confirmed' WHERE registration_id = 1;

-- 10. Index usage
EXPLAIN SELECT * FROM events WHERE event_date = CURDATE() + INTERVAL 10 DAY;

-- 11. Transaction with ROLLBACK
START TRANSACTION;
DELETE FROM registrations WHERE event_id = 1;
SELECT COUNT(*) FROM registrations WHERE event_id = 1;   -- 0
ROLLBACK;
SELECT COUNT(*) FROM registrations WHERE event_id = 1;   -- rows are back

-- 12. SAVEPOINT
START TRANSACTION;
UPDATE events SET max_seats = 50 WHERE event_id = 1;
SAVEPOINT after_seats;
UPDATE events SET status = 'Closed' WHERE event_id = 1;
ROLLBACK TO after_seats;     -- status change undone, seat change kept
COMMIT;
UPDATE events SET max_seats = 40 WHERE event_id = 1;

-- 13. LOCKING DEMO: open TWO query tabs with separate connections.
-- Tab A:  START TRANSACTION; SELECT * FROM events WHERE event_id = 5 FOR UPDATE;
-- Tab B:  START TRANSACTION; SELECT * FROM events WHERE event_id = 5 FOR UPDATE;  -- waits
-- Tab A:  COMMIT;   -- Tab B now continues
-- Tab B:  COMMIT;
