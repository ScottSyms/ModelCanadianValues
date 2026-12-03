"""Cohere (Canadian-developed models) via the Cohere v2 SDK."""

from __future__ import annotations

import cohere

from .base import Provider, ProviderError


class CohereProvider(Provider):
    default_key_env = "CO_API_KEY"

    def __init__(self, spec):
        super().__init__(spec)
        key = self.api_key()
        if not key:
            raise ProviderError(f"set {spec.api_key_env or self.default_key_env} for Cohere")
        self.client = cohere.ClientV2(api_key=key, base_url=spec.base_url, max_retries=6)

    def complete(self, prompt, temperature, meta):
        params = {"model": self.spec.model,
                  "messages": [{"role": "user", "content": prompt}],
                  "max_tokens": self.max_tokens, **self.spec.extra}
        if self.spec.send_temperature:
            params["temperature"] = temperature
        resp = self.client.chat(**params)
        parts = resp.message.content or []
        return "".join(getattr(p, "text", "") or "" for p in parts).strip()
