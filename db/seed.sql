INSERT OR IGNORE INTO guides (id, full_name, phone, email, experience_years) VALUES
    (1, 'Анна Смирнова', '+7 900 123-45-67', 'anna.smirnova@example.com', 5),
    (2, 'Игорь Волков', '+7 900 234-56-78', 'igor.volkov@example.com', 8);

INSERT OR IGNORE INTO clients (id, full_name, phone, email) VALUES
    (1, 'Мария Петрова', '+7 911 111-22-33', 'maria.petrova@example.com'),
    (2, 'Павел Иванов', '+7 911 444-55-66', 'pavel.ivanov@example.com');

INSERT OR IGNORE INTO tours (id, guide_id, name, description, meeting_point, duration_minutes, price, max_participants) VALUES
    (1, 1, 'Исторический центр', 'Пешая экскурсия по главным достопримечательностям центра города.', 'Площадь Революции, 1', 120, 1500.00, 20),
    (2, 2, 'Музеи и галереи', 'Посещение городского музея и современной художественной галереи.', 'Вход в музей, ул. Центральная, 10', 180, 2200.00, 15);

INSERT OR IGNORE INTO bookings (id, tour_id, client_id, booking_date, participants_count, status) VALUES
    (1, 1, 1, '2026-06-15', 2, 'confirmed'),
    (2, 2, 2, '2026-06-20', 1, 'new');
