"""Server-side audio transcription fallback using Gemini or OpenAI REST APIs."""
import asyncio
import base64
from typing import Dict

import httpx

from backend.config import get_settings

MIME_ALIASES = {
    "audio/x-m4a": "audio/mp4",
    "audio/m4a": "audio/mp4",
    "audio/wave": "audio/wav",
    "audio/x-wav": "audio/wav",
    "video/webm": "audio/webm",
}


def _normalize_mime(mime_type: str) -> str:
    base = (mime_type or "audio/webm").split(";")[0].strip().lower() or "audio/webm"
    return MIME_ALIASES.get(base, base)


async def transcribe_audio_base64(
    audio_base64: str,
    mime_type: str = "audio/webm",
    lang: str = "en-IN",
) -> Dict:
    """Transcribe recorded audio (webm, mp4, wav, ogg, m4a) using Gemini REST or OpenAI Whisper."""
    settings = get_settings()
    provider = (settings.AI_PROVIDER or "mock").strip().lower()

    if not audio_base64 or len(audio_base64) < 16:
        return {
            "transcript": "",
            "provider": provider,
            "available": False,
            "detail": "No audio data received.",
        }

    clean_mime = _normalize_mime(mime_type)

    # Use Gemini REST generateContent with inline_data when Gemini is active or GEMINI_API_KEY is configured
    if provider == "gemini" or (provider == "mock" and settings.GEMINI_API_KEY):
        if not settings.GEMINI_API_KEY:
            return {
                "transcript": "",
                "provider": "gemini",
                "available": False,
                "detail": "GEMINI_API_KEY is missing in .env. Please add it or type your message.",
            }

        model = (settings.AI_MODEL or "").strip() or "gemini-2.5-flash"
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model}:generateContent?key={settings.GEMINI_API_KEY}"
        )
        payload = {
            "contents": [
                {
                    "role": "user",
                    "parts": [
                        {
                            "text": (
                                f"Transcribe the spoken audio accurately in {lang} (or English). "
                                "Return only the plain spoken transcript without extra commentary."
                            )
                        },
                        {"inline_data": {"mime_type": clean_mime, "data": audio_base64}},
                    ],
                }
            ],
            "generationConfig": {"temperature": 0.1, "maxOutputTokens": 512},
        }
        delays = [1, 2, 4]
        resp = None
        try:
            async with httpx.AsyncClient(timeout=settings.AI_TIMEOUT_SECONDS) as client:
                for attempt, delay in enumerate(delays, start=1):
                    resp = await client.post(url, json=payload)
                    if resp.status_code != 503:
                        break
                    if attempt < len(delays):
                        await asyncio.sleep(delay)
        except httpx.TimeoutException:
            return {
                "transcript": "",
                "provider": "gemini",
                "available": False,
                "detail": "Gemini transcription timed out. Please try again or type your message.",
            }
        except httpx.RequestError as exc:
            err_detail = f"{type(exc).__name__}: {exc or repr(exc)}"
            return {
                "transcript": "",
                "provider": "gemini",
                "available": False,
                "detail": f"Could not reach Gemini transcription service ({err_detail})",
            }

        if resp is None:
            return {
                "transcript": "",
                "provider": "gemini",
                "available": False,
                "detail": "Gemini transcription did not return a response.",
            }

        if resp.status_code == 429:
            return {
                "transcript": "",
                "provider": "gemini",
                "available": False,
                "detail": "Gemini API rate limit exceeded (429). Please wait a moment or type your message.",
            }
        if resp.status_code in (401, 403):
            return {
                "transcript": "",
                "provider": "gemini",
                "available": False,
                "detail": "Gemini API key was rejected (401/403). Check GEMINI_API_KEY in .env.",
            }
        if resp.status_code >= 400:
            return {
                "transcript": "",
                "provider": "gemini",
                "available": False,
                "detail": f"Gemini transcription error ({resp.status_code}). Please type your message.",
            }

        data = resp.json()
        parts = (data.get("candidates") or [{}])[0].get("content", {}).get("parts", [])
        text = "".join(p.get("text", "") for p in parts).strip()
        return {"transcript": text, "provider": "gemini", "available": True, "detail": "ok"}

    if provider == "openai" and settings.OPENAI_API_KEY:
        try:
            raw_bytes = base64.b64decode(audio_base64)
            ext = "webm" if "webm" in clean_mime else ("ogg" if "ogg" in clean_mime else "mp4")
            files = {"file": (f"voice.{ext}", raw_bytes, clean_mime)}
            data = {"model": "whisper-1"}
            headers = {"Authorization": f"Bearer {settings.OPENAI_API_KEY}"}
            async with httpx.AsyncClient(timeout=settings.AI_TIMEOUT_SECONDS) as client:
                resp = await client.post(
                    "https://api.openai.com/v1/audio/transcriptions",
                    headers=headers,
                    data=data,
                    files=files,
                )
            if resp.status_code == 200:
                return {
                    "transcript": (resp.json().get("text") or "").strip(),
                    "provider": "openai",
                    "available": True,
                    "detail": "ok",
                }
            return {
                "transcript": "",
                "provider": "openai",
                "available": False,
                "detail": f"OpenAI transcription unavailable ({resp.status_code}). Please type your message.",
            }
        except (ValueError, httpx.RequestError):
            return {
                "transcript": "",
                "provider": "openai",
                "available": False,
                "detail": "Audio transcription failed. Please type your message.",
            }

    return {
        "transcript": "",
        "provider": provider,
        "available": False,
        "detail": (
            "Browser speech network unavailable and no live transcription API key "
            "(GEMINI_API_KEY or OPENAI_API_KEY) is configured. You can type your message directly."
        ),
    }
