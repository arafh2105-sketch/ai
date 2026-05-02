#!/usr/bin/env python3
"""
Luqman AI — One-click setup script.
Run this ONCE in CloudStation terminal:
  python3 setup.py
"""

import os, textwrap

BASE = "/opt/luqman-ai"
os.makedirs(BASE, exist_ok=True)
os.chdir(BASE)
print(f"📁 Working in {BASE}")

# ── .env ──────────────────────────────────────────────────────────────────
env = """EVOLUTION_BASE_URL=https://cst-evolution-api-da65edb0-d7394663.usecloudstation.com
EVOLUTION_API_KEY=594dca64305c4eec
EVOLUTION_INSTANCE=Charlie
OPENAI_API_KEY=sk-REPLACE-WITH-YOUR-KEY
OPENAI_MODEL=gpt-4o-mini
GOOGLE_SHEET_ID=1S2j9Sf5rqTSvnBXz_zpmWqXMf2PmskDdm9RY-4DhUoY
GOOGLE_SERVICE_ACCOUNT_JSON=
GOOGLE_CALENDAR_ID=primary
TEAM_EMAIL=arafh2105@gmail.com
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=arafh2105@gmail.com
SMTP_PASSWORD=
PORT=8000
DB_PATH=agent.db
WEBHOOK_SECRET=
"""
open(".env", "w").write(env)
print("✅ .env created")

# ── config.py ─────────────────────────────────────────────────────────────
open("config.py", "w").write(textwrap.dedent("""
import os
from dotenv import load_dotenv
load_dotenv()

EVOLUTION_BASE_URL = os.getenv("EVOLUTION_BASE_URL")
EVOLUTION_API_KEY  = os.getenv("EVOLUTION_API_KEY")
EVOLUTION_INSTANCE = os.getenv("EVOLUTION_INSTANCE", "Charlie")
OPENAI_API_KEY     = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL       = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
SHEET_ID           = os.getenv("GOOGLE_SHEET_ID", "")
GOOGLE_SERVICE_ACCOUNT = os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON", "")
GOOGLE_CALENDAR_ID = os.getenv("GOOGLE_CALENDAR_ID", "primary")
TEAM_EMAIL         = os.getenv("TEAM_EMAIL", "arafh2105@gmail.com")
SMTP_HOST          = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT          = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER          = os.getenv("SMTP_USER", "")
SMTP_PASSWORD      = os.getenv("SMTP_PASSWORD", "")
PORT               = int(os.getenv("PORT", 8000))
DB_PATH            = os.getenv("DB_PATH", "agent.db")
SECRET_KEY         = os.getenv("WEBHOOK_SECRET", "")
""").strip())
print("✅ config.py created")

# ── whatsapp.py ───────────────────────────────────────────────────────────
open("whatsapp.py", "w").write(textwrap.dedent("""
import httpx, logging
from config import EVOLUTION_BASE_URL, EVOLUTION_API_KEY, EVOLUTION_INSTANCE

log = logging.getLogger(__name__)
HEADERS = {"apikey": EVOLUTION_API_KEY, "Content-Type": "application/json"}

def get_real_number(key):
    alt = key.get("remoteJidAlt", "")
    if alt: return alt.replace("@s.whatsapp.net", "")
    return key.get("remoteJid", "").replace("@s.whatsapp.net", "")

def extract_text(message):
    return (
        message.get("conversation") or
        message.get("extendedTextMessage", {}).get("text") or
        message.get("imageMessage", {}).get("caption") or ""
    )

def is_incoming_dm(data):
    key = data.get("key", {})
    if key.get("fromMe", True): return False
    if "@g.us" in key.get("remoteJid", ""): return False
    return True

async def send_message(number, text):
    url = f"{EVOLUTION_BASE_URL}/message/sendText/{EVOLUTION_INSTANCE}"
    async with httpx.AsyncClient(timeout=15) as c:
        r = await c.post(url, headers=HEADERS, json={"number": number, "text": text})
        r.raise_for_status()
        return r.json()

async def send_typing(number, duration_ms=1200):
    try:
        url = f"{EVOLUTION_BASE_URL}/chat/sendPresence/{EVOLUTION_INSTANCE}"
        async with httpx.AsyncClient(timeout=8) as c:
            await c.post(url, headers=HEADERS,
                json={"number": number, "options": {"presence": "composing", "delay": duration_ms}})
    except Exception as e:
        log.warning(f"Typing skipped: {e}")
""").strip())
print("✅ whatsapp.py created")

# ── database.py ───────────────────────────────────────────────────────────
open("database.py", "w").write(textwrap.dedent("""
import sqlite3
from config import DB_PATH

def get_conn():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    return c

def init_db():
    with get_conn() as c:
        c.executescript('''
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            phone TEXT UNIQUE, name TEXT, email TEXT,
            service TEXT, notes TEXT,
            created_at TEXT DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            phone TEXT, name TEXT, service TEXT,
            appt_date TEXT, appt_time TEXT,
            notes TEXT, calendar_event TEXT,
            created_at TEXT DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            phone TEXT, role TEXT, content TEXT,
            created_at TEXT DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS seen_messages (
            msg_id TEXT PRIMARY KEY,
            created_at TEXT DEFAULT (datetime('now'))
        );
        ''')
    print("✅ DB ready")

def upsert_customer(phone, name=None, email=None, service=None, notes=None):
    with get_conn() as c:
        row = c.execute("SELECT * FROM customers WHERE phone=?", (phone,)).fetchone()
        if row:
            upd = {k:v for k,v in [("name",name),("email",email),("service",service),("notes",notes)] if v}
            if upd:
                sets = ", ".join(f"{k}=?" for k in upd)
                c.execute(f"UPDATE customers SET {sets} WHERE phone=?", list(upd.values())+[phone])
        else:
            c.execute("INSERT INTO customers (phone,name,email,service,notes) VALUES (?,?,?,?,?)",
                      (phone, name or "Unknown", email, service, notes))
        c.commit()

def get_customer(phone):
    with get_conn() as c:
        row = c.execute("SELECT * FROM customers WHERE phone=?", (phone,)).fetchone()
        return dict(row) if row else None

def get_all_customers():
    with get_conn() as c:
        return [dict(r) for r in c.execute("SELECT * FROM customers ORDER BY created_at DESC").fetchall()]

def save_appointment(phone, name, service, appt_date, appt_time, notes=None, calendar_event=None):
    with get_conn() as c:
        c.execute("INSERT INTO appointments (phone,name,service,appt_date,appt_time,notes,calendar_event) VALUES (?,?,?,?,?,?,?)",
                  (phone,name,service,appt_date,appt_time,notes,calendar_event))
        c.commit()

def get_all_appointments():
    with get_conn() as c:
        return [dict(r) for r in c.execute("SELECT * FROM appointments ORDER BY created_at DESC").fetchall()]

def add_message(phone, role, content):
    with get_conn() as c:
        c.execute("INSERT INTO conversations (phone,role,content) VALUES (?,?,?)", (phone,role,content))
        c.commit()

def get_history(phone, limit=10):
    with get_conn() as c:
        rows = c.execute("SELECT role,content FROM conversations WHERE phone=? ORDER BY created_at DESC LIMIT ?", (phone,limit)).fetchall()
    return [{"role":r["role"],"content":r["content"]} for r in reversed(rows)]

def is_seen(msg_id):
    with get_conn() as c:
        return c.execute("SELECT 1 FROM seen_messages WHERE msg_id=?", (msg_id,)).fetchone() is not None

def mark_seen(msg_id):
    with get_conn() as c:
        c.execute("INSERT OR IGNORE INTO seen_messages (msg_id) VALUES (?)", (msg_id,))
        c.commit()
""").strip())
print("✅ database.py created")

# ── sheets.py ─────────────────────────────────────────────────────────────
open("sheets.py", "w").write(textwrap.dedent("""
import json, logging
from datetime import datetime
from config import SHEET_ID, GOOGLE_SERVICE_ACCOUNT

log = logging.getLogger(__name__)
_sh = None

def _get_sheet():
    global _sh
    if _sh: return _sh
    if not GOOGLE_SERVICE_ACCOUNT: return None
    try:
        import gspread
        from google.oauth2.service_account import Credentials
        creds = Credentials.from_service_account_info(
            json.loads(GOOGLE_SERVICE_ACCOUNT),
            scopes=["https://www.googleapis.com/auth/spreadsheets","https://www.googleapis.com/auth/drive"])
        gc = gspread.authorize(creds)
        _sh = gc.open_by_key(SHEET_ID)
        _ensure(_sh)
        return _sh
    except Exception as e:
        log.error(f"Sheets: {e}"); return None

def _ensure(sh):
    tabs = [w.title for w in sh.worksheets()]
    if "Leads" not in tabs:
        w = sh.add_worksheet("Leads", 1000, 10)
        w.append_row(["Full Name","Phone","Email","Status/Note","Date Added"])
    if "Consultations" not in tabs:
        w = sh.add_worksheet("Consultations", 1000, 10)
        w.append_row(["Full Name","Phone","Email","Date","Time","Purpose","Booked At"])

def save_lead(name, phone, email="", note="New Lead"):
    sh = _get_sheet()
    if not sh: return
    try:
        sh.worksheet("Leads").append_row([name, phone, email or "", note, datetime.now().strftime("%Y-%m-%d %H:%M")])
    except Exception as e: log.error(f"save_lead: {e}")

def save_consultation(name, phone, email, date, time, purpose):
    sh = _get_sheet()
    if not sh: return
    try:
        sh.worksheet("Consultations").append_row([name, phone, email or "", date, time, purpose, datetime.now().strftime("%Y-%m-%d %H:%M")])
    except Exception as e: log.error(f"save_consultation: {e}")
""").strip())
print("✅ sheets.py created")

# ── emailer.py ────────────────────────────────────────────────────────────
open("emailer.py", "w").write(textwrap.dedent("""
import smtplib, logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from config import SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, TEAM_EMAIL

log = logging.getLogger(__name__)

def _send(to, subject, body):
    if not SMTP_USER or not SMTP_PASSWORD:
        log.warning("SMTP not set — email skipped"); return
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"]    = SMTP_USER
        msg["To"]      = to
        msg.attach(MIMEText(body, "plain", "utf-8"))
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as s:
            s.starttls(); s.login(SMTP_USER, SMTP_PASSWORD)
            s.sendmail(SMTP_USER, to, msg.as_string())
        log.info(f"Email → {to}")
    except Exception as e: log.error(f"Email failed: {e}")

def send_client_confirmation(email, name, date, time, purpose):
    if not email: return
    _send(email, "Appointment Confirmed — Bin Luqman Ltd",
        f"Dear {name},\\n\\nYour appointment is confirmed! ✅\\n\\nDate: {date}\\nTime: {time}\\nPurpose: {purpose}\\n\\nOur team will contact you shortly.\\n\\nBin Luqman Ltd | +880 1677-339859")

def send_team_notification(name, phone, email, date, time, purpose):
    _send(TEAM_EMAIL, f"New Appointment: {name} on {date}",
        f"New booking via WhatsApp:\\n\\nClient: {name}\\nPhone: {phone}\\nEmail: {email or 'N/A'}\\nDate: {date}\\nTime: {time}\\nPurpose: {purpose}\\n\\n— Luqman AI")

def send_error_notification(error, phone):
    _send(TEAM_EMAIL, "⚠️ Luqman AI Error", f"Error for {phone}:\\n{error}")
""").strip())
print("✅ emailer.py created")

# ── calendar_handler.py ───────────────────────────────────────────────────
open("calendar_handler.py", "w").write(textwrap.dedent("""
import json, logging
from datetime import datetime, timedelta
from config import GOOGLE_SERVICE_ACCOUNT, GOOGLE_CALENDAR_ID

log = logging.getLogger(__name__)

def create_calendar_event(name, phone, service, date_str, time_str, notes=None, email=None):
    if not GOOGLE_SERVICE_ACCOUNT: return None
    try:
        from google.oauth2.service_account import Credentials
        from googleapiclient.discovery import build
        creds = Credentials.from_service_account_info(
            json.loads(GOOGLE_SERVICE_ACCOUNT),
            scopes=["https://www.googleapis.com/auth/calendar"])
        svc = build("calendar","v3",credentials=creds,cache_discovery=False)
        start = datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M")
        end   = start + timedelta(hours=1)
        body  = {"summary": f"Consultation — {name} ({service})",
                 "description": f"Client: {name}\\nPhone: {phone}\\nNotes: {notes or ''}",
                 "start": {"dateTime": start.isoformat(), "timeZone": "Asia/Dhaka"},
                 "end":   {"dateTime": end.isoformat(),   "timeZone": "Asia/Dhaka"},
                 "attendees": [{"email": email}] if email else []}
        ev = svc.events().insert(calendarId=GOOGLE_CALENDAR_ID, body=body,
                                  sendUpdates="all" if email else "none").execute()
        return ev.get("htmlLink")
    except Exception as e:
        log.error(f"Calendar: {e}"); return None
""").strip())
print("✅ calendar_handler.py created")

# ── knowledge_base download notice ────────────────────────────────────────
if not os.path.exists("knowledge_base.txt"):
    open("knowledge_base.txt", "w").write("# Upload knowledge_base.txt from the zip file")
    print("⚠️  Upload knowledge_base.txt from the zip manually")
else:
    print("✅ knowledge_base.txt found")

print("\n" + "="*50)
print("✅ All files created in", BASE)
print("="*50)
print("\nNEXT STEP — edit your OpenAI key:")
print(f"  nano {BASE}/.env")
print("\nThen run:")
print("  pip install fastapi uvicorn httpx openai python-dotenv gspread google-auth google-api-python-client")
print("  uvicorn main:app --host 0.0.0.0 --port 8000")
