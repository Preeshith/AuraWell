"""Base AI provider interface and standardized response/error types."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


class AIProviderError(Exception):
    """Base exception for AI provider failures."""


class AIProviderUnavailableError(AIProviderError):
    """Raised when a provider is not configured or unreachable."""


class AIRateLimitError(AIProviderError):
    """Raised when an external AI provider returns a rate limit error."""


@dataclass
class AIResponse:
    """Standardized response returned by every AI provider adapter."""

    text: str
    provider: str
    model: str
    structured_data: Optional[Dict[str, Any]] = None
    finish_reason: str = "stop"
    raw_usage: Dict[str, Any] = field(default_factory=dict)


class BaseAIProvider(ABC):
    """Common interface for all AI provider adapters."""

    provider_name: str = "base"

    @abstractmethod
    def is_configured(self) -> bool:
        """Return True if the provider has the required configuration/credentials."""

    @abstractmethod
    async def generate(
        self,
        system_prompt: str,
        messages: List[Dict[str, str]],
        json_mode: bool = False,
    ) -> AIResponse:
        """Generate a standardized AIResponse from system prompt and message history."""
