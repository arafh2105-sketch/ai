"""SQLite storage for customers, appointments, and conversation history."""

import sqlite3
import json
from datetime import datetime
from config import DB_PATH


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create tables if they don't exist."""
    with get_conn() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS customers (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            phone       TEXT UNIQUE,
            name        TEXT,
            email       TEXT,
            service     TEXT,
            notes       TEXT,
            created_at  TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS appointments (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            phone           TEXT,
            name            TEXT,
            service         TEXT,
            appt_date       TEXT,
            appt_time       TEXT,
            notes           TEXT,
            calendar_event  TEXT,
            created_at      TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS conversations (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            phone       TEXT,
            role        TEXT,
            content     TEXT,
            created_at  TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS seen_messages (
            msg_id TEXT PRIMARY KEY,
            created_at TEXT DEFAULT (datetime('now'))
        );
        """)
    print("✅ Database initialised")


# ── Customer ──────────────────────────────────────────────────────────────

def upsert_customer(phone: str, name: str = None, email: str = None,
                    service: str = None, notes: str = None):
    with get_conn() as conn:
        existing = conn.execute(
            "SELECT * FROM customers WHERE phone = ?", (phone,)
        ).fetchone()
        if existing:
            updates = {}
            if name:    updates["name"]    = name
            if email:   updates["email"]   = email
            if service: updates["service"] = service
            if notes:   updates["notes"]   = notes
            if updates:
                sets = ", ".join(f"{k}=?" for k in updates)
                conn.execute(
                    f"UPDATE customers SET {sets} WHERE phone=?",
                    list(updates.values()) + [phone]
                )
        else:
            conn.execute(
                "INSERT INTO customers (phone, name, email, service, notes) VALUES (?,?,?,?,?)",
                (phone, name or "Unknown", email, service, notes)
            )
        conn.commit()


def get_customer(phone: str) -> dict | None:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM customers WHERE phone=?", (phone,)
        ).fetchone()
        return dict(row) if row else None


def get_all_customers() -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM customers ORDER BY created_at DESC"
        ).fetchall()
        return [dict(r) for r in rows]


# ── Appointments ─────────────────────────────────────────────────────────

def save_appointment(phone: str, name: str, service: str,
                     appt_date: str, appt_time: str,
                     notes: str = None, calendar_event: str = None):
    with get_conn() as conn:
        conn.execute(
            """INSERT INTO appointments
               (phone, name, service, appt_date, appt_time, notes, calendar_event)
               VALUES (?,?,?,?,?,?,?)""",
            (phone, name, service, appt_date, appt_time, notes, calendar_event)
        )
        conn.commit()


def get_all_appointments() -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM appointments ORDER BY created_at DESC"
        ).fetchall()
        return [dict(r) for r in rows]


# ── Conversation history ──────────────────────────────────────────────────

def add_message(phone: str, role: str, content: str):
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO conversations (phone, role, content) VALUES (?,?,?)",
            (phone, role, content)
        )
        conn.commit()


def get_history(phone: str, limit: int = 12) -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            """SELECT role, content FROM conversations
               WHERE phone=?
               ORDER BY created_at DESC LIMIT ?""",
            (phone, limit)
        ).fetchall()
    return [{"role": r["role"], "content": r["content"]} for r in reversed(rows)]


# ── Deduplication ─────────────────────────────────────────────────────────

def is_seen(msg_id: str) -> bool:
    with get_conn() as conn:
        return conn.execute(
            "SELECT 1 FROM seen_messages WHERE msg_id=?", (msg_id,)
        ).fetchone() is not None


def mark_seen(msg_id: str):
    with get_conn() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO seen_messages (msg_id) VALUES (?)", (msg_id,)
        )
        conn.commit()
