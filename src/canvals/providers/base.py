"""Provider interface. Each provider wraps one chat API."""

from __future__ import annotations

import os
from abc import ABC, abstractmethod

from ..schema import ModelSpec


class ProviderError(RuntimeError):
    pass


class Provider(ABC):
    default_key_env: str | None = None
    default_max_tokens: int = 16  # a bare option number needs very few tokens

    def __init__(self, spec: ModelSpec):
        self.spec = spec

    @property
    def max_tokens(self) -> int:
        return self.spec.max_tokens or self.default_max_tokens

    def api_key(self) -> str | None:
        env = self.spec.api_key_env or self.default_key_env
        return os.environ.get(env) if env else None

    @abstractmethod
    def complete(self, prompt: str, temperature: float, meta: dict) -> str:
        """Return the model's text reply to a single-turn user prompt."""

    def option_logprobs(self, prompt: str, k: int, meta: dict) -> dict[int, float]:
        """Return {display_number: probability} over options 1..k from next-token logprobs.

        Only providers that expose logprobs implement this.
        """
        raise ProviderError(f"{type(self).__name__} does not support logprob mode")
