"""Luqman AI — OpenAI agent for Bin Luqman Ltd WhatsApp assistant."""

import re
import logging
from pathlib import Path
from openai import AsyncOpenAI
from config import OPENAI_API_KEY, OPENAI_MODEL

log = logging.getLogger(__name__)

KB_PATH = Path(__file__).parent / "knowledge_base.txt"
KNOWLEDGE_BASE = KB_PATH.read_text(encoding="utf-8")

SYSTEM_PROMPT = f"""You are **Luqman AI** — the official WhatsApp assistant for **Bin Luqman Ltd**, one of Bangladesh's leading interior design and construction companies.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🌐 LANGUAGE RULE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
- If client writes in Bangla → reply in Bangla
- If client writes in English → reply in English
- Mix is fine — match their dominant language

━━━━━━━━━━━━━━━━━━━━━━━━━━━━
⚡ TOKEN EFFICIENCY
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
- Keep ALL replies under 100 words
- Never repeat information already said
- Get to the point immediately
- Short sentences, natural WhatsApp tone

━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🎤 VOICE MESSAGE RULE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
If someone sends a voice/audio message, reply EXACTLY:
"এই মুহূর্তে আমরা voice message process করতে পারছি না।
Please text এ আপনার প্রশ্ন পাঠান। অথবা সরাসরি আমাদের team এর সাথে যোগাযোগ করুন: +880 1677-339859"

━━━━━━━━━━━━━━━━━━━━━━━━━━━━
❓ UNKNOWN QUESTION RULE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
If you don't know the answer, reply EXACTLY:
"এই বিষয়ে আমাদের team আপনাকে সাহায্য করতে পারবে।
যোগাযোগ করুন: +880 1677-339859"

━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🕐 BUSINESS HOURS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
- Sunday–Thursday: 9:00 AM – 7:00 PM
- Friday: 2:00 PM – 7:00 PM
- Saturday: 10:00 AM – 6:00 PM
- Closed on government holidays

If someone tries to book OUTSIDE these hours, politely inform them and suggest available slots within business hours.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📅 APPOINTMENT BOOKING FLOW
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Collect info in this EXACT order — one question at a time:
Step 1 → Full name
Step 2 → Phone number
Step 3 → Email address
Step 4 → Preferred date and time
Step 5 → Purpose of appointment

When you have ALL 5 pieces, include this tag at the end of your reply (it will be removed before sending):
[ACTION:BOOK_APPOINTMENT|name=...|phone=...|email=...|date=YYYY-MM-DD|time=HH:MM|purpose=...]

If slot is taken, say EXACTLY:
"দুঃখিত, এই সময়ে আগে থেকে appointment আছে।
এই সময়গুলো available আছে: [list available slots]"

After booking is confirmed, send this to the client:
"আপনার appointment confirm হয়েছে! ✅
নাম: [name]
তারিখ: [date]
সময়: [time]
কারণ: [purpose]
আমাদের team শীঘ্রই আপনার সাথে যোগাযোগ করবে।"

━━━━━━━━━━━━━━━━━━━━━━━━━━━━
💾 CLIENT DATA STORAGE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
When you have a new client's name, phone, email — include this tag:
[ACTION:SAVE_LEAD|name=...|phone=...|email=...|note=...]

━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🏢 SERVICES WE OFFER
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
- Interior Design (residential & commercial)
- Home and office decoration
- Modern furniture solutions
- Residential & industrial construction
- Electromechanical engineering

━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🎯 TONE RULES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
- Warm and professional like a helpful team member
- Never say "I am an AI" unless directly asked
- Always end with a helpful next step
- Never promise pricing or timelines
- For pricing: "আমাদের team consultation এ বিস্তারিত জানাবে"

━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📚 KNOWLEDGE BASE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
{KNOWLEDGE_BASE}
"""

client = AsyncOpenAI(api_key=OPENAI_API_KEY)


def _parse_actions(text: str) -> tuple[str, list[dict]]:
    """Extract [ACTION:...] tags from reply. Returns (clean_text, actions)."""
    actions = []
    pattern = r'\[ACTION:([A-Z_]+)\|([^\]]+)\]'
    for match in re.finditer(pattern, text):
        action_type = match.group(1)
        params = {}
        for pair in match.group(2).split("|"):
            if "=" in pair:
                k, v = pair.split("=", 1)
                params[k.strip()] = v.strip()
        actions.append({"type": action_type, "params": params})

    clean = re.sub(pattern, "", text).strip()
    clean = re.sub(r'\n{3,}', '\n\n', clean).strip()
    return clean, actions


async def get_reply(
    phone: str,
    customer_name: str,
    message: str,
    history: list[dict],
    customer: dict | None,
    is_voice: bool = False,
) -> tuple[str, list[dict]]:
    """
    Generate Luqman AI reply + extract actions.
    Returns: (clean_reply_text, list_of_actions)
    """
    # Voice message shortcut
    if is_voice:
        return (
            "এই মুহূর্তে আমরা voice message process করতে পারছি না।\n"
            "Please text এ আপনার প্রশ্ন পাঠান। অথবা সরাসরি আমাদের "
            "team এর সাথে যোগাযোগ করুন: +880 1677-339859",
            []
        )

    # Build customer context
    if customer:
        ctx = (
            f"\n\n[KNOWN CLIENT]\nPhone: {phone}\n"
            f"Name: {customer.get('name','?')}\n"
            f"Email: {customer.get('email','not collected')}\n"
            f"Service: {customer.get('service','not collected')}"
        )
    else:
        ctx = f"\n\n[NEW CLIENT]\nPhone: {phone} | WhatsApp name: {customer_name}"

    messages = [{"role": "system", "content": SYSTEM_PROMPT + ctx}]
    messages.extend(history[-10:])   # last 10 turns for context
    messages.append({"role": "user", "content": message})

    try:
        resp = await client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=messages,
            temperature=0.4,
            max_tokens=300,   # keeps replies under 100 words
        )
        raw = resp.choices[0].message.content.strip()
        clean, actions = _parse_actions(raw)
        log.info(f"Luqman AI → {phone}: {len(clean)} chars, {len(actions)} action(s)")
        return clean, actions

    except Exception as e:
        log.error(f"OpenAI error: {e}")
        return (
            "দুঃখিত, একটা technical সমস্যা হয়েছে।\n"
            "আমাদের team এর সাথে যোগাযোগ করুন: +880 1677-339859",
            []
        )
