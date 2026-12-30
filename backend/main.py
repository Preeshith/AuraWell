"""FastAPI application entry point serving API routes and frontend SPA."""

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.ai.ai_service import get_ai_provider
from backend.ai.providers.base_provider import AIProviderError
from backend.config import get_settings
from backend.routes.activity_routes import router as activity_router
from backend.routes.auth_routes import router as auth_router
from backend.routes.chat_routes import router as chat_router
from backend.routes.food_routes import router as food_router
from backend.routes.profile_routes import router as profile_router
from backend.routes.wellness_routes import router as wellness_router

settings = get_settings()
BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"

app = FastAPI(
    title=settings.APP_NAME,
    description="AI-Powered Personal Fitness and Wellness Platform",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(profile_router)
app.include_router(food_router)
app.include_router(activity_router)
app.include_router(wellness_router)
app.include_router(chat_router)


@app.get("/api/health")
def health_check():
    cfg = get_settings()
    return {
        "status": "ok",
        "app": cfg.APP_NAME,
        "ai_provider": cfg.AI_PROVIDER,
    }


@app.get("/api/ai/health")
async def ai_health_check():
    """Diagnostic check for the configured AI provider and model without exposing secrets."""
    cfg = get_settings()
    provider = get_ai_provider(settings=cfg)
    result = {
        "provider": provider.provider_name,
        "model": getattr(provider, "model", cfg.AI_MODEL),
        "configured": provider.is_configured(),
        "ok": False,
        "error": None,
    }
    if not provider.is_configured():
        result["error"] = f"{provider.provider_name} API key is not configured in .env."
        return result

    try:
        resp = await provider.generate(
            system_prompt="You are a health check.",
            messages=[{"role": "user", "content": "Reply with OK."}],
            json_mode=False,
        )
        result["ok"] = bool(resp.text)
        result["sample_reply"] = resp.text[:80]
    except AIProviderError as exc:
        err_msg = str(exc)
        for secret in (cfg.GEMINI_API_KEY, cfg.OPENAI_API_KEY, cfg.ANTHROPIC_API_KEY):
            if secret:
                err_msg = err_msg.replace(secret, "***")
        result["error"] = err_msg
    return result


if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


@app.get("/")
def serve_index():
    index_path = FRONTEND_DIR / "index.html"
    if index_path.exists():
        return FileResponse(str(index_path))
    return {"message": f"{settings.APP_NAME} API is running."}
