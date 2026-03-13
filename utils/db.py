import sqlite3
import json
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "fitcoach.db"


def get_conn():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_conn() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS profiles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER UNIQUE NOT NULL REFERENCES users(id),
                name TEXT,
                age INTEGER,
                sex TEXT,
                height_cm REAL,
                weight_kg REAL,
                body_fat_pct REAL,
                goals TEXT,
                target_weight_kg REAL,
                timeline_weeks INTEGER,
                injuries TEXT,
                medical_conditions TEXT,
                diet_type TEXT,
                food_allergies TEXT,
                meals_per_day INTEGER,
                activity_level TEXT,
                work_schedule TEXT,
                sessions_per_week INTEGER,
                session_length_mins INTEGER,
                experience_level TEXT,
                preferred_style TEXT,
                equipment TEXT,
                stress_level TEXT,
                sleep_hours REAL,
                supplements TEXT,
                created_at TEXT DEFAULT (datetime('now')),
                updated_at TEXT DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS plans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id),
                plan_type TEXT NOT NULL,
                content TEXT NOT NULL,
                generated_at TEXT DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS workout_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id),
                date TEXT NOT NULL,
                day_name TEXT,
                session_goal TEXT,
                exercises_json TEXT,
                notes TEXT,
                energy_level INTEGER,
                created_at TEXT DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS body_metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id),
                date TEXT NOT NULL,
                weight_kg REAL,
                body_fat_pct REAL,
                notes TEXT,
                created_at TEXT DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS settings (
                user_id INTEGER PRIMARY KEY REFERENCES users(id),
                anthropic_api_key TEXT,
                updated_at TEXT DEFAULT (datetime('now'))
            );
        """)


# ─── Users ────────────────────────────────────────────────────────────────────

def create_user(username: str, email: str, password_hash: str) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
            (username, email, password_hash),
        )
        return cur.lastrowid


def get_user_by_username(username: str) -> dict | None:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()
        return dict(row) if row else None


def get_user_by_email(email: str) -> dict | None:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE email = ?", (email,)
        ).fetchone()
        return dict(row) if row else None


# ─── Profiles ─────────────────────────────────────────────────────────────────

_PROFILE_SCHEMA_COLS = {
    "user_id", "name", "age", "sex", "height_cm", "weight_kg", "body_fat_pct",
    "goals", "target_weight_kg", "timeline_weeks", "injuries", "medical_conditions",
    "diet_type", "food_allergies", "meals_per_day", "activity_level", "work_schedule",
    "sessions_per_week", "session_length_mins", "experience_level", "preferred_style",
    "equipment", "stress_level", "sleep_hours", "supplements", "updated_at",
}


def save_profile(user_id: int, data: dict):
    """Insert or replace profile for a user. Strips any non-schema keys."""
    # Strip metadata / unknown keys so we never try to INSERT id, created_at, etc.
    clean = {k: v for k, v in data.items() if k in _PROFILE_SCHEMA_COLS}

    json_fields = ["goals", "injuries", "equipment", "supplements"]
    for f in json_fields:
        if f in clean and isinstance(clean[f], (list, dict)):
            clean[f] = json.dumps(clean[f])

    clean["user_id"] = user_id
    clean["updated_at"] = datetime.utcnow().isoformat()

    cols = ", ".join(clean.keys())
    placeholders = ", ".join(["?" for _ in clean])
    update_clause = ", ".join([f"{k} = excluded.{k}" for k in clean if k != "user_id"])

    with get_conn() as conn:
        conn.execute(
            f"""
            INSERT INTO profiles ({cols}) VALUES ({placeholders})
            ON CONFLICT(user_id) DO UPDATE SET {update_clause}
            """,
            list(clean.values()),
        )


def get_profile(user_id: int) -> dict | None:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM profiles WHERE user_id = ?", (user_id,)
        ).fetchone()
    if not row:
        return None
    profile = dict(row)
    for f in ["goals", "injuries", "equipment", "supplements"]:
        if profile.get(f):
            try:
                profile[f] = json.loads(profile[f])
            except (json.JSONDecodeError, TypeError):
                pass
    return profile


# ─── Plans ────────────────────────────────────────────────────────────────────

def save_plan(user_id: int, plan_type: str, content: str):
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO plans (user_id, plan_type, content) VALUES (?, ?, ?)",
            (user_id, plan_type, content),
        )


def get_latest_plan(user_id: int, plan_type: str = "combined") -> dict | None:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM plans WHERE user_id = ? AND plan_type = ? ORDER BY generated_at DESC LIMIT 1",
            (user_id, plan_type),
        ).fetchone()
        return dict(row) if row else None


def get_all_plans(user_id: int) -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM plans WHERE user_id = ? ORDER BY generated_at DESC",
            (user_id,),
        ).fetchall()
        return [dict(r) for r in rows]


# ─── Workout Logs ─────────────────────────────────────────────────────────────

def log_workout(user_id: int, date: str, day_name: str, session_goal: str,
                exercises: list, notes: str, energy_level: int):
    with get_conn() as conn:
        conn.execute(
            """INSERT INTO workout_logs
               (user_id, date, day_name, session_goal, exercises_json, notes, energy_level)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (user_id, date, day_name, session_goal, json.dumps(exercises), notes, energy_level),
        )


def get_workout_logs(user_id: int, limit: int = 30) -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM workout_logs WHERE user_id = ? ORDER BY date DESC LIMIT ?",
            (user_id, limit),
        ).fetchall()
    result = []
    for r in rows:
        d = dict(r)
        try:
            d["exercises_json"] = json.loads(d["exercises_json"] or "[]")
        except (json.JSONDecodeError, TypeError):
            d["exercises_json"] = []
        result.append(d)
    return result


def get_workout_log_by_date(user_id: int, date: str) -> dict | None:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM workout_logs WHERE user_id = ? AND date = ?",
            (user_id, date),
        ).fetchone()
    if not row:
        return None
    d = dict(row)
    try:
        d["exercises_json"] = json.loads(d["exercises_json"] or "[]")
    except (json.JSONDecodeError, TypeError):
        d["exercises_json"] = []
    return d


def get_workout_streak(user_id: int) -> int:
    """Count consecutive days with logged workouts up to today."""
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT DISTINCT date FROM workout_logs WHERE user_id = ? ORDER BY date DESC",
            (user_id,),
        ).fetchall()
    if not rows:
        return 0
    dates = [row["date"] for row in rows]
    today = datetime.utcnow().date().isoformat()
    streak = 0
    from datetime import date, timedelta
    check = date.today()
    for d in dates:
        if d == check.isoformat():
            streak += 1
            check -= timedelta(days=1)
        elif d < check.isoformat():
            break
    return streak


# ─── Body Metrics ─────────────────────────────────────────────────────────────

def log_metric(user_id: int, date: str, weight_kg: float = None,
               body_fat_pct: float = None, notes: str = ""):
    with get_conn() as conn:
        conn.execute(
            """INSERT INTO body_metrics (user_id, date, weight_kg, body_fat_pct, notes)
               VALUES (?, ?, ?, ?, ?)""",
            (user_id, date, weight_kg, body_fat_pct, notes),
        )


def get_metrics(user_id: int, limit: int = 90) -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM body_metrics WHERE user_id = ? ORDER BY date DESC LIMIT ?",
            (user_id, limit),
        ).fetchall()
        return [dict(r) for r in rows]


# ─── Settings ─────────────────────────────────────────────────────────────────

def save_setting(user_id: int, key: str, value: str):
    with get_conn() as conn:
        conn.execute(
            f"""INSERT INTO settings (user_id, {key}, updated_at)
                VALUES (?, ?, datetime('now'))
                ON CONFLICT(user_id) DO UPDATE SET {key} = excluded.{key}, updated_at = excluded.updated_at""",
            (user_id, value),
        )


def get_setting(user_id: int, key: str) -> str | None:
    with get_conn() as conn:
        row = conn.execute(
            f"SELECT {key} FROM settings WHERE user_id = ?", (user_id,)
        ).fetchone()
        return row[key] if row else None


# Initialise DB on first import
init_db()
