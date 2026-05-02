# 🤖 Luqman AI — WhatsApp Agent
### Bin Luqman Ltd | FastAPI + OpenAI + Evolution API

---

## ⚡ Quick Start (3 Steps)

### Step 1 — Set your OpenAI key
```bash
cp .env.example .env
nano .env
# Fill in: OPENAI_API_KEY=sk-xxxxx
# Optional: SMTP_PASSWORD for emails
# Optional: GOOGLE_SERVICE_ACCOUNT_JSON for Sheets
```

### Step 2 — Run with Docker
```bash
docker-compose up -d --build
docker-compose logs -f
```

### Step 3 — Point Evolution API webhook
```bash
curl -X POST https://cst-evolution-api-da65edb0-d7394663.usecloudstation.com/webhook/set/Charlie \
  -H "apikey: 594dca64305c4eec" \
  -H "Content-Type: application/json" \
  -d '{"url":"http://YOUR_SERVER_URL/webhook","events":["MESSAGES_UPSERT"]}'
```

---

## 🧠 What Luqman AI Does

| Feature | Detail |
|---------|--------|
| Language detection | Auto Bangla / English |
| FAQ answering | 50 questions from knowledge base |
| Lead capture | Name, phone, email → Google Sheets |
| Appointment booking | Full flow → Google Calendar + Sheets |
| Email confirmations | Client + team notification |
| Voice message handling | Polite redirect message |
| Business hours check | Rejects out-of-hours bookings |
| Reply speed | ~2–3 seconds (webhook, not polling) |
| Token efficiency | Max 100 words per reply |

---

## 📊 Admin Endpoints

| URL | What it shows |
|-----|--------------|
| `GET /` | Agent status |
| `GET /health` | Health check |
| `GET /admin/leads` | All leads (JSON) |
| `GET /admin/appointments` | All appointments (JSON) |
| `GET /admin/export/leads.csv` | Download leads CSV |
| `GET /admin/export/appointments.csv` | Download appointments CSV |

---

## 📋 Required Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `OPENAI_API_KEY` | ✅ Yes | Your OpenAI key |
| `EVOLUTION_BASE_URL` | Pre-filled | Your Evolution API URL |
| `EVOLUTION_API_KEY` | Pre-filled | Your API key |
| `EVOLUTION_INSTANCE` | Pre-filled | Charlie |
| `GOOGLE_SHEET_ID` | Pre-filled | Your sheet ID |
| `GOOGLE_SERVICE_ACCOUNT_JSON` | Optional | For Sheets sync |
| `SMTP_USER` | Optional | Gmail for email alerts |
| `SMTP_PASSWORD` | Optional | Gmail App Password |

---

## 🗄️ Google Sheets Setup (Optional)

1. Go to [Google Cloud Console](https://console.cloud.google.com)
2. Enable **Sheets API** + **Calendar API**
3. Create a **Service Account** → Download JSON key
4. Open your Google Sheet → Share with the service account email
5. Paste JSON as one line in `GOOGLE_SERVICE_ACCOUNT_JSON`

Sheets auto-created:
- **Leads** — all new clients
- **Consultations** — all appointments

---

## 📧 Gmail Email Setup (Optional)

1. Go to [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords)
2. Create an App Password for "Mail"
3. Set `SMTP_USER=arafh2105@gmail.com`
4. Set `SMTP_PASSWORD=xxxx xxxx xxxx xxxx`
