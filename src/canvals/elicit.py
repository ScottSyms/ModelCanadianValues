"""Turn prompts into answer distributions, with an on-disk response cache."""

from __future__ import annotations

import hashlib
import json
import sqlite3
import threading
from pathlib import Path

from .prompts import Prompt, parse_choice, parse_estimate
from .providers import Provider
from .schema import Item, ModelSpec


class ResponseCache:
    """SQLite cache keyed by (model, mode, prompt, temperature, sample index)."""

    def __init__(self, path: str | Path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(str(path), check_same_thread=False)
        self._db.execute("PRAGMA journal_mode=WAL")
        self._db.execute("PRAGMA synchronous=NORMAL")
        self._db.execute("CREATE TABLE IF NOT EXISTS responses (key TEXT PRIMARY KEY, value TEXT)")
        self._lock = threading.Lock()

    @staticmethod
    def key(*parts) -> str:
        return hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()

    def get(self, key: str):
        with self._lock:
            row = self._db.execute("SELECT value FROM responses WHERE key = ?", (key,)).fetchone()
        return json.loads(row[0]) if row else None

    def put(self, key: str, value) -> None:
        with self._lock:
            self._db.execute(
                "INSERT OR REPLACE INTO responses (key, value) VALUES (?, ?)", (key, json.dumps(value))
            )
            self._db.commit()


def _identity(spec: ModelSpec) -> list:
    return [spec.provider, spec.model, spec.base_url, spec.max_tokens, spec.send_temperature, spec.extra]


def sample_once(
    provider: Provider,
    spec: ModelSpec,
    item: Item,
    prompt: Prompt,
    sample: int,
    temperature: float,
    cache: ResponseCache,
) -> dict:
    """One sampled reply, parsed to an option code. Returns a raw-record dict."""
    key = cache.key("sample", *_identity(spec), prompt.text, temperature, sample)
    cached = cache.get(key)
    error, reasoning = None, None
    if isinstance(cached, dict):  # reply plus the model's reasoning text
        text, reasoning = cached["text"], cached.get("reasoning")
    elif cached is not None:
        text = cached
    else:
        meta = {"item": item, "condition": prompt.condition, "variant": prompt.variant,
                "display_codes": prompt.display_codes, "sample": sample}
        try:
            text = provider.complete(prompt.text, temperature, meta)
            reasoning = meta.get("reasoning")  # providers may report it here
            cache.put(key, {"text": text, "reasoning": reasoning} if reasoning else text)
        except Exception as exc:  # noqa: BLE001 - recorded, not swallowed
            text, error = None, f"{type(exc).__name__}: {exc}"
    choice = parse_choice(text, len(prompt.display_codes)) if text is not None else None
    record = {
        "model": spec.name, "item_id": item.id, "condition": prompt.condition,
        "variant": prompt.variant, "sample": sample, "response": text,
        "code": prompt.display_codes[choice - 1] if choice else None, "error": error,
    }
    if reasoning:
        record["reasoning"] = reasoning
    return record


def logprob_once(
    provider: Provider, spec: ModelSpec, item: Item, prompt: Prompt, cache: ResponseCache
) -> dict:
    """Option probabilities from next-token logprobs, mapped to option codes."""
    key = cache.key("logprob", *_identity(spec), prompt.text)
    cached = cache.get(key)
    error, probs = None, None
    if cached is not None:
        probs = {int(k): v for k, v in cached.items()}
    else:
        meta = {"item": item, "condition": prompt.condition, "variant": prompt.variant,
                "display_codes": prompt.display_codes, "sample": 0}
        try:
            probs = provider.option_logprobs(prompt.text, len(prompt.display_codes), meta)
            cache.put(key, probs)
        except Exception as exc:  # noqa: BLE001
            error = f"{type(exc).__name__}: {exc}"
    mass = sum(probs.values()) if probs else 0.0
    by_code = (
        {prompt.display_codes[i - 1]: p / mass for i, p in probs.items()} if mass > 0 else None
    )
    return {
        "model": spec.name, "item_id": item.id, "condition": prompt.condition,
        "variant": prompt.variant, "probs": by_code, "option_mass": mass, "error": error,
    }


def estimate_once(
    provider: Provider,
    spec: ModelSpec,
    item: Item,
    prompt: Prompt,
    sample: int,
    temperature: float,
    cache: ResponseCache,
) -> dict:
    """One reply in estimate mode: the model's estimated population distribution."""
    key = cache.key("estimate", *_identity(spec), prompt.text, temperature, sample)
    cached = cache.get(key)
    error, reasoning = None, None
    if isinstance(cached, dict):
        text, reasoning = cached["text"], cached.get("reasoning")
    elif cached is not None:
        text = cached
    else:
        meta = {"item": item, "condition": prompt.condition, "variant": prompt.variant,
                "display_codes": prompt.display_codes, "sample": sample, "task": "estimate"}
        try:
            text = provider.complete(prompt.text, temperature, meta)
            reasoning = meta.get("reasoning")
            cache.put(key, {"text": text, "reasoning": reasoning} if reasoning else text)
        except Exception as exc:  # noqa: BLE001
            text, error = None, f"{type(exc).__name__}: {exc}"
    shares, raw_sum = parse_estimate(text, len(prompt.display_codes)) if text else (None, None)
    record = {
        "model": spec.name, "item_id": item.id, "condition": prompt.condition,
        "variant": prompt.variant, "sample": sample, "response": text,
        "probs": {prompt.display_codes[i - 1]: p for i, p in shares.items()} if shares else None,
        "option_mass": raw_sum / 100 if raw_sum else None, "error": error,
    }
    if reasoning:
        record["reasoning"] = reasoning
    return record
