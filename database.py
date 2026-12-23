"""SQL layer (SQLite): user registration, login and login history.

The UserDatabase class keeps two tables:
    users         - registered accounts
    login_events  - every login attempt (success = 1 / failure = 0)

Note: to keep the project simple, passwords are stored as plain text.
A real application would store only password hashes.

Run once from the project folder to create the database (optional):
    python database.py
"""

import sqlite3
from datetime import datetime

import pandas as pd


class UserDatabase:
    def __init__(self, db_path="users.db"):
        self.db_path = db_path
        self.create_tables()

    def connect(self):
        return sqlite3.connect(self.db_path)

    def create_tables(self):
        conn = self.connect()
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                username   TEXT NOT NULL UNIQUE,
                password   TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS login_events (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id    INTEGER NOT NULL,
                login_time TEXT NOT NULL,
                success    INTEGER NOT NULL
            )
        """)
        conn.commit()
        conn.close()

    def now(self):
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def check_registration_data(self, username, password, password_repeat):
        """Return an error message, or None if the data is correct."""
        if len(username) < 3:
            return "Username must have at least 3 characters."
        if not username.isalnum():
            return "Username can contain only letters and digits."
        if len(password) < 6:
            return "Password must have at least 6 characters."
        if password != password_repeat:
            return "Passwords do not match."
        return None

    def register(self, username, password):
        """Add a new user. Returns (True, message) or (False, error)."""
        conn = self.connect()
        try:
            conn.execute(
                "INSERT INTO users (username, password, created_at) VALUES (?, ?, ?)",
                (username, password, self.now()),
            )
            conn.commit()
            result = (True, "Account created. You can log in now.")
        except sqlite3.IntegrityError:
            result = (False, "This username is already taken.")
        conn.close()
        return result

    def login(self, username, password):
        """Check the username and password and save the attempt. Returns True or False."""
        conn = self.connect()
        row = conn.execute(
            "SELECT id, password FROM users WHERE username = ?", (username,)
        ).fetchone()

        if row is None:
            conn.close()
            return False

        user_id = row[0]
        if row[1] == password:
            success = 1
        else:
            success = 0

        conn.execute(
            "INSERT INTO login_events (user_id, login_time, success) VALUES (?, ?, ?)",
            (user_id, self.now(), success),
        )
        conn.commit()
        conn.close()
        return success == 1

    def run_query(self, sql, params=()):
        """Run a SELECT query and return the result as a pandas DataFrame."""
        conn = self.connect()
        df = pd.read_sql_query(sql, conn, params=params)
        conn.close()
        return df

    # ---------- Queries for the "Login statistics" tab ----------

    def get_totals(self):
        users = self.run_query("SELECT COUNT(*) AS n FROM users")["n"][0]
        attempts = self.run_query("SELECT COUNT(*) AS n FROM login_events")["n"][0]
        successful = self.run_query(
            "SELECT COUNT(*) AS n FROM login_events WHERE success = 1")["n"][0]
        return users, attempts, successful

    def get_logins_per_user(self):
        """JOIN + GROUP BY: login attempts for every user."""
        df = self.run_query("""
            SELECT u.username,
                   u.created_at       AS registered,
                   COUNT(e.id)        AS attempts,
                   SUM(e.success)     AS successful,
                   MAX(e.login_time)  AS last_attempt
            FROM users u
            JOIN login_events e ON e.user_id = u.id
            GROUP BY u.username, u.created_at
            ORDER BY attempts DESC
        """)
        df["failed"] = df["attempts"] - df["successful"]
        return df

    def get_logins_per_day(self):
        """GROUP BY day: number of attempts and users per day."""
        return self.run_query("""
            SELECT DATE(login_time)        AS day,
                   COUNT(*)                AS attempts,
                   SUM(success)            AS successful,
                   COUNT(DISTINCT user_id) AS users
            FROM login_events
            GROUP BY DATE(login_time)
            ORDER BY day DESC
        """)

    def get_failed_logins(self):
        """JOIN + WHERE: list of failed login attempts."""
        return self.run_query("""
            SELECT u.username, e.login_time
            FROM login_events e
            JOIN users u ON u.id = e.user_id
            WHERE e.success = 0
            ORDER BY e.login_time DESC
        """)

    def get_user_history(self, username):
        """Last 20 login attempts of one user."""
        df = self.run_query("""
            SELECT e.login_time, e.success
            FROM login_events e
            JOIN users u ON u.id = e.user_id
            WHERE u.username = ?
            ORDER BY e.login_time DESC
            LIMIT 20
        """, (username,))
        df["result"] = df["success"].replace({1: "success", 0: "failed"})
        return df[["login_time", "result"]]


if __name__ == "__main__":
    UserDatabase()
    print("Database ready: users.db")
