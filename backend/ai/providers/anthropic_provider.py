"""Anthropic Claude provider adapter."""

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


class AnthropicProvider(BaseAIProvider):
    """Adapter for Anthropic Messages API."""

    provider_name = "anthropic"
    DEFAULT_MODEL = "claude-3-5-haiku-latest"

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
            raise AIProviderUnavailableError("Anthropic API key is not configured.")

        api_messages = [
            {"role": "assistant" if m.get("role") == "assistant" else "user", "content": m.get("content", "")}
            for m in messages
        ]
        payload: Dict = {
            "model": self.model,
            "system": system_prompt,
            "messages": api_messages,
            "max_tokens": 1024,
            "temperature": 0.4,
        }
        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json",
        }

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                resp = await client.post("https://api.anthropic.com/v1/messages", json=payload, headers=headers)
        except httpx.RequestError as exc:
            raise AIProviderUnavailableError(f"Failed to reach Anthropic API: {exc}") from exc

        if resp.status_code == 429:
            raise AIRateLimitError("Anthropic API rate limit exceeded.")
        if resp.status_code in (401, 403):
            raise AIProviderUnavailableError("Anthropic API authentication failed. Check ANTHROPIC_API_KEY.")
        if resp.status_code >= 400:
            raise AIProviderError(f"Anthropic API error ({resp.status_code}): {resp.text[:300]}")

        data = resp.json()
        blocks = data.get("content") or []
        raw_text = "".join(b.get("text", "") for b in blocks if b.get("type") == "text").strip()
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
            finish_reason=data.get("stop_reason", "stop"),
            raw_usage=data.get("usage", {}),
        )
