"""OpenAI provider adapter."""

import json
from typing import Dict, List

import httpx

from backend.ai.providers.base_provider import (
    AIProviderError,
    AIProviderUnavailableError,
    AIRateLimitError,
    AIResponse,
    BaseAIProvider,
)


class OpenAIProvider(BaseAIProvider):
    """Adapter for OpenAI Chat Completions API."""

    provider_name = "openai"
    DEFAULT_MODEL = "gpt-4o-mini"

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
            raise AIProviderUnavailableError("OpenAI API key is not configured.")

        api_messages = [{"role": "system", "content": system_prompt}] + [
            {"role": m.get("role", "user"), "content": m.get("content", "")} for m in messages
        ]
        payload: Dict = {
            "model": self.model,
            "messages": api_messages,
            "temperature": 0.4,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}

        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                resp = await client.post("https://api.openai.com/v1/chat/completions", json=payload, headers=headers)
        except httpx.RequestError as exc:
            raise AIProviderUnavailableError(f"Failed to reach OpenAI API: {exc}") from exc

        if resp.status_code == 429:
            raise AIRateLimitError("OpenAI API rate limit exceeded.")
        if resp.status_code in (401, 403):
            raise AIProviderUnavailableError("OpenAI API authentication failed. Check OPENAI_API_KEY.")
        if resp.status_code >= 400:
            raise AIProviderError(f"OpenAI API error ({resp.status_code}): {resp.text[:300]}")

        data = resp.json()
        choice = (data.get("choices") or [{}])[0]
        raw_text = choice.get("message", {}).get("content", "").strip()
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
            finish_reason=choice.get("finish_reason", "stop"),
            raw_usage=data.get("usage", {}),
        )
