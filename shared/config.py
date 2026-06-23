"""
shared/config.py — Central configuration for both apps.

Database config priority:
  1. Streamlit secrets (st.secrets["database"]) — for cloud deployment
  2. Environment variables (DATABASE_URL) — for Docker/production
  3. Fallback to local SQLite — for local development
"""

import os

# ── Resolve paths relative to repo root ──
# Works whether app.py is at root or inside a subfolder
_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.dirname(_THIS_DIR)  # repo root (one level up from shared/)

# ── Database Configuration ──
# DB_MODE: "sqlite" or "postgres"
# Automatically detected from environment / secrets
DB_MODE = os.getenv("DB_MODE", "sqlite")
DB_PATH = os.path.join(BASE_DIR, "data", "interviews.db")  # SQLite path
DATABASE_URL = os.getenv("DATABASE_URL", "")  # PostgreSQL connection string

def get_db_config() -> dict:
    """
    Resolve database config from Streamlit secrets → env vars → fallback.
    Returns {"mode": "sqlite"|"postgres", "path": ..., "url": ...}
    """
    mode = DB_MODE
    path = DB_PATH
    url = DATABASE_URL

    # Try Streamlit secrets first (cloud deployment)
    try:
        import streamlit as st
        if "database" in st.secrets:
            db_sec = st.secrets["database"]
            mode = db_sec.get("mode", mode)
            url = db_sec.get("url", url)
            path = db_sec.get("path", path)
    except Exception:
        pass

    # Auto-detect: if DATABASE_URL is set, switch to postgres
    if url and not url.startswith("sqlite"):
        mode = "postgres"

    return {"mode": mode, "path": path, "url": url}


# ── Paths ──
PROMPTS_DIR = os.path.join(BASE_DIR, "prompts")

# ── App Settings ──
QUESTIONS_PER_INTERVIEW = 10
INTERVIEW_LINK_EXPIRY_DAYS = 7
DATA_RETENTION_DAYS = 90
CANDIDATE_APP_URL = os.getenv("CANDIDATE_APP_URL", "http://localhost:8501")

# Try Streamlit secrets for CANDIDATE_APP_URL
try:
    import streamlit as _st_cfg
    _cau = _st_cfg.secrets.get("CANDIDATE_APP_URL", None)
    if _cau:
        CANDIDATE_APP_URL = _cau
except Exception:
    pass

# ── OpenAI ──
def get_openai_key() -> str | None:
    """Resolve OpenAI key from Streamlit secrets → env var."""
    # Try Streamlit secrets first
    try:
        import streamlit as st
        key = st.secrets.get("OPENAI_API_KEY", None)
        if key:
            return key
    except Exception:
        pass
    return os.getenv("OPENAI_API_KEY")

# ── Protiviti Brand Colors ──
NAVY = "#002B49"
NAVY_LIGHT = "#003D6B"
ORANGE = "#F37021"
ORANGE_LIGHT = "#F5914D"
WHITE = "#FFFFFF"
CREAM = "#FAF8F5"
GRAY_50 = "#F9FAFB"
GRAY_100 = "#F3F4F6"
GRAY_200 = "#E5E7EB"
GRAY_400 = "#9CA3AF"
GRAY_600 = "#4B5563"
GRAY_800 = "#1F2937"
GREEN = "#059669"
GREEN_LIGHT = "#D1FAE5"
YELLOW = "#D97706"
YELLOW_LIGHT = "#FEF3C7"
RED = "#DC2626"
RED_LIGHT = "#FEE2E2"
BLUE = "#2563EB"
BLUE_LIGHT = "#DBEAFE"

# ── Recruiter Credentials (demo only — production uses Entra ID) ──
DEMO_USERS = {
    "admin": {"name": "Admin User", "password": "protiviti2026"},
    "recruiter1": {"name": "Priya Mehta", "password": "recruit123"},
    "recruiter2": {"name": "Rahul Kapoor", "password": "recruit123"},
}