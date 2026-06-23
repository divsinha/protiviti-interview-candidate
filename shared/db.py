"""
shared/db.py — Pluggable database layer.

Supports two backends:
  - SQLite  (local dev, single-user demo)
  - PostgreSQL (cloud deployment, multi-user)

The backend is auto-detected from config. All CRUD functions use
standard SQL that works on both. The only difference is the
connection function and placeholder style (? vs %s).

To switch backends:
  - Set DATABASE_URL env var to a postgres:// connection string, OR
  - Add [database] section to .streamlit/secrets.toml:
      [database]
      mode = "postgres"
      url = "postgresql://user:pass@host:5432/dbname"
"""

import json
import os
from datetime import datetime, timedelta
from contextlib import contextmanager

# ── Backend state ──
_config = None
_PH = "?"  # placeholder: "?" for sqlite, "%s" for postgres


def init_db(db_config: dict = None):
    """
    Initialize the database. Call once at app startup.
    Accepts an optional config dict, otherwise reads from shared.config.
    """
    global _config, _PH

    if db_config:
        _config = db_config
    else:
        from shared.config import get_db_config
        _config = get_db_config()

    if _config["mode"] == "postgres":
        _PH = "%s"
    else:
        _PH = "?"
        # Ensure data directory exists for SQLite
        os.makedirs(os.path.dirname(_config["path"]), exist_ok=True)

    # Create table
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(_sql("""
            CREATE TABLE IF NOT EXISTS interviews (
                interview_id    TEXT PRIMARY KEY,
                candidate_name  TEXT NOT NULL,
                candidate_email TEXT DEFAULT '',
                technology      TEXT NOT NULL,
                role_level      TEXT NOT NULL,
                status          TEXT DEFAULT 'Scheduled',
                scheduled_by    TEXT DEFAULT '',
                interview_date  TEXT,
                duration_seconds INTEGER,
                overall_score   REAL,
                scenario_score  INTEGER,
                scenario_band   TEXT,
                recommendation  TEXT,
                verdict_summary TEXT,
                scorecard_json  TEXT,
                transcript_json TEXT,
                recruiter_notes TEXT DEFAULT '',
                created_at      TEXT NOT NULL,
                completed_at    TEXT,
                expires_at      TEXT NOT NULL,
                email_sent      INTEGER DEFAULT 0
            )
        """))
        conn.commit()


def _sql(query: str) -> str:
    """Convert '?' placeholders to '%s' for PostgreSQL if needed."""
    if _config and _config["mode"] == "postgres":
        return query.replace("?", "%s")
    return query


@contextmanager
def _get_conn():
    """Get a database connection for the configured backend."""
    if _config["mode"] == "postgres":
        import psycopg2
        import psycopg2.extras
        conn = psycopg2.connect(_config["url"])
        try:
            yield conn
        finally:
            conn.close()
    else:
        import sqlite3
        conn = sqlite3.connect(_config["path"])
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()


def _fetchone(conn, query: str, params: tuple = ()) -> dict | None:
    """Execute query and return one row as dict."""
    cur = conn.cursor()
    if _config["mode"] == "postgres":
        import psycopg2.extras
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute(_sql(query), params)
    row = cur.fetchone()
    if row is None:
        return None
    return dict(row)


def _fetchall(conn, query: str, params: tuple = ()) -> list[dict]:
    """Execute query and return all rows as list of dicts."""
    cur = conn.cursor()
    if _config["mode"] == "postgres":
        import psycopg2.extras
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute(_sql(query), params)
    return [dict(r) for r in cur.fetchall()]


# ═══════════════════════════════════════
#  CREATE
# ═══════════════════════════════════════

def create_interview(interview_id: str, candidate_name: str, candidate_email: str,
                     technology: str, role_level: str, scheduled_by: str = "") -> dict:
    """Create a new scheduled interview session."""
    from shared.config import DATA_RETENTION_DAYS
    now = datetime.now().isoformat()
    expires = (datetime.now() + timedelta(days=DATA_RETENTION_DAYS)).isoformat()

    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(_sql("""
            INSERT INTO interviews (interview_id, candidate_name, candidate_email,
                technology, role_level, status, scheduled_by, created_at, expires_at)
            VALUES (?, ?, ?, ?, ?, 'Scheduled', ?, ?, ?)
        """), (interview_id, candidate_name, candidate_email,
               technology, role_level, scheduled_by, now, expires))
        conn.commit()

    return get_interview(interview_id)


# ═══════════════════════════════════════
#  READ
# ═══════════════════════════════════════

def get_interview(interview_id: str) -> dict | None:
    """Fetch a single interview by ID."""
    with _get_conn() as conn:
        return _fetchone(conn, "SELECT * FROM interviews WHERE interview_id = ?",
                         (interview_id,))


def get_all_interviews() -> list[dict]:
    """Fetch all interviews, newest first."""
    with _get_conn() as conn:
        return _fetchall(conn, "SELECT * FROM interviews ORDER BY created_at DESC")


def get_interviews_by_status(status: str) -> list[dict]:
    """Fetch interviews filtered by status."""
    with _get_conn() as conn:
        return _fetchall(conn,
            "SELECT * FROM interviews WHERE status = ? ORDER BY created_at DESC",
            (status,))


# ═══════════════════════════════════════
#  UPDATE
# ═══════════════════════════════════════

def start_interview(interview_id: str):
    """Mark an interview as In Progress."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(_sql(
            "UPDATE interviews SET status = 'In Progress', interview_date = ? WHERE interview_id = ?"
        ), (datetime.now().isoformat(), interview_id))
        conn.commit()


def complete_interview(interview_id: str, scorecard: dict, transcript: list,
                       duration_seconds: int):
    """Save completed interview results."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(_sql("""
            UPDATE interviews SET
                status = 'Completed',
                completed_at = ?,
                duration_seconds = ?,
                overall_score = ?,
                scenario_score = ?,
                scenario_band = ?,
                recommendation = ?,
                verdict_summary = ?,
                scorecard_json = ?,
                transcript_json = ?
            WHERE interview_id = ?
        """), (
            datetime.now().isoformat(),
            duration_seconds,
            scorecard.get("overall_score"),
            scorecard.get("scenario_score"),
            scorecard.get("scenario_band"),
            scorecard.get("recommendation"),
            scorecard.get("verdict_summary"),
            json.dumps(scorecard),
            json.dumps(transcript),
            interview_id
        ))
        conn.commit()


def update_recruiter_notes(interview_id: str, notes: str):
    """Save recruiter notes for an interview."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(_sql(
            "UPDATE interviews SET recruiter_notes = ? WHERE interview_id = ?"
        ), (notes, interview_id))
        conn.commit()


def mark_email_sent(interview_id: str):
    """Mark that the confirmation email has been sent."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(_sql(
            "UPDATE interviews SET email_sent = 1 WHERE interview_id = ?"
        ), (interview_id,))
        conn.commit()


# ═══════════════════════════════════════
#  DELETE / CLEANUP
# ═══════════════════════════════════════

def purge_expired() -> int:
    """Delete interviews past their retention period. Returns count deleted."""
    now = datetime.now().isoformat()
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(_sql("DELETE FROM interviews WHERE expires_at < ?"), (now,))
        count = cur.rowcount
        conn.commit()
        return count


def get_summary_stats() -> dict:
    """Get aggregate stats for the recruiter dashboard."""
    with _get_conn() as conn:
        def _count(q, params=()):
            cur = conn.cursor()
            cur.execute(_sql(q), params)
            return cur.fetchone()[0]

        total = _count("SELECT COUNT(*) FROM interviews")
        completed = _count("SELECT COUNT(*) FROM interviews WHERE status = 'Completed'")
        selected = _count("SELECT COUNT(*) FROM interviews WHERE recommendation = 'Selected'")
        not_selected = _count("SELECT COUNT(*) FROM interviews WHERE recommendation = 'Not Selected'")
        pending = _count("SELECT COUNT(*) FROM interviews WHERE status IN ('Scheduled', 'In Progress')")
        avg_score = _count("SELECT AVG(overall_score) FROM interviews WHERE overall_score IS NOT NULL")

    return {
        "total": total,
        "completed": completed,
        "selected": selected,
        "not_selected": not_selected,
        "pending": pending,
        "avg_score": round(avg_score, 1) if avg_score else 0,
    }