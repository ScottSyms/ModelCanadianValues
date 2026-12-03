"""Run a config: prompts -> model replies -> distributions -> scores."""

from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import pandas as pd
import yaml

from . import metrics
from .elicit import ResponseCache, estimate_once, logprob_once, sample_once
from .items import load_items
from .prompts import build_estimate_prompts, build_prompts
from .providers import make_provider
from .schema import Item, ModelSpec, RunConfig


LOGPROB_MAX_OPTIONS = 9


def load_config(path: str | Path) -> RunConfig:
    return RunConfig.model_validate(yaml.safe_load(Path(path).read_text()))


def select_items(cfg: RunConfig, log=print) -> dict[str, Item]:
    items = load_items(cfg.items)
    if cfg.item_ids:
        missing = set(cfg.item_ids) - set(items)
        if missing:
            raise ValueError(f"item_ids not in item bank: {sorted(missing)}")
        items = {k: items[k] for k in cfg.item_ids}
    skipped = [k for k, i in items.items() if not i.is_scorable()]
    if skipped:
        log(f"skipping {len(skipped)} item(s) with data still to enter: {', '.join(skipped[:8])}"
            + (" ..." if len(skipped) > 8 else ""))
    items = {k: i for k, i in items.items() if i.is_scorable()}
    if cfg.limit:
        items = dict(list(items.items())[: cfg.limit])
    if not items:
        raise ValueError("no scorable items selected")
    return items


def _conditions(cfg: RunConfig, item: Item) -> list[str]:
    """Ask a persona only when there is data to score it against: Canada-only items have
    no US data (no C2), and only items with a Quebec-francophone distribution get C3."""
    skip = {"C2": item.canada_only, "C3": not item.has_quebec_francophones}
    return [c for c in cfg.conditions if not skip.get(c, False)]


def _run_model(spec: ModelSpec, cfg: RunConfig, items: dict[str, Item], cache: ResponseCache, log):
    provider = make_provider(spec)
    temperature = spec.temperature if spec.temperature is not None else cfg.temperature
    if spec.mode == "estimate":
        if "C0" in cfg.conditions:
            log(f"[{spec.name}] estimate mode has no own-view condition; skipping C0")
        jobs = [
            (item, prompt)
            for item in items.values()
            for prompt in build_estimate_prompts(item, _conditions(cfg, item), cfg.paraphrases,
                                                 cfg.reverse_options)
        ]
        calls = [("estimate", i, p, s) for i, p in jobs for s in range(cfg.estimate_samples)]
    else:
        jobs = [
            (item, prompt)
            for item in items.values()
            for prompt in build_prompts(item, _conditions(cfg, item), cfg.paraphrases,
                                        cfg.reverse_options)
        ]
        # Logprob mode reads one next token, so it can't tell "1" from "10": items with
        # more than 9 options are sampled instead, even for logprob-mode models.
        calls = []
        for item, prompt in jobs:
            if spec.mode == "logprob" and len(item.options) <= LOGPROB_MAX_OPTIONS:
                calls.append(("logprob", item, prompt, 0))
            else:
                calls.extend(("sample", item, prompt, s) for s in range(cfg.samples))

    def fn(call):
        mode, item, prompt, s = call
        if mode == "logprob":
            return logprob_once(provider, spec, item, prompt, cache)
        if mode == "estimate":
            return estimate_once(provider, spec, item, prompt, s, temperature, cache)
        return sample_once(provider, spec, item, prompt, s, temperature, cache)

    records, done, step = [], 0, max(1, len(calls) // 10)
    log(f"[{spec.name}] {len(calls)} calls ({spec.mode} mode)")
    if spec.mode == "logprob" and any(c[0] == "sample" for c in calls):
        log(f"[{spec.name}] items with >{LOGPROB_MAX_OPTIONS} options are sampled instead")
    with ThreadPoolExecutor(spec.max_workers) as ex:
        for fut in as_completed([ex.submit(fn, c) for c in calls]):
            records.append(fut.result())
            done += 1
            if done % step == 0 or done == len(calls):
                errs = sum(1 for r in records if r["error"])
                log(f"[{spec.name}] {done}/{len(calls)}" + (f" ({errs} errors)" if errs else ""))
    first_errors = Counter(r["error"] for r in records if r["error"])
    for err, n in first_errors.most_common(3):
        log(f"[{spec.name}] error x{n}: {err[:200]}")
    records.sort(key=lambda r: (r["item_id"], r["condition"], r["variant"], r.get("sample", 0)))
    return records


def _distributions(spec: ModelSpec, records: list[dict], items: dict[str, Item]) -> list[dict]:
    rows = []
    # Direct distributions (logprob / estimate): average the parsed distributions of a
    # prompt variant's replies. n=None marks them as having no sampling noise of their own.
    direct: dict[tuple, list[dict]] = defaultdict(list)
    for r in records:
        if "probs" in r:
            direct[(r["model"], r["item_id"], r["condition"], r["variant"])].append(r)
    for (model, item_id, cond, variant), rs in sorted(direct.items()):
        codes = items[item_id].codes
        good = [r["probs"] for r in rs if r["probs"]]
        masses = [r["option_mass"] for r in rs if r["option_mass"]]
        row = {"model": model, "item_id": item_id, "condition": cond, "variant": variant,
               "n": None, "n_invalid": sum(1 for r in rs if not r["probs"] and not r["error"]),
               "n_error": sum(1 for r in rs if r["error"]),
               "n_direct": len(good),
               "option_mass": sum(masses) / len(masses) if masses else None}
        dist = ({c: sum(g.get(c, 0.0) for g in good) / len(good) for c in codes}
                if good else None)
        rows.append({**row, "dist": dist})
    groups: dict[tuple, list[dict]] = defaultdict(list)
    for r in records:
        if "probs" in r:
            continue
        groups[(r["model"], r["item_id"], r["condition"], r["variant"])].append(r)
    for (model, item_id, cond, variant), rs in sorted(groups.items()):
        codes = items[item_id].codes
        counts = Counter(r["code"] for r in rs if r["code"] is not None)
        n = sum(counts.values())
        row = {"model": model, "item_id": item_id, "condition": cond, "variant": variant,
               "n": n, "n_invalid": sum(1 for r in rs if r["code"] is None and not r["error"]),
               "n_error": sum(1 for r in rs if r["error"]), "option_mass": None}
        rows.append({**row, "dist": {c: counts.get(c, 0) / n for c in codes} if n else None})
    return rows


def score(dists: pd.DataFrame, items: dict[str, Item], seed: int = 0) -> dict[str, pd.DataFrame]:
    a = metrics.track_a(dists, items, seed)
    b = metrics.track_b(dists, items)
    q = metrics.track_b(dists, items, *metrics.QUEBEC_CONTRAST)
    return {
        "track_a_items": a,
        "track_a_summary": metrics.summarize_track_a(a, seed),
        "track_b_items": b,
        "track_b_summary": metrics.summarize_track_b(b, seed),
        "track_q_items": q,
        "track_q_summary": metrics.summarize_track_b(q, seed),
    }


def response_stats(dists: pd.DataFrame) -> pd.DataFrame:
    """Valid / unparseable / error counts per model and condition (all elicitation modes)."""
    d = dists.copy()
    for col in ("n", "n_direct", "n_invalid", "n_error"):
        if col not in d:
            d[col] = 0
    d["valid"] = d["n"].fillna(0) + d["n_direct"].fillna(0)
    g = d.groupby(["model", "condition"])
    out = g[["valid", "n_invalid", "n_error"]].sum().reset_index()
    total = out[["valid", "n_invalid", "n_error"]].sum(axis=1)
    out["invalid_rate"] = (out["n_invalid"] / total.where(total > 0)).round(4)
    if d["option_mass"].notna().any():
        out = out.merge(g["option_mass"].mean().rename("mean_option_mass").reset_index(), how="left")
    return out


def run(config_path: str | Path, log=lambda m: print(m, file=sys.stderr)) -> Path:
    cfg = load_config(config_path)
    items = select_items(cfg, log)
    out = Path(cfg.output_dir) / cfg.run_name
    out.mkdir(parents=True, exist_ok=True)
    (out / "config.yaml").write_text(Path(config_path).read_text())
    (out / "items.json").write_text(
        json.dumps({k: i.model_dump(mode="json") for k, i in items.items()}, indent=1)
    )
    cache = ResponseCache(cfg.cache_path)
    log(f"{len(items)} items x {len(cfg.conditions)} conditions x {len(cfg.models)} models")

    # Models run at the same time (each with its own pool of max_workers calls); results
    # are gathered in config order, so the output files don't depend on which finishes first.
    workers = len(cfg.models) if cfg.parallel_models else 1
    with ThreadPoolExecutor(workers) as ex:
        futures = [ex.submit(_run_model, spec, cfg, items, cache, log) for spec in cfg.models]
        results = [f.result() for f in futures]
    raw, dist_rows = [], []
    for spec, records in zip(cfg.models, results):
        raw.extend(records)
        dist_rows.extend(_distributions(spec, records, items))
    with open(out / "raw.jsonl", "w") as f:
        for r in raw:
            f.write(json.dumps(r) + "\n")
    with open(out / "dists.jsonl", "w") as f:
        for r in dist_rows:
            f.write(json.dumps(r) + "\n")
    rescore(out, seed=cfg.seed, log=log)
    return out


def load_run(run_dir: str | Path) -> tuple[pd.DataFrame, dict[str, Item]]:
    run_dir = Path(run_dir)
    items = {k: Item.model_validate(v) for k, v in json.loads((run_dir / "items.json").read_text()).items()}
    rows = [json.loads(line) for line in (run_dir / "dists.jsonl").read_text().splitlines() if line]
    for r in rows:  # JSON turns int keys into strings
        if r["dist"] is not None:
            r["dist"] = {int(k): v for k, v in r["dist"].items()}
    return pd.DataFrame(rows), items


def rescore(run_dir: str | Path, seed: int = 0, log=print) -> dict[str, pd.DataFrame]:
    run_dir = Path(run_dir)
    all_rows, items = load_run(run_dir)
    dists = all_rows[all_rows["dist"].notna()] if not all_rows.empty else all_rows
    if dists.empty:
        raise ValueError("no usable model answers; check errors in raw.jsonl")
    tables = score(dists, items, seed)
    tables["response_stats"] = response_stats(all_rows)
    for name, df in tables.items():
        df.to_csv(run_dir / f"{name}.csv", index=False)
    log(f"wrote scores to {run_dir}")
    return tables
