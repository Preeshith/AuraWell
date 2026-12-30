"""Google Gemini AI provider adapter."""
import asyncio
import json
import logging
from typing import Dict, List

import httpx

logger = logging.getLogger("aurawell.ai.gemini")

from backend.ai.providers.base_provider import (
    AIProviderError,
    AIProviderUnavailableError,
    AIRateLimitError,
    AIResponse,
    BaseAIProvider,
)


class GeminiProvider(BaseAIProvider):
    """Adapter for the Google Gemini generateContent REST API."""

    provider_name = "gemini"
    DEFAULT_MODEL = "gemini-2.5-flash"

    def __init__(self, api_key: str, model: str = "", timeout: float = 20.0):
        self.api_key = (api_key or "").strip()
        self.model = (model or "").strip() or self.DEFAULT_MODEL
        self.timeout = timeout

    def is_configured(self) -> bool:
        return bool(self.api_key)

    async def generate(
        self,
        system_prompt: str,
        messages: List[Dict[str, str]],
        json_mode: bool = False,
    ) -> AIResponse:
        if not self.is_configured():
            raise AIProviderUnavailableError("Gemini API key is not configured.")

        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model}:generateContent?key={self.api_key}"
        )

        contents = []
        for msg in messages:
            role = "model" if msg.get("role") == "assistant" else "user"
            contents.append({"role": role, "parts": [{"text": msg.get("content", "")}]})

        contents = []
        for msg in messages:
            text = (msg.get("content") or "").strip()
            if not text:
                continue
            role = "model" if msg.get("role") == "assistant" else "user"
            if contents and contents[-1]["role"] == role:
                contents[-1]["parts"][0]["text"] += f"\n{text}"
            else:
                contents.append({"role": role, "parts": [{"text": text}]})

        while contents and contents[-1]["role"] != "user":
            contents.pop()

        if not contents:
            raise AIProviderError("No valid user message to send to Gemini.")

        payload: Dict = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": contents,
            "generationConfig": {
                "temperature": 0.4,
                "maxOutputTokens": 1024,
            },
        }
        if json_mode:
            payload["generationConfig"]["responseMimeType"] = "application/json"

        delays = [1, 2, 4]
        resp = None
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                for attempt, delay in enumerate(delays, start=1):
                    resp = await client.post(url, json=payload)
                    if resp.status_code != 503:
                        break
                    logger.warning(
                        "Gemini 503 on attempt %s/%s (model=%s); retrying in %ss",
                        attempt,
                        len(delays),
                        self.model,
                        delay,
                    )
                    if attempt < len(delays):
                        await asyncio.sleep(delay)
        except httpx.RequestError as exc:
            err_detail = f"{type(exc).__name__}: {exc or repr(exc)}"
            logger.error("Gemini request failed (model=%s): %s", self.model, err_detail)
            raise AIProviderUnavailableError(f"Failed to reach Gemini API ({err_detail})") from exc
        if resp is None:
            raise AIProviderUnavailableError("Gemini API did not return a response.")

        if resp.status_code == 429:
            logger.warning("Gemini 429 rate limit (model=%s): %s", self.model, resp.text[:500])
            raise AIRateLimitError(f"Gemini API rate limit exceeded (429): {resp.text[:200]}")
        if resp.status_code in (401, 403):
            logger.error("Gemini auth error %s (model=%s): %s", resp.status_code, self.model, resp.text[:500])
            raise AIProviderUnavailableError(
                f"Gemini API authentication failed ({resp.status_code}): {resp.text[:200]}"
            )
        if resp.status_code >= 400:
            logger.error("Gemini HTTP %s error (model=%s): %s", resp.status_code, self.model, resp.text[:500])
            raise AIProviderError(f"Gemini API error ({resp.status_code}): {resp.text[:300]}")

        data = resp.json()
        candidates = data.get("candidates") or []
        if not candidates:
            raise AIProviderError("Gemini API returned no candidates.")

        parts = candidates[0].get("content", {}).get("parts", [])
        raw_text = "".join(p.get("text", "") for p in parts).strip()
        structured = None
        display_text = raw_text

        if json_mode and raw_text:
            try:
                structured = json.loads(raw_text)
                if isinstance(structured, dict) and "reply" in structured:
                    display_text = str(structured["reply"])
            except json.JSONDecodeError:
                structured = None

        return AIResponse(
            text=display_text,
            provider=self.provider_name,
            model=self.model,
            structured_data=structured,
            finish_reason=candidates[0].get("finishReason", "stop"),
            raw_usage=data.get("usageMetadata", {}),
        )
