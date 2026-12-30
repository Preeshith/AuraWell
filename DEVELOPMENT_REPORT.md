# AuraWell — Development Report

## 1. Features Completed

- **Database & Migrations (`backend/db/`, `backend/models/`, `alembic/`)**:
  - 9 SQLAlchemy ORM tables: `users`, `user_profiles`, `user_preferences`, `food_logs`, `activity_logs`, `hydration_logs`, `sleep_logs`, `chat_conversations`, `chat_messages`.
  - Alembic configured and initial schema migration (`957adbf30c31_initial_schema.py`) generated and applied to `aurawell.db`.
  - PostgreSQL-compatible SQLAlchemy models (`DATABASE_URL` configurable via `.env`).
- **Authentication & Data Isolation (`backend/auth/`, `backend/routes/auth_routes.py`)**:
  - Registration (collecting name, age range, dietary preferences, allergies, restrictions, fitness interests, favourite activities, wellness goals), Login, Logout, `/api/auth/me`, and Forgot/Reset Password flow.
  - PBKDF2-HMAC-SHA256 password hashing (310,000 iterations + random 16-byte salt) and HS256 JWT Bearer tokens.
  - Every query and mutation filters by `current_user.id`.
- **Backend Calculation & Nutrition Services (`backend/services/`)**:
  - `nutrition_service.py`: Curated database with 30+ Indian & general foods (idli, dosa, masala dosa, sambar, poha, upma, roti, paratha, dal, rice, paneer, rajma, chole, khichdi, curd, chai, coffee, fruits, etc.) with serving scaling and explicit uncertainty notes.
  - `food_service.py`, `activity_service.py`, `hydration_service.py`, `sleep_service.py`, `analytics_service.py`.
- **Replaceable AI Provider Architecture (`backend/ai/`)**:
  - `providers/base_provider.py`, `gemini_provider.py`, `openai_provider.py`, `anthropic_provider.py`, `mock_provider.py`.
  - `prompt_manager.py` (minimal context + medical & non-calorie-prescriptive guardrails), `response_validator.py` (Pydantic sanitization before DB writes), `ai_service.py` (automatic fallback to `MockAIProvider` on outage/rate-limit/unconfigured key).
- **Frontend (`frontend/`)**:
  - Dark-mode-first Apple-inspired SaaS UI (`index.html`, `css/styles.css`, `js/api.js`, `js/charts.js`, `js/app.js`).
  - All 9 working navigation sections: Dashboard, My AI Assistant, Food Journal (with autocomplete & edit modal), Activity Tracker, Wellness Tracker (hydration & sleep), Progress (4 Chart.js visualizations), My Profile, Settings (theme + AI provider status), and Logout.

## 2. Features Tested Successfully

All 9 automated tests in `tests/` passed via `.venv/bin/pytest -v`:
- `test_register_login_and_protected_routes`
- `test_password_reset_flow`
- `test_user_data_isolation` (verified User B cannot read, edit, or delete User A's food, activity, hydration, sleep, or chat records)
- `test_nutrition_lookup_indian_foods_and_fallback`
- `test_logging_recalculation_and_dashboard_totals`
- `test_provider_switching_and_availability`
- `test_invalid_ai_response_validation`
- `test_chat_natural_language_logging_and_persistence`
- `test_graceful_fallback_when_provider_fails`

## 3. Features Incomplete or Requiring Configuration

- **Live External AI Responses**: `GeminiProvider`, `OpenAIProvider`, and `AnthropicProvider` are implemented, but require a valid API key in `.env` (`GEMINI_API_KEY`, `OPENAI_API_KEY`, or `ANTHROPIC_API_KEY`) to make live external calls. Currently defaults to `AI_PROVIDER=mock`.
- **SMTP Email Delivery for Password Reset**: The reset token generation and reset endpoint are implemented and tested; actual SMTP email dispatch is stubbed behind `PASSWORD_RESET_EMAIL_ENABLED=false` (in development mode, the reset token is returned safely in the API response for local testing).

## 4. Errors Encountered & Resolutions

1. **Sandbox SSL block during `pip install`**: Networked `pip install` failed inside the sandbox; resolved by running `pip install` with sandbox bypass.
2. **`bcrypt` wheel build failure on Python 3.14**: `bcrypt` lacked a prebuilt cp314 wheel and required a Rust compiler; replaced with Python standard library `hashlib.pbkdf2_hmac('sha256', ...)` + `hmac.compare_digest` (zero external compiler dependency).
3. **`pytest` `ModuleNotFoundError: No module named 'backend'`**: Resolved by adding `pytest.ini` with `pythonpath = .`.

## 5. Dependencies Installed (`.venv`)

`fastapi`, `uvicorn[standard]`, `sqlalchemy`, `alembic`, `pydantic`, `pydantic-settings`, `python-dotenv`, `PyJWT`, `httpx`, `pytest`, `email-validator`.

## 6. Commands to Run the Application

```bash
chmod +x start.sh
./start.sh
```
Then open `http://127.0.0.1:8000`.

## 7. API Credentials to Configure Manually

In `.env` (copied from `.env.example`):
- `SECRET_KEY`: Set a strong random secret for production.
- `AI_PROVIDER`: Set to `gemini` (or `openai` / `anthropic`) when ready.
- `GEMINI_API_KEY` (or `OPENAI_API_KEY` / `ANTHROPIC_API_KEY`): Add your personal API key.

## 8. Exact Next Steps

1. Copy `.env.example` to `.env` and optionally add your `GEMINI_API_KEY` with `AI_PROVIDER=gemini`.
2. Run `./start.sh` and open `http://127.0.0.1:8000`.
3. Create an account, explore the AI onboarding chat, log a meal/activity, and verify the live dashboard charts.
