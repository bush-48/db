PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS guides (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    phone TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    experience_years INTEGER NOT NULL CHECK (experience_years >= 0)
);

CREATE TABLE IF NOT EXISTS clients (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    phone TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS tours (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    guide_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    description TEXT NOT NULL,
    meeting_point TEXT NOT NULL,
    duration_minutes INTEGER NOT NULL CHECK (duration_minutes > 0),
    price REAL NOT NULL CHECK (price >= 0),
    max_participants INTEGER NOT NULL CHECK (max_participants > 0),
    FOREIGN KEY (guide_id) REFERENCES guides (id) ON UPDATE CASCADE ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS bookings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tour_id INTEGER NOT NULL,
    client_id INTEGER NOT NULL,
    booking_date TEXT NOT NULL,
    participants_count INTEGER NOT NULL CHECK (participants_count > 0),
    status TEXT NOT NULL CHECK (status IN ('new', 'confirmed', 'cancelled', 'completed')),
    FOREIGN KEY (tour_id) REFERENCES tours (id) ON UPDATE CASCADE ON DELETE RESTRICT,
    FOREIGN KEY (client_id) REFERENCES clients (id) ON UPDATE CASCADE ON DELETE RESTRICT
);

CREATE INDEX IF NOT EXISTS idx_tours_guide_id ON tours (guide_id);
CREATE INDEX IF NOT EXISTS idx_bookings_tour_id ON bookings (tour_id);
CREATE INDEX IF NOT EXISTS idx_bookings_client_id ON bookings (client_id);
