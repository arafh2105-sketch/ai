"""
Email notifications — appointment confirmations & team alerts.
Uses SMTP (Gmail by default). Set SMTP_USER + SMTP_PASSWORD in .env.
"""

import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from config import SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, TEAM_EMAIL

log = logging.getLogger(__name__)


def _send(to: str, subject: str, body: str):
    if not SMTP_USER or not SMTP_PASSWORD:
        log.warning("SMTP not configured — email skipped")
        return False
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"]    = SMTP_USER
        msg["To"]      = to
        msg.attach(MIMEText(body, "plain", "utf-8"))

        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.ehlo()
            server.starttls()
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.sendmail(SMTP_USER, to, msg.as_string())

        log.info(f"Email sent → {to}")
        return True
    except Exception as e:
        log.error(f"Email failed → {to}: {e}")
        return False


def send_client_confirmation(email: str, name: str, date: str,
                              time: str, purpose: str):
    """Send appointment confirmation to the client."""
    if not email:
        return
    subject = "Appointment Confirmation — Bin Luqman Ltd"
    body = f"""Dear {name},

Your appointment has been confirmed! ✅

Name    : {name}
Date    : {date}
Time    : {time}
Purpose : {purpose}

Our team will contact you shortly.

Best regards,
Luqman AI — Bin Luqman Ltd
📞 +880 1677-339859
"""
    _send(email, subject, body)


def send_team_notification(name: str, phone: str, email: str,
                            date: str, time: str, purpose: str):
    """Notify the team about a new appointment."""
    subject = f"New Appointment: {name} on {date}"
    body = f"""New appointment booked via WhatsApp:

Client  : {name}
Phone   : {phone}
Email   : {email or 'N/A'}
Date    : {date}
Time    : {time}
Purpose : {purpose}

Please confirm availability and follow up.

— Luqman AI
"""
    _send(TEAM_EMAIL, subject, body)


def send_error_notification(error_msg: str, phone: str):
    """Alert team when a workflow error occurs."""
    subject = "⚠️ Luqman AI — Workflow Error"
    body = f"""An error occurred in the WhatsApp agent:

Phone   : {phone}
Error   : {error_msg}

Please investigate.

— Luqman AI
"""
    _send(TEAM_EMAIL, subject, body)
