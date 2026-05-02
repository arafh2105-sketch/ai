"""Evolution API client — send messages and typing indicators."""

import httpx
import logging
from config import EVOLUTION_BASE_URL, EVOLUTION_API_KEY, EVOLUTION_INSTANCE

log = logging.getLogger(__name__)

HEADERS = {
    "apikey": EVOLUTION_API_KEY,
    "Content-Type": "application/json",
}


def get_real_number(key: dict) -> str:
    """Extract real WhatsApp number — handles LID addressing."""
    alt = key.get("remoteJidAlt", "")
    if alt:
        return alt.replace("@s.whatsapp.net", "")
    return key.get("remoteJid", "").replace("@s.whatsapp.net", "")


def extract_text(message: dict) -> str:
    """Extract plain text from any message type."""
    return (
        message.get("conversation") or
        message.get("extendedTextMessage", {}).get("text") or
        message.get("imageMessage", {}).get("caption") or
        message.get("videoMessage", {}).get("caption") or
        ""
    )


async def send_message(number: str, text: str) -> dict:
    """Send a WhatsApp text message via Evolution API."""
    url = f"{EVOLUTION_BASE_URL}/message/sendText/{EVOLUTION_INSTANCE}"
    payload = {"number": number, "text": text}
    async with httpx.AsyncClient(timeout=15) as client:
        r = await client.post(url, headers=HEADERS, json=payload)
        r.raise_for_status()
        log.info(f"Message sent to {number}: {r.status_code}")
        return r.json()


async def send_typing(number: str, duration_ms: int = 2000):
    """Send a typing indicator (makes the bot feel more human)."""
    try:
        url = f"{EVOLUTION_BASE_URL}/chat/sendPresence/{EVOLUTION_INSTANCE}"
        payload = {
            "number": number,
            "options": {"presence": "composing", "delay": duration_ms}
        }
        async with httpx.AsyncClient(timeout=10) as client:
            await client.post(url, headers=HEADERS, json=payload)
    except Exception as e:
        log.warning(f"Typing indicator failed (non-critical): {e}")


def is_incoming_dm(data: dict) -> bool:
    """Return True if this webhook event is an incoming direct message."""
    key = data.get("key", {})
    if key.get("fromMe", True):
        return False
    if "@g.us" in key.get("remoteJid", ""):
        return False
    return True
