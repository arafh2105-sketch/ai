"""
Google Sheets — Leads & Consultations
Sheet ID: 1S2j9Sf5rqTSvnBXz_zpmWqXMf2PmskDdm9RY-4DhUoY
Tabs: 'Leads'  and  'Consultations'
"""

import json
import logging
from datetime import datetime
from config import SHEET_ID, GOOGLE_SERVICE_ACCOUNT

log = logging.getLogger(__name__)

_gc = None
_sh = None


def _get_sheet():
    global _gc, _sh
    if _sh:
        return _sh
    if not GOOGLE_SERVICE_ACCOUNT:
        log.warning("GOOGLE_SERVICE_ACCOUNT_JSON not set — Sheets disabled")
        return None
    try:
        import gspread
        from google.oauth2.service_account import Credentials

        scopes = [
            "https://www.googleapis.com/auth/spreadsheets",
            "https://www.googleapis.com/auth/drive",
        ]
        creds = Credentials.from_service_account_info(
            json.loads(GOOGLE_SERVICE_ACCOUNT), scopes=scopes
        )
        _gc = gspread.authorize(creds)
        _sh = _gc.open_by_key(SHEET_ID)
        _ensure_tabs(_sh)
        log.info("✅ Google Sheets connected")
        return _sh
    except Exception as e:
        log.error(f"Sheets init failed: {e}")
        return None


def _ensure_tabs(sh):
    """Create Leads and Consultations tabs if missing."""
    existing = [ws.title for ws in sh.worksheets()]

    if "Leads" not in existing:
        ws = sh.add_worksheet(title="Leads", rows=1000, cols=10)
        ws.append_row(["Full Name", "Phone", "Email", "Status/Note", "Date Added"])
        log.info("Created 'Leads' tab")

    if "Consultations" not in existing:
        ws = sh.add_worksheet(title="Consultations", rows=1000, cols=10)
        ws.append_row(["Full Name", "Phone", "Email", "Date", "Time", "Purpose", "Booked At"])
        log.info("Created 'Consultations' tab")


def save_lead(name: str, phone: str, email: str = "", note: str = "New Lead"):
    sh = _get_sheet()
    if not sh:
        return
    try:
        ws = sh.worksheet("Leads")
        ws.append_row([
            name, phone, email or "", note,
            datetime.now().strftime("%Y-%m-%d %H:%M")
        ])
        log.info(f"Lead saved: {name} / {phone}")
    except Exception as e:
        log.error(f"save_lead failed: {e}")


def save_consultation(name: str, phone: str, email: str,
                       date: str, time: str, purpose: str):
    sh = _get_sheet()
    if not sh:
        return
    try:
        ws = sh.worksheet("Consultations")
        ws.append_row([
            name, phone, email or "", date, time, purpose,
            datetime.now().strftime("%Y-%m-%d %H:%M")
        ])
        log.info(f"Consultation saved: {name} on {date} at {time}")
    except Exception as e:
        log.error(f"save_consultation failed: {e}")
