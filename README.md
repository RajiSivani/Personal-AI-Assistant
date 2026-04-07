# Personal AI Daily Assistant (MCP-based)

A multi-source personal assistant that aggregates weather, calendar events, news, and email into a single conversational interface — powered by Model Context Protocol (MCP) and a Groq-hosted LLM.

Built as part of the Agentic AI course at UT Dallas (BUAN 6V99).

---

## What it does

Ask natural language questions and get answers pulled from live data sources — no manual switching between apps.

Example queries:
- *"What's the weather in Dallas today?"*
- *"What's on my calendar this afternoon?"*
- *"Give me a summary of today's AI news"*
- *"Email me today's briefing"*

---

## Tech Stack

| Component | Tool |
|---|---|
| LLM | Groq API (LLaMA 3.3 70B) |
| Orchestration | Model Context Protocol (MCP) |
| Backend | Node.js + Express |
| Weather | OpenWeatherMap API |
| Calendar | Google Calendar API (OAuth2) |
| News | NewsAPI |
| Email | SMTP via Python (nodemailer / smtplib) |
| Frontend | HTML + CSS (served via Express static) |

---

## Architecture

```
User Query (chat UI)
      ↓
Express Backend (server.js)
      ↓
Groq LLM with Tool Definitions (MCP-style)
      ↓ (decides which tools to call)
┌─────────────────────────────────────┐
│  tool_get_weather   → OpenWeatherMap│
│  tool_get_news      → NewsAPI       │
│  tool_get_calendar  → Google Cal    │
│  send_email         → SMTP          │
└─────────────────────────────────────┘
      ↓
LLM synthesizes tool results → Final response
```

The LLM dynamically selects and invokes the right API based on user intent — no hardcoded routing.

---

## How to Run

### Prerequisites

1. Node.js 18+ and Python 3.9+
2. API keys for: OpenWeatherMap, NewsAPI, Groq, Google Cloud (Calendar OAuth)

### Setup

1. Clone the repo:
```bash
git clone https://github.com/RajiSivani/personal-ai-assistant.git
cd personal-ai-assistant
```

2. Install Node dependencies:
```bash
npm install
```

3. Install Python dependencies:
```bash
pip install mcp httpx python-dotenv
```

4. Create a `.env` file (use `.env.example` as a template):
```
GROQ_API_KEY=your_groq_key
WEATHER_API_KEY=your_openweathermap_key
NEWS_API_KEY=your_newsapi_key
GOOGLE_CLIENT_ID=your_google_client_id
GOOGLE_CLIENT_SECRET=your_google_client_secret
GOOGLE_REDIRECT_URI=http://localhost:3000/auth/callback
SMTP_USER=your_email@gmail.com
SMTP_PASS=your_app_password
```

5. Start the server:
```bash
node server.js
```

6. Open `http://localhost:3000` in your browser.

---

## MCP Servers

Each data source is implemented as a standalone MCP server:

| File | Tools Exposed |
|---|---|
| `weather_server.py` | `get_weather`, `get_forecast` |
| `email_server.py` | `send_email` |
| `calendar_server.py` | `get_today_events` |
| `news_server.py` | `get_news` |
| `summary_server.py` | `generate_summary` |

---

## Notes

- Google Calendar requires OAuth2 setup. On first run, visit `/auth/google` to authorize and generate `tokens.json`.
- `.env` and `tokens.json` are excluded from this repo. Never commit these files.
