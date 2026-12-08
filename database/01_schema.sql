-- EVENTORA schema (MySQL 8). WARNING: re-running this deletes all data.
DROP DATABASE IF EXISTS eventora;
CREATE DATABASE eventora;
USE eventora;

CREATE TABLE admins (
    admin_id      INT AUTO_INCREMENT PRIMARY KEY,
    username      VARCHAR(50)  NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL
);

CREATE TABLE departments (
    department_id   INT AUTO_INCREMENT PRIMARY KEY,
    department_name VARCHAR(80) NOT NULL UNIQUE
);

CREATE TABLE students (
    student_id    INT AUTO_INCREMENT PRIMARY KEY,
    roll_no       VARCHAR(20)  NOT NULL UNIQUE,
    full_name     VARCHAR(100) NOT NULL,
    email         VARCHAR(120) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    department_id INT NOT NULL,
    study_year    TINYINT NOT NULL CHECK (study_year BETWEEN 1 AND 4),
    created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (department_id) REFERENCES departments(department_id)
);

CREATE TABLE categories (
    category_id   INT AUTO_INCREMENT PRIMARY KEY,
    category_name VARCHAR(50) NOT NULL UNIQUE
);

CREATE TABLE venues (
    venue_id   INT AUTO_INCREMENT PRIMARY KEY,
    venue_name VARCHAR(100) NOT NULL UNIQUE,
    capacity   INT NOT NULL CHECK (capacity > 0)
);

CREATE TABLE events (
    event_id    INT AUTO_INCREMENT PRIMARY KEY,
    title       VARCHAR(150) NOT NULL,
    description TEXT NOT NULL,
    category_id INT NOT NULL,
    venue_id    INT NOT NULL,
    event_date  DATE NOT NULL,
    start_time  TIME NOT NULL,
    max_seats   INT NOT NULL CHECK (max_seats > 0),
    status      ENUM('Open','Closed','Cancelled') NOT NULL DEFAULT 'Open',
    created_by  INT NOT NULL,
    FOREIGN KEY (category_id) REFERENCES categories(category_id),
    FOREIGN KEY (venue_id)    REFERENCES venues(venue_id),
    FOREIGN KEY (created_by)  REFERENCES admins(admin_id),
    UNIQUE (venue_id, event_date, start_time)   -- no double booking at the same start time
);

-- Resolves the many-to-many relationship between students and events
CREATE TABLE registrations (
    registration_id INT AUTO_INCREMENT PRIMARY KEY,
    student_id      INT NOT NULL,
    event_id        INT NOT NULL,
    status          ENUM('Confirmed','Cancelled') NOT NULL DEFAULT 'Confirmed',
    registered_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (student_id, event_id),
    FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE,
    FOREIGN KEY (event_id)   REFERENCES events(event_id)     ON DELETE CASCADE
);

CREATE TABLE registration_log (
    log_id          INT AUTO_INCREMENT PRIMARY KEY,
    registration_id INT NOT NULL,
    old_status      VARCHAR(20),
    new_status      VARCHAR(20) NOT NULL,
    changed_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_events_date ON events(event_date);
CREATE INDEX idx_reg_event_status ON registrations(event_id, status);

-- VIEW: seats are calculated, never stored, so they can never disagree
CREATE VIEW event_summary AS
SELECT e.event_id, e.title, e.description, e.event_date, e.start_time,
       e.max_seats, e.status, e.category_id, e.venue_id,
       c.category_name, v.venue_name,
       COUNT(r.registration_id)               AS booked,
       e.max_seats - COUNT(r.registration_id) AS seats_left
FROM events e
JOIN categories c ON c.category_id = e.category_id
JOIN venues v     ON v.venue_id    = e.venue_id
LEFT JOIN registrations r ON r.event_id = e.event_id AND r.status = 'Confirmed'
GROUP BY e.event_id, c.category_name, v.venue_name;

-- TRIGGERS: keep a history of every registration change
DELIMITER $$
CREATE TRIGGER trg_reg_insert AFTER INSERT ON registrations
FOR EACH ROW
BEGIN
    INSERT INTO registration_log (registration_id, old_status, new_status)
    VALUES (NEW.registration_id, NULL, NEW.status);
END$$

CREATE TRIGGER trg_reg_update AFTER UPDATE ON registrations
FOR EACH ROW
BEGIN
    IF OLD.status <> NEW.status THEN
        INSERT INTO registration_log (registration_id, old_status, new_status)
        VALUES (NEW.registration_id, OLD.status, NEW.status);
    END IF;
END$$

-- STORED PROCEDURE: participants of one event
CREATE PROCEDURE event_participants(IN p_event_id INT)
BEGIN
    SELECT s.roll_no, s.full_name, d.department_name, r.registered_at
    FROM registrations r
    JOIN students s    ON s.student_id    = r.student_id
    JOIN departments d ON d.department_id = s.department_id
    WHERE r.event_id = p_event_id AND r.status = 'Confirmed'
    ORDER BY r.registered_at;
END$$
DELIMITER ;
