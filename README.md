# ClauseWise

An AI-powered Indian health insurance decoder. Upload your policy, understand what you're actually covered for, and fight back if your claim gets rejected.

---

## What it does

Most people sign insurance policies without understanding them. ClauseWise reads the fine print so you don't have to — on web and on Telegram.

**Analyze** — Upload your Policy Schedule and/or Policy Wording PDF. ClauseWise extracts every clause that matters: sum insured, room rent limits, co-payment percentages, waiting periods, exclusions, restoration benefits, NCB, and hidden conditional co-pay triggers. It then scores your policy on a 0–100 risk scale using 13 proprietary financial formulas and flags the traps in plain English.

**Compare** — Upload 2–3 policy PDFs side by side. ClauseWise runs each through the full scoring engine, then enriches the comparison with live claim-settlement ratio data (via web search) and an LLM comparative verdict. One policy is flagged as recommended with bullet-point reasons.

**Recommend** — Tell us your age, city, and any pre-existing conditions. ClauseWise searches the live market and recommends the top 4 policies suited to your profile.

**Fight Rejection** — If your claim was rejected, describe what happened in plain language. ClauseWise runs a multi-stage AI legal guidance flow: extracts the facts, searches live IRDAI regulations, scores your case strength (0–100), and gives you a personalized action roadmap — which forum to go to, what documents to gather, what deadlines to watch, and what not to say. Download a ready-to-file Ombudsman petition as a PDF.

**Telegram Bot** — Everything the web app does, straight from Telegram. Send `/start`, tap **Analyse Policy**, upload any policy PDF, and get a formatted scorecard in seconds.

---

## Tech stack

| Layer | Technology |
|---|---|
| Frontend | React 19, React Router 7, Vite 8 |
| Backend | FastAPI, Uvicorn, Pydantic |
| Telegram Bot | python-telegram-bot 20+, httpx |
| LLM (primary) | Groq — llama-3.3-70b-versatile |
| LLM (fallback) | Google Gemini 2.0 Flash |
| Database / Auth | Supabase (Postgres + JWT) |
| PDF extraction | pdfplumber |
| PDF generation | ReportLab |
| Regulation search | DuckDuckGo Search (live IRDAI lookup) |
| Privacy layer | Custom regex-based PII redactor (no LLM dependency) |

---

## Project structure

```
insurance_policy_decoder/
├── backend/
│   ├── main.py                  # FastAPI app — all routes
│   ├── core/
│   │   ├── extractor.py         # PDF text extraction + LLM parsing
│   │   ├── engine.py            # 13-formula policy risk scoring engine
│   │   ├── copay_analyzer.py    # Co-payment clause analysis
│   │   ├── compare_advisor.py   # Web search + LLM enrichment for comparisons
│   │   ├── dispute_chatbot.py   # Fight Rejection chatbot + analysis pipeline
│   │   ├── pdf_generator.py     # Ombudsman petition PDF generation
│   │   ├── recommender.py       # Policy recommendation engine
│   │   ├── pii_redactor.py      # PII redaction before every LLM call
│   │   ├── gemini_client.py     # Groq + Gemini unified LLM client
│   │   ├── database.py          # Supabase read/write helpers
│   │   └── formulas.py          # Scoring formulas
│   ├── tests/
│   │   └── test_pii_redactor.py # 28 unit tests for the privacy layer
│   └── requirements.txt
├── frontend/
│   └── src/
│       ├── components/
│       │   ├── Navbar.jsx
│       │   ├── Footer.jsx
│       │   ├── LoginModal.jsx
│       │   └── ProfileSidebar.jsx
│       └── pages/
│           ├── Home.jsx
│           ├── Analyze.jsx      # Policy upload + risk score UI
│           ├── Compare.jsx      # Side-by-side policy comparison
│           ├── Dispute.jsx      # Fight Rejection chatbot UI
│           ├── Recommend.jsx    # Policy recommendation UI
│           └── History.jsx      # Past analysis history
└── telegram_bot/
    ├── bot.py                   # Entry point — Application setup + polling
    ├── handlers/
    │   ├── start.py             # /start command + inline menu callbacks
    │   └── analysis.py          # PDF document handler → backend call
    ├── services/
    │   └── backend.py           # Async HTTP client for /analyze
    ├── utils/
    │   └── formatter.py         # Formats scorecard dict → Telegram message
    ├── .env.example
    └── requirements.txt
```

---

## Getting started

### Prerequisites

- Python 3.11+
- Node.js 18+
- A free [Groq API key](https://console.groq.com) (30 RPM free tier is enough)
- A [Supabase](https://supabase.com) project for auth and history storage
- A Telegram bot token from [@BotFather](https://t.me/botfather) *(only for the Telegram bot)*

### Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Create a `.env` file in `backend/`:

```
GROQ_API_KEY=your_groq_key
GEMINI_API_KEY=your_gemini_key          # optional fallback
SUPABASE_URL=your_supabase_url
SUPABASE_KEY=your_supabase_anon_key
CLAUSEWISE_DEBUG=false                  # set true to see PII redaction counts in API responses
```

Start the server:

```bash
uvicorn main:app --reload
```

API runs at `http://localhost:8000`.

### Frontend

```bash
cd frontend
npm install
npm run dev
```

App runs at `http://localhost:5173`.

### Telegram Bot

```bash
cd telegram_bot
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and fill in your values:

```
BOT_TOKEN=your-telegram-bot-token-here
BACKEND_URL=http://localhost:8000       # or your ngrok / deployed URL
```

Start the bot:

```bash
python bot.py
```

The bot connects to the same FastAPI backend — no duplicate logic. For local development, use [ngrok](https://ngrok.com) to expose your backend publicly if needed.

---

## Privacy

No personal data ever reaches an external LLM. Every user message and PDF text is passed through a deterministic PII redaction layer before any Groq or Gemini call. Names, Aadhaar numbers, PAN cards, policy numbers, claim IDs, phone numbers, email addresses, and DOBs are replaced with numbered placeholders like `[NAME_1]` and `[POLICY_ID_1]`. For petition generation, the placeholders are restored to real values only in the final downloadable PDF — reasoning happens entirely on sanitized text.

This applies equally to Telegram messages and web app inputs.

Run the privacy test suite:

```bash
cd backend
python3 -m pytest tests/test_pii_redactor.py -v
```

---

## Key API endpoints

| Method | Endpoint | What it does |
|---|---|---|
| `POST` | `/analyze` | Upload policy PDF, get risk score + clause breakdown |
| `POST` | `/compare` | Upload 2–3 PDFs, get side-by-side comparison table |
| `POST` | `/compare-smart` | Same as `/compare` + web claim-settlement data + LLM verdict |
| `POST` | `/dispute/start` | Start a Fight Rejection session |
| `POST` | `/dispute/chat` | Send a message, get bot reply or full analysis |
| `POST` | `/dispute/petition` | Download Ombudsman petition as PDF |
| `POST` | `/recommend` | Get policy recommendations by profile |
| `GET` | `/history` | Fetch past analyses for logged-in user |
| `GET` | `/profile` | Fetch saved user profile (age, city, conditions) |

---

## Regulatory context

ClauseWise is built specifically for the Indian insurance market and references:

- IRDAI (Protection of Policyholders' Interests) Regulations, 2017
- IRDAI Health Insurance Regulations, 2016
- IRDAI Standardization of Health Insurance Products Circular
- Insurance Ombudsman Rules, 2017
- Insurance Act, 1938

The Fight Rejection feature searches live IRDAI circulars and Ombudsman precedents via DuckDuckGo before generating legal guidance. The Smart Compare feature similarly searches live claim-settlement ratios for each insurer before producing its verdict.

---

## Limitations

- PDF extraction requires digital PDFs. Scanned image PDFs are not supported.
- Policy recommendation uses live web search and may not reflect the latest premium pricing.
- Legal guidance is informational only and does not constitute legal advice.
- In-memory session storage for dispute chats resets on server restart (prototype-grade).
- Telegram bot dispute resolution is coming soon — currently redirects to the web app.
