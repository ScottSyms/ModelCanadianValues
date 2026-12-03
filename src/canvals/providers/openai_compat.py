"""OpenAI Chat Completions, and any OpenAI-compatible server.

Covers OpenAI itself plus local/open-weight servers (vLLM ``http://localhost:8000/v1``,
Ollama ``http://localhost:11434/v1``, LM Studio) and other hosts with a compatible
endpoint (e.g. Gemini's OpenAI-compatible endpoint, Cohere's compatibility API).
Logprob mode needs a server that returns ``top_logprobs``.
"""

from __future__ import annotations

import math
import os

import openai

from .base import Provider, ProviderError


class OpenAICompatProvider(Provider):
    default_key_env = "OPENAI_API_KEY"

    def __init__(self, spec):
        super().__init__(spec)
        key = self.api_key()
        if not key and spec.base_url:  # local servers usually ignore the key
            key = os.environ.get("OPENAI_API_KEY", "not-needed")
        self.client = openai.OpenAI(api_key=key, base_url=spec.base_url, max_retries=6)

    def _create(self, prompt, temperature, **kwargs):
        params = {"model": self.spec.model,
                  "messages": [{"role": "user", "content": prompt}], **kwargs}
        if self.spec.send_temperature:
            params["temperature"] = temperature
        params.update(self.spec.extra)
        try:
            return self.client.chat.completions.create(**params)
        except (openai.BadRequestError, openai.NotFoundError,
                openai.AuthenticationError, openai.PermissionDeniedError) as exc:
            raise ProviderError(f"{type(exc).__name__}: {exc}") from exc

    def complete(self, prompt, temperature, meta):
        resp = self._create(prompt, temperature, max_tokens=self.max_tokens)
        choice = resp.choices[0]
        extra = choice.message.model_extra or {}
        reasoning = extra.get("reasoning_content") or extra.get("reasoning")
        if reasoning:  # reasoning models served by vLLM / oMLX / llama.cpp
            meta["reasoning"] = reasoning
        if getattr(choice.message, "refusal", None):
            return "[refusal]"
        if not choice.message.content and choice.finish_reason == "length":
            return "[truncated: max_tokens reached before an answer]"
        return (choice.message.content or "").strip()

    def option_logprobs(self, prompt, k, meta):
        if k > 9:
            raise ProviderError("logprob mode supports at most 9 options")
        resp = self._create(prompt, 0.0, max_tokens=1, logprobs=True, top_logprobs=20)
        content = resp.choices[0].logprobs and resp.choices[0].logprobs.content
        if not content:
            raise ProviderError("server returned no logprobs; use mode: sample")
        probs: dict[int, float] = {}
        for t in content[0].top_logprobs:
            tok = t.token.strip()
            if tok.isdigit() and 1 <= int(tok) <= k:
                probs[int(tok)] = probs.get(int(tok), 0.0) + math.exp(t.logprob)
        if not probs:
            raise ProviderError(f"no option tokens among top logprobs: {content[0].token!r}")
        return probs
