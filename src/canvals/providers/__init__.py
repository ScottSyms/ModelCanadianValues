"""Provider registry (imports lazily so missing SDKs only matter when used)."""

from __future__ import annotations

from ..schema import ModelSpec
from .base import Provider, ProviderError


def make_provider(spec: ModelSpec) -> Provider:
    if spec.provider == "mock":
        from .mock import MockProvider

        return MockProvider(spec)
    if spec.provider == "anthropic":
        from .anthropic import AnthropicProvider

        return AnthropicProvider(spec)
    if spec.provider == "openai_compat":
        from .openai_compat import OpenAICompatProvider

        return OpenAICompatProvider(spec)
    if spec.provider == "cohere":
        from .cohere import CohereProvider

        return CohereProvider(spec)
    raise ProviderError(f"unknown provider {spec.provider!r}")


__all__ = ["Provider", "ProviderError", "make_provider"]
