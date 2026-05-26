# INFO: This script is responsible for creating the database schema for the event management application. It connects to the MySQL database using credentials from the .env file, and executes a series of SQL statements to create the necessary tables and relationships.

import pymysql
from urllib.parse import urlparse
from dotenv import load_dotenv
import os

load_dotenv(dotenv_path="../.env")

db_url = os.getenv("DATABASE_URL")
url = urlparse(db_url)

print(db_url)
connection = {
    "host": url.hostname,
    "port": url.port or 3306,
    "user": url.username,
    "password": url.password,
    "database": url.path.lstrip("/"),  # type: ignore #NOTE: this comment is only for the linter to ignore the fact that url.path is a string and we are calling lstrip on it, which is valid for strings.
}

schema_sql = """

CREATE TABLE IF NOT EXISTS users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    first_name VARCHAR(50),
    last_name VARCHAR(50),
    email VARCHAR(120) UNIQUE NOT NULL,
    phone VARCHAR(20),
    password VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS guest_preferences (
    preference_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT UNIQUE,
    preferred_city VARCHAR(100),
    max_travel_km INT,
    budget_range VARCHAR(50),
    indoor_outdoor ENUM('indoor','outdoor','both'),
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS venues (
    venue_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    name VARCHAR(150),
    address TEXT,
    city VARCHAR(100),
    latitude DECIMAL(10,7),
    longitude DECIMAL(10,7),
    capacity INT,
    price_range VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX ix_venues_user_id (user_id),
    CONSTRAINT fk_venues_user_id FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS events (
    event_id INT AUTO_INCREMENT PRIMARY KEY,
    creator_id INT,
    venue_id INT,
    title VARCHAR(150),
    description TEXT,
    event_date DATETIME,
    capacity INT,
    rsvp_deadline DATETIME,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (creator_id) REFERENCES users(user_id) ON DELETE CASCADE,
    FOREIGN KEY (venue_id) REFERENCES venues(venue_id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS venue_ratings (
    rating_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    venue_id INT,
    rating INT,
    review TEXT,
    UNIQUE KEY uq_venue_ratings_user_venue (user_id, venue_id),
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    FOREIGN KEY (venue_id) REFERENCES venues(venue_id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS event_guests (
    event_guest_id INT AUTO_INCREMENT PRIMARY KEY,
    event_id INT,
    user_id INT,
    rsvp_status ENUM('going','not_going','maybe') DEFAULT 'maybe',
    rsvp_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    qr_token VARCHAR(255),
    UNIQUE(event_id, user_id),
    FOREIGN KEY (event_id) REFERENCES events(event_id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS waitlist (
    waitlist_id INT AUTO_INCREMENT PRIMARY KEY,
    event_id INT,
    user_id INT,
    position INT,
    added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(event_id, user_id),
    FOREIGN KEY (event_id) REFERENCES events(event_id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS reminders (
    reminder_id INT AUTO_INCREMENT PRIMARY KEY,
    event_id INT,
    reminder_type ENUM('email','sms','push'),
    scheduled_time DATETIME,
    sent BOOLEAN DEFAULT FALSE,
    FOREIGN KEY (event_id) REFERENCES events(event_id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS checkins (
    checkin_id INT AUTO_INCREMENT PRIMARY KEY,
    event_id INT,
    user_id INT,
    qr_token VARCHAR(255),
    checked_in BOOLEAN DEFAULT FALSE,
    checkin_time DATETIME,
    UNIQUE(event_id, user_id),
    FOREIGN KEY (event_id) REFERENCES events(event_id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
) ENGINE=InnoDB;

"""


def ensure_venue_owner_column(cursor):
    cursor.execute(
        """
        SELECT COUNT(*)
        FROM information_schema.columns
        WHERE table_schema = DATABASE()
          AND table_name = 'venues'
          AND column_name = 'user_id'
        """
    )
    if cursor.fetchone()[0] == 0:
        cursor.execute("ALTER TABLE venues ADD COLUMN user_id INT NULL AFTER venue_id")

    cursor.execute(
        """
        SELECT COUNT(*)
        FROM information_schema.statistics
        WHERE table_schema = DATABASE()
          AND table_name = 'venues'
          AND index_name = 'ix_venues_user_id'
        """
    )
    if cursor.fetchone()[0] == 0:
        cursor.execute("CREATE INDEX ix_venues_user_id ON venues (user_id)")

    cursor.execute(
        """
        SELECT COUNT(*)
        FROM information_schema.referential_constraints
        WHERE constraint_schema = DATABASE()
          AND table_name = 'venues'
          AND constraint_name = 'fk_venues_user_id'
        """
    )
    if cursor.fetchone()[0] == 0:
        cursor.execute(
            """
            ALTER TABLE venues
            ADD CONSTRAINT fk_venues_user_id
            FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE SET NULL
            """
        )


def ensure_venue_rating_unique_constraint(cursor):
    cursor.execute(
        """
        SELECT COUNT(*)
        FROM information_schema.statistics
        WHERE table_schema = DATABASE()
          AND table_name = 'venue_ratings'
          AND index_name = 'uq_venue_ratings_user_venue'
        """
    )
    if cursor.fetchone()[0] == 0:
        cursor.execute(
            """
            ALTER TABLE venue_ratings
            ADD CONSTRAINT uq_venue_ratings_user_venue UNIQUE (user_id, venue_id)
            """
        )


def run():
    conn = pymysql.connect(**connection)
    cursor = conn.cursor()

    for statement in schema_sql.split(";"):
        stmt = statement.strip()
        if stmt:
            cursor.execute(stmt)

    ensure_venue_owner_column(cursor)
    ensure_venue_rating_unique_constraint(cursor)

    conn.commit()
    cursor.close()
    conn.close()
    print("Database schema created successfully.")


if __name__ == "__main__":
    run()
