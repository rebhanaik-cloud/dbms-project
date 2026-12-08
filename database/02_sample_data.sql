USE eventora;

-- Logins:  admin / admin123    and    any student email / student123
INSERT INTO admins (username, password_hash) VALUES ('admin', 'pbkdf2:sha256:1000000$hm7HEXUqYtAzs2ia$e1bdaceb1c2ed199117450a784438aaf94d81b54aa92f708d383fdc31f9ab69b');

INSERT INTO departments (department_name) VALUES
('Computer Science'), ('Information Technology'), ('Electronics'), ('Mechanical'), ('Civil');

INSERT INTO students (roll_no, full_name, email, password_hash, department_id, study_year) VALUES
('CS001','Aarav Sharma','aarav@college.edu','pbkdf2:sha256:1000000$2SxzlVWOjRLW8buY$f9946dd8672857a6bb2a6079b2974656450fe869cebc7647d91317a496ad1f21',1,2),
('CS002','Diya Patel','diya@college.edu','pbkdf2:sha256:1000000$2SxzlVWOjRLW8buY$f9946dd8672857a6bb2a6079b2974656450fe869cebc7647d91317a496ad1f21',1,3),
('IT001','Kabir Singh','kabir@college.edu','pbkdf2:sha256:1000000$2SxzlVWOjRLW8buY$f9946dd8672857a6bb2a6079b2974656450fe869cebc7647d91317a496ad1f21',2,2),
('EC001','Ananya Rao','ananya@college.edu','pbkdf2:sha256:1000000$2SxzlVWOjRLW8buY$f9946dd8672857a6bb2a6079b2974656450fe869cebc7647d91317a496ad1f21',3,1),
('ME001','Rohan Verma','rohan@college.edu','pbkdf2:sha256:1000000$2SxzlVWOjRLW8buY$f9946dd8672857a6bb2a6079b2974656450fe869cebc7647d91317a496ad1f21',4,4);

INSERT INTO categories (category_name) VALUES ('Technical'), ('Cultural'), ('Sports'), ('Workshop');

INSERT INTO venues (venue_name, capacity) VALUES
('Main Auditorium',500), ('Seminar Hall',120), ('Computer Lab 1',60), ('Sports Ground',1000);

-- Dates are relative to today, so the sample events are always upcoming
INSERT INTO events (title, description, category_id, venue_id, event_date, start_time, max_seats, created_by) VALUES
('CodeSprint Hackathon','A one day team coding challenge.',1,3,CURDATE() + INTERVAL 10 DAY,'09:00',40,1),
('Rhythm Night','Music and dance performances by students.',2,1,CURDATE() + INTERVAL 15 DAY,'17:30',400,1),
('Inter-Department Football','Knockout football tournament.',3,4,CURDATE() + INTERVAL 20 DAY,'08:00',100,1),
('SQL Bootcamp','Hands-on MySQL: joins, transactions and indexes.',4,3,CURDATE() + INTERVAL 7 DAY,'10:00',30,1),
('AI Seminar','Talk on practical uses of artificial intelligence.',1,2,CURDATE() + INTERVAL 25 DAY,'11:00',2,1);

INSERT INTO registrations (student_id, event_id) VALUES (1,1),(2,1),(3,1),(1,4),(4,2),(5,3),(2,5);
