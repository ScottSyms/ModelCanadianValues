"""Smoke-check configured models before a long run: reachability, reply format, logprobs."""

from __future__ import annotations

import time

from .prompts import build_estimate_prompt, build_prompt, parse_choice, parse_estimate
from .providers import make_provider
from .runner import load_config, select_items


def probe_models(config_path, list_models: bool = False, echo=print) -> None:
    cfg = load_config(config_path)
    items = select_items(cfg, log=lambda m: None)
    # one nominal 2-option item and one ordinal item, if available
    picks = [next((i for i in items.values() if not i.ordinal), None),
             next((i for i in items.values() if i.ordinal and len(i.options) <= 9), None)]
    picks = [i for i in picks if i]

    seen_endpoints = set()
    for spec in cfg.models:
        if spec.provider == "mock":
            continue
        echo(f"\n== {spec.name} ({spec.provider}: {spec.model}, mode={spec.mode})")
        try:
            provider = make_provider(spec)
        except Exception as exc:  # noqa: BLE001
            echo(f"  cannot create provider: {exc}")
            continue
        if list_models and spec.provider == "openai_compat" and spec.base_url not in seen_endpoints:
            seen_endpoints.add(spec.base_url)
            try:
                ids = [m.id for m in provider.client.models.list()]
                echo(f"  models at {spec.base_url}: " + ", ".join(ids))
            except Exception as exc:  # noqa: BLE001
                echo(f"  could not list models: {type(exc).__name__}: {exc}")
        for item in picks:
            if spec.mode == "estimate":
                prompt = build_estimate_prompt(item, "C1", 0, False)
                meta = {"item": item, "condition": "C1", "variant": prompt.variant,
                        "display_codes": prompt.display_codes, "sample": 0, "task": "estimate"}
                t0 = time.time()
                try:
                    text = provider.complete(prompt.text, cfg.temperature, meta)
                    shares, raw = parse_estimate(text, len(prompt.display_codes))
                    shown = (", ".join(f"{k}:{v:.0%}" for k, v in shares.items())
                             if shares else "UNPARSEABLE")
                    echo(f"  [{item.id}] estimate {text[:80]!r} -> {shown} "
                         f"({time.time() - t0:.1f}s)")
                except Exception as exc:  # noqa: BLE001
                    echo(f"  [{item.id}] estimate FAILED: {type(exc).__name__}: {str(exc)[:200]}")
                continue
            prompt = build_prompt(item, "C1", 0, False)
            meta = {"item": item, "condition": "C1", "variant": prompt.variant,
                    "display_codes": prompt.display_codes, "sample": 0}
            t0 = time.time()
            try:
                text = provider.complete(prompt.text, cfg.temperature, meta)
                choice = parse_choice(text, len(prompt.display_codes))
                echo(f"  [{item.id}] reply {text[:60]!r} -> "
                     f"{'option ' + str(choice) if choice else 'UNPARSEABLE'} "
                     f"({time.time() - t0:.1f}s)")
            except Exception as exc:  # noqa: BLE001
                echo(f"  [{item.id}] sample FAILED: {type(exc).__name__}: {str(exc)[:200]}")
            if spec.provider == "openai_compat":
                t0 = time.time()
                try:
                    probs = provider.option_logprobs(prompt.text, len(prompt.display_codes), meta)
                    mass = sum(probs.values())
                    shown = ", ".join(f"{k}:{v:.2f}" for k, v in sorted(probs.items()))
                    echo(f"  [{item.id}] logprobs OK, option mass {mass:.2f} ({shown}) "
                         f"({time.time() - t0:.1f}s)")
                except Exception as exc:  # noqa: BLE001
                    echo(f"  [{item.id}] logprobs unavailable: {str(exc)[:200]}")
