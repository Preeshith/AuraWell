# AuraWell — Personal AI Fitness & Wellness Platform

AuraWell is a full-stack, privacy-first personal fitness and wellness web application built with **FastAPI**, **SQLAlchemy + Alembic + SQLite**, **Vanilla ES Modules + Chart.js**, and a **replaceable AI provider layer**.

## Features

- **User Accounts & Isolation**: Registration, login, logout, password reset flow, PBKDF2-HMAC-SHA256 password hashing, JWT authentication, and strict per-user database ownership.
- **Personal AI Wellness Assistant**: Conversational chatbot with first-login onboarding, natural-language food/activity/hydration/sleep logging, medical & non-prescriptive wellness guardrails, and graceful fallback when external AI providers are unavailable.
- **Replaceable AI Provider Architecture**: Clean adapter pattern supporting `mock` (zero-key default), `gemini`, `openai`, and `anthropic`.
- **Curated Nutrition Database**: Includes Indian staples (idli, dosa, masala dosa, sambar, poha, upma, roti, paratha, dal, rice, paneer, rajma, chole, khichdi, curd, chai) and general foods with serving-size adjustments and approximate uncertainty labels.
- **Interactive Dashboard & Trackers**: Food Journal, Activity Tracker, Wellness Tracker (hydration & sleep), Progress Charts (Chart.js), Profile, and Settings.

## Quick Start (macOS / Linux)

1. **Create `.env` from the example:**
   ```bash
   cp .env.example .env
   ```
   By default, `AI_PROVIDER=mock` is enabled so the entire app works immediately without any API keys.

2. **Run with the startup script:**
   ```bash
   chmod +x start.sh
   ./start.sh
   ```
   Or manually:
   ```bash
   python3 -m venv .venv
   .venv/bin/pip install -r requirements.txt
   .venv/bin/alembic upgrade head
   .venv/bin/uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
   ```

3. Open **http://127.0.0.1:8000** in your browser.

## Configuring & Switching AI Providers

### Google Gemini (Recommended Live Provider)
1. Obtain a Gemini API key from Google AI Studio (`https://aistudio.google.com/apikey`).
2. Update `.env`:
   ```env
   AI_PROVIDER=gemini
   AI_MODEL=gemini-2.5-flash
   GEMINI_API_KEY=your_gemini_api_key_here
   ```
3. Restart the server.

### OpenAI or Anthropic
Set `AI_PROVIDER=openai` (with `OPENAI_API_KEY`) or `AI_PROVIDER=anthropic` (with `ANTHROPIC_API_KEY`) in `.env` and restart. If a key is missing or an upstream API fails/rate-limits, AuraWell automatically falls back to the local `mock` assistant so your dashboard and logging never break.

## Running Automated Tests

```bash
.venv/bin/pytest -v
```
