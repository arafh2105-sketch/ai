"""
Google Calendar integration (optional).
Set GOOGLE_SERVICE_ACCOUNT_JSON and GOOGLE_CALENDAR_ID in .env to enable.
Falls back gracefully if not configured.
"""

import json
import logging
from datetime import datetime, timedelta

log = logging.getLogger(__name__)


def _get_service():
    """Return a Google Calendar service object, or None if not configured."""
    from config import GOOGLE_SERVICE_ACCOUNT, GOOGLE_CALENDAR_ID
    if not GOOGLE_SERVICE_ACCOUNT:
        return None, None
    try:
        from google.oauth2.service_account import Credentials
        from googleapiclient.discovery import build

        scopes = ["https://www.googleapis.com/auth/calendar"]
        creds = Credentials.from_service_account_info(
            json.loads(GOOGLE_SERVICE_ACCOUNT), scopes=scopes
        )
        service = build("calendar", "v3", credentials=creds, cache_discovery=False)
        return service, GOOGLE_CALENDAR_ID or "primary"
    except Exception as e:
        log.error(f"Calendar init failed: {e}")
        return None, None


def create_calendar_event(name: str, phone: str, service: str,
                           date_str: str, time_str: str,
                           notes: str = None, email: str = None) -> str | None:
    """
    Create a Google Calendar event for the appointment.
    Returns the event URL or None if Calendar is not configured / creation failed.
    """
    service, calendar_id = _get_service()
    if not service:
        log.info("Calendar not configured — skipping event creation")
        return None

    try:
        # Parse date and time
        dt_str = f"{date_str} {time_str}"
        try:
            start_dt = datetime.strptime(dt_str, "%Y-%m-%d %H:%M")
        except ValueError:
            start_dt = datetime.strptime(dt_str, "%Y-%m-%d %I:%M %p")

        end_dt = start_dt + timedelta(hours=1)

        attendees = []
        if email:
            attendees.append({"email": email})

        event_body = {
            "summary": f"Consultation — {name} ({service})",
            "description": (
                f"Customer: {name}\n"
                f"Phone: {phone}\n"
                f"Service: {service}\n"
                f"Notes: {notes or 'None'}"
            ),
            "start": {"dateTime": start_dt.isoformat(), "timeZone": "UTC"},
            "end":   {"dateTime": end_dt.isoformat(),   "timeZone": "UTC"},
            "attendees": attendees,
            "reminders": {
                "useDefault": False,
                "overrides": [
                    {"method": "email",  "minutes": 1440},
                    {"method": "popup",  "minutes": 30},
                ],
            },
        }

        event = service.events().insert(
            calendarId=calendar_id,
            body=event_body,
            sendUpdates="all" if attendees else "none",
        ).execute()

        link = event.get("htmlLink", "")
        log.info(f"Calendar event created: {link}")
        return link

    except Exception as e:
        log.error(f"Calendar event creation failed: {e}")
        return None
