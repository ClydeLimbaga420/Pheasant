
import json
import sqlite3

from pathlib import Path
from datetime import datetime, timezone


BASE_DIR = Path(__file__).resolve().parent.parent
DATABASE_DIR = BASE_DIR / "database"
DATABASE_PATH = DATABASE_DIR / "pheasant.db"


def get_connection():
    """Create a connection to the Pheasant database."""

    DATABASE_DIR.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def initialize_database():
    """Create the database tables if they do not exist."""

    with get_connection() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS scans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                account_email TEXT,
                scanned_at TEXT NOT NULL,
                total_emails INTEGER NOT NULL DEFAULT 0
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS emails (
                gmail_id TEXT PRIMARY KEY,
                thread_id TEXT,
                sender_name TEXT,
                sender_email TEXT,
                subject TEXT,
                email_date TEXT,
                snippet TEXT,
                category TEXT,
                recommendation TEXT,
                reason TEXT,
                age_days INTEGER,
                first_seen TEXT NOT NULL,
                last_seen TEXT NOT NULL
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS scan_emails (
                scan_id INTEGER NOT NULL,
                gmail_id TEXT NOT NULL,
                category TEXT,
                recommendation TEXT,
                reason TEXT,
                age_days INTEGER,
                PRIMARY KEY (scan_id, gmail_id),
                FOREIGN KEY (scan_id)
                    REFERENCES scans(id) ON DELETE CASCADE,
                FOREIGN KEY (gmail_id)
                    REFERENCES emails(gmail_id) ON DELETE CASCADE
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_emails_category
            ON emails(category)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_emails_recommendation
            ON emails(recommendation)
        """)

    print("[PHEASANT DB] Database initialized.")


def save_scan_results(emails, account_email=None):
    """Save a completed scan and its email analysis."""

    scanned_at = datetime.now(timezone.utc).isoformat()

    with get_connection() as connection:

        cursor = connection.execute("""
            INSERT INTO scans (
                account_email,
                scanned_at,
                total_emails
            )
            VALUES (?, ?, ?)
        """, (
            account_email,
            scanned_at,
            len(emails)
        ))

        scan_id = cursor.lastrowid

        for email in emails:

            cleanup = email.get("cleanup", {})

            gmail_id = email.get("id")

            if not gmail_id:
                continue

            reasons = cleanup.get("reason", [])

            reason_json = json.dumps(reasons)

            values = (
                email.get("thread_id"),
                email.get("sender_name"),
                email.get("sender_email"),
                email.get("subject"),
                email.get("date"),
                email.get("snippet"),
                email.get("category", "Uncertain"),
                cleanup.get("recommendation", "Keep"),
                reason_json,
                cleanup.get("age_days"),
                scanned_at
            )

            connection.execute("""
                INSERT INTO emails (
                    gmail_id,
                    thread_id,
                    sender_name,
                    sender_email,
                    subject,
                    email_date,
                    snippet,
                    category,
                    recommendation,
                    reason,
                    age_days,
                    first_seen,
                    last_seen
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)

                ON CONFLICT(gmail_id) DO UPDATE SET
                    thread_id = excluded.thread_id,
                    sender_name = excluded.sender_name,
                    sender_email = excluded.sender_email,
                    subject = excluded.subject,
                    email_date = excluded.email_date,
                    snippet = excluded.snippet,
                    category = excluded.category,
                    recommendation = excluded.recommendation,
                    reason = excluded.reason,
                    age_days = excluded.age_days,
                    last_seen = excluded.last_seen
            """, (
                gmail_id,
                *values[:-1],
                scanned_at,
                scanned_at
            ))

            connection.execute("""
                INSERT OR REPLACE INTO scan_emails (
                    scan_id,
                    gmail_id,
                    category,
                    recommendation,
                    reason,
                    age_days
                )
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                scan_id,
                gmail_id,
                email.get("category", "Uncertain"),
                cleanup.get("recommendation", "Keep"),
                reason_json,
                cleanup.get("age_days")
            ))

    print(
        f"[PHEASANT DB] Saved {len(emails)} email results "
        f"under scan #{scan_id}."
    )

    return scan_id


def get_scan_history(limit=20):
    """Retrieve recent scan history."""

    with get_connection() as connection:

        rows = connection.execute("""
            SELECT *
            FROM scans
            ORDER BY scanned_at DESC
            LIMIT ?
        """, (limit,)).fetchall()

        return [dict(row) for row in rows]


def get_saved_emails(limit=100):
    """Retrieve the most recently analyzed emails."""

    with get_connection() as connection:

        rows = connection.execute("""
            SELECT *
            FROM emails
            ORDER BY last_seen DESC
            LIMIT ?
        """, (limit,)).fetchall()

        return [dict(row) for row in rows]


def get_database_summary():
    """Return basic database statistics."""

    with get_connection() as connection:

        total_emails = connection.execute("""
            SELECT COUNT(*) FROM emails
        """).fetchone()[0]

        total_scans = connection.execute("""
            SELECT COUNT(*) FROM scans
        """).fetchone()[0]

        cleanup_candidates = connection.execute("""
            SELECT COUNT(*)
            FROM emails
            WHERE recommendation = 'Cleanup Candidate'
        """).fetchone()[0]

        return {
            "total_emails": total_emails,
            "total_scans": total_scans,
            "cleanup_candidates": cleanup_candidates
        }
