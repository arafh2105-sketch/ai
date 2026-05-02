import os
from dotenv import load_dotenv
load_dotenv()

# ── Evolution API ──────────────────────────────────────────────────────────
EVOLUTION_BASE_URL = os.getenv("EVOLUTION_BASE_URL", "https://cst-evolution-api-da65edb0-d7394663.usecloudstation.com")
EVOLUTION_API_KEY  = os.getenv("EVOLUTION_API_KEY",  "594dca64305c4eec")
EVOLUTION_INSTANCE = os.getenv("EVOLUTION_INSTANCE", "Charlie")

# ── OpenAI ─────────────────────────────────────────────────────────────────
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL   = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

# ── Google Sheets ──────────────────────────────────────────────────────────
SHEET_ID                = os.getenv("GOOGLE_SHEET_ID", "1S2j9Sf5rqTSvnBXz_zpmWqXMf2PmskDdm9RY-4DhUoY")
GOOGLE_SERVICE_ACCOUNT  = os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON", "")

# ── Google Calendar ────────────────────────────────────────────────────────
GOOGLE_CALENDAR_ID = os.getenv("GOOGLE_CALENDAR_ID", "primary")

# ── Email notifications ────────────────────────────────────────────────────
TEAM_EMAIL    = os.getenv("TEAM_EMAIL", "arafh2105@gmail.com")
SMTP_HOST     = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT     = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER     = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")

# ── App ────────────────────────────────────────────────────────────────────
PORT       = int(os.getenv("PORT", 8000))
DB_PATH    = os.getenv("DB_PATH", "agent.db")
SECRET_KEY = os.getenv("WEBHOOK_SECRET", "")
