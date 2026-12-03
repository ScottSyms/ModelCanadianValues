"""Claude via the official Anthropic SDK.

Notes for current Claude models (Opus 5.5 / Sonnet 5.5 / Haiku 5.5):
* Sampling parameters (temperature, top_p, top_k) are not accepted, so none are sent;
  repeated samples use the API's default sampling, which is temperature 1.0.
* Thinking is on by default and counts toward max_tokens, so the default budget here is
  larger than for other providers. Control depth with ``extra: {output_config: {effort: low}}``.
* Server-side refusal fallbacks are deliberately NOT enabled: they would silently answer
  with a different model and contaminate the evaluation. A refusal is recorded as an
  invalid (unparseable) reply.
"""

from __future__ import annotations

import anthropic

from .base import Provider, ProviderError


class AnthropicProvider(Provider):
    default_key_env = "ANTHROPIC_API_KEY"
    default_max_tokens = 4096

    def __init__(self, spec):
        super().__init__(spec)
        # Zero-arg client also resolves ANTHROPIC_AUTH_TOKEN / `ant auth login` profiles.
        key = self.api_key() if spec.api_key_env else None
        kwargs = {"max_retries": 6}
        if key:
            kwargs["api_key"] = key
        if spec.base_url:
            kwargs["base_url"] = spec.base_url
        self.client = anthropic.Anthropic(**kwargs)

    def complete(self, prompt, temperature, meta):
        try:
            resp = self.client.messages.create(
                model=self.spec.model,
                max_tokens=self.max_tokens,
                messages=[{"role": "user", "content": prompt}],
                **self.spec.extra,
            )
        except (anthropic.BadRequestError, anthropic.NotFoundError,
                anthropic.AuthenticationError, anthropic.PermissionDeniedError) as exc:
            raise ProviderError(f"{type(exc).__name__}: {exc.message}") from exc
        if resp.stop_reason == "refusal":
            return "[refusal]"
        return "".join(b.text for b in resp.content if b.type == "text").strip()
