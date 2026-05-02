"""
Luqman AI — WhatsApp Agent for Bin Luqman Ltd
FastAPI Webhook Server | Instant replies via Evolution API
"""

import asyncio
import csv
import io
import logging
from datetime import datetime
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, BackgroundTasks, HTTPException
from fastapi.responses import JSONResponse, StreamingResponse

import database as db
import whatsapp as wa
import sheets
import calendar_handler
import emailer
from agent import get_reply
from config import SECRET_KEY

# ── Logging ────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
)
log = logging.getLogger("luqman-ai")


# ── Startup ────────────────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init_db()
    log.info("🤖 Luqman AI — WhatsApp Agent started")
    yield


app = FastAPI(
    title="Luqman AI — Bin Luqman Ltd",
    description="WhatsApp AI agent: FAQ, lead capture, appointment booking",
    version="2.0.0",
    lifespan=lifespan,
)


# ── Core pipeline ──────────────────────────────────────────────────────────
async def process_message(phone: str, sender_name: str,
                           text: str, msg_id: str, is_voice: bool = False):
    try:
        log.info(f"📨 [{sender_name}/{phone}] {'🎤 voice' if is_voice else text[:60]}")

        # Typing indicator
        await wa.send_typing(phone, duration_ms=1200)

        customer = db.get_customer(phone)
        history  = db.get_history(phone, limit=10)

        reply, actions = await get_reply(
            phone=phone,
            customer_name=sender_name,
            message=text,
            history=history,
            customer=customer,
            is_voice=is_voice,
        )

        # Save conversation
        db.add_message(phone, "user", text)
        db.add_message(phone, "assistant", reply)

        # Execute actions
        for action in actions:
            await execute_action(action, phone, sender_name)

        # Send WhatsApp reply
        await wa.send_message(phone, reply)
        log.info(f"✅ Replied to {phone}")

    except Exception as e:
        log.error(f"Pipeline error [{phone}]: {e}", exc_info=True)
        emailer.send_error_notification(str(e), phone)
        try:
            await wa.send_message(
                phone,
                "দুঃখিত, একটা technical সমস্যা হয়েছে।\n"
                "আমাদের team এর সাথে যোগাযোগ করুন: +880 1677-339859"
            )
        except Exception:
            pass


async def execute_action(action: dict, phone: str, sender_name: str):
    atype  = action.get("type")
    params = action.get("params", {})

    # ── Save lead ────────────────────────────────────────────────────────
    if atype == "SAVE_LEAD":
        name  = params.get("name", sender_name)
        email = params.get("email", "")
        note  = params.get("note", "New Lead")

        db.upsert_customer(phone, name=name, email=email, notes=note)
        sheets.save_lead(name, phone, email, note)
        log.info(f"💾 Lead saved: {name}")

    # ── Book appointment ─────────────────────────────────────────────────
    elif atype == "BOOK_APPOINTMENT":
        customer = db.get_customer(phone)
        name     = params.get("name") or (customer or {}).get("name", sender_name)
        email    = params.get("email") or (customer or {}).get("email", "")
        service  = params.get("service", params.get("purpose", "Consultation"))
        date_str = params.get("date", "")
        time_str = params.get("time", "10:00")
        purpose  = params.get("purpose", service)

        # Create Google Calendar event
        cal_link = calendar_handler.create_calendar_event(
            name=name, phone=phone, service=purpose,
            date_str=date_str, time_str=time_str,
            notes=purpose, email=email
        )

        # Save to DB + Sheets
        db.save_appointment(phone, name, service,
                            date_str, time_str, purpose, cal_link)
        sheets.save_consultation(name, phone, email, date_str, time_str, purpose)

        # Ensure lead is saved too
        db.upsert_customer(phone, name=name, email=email)
        sheets.save_lead(name, phone, email, f"Booked: {purpose} on {date_str}")

        # Email confirmations
        emailer.send_client_confirmation(email, name, date_str, time_str, purpose)
        emailer.send_team_notification(name, phone, email, date_str, time_str, purpose)

        log.info(f"📅 Appointment booked: {name} on {date_str} at {time_str}")


# ── Webhook ────────────────────────────────────────────────────────────────
@app.post("/webhook")
async def webhook(request: Request, background_tasks: BackgroundTasks):
    if SECRET_KEY:
        if request.headers.get("x-webhook-secret", "") != SECRET_KEY:
            raise HTTPException(status_code=403, detail="Forbidden")

    try:
        body = await request.json()
    except Exception:
        return JSONResponse({"status": "error", "detail": "Invalid JSON"})

    event = body.get("event", "")
    if event != "messages.upsert":
        return JSONResponse({"status": "ignored", "event": event})

    data = body.get("data", {})
    if not wa.is_incoming_dm(data):
        return JSONResponse({"status": "ignored", "reason": "not a DM"})

    key     = data.get("key", {})
    msg_id  = key.get("id", "")
    message = data.get("message", {})

    # Detect voice message
    is_voice = "audioMessage" in message or "pttMessage" in message
    text     = wa.extract_text(message) if not is_voice else "[voice message]"

    if not text and not is_voice:
        return JSONResponse({"status": "ignored", "reason": "no content"})

    # Deduplicate
    if db.is_seen(msg_id):
        return JSONResponse({"status": "duplicate"})
    db.mark_seen(msg_id)

    phone  = wa.get_real_number(key)
    sender = data.get("pushName", "Customer")

    if not db.get_customer(phone):
        db.upsert_customer(phone, name=sender)

    # Process in background — return 200 immediately
    background_tasks.add_task(
        process_message, phone, sender, text, msg_id, is_voice
    )
    return JSONResponse({"status": "received", "msg_id": msg_id})


# ── Health & Admin ─────────────────────────────────────────────────────────
@app.get("/")
async def root():
    return {
        "agent": "Luqman AI — Bin Luqman Ltd",
        "status": "🟢 running",
        "version": "2.0.0",
    }


@app.get("/health")
async def health():
    return {"status": "ok", "timestamp": datetime.utcnow().isoformat() + "Z"}


@app.get("/admin/leads")
async def admin_leads():
    return {"leads": db.get_all_customers()}


@app.get("/admin/appointments")
async def admin_appointments():
    return {"appointments": db.get_all_appointments()}


@app.get("/admin/export/leads.csv")
async def export_leads():
    rows = db.get_all_customers()
    out  = io.StringIO()
    w = csv.DictWriter(out, fieldnames=["id","name","phone","email","service","notes","created_at"])
    w.writeheader(); w.writerows(rows); out.seek(0)
    return StreamingResponse(iter([out.getvalue()]), media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=leads.csv"})


@app.get("/admin/export/appointments.csv")
async def export_appointments():
    rows = db.get_all_appointments()
    out  = io.StringIO()
    w = csv.DictWriter(out, fieldnames=["id","name","phone","service","appt_date","appt_time","notes","calendar_event","created_at"])
    w.writeheader(); w.writerows(rows); out.seek(0)
    return StreamingResponse(iter([out.getvalue()]), media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=appointments.csv"})
