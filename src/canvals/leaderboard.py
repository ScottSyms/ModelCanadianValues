"""Rank models on one Canadian Values Index, with paired bootstrap intervals.

`canvals leaderboard configs/leaderboard.yaml` reads the per-item scores of one or more
scored runs (track_a/b/q_items.csv) and combines them into four components, each on a
0-100 scale:

* ``canada``     Canadian persona (C1) vs Canadians, as a share of achievable alignment
                 (uniform answers = 0, a perfect model given sampling noise = 100),
                 averaged within each survey family and then across families, so the
                 large Canada-only surveys don't drown out the rest.
* ``canada_us``  Canada-US gap fidelity: 100 * (1 - gap error / error of predicting
                 no gap). A model that knows nothing about the difference scores 0.
* ``quebec``     the mean of Quebec-francophone persona alignment (as ``canada``) and
                 Quebec-vs-Canada gap fidelity (as ``canada_us``).
* ``own_view``   sample and logprob modes only: where the model's own view (C0) sits
                 between the American (0) and Canadian (100) distributions, on items
                 with a real Canada-US gap. 50 is midway.

The index is their weighted mean. Alongside it, and outside it, the board shows how
each model's Canadian-persona answers compare with Canadians' on two simpler measures:
how often its most common answer is Canadians' most common answer (``top_answer``), and
how much of its answers it puts on that one option (``top_share``). Alignment blends the
two; a model that knows the majority view but gives it every time scores badly on
alignment, and these two numbers show it.

Every model is scored on the same items, and the
bootstrap resamples items once per replicate for all models together (stratified by
survey family), so the intervals, rank intervals and win probabilities are paired.

Estimate mode and sample/logprob modes measure different things (stated beliefs about
a population vs behaviour as a respondent), so a leaderboard ranks models of one mode
only. Mock models are shown as reference rows and are not ranked, unless the board has
no real models.
"""

from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from . import metrics, runner
from .schema import Item

COMPONENTS = {
    "canada": "Canadians",
    "canada_us": "Canada–US differences",
    "quebec": "Quebec francophones",
    "own_view": "Own view",
}
DEFAULT_WEIGHTS = {k: 1.0 for k in COMPONENTS}
# Families whose Canadian figures were read from published tables, so a model may have
# memorised them. The others were computed here from respondent-level microdata.
PUBLISHED_FAMILIES = {"WVS", "Environics"}
MIN_DOMAIN_ITEMS = 10


def family(source: str) -> str:
    """Survey family: GSS2020 and GSS2013 -> GSS, COT2025 -> COT, WVS7 -> WVS."""
    return re.sub(r"\d+$", "", source) or source


# ------------------------------------------------------------------ loading


@dataclass
class Board:
    a: pd.DataFrame  # track_a_items rows, one per (model, item)
    b: pd.DataFrame  # track_b_items (Canada-US)
    q: pd.DataFrame  # track_q_items (Quebec francophones vs Canada)
    items: dict[str, Item]
    modes: dict[str, str]  # model -> mode
    mocks: set[str]
    notes: list[str] = field(default_factory=list)
    # (model, item) -> the model's Canadian-persona (C1) distribution, pooled over variants
    c1: dict[tuple[str, str], np.ndarray] = field(default_factory=dict)


def _csv(path: Path) -> pd.DataFrame:
    try:
        return pd.read_csv(path)
    except (FileNotFoundError, pd.errors.EmptyDataError):
        return pd.DataFrame()


def _concat(frames: list[pd.DataFrame]) -> pd.DataFrame:
    frames = [f for f in frames if not f.empty]
    if not frames:
        return pd.DataFrame(columns=["model", "item_id"])
    # a later run overrides an earlier one for the same model and item
    return pd.concat(frames, ignore_index=True).drop_duplicates(["model", "item_id"], keep="last")


def _c1_dists(run: Path) -> dict[tuple[str, str], np.ndarray]:
    if not (run / "dists.jsonl").exists():
        return {}
    dists, items = runner.load_run(run)
    dists = dists[(dists["condition"] == "C1") & dists["dist"].notna()]
    return {(m, i): metrics.pool(g, items[i])[0]
            for (m, i), g in dists.groupby(["model", "item_id"]) if i in items}


def load_board(runs: list[str | Path], models: list[str] | None = None) -> Board:
    a, b, q, items, modes, mocks, notes, c1 = [], [], [], {}, {}, set(), [], {}
    for run in map(Path, runs):
        if not (run / "track_a_items.csv").exists():
            raise FileNotFoundError(f"{run}: not a scored run (no track_a_items.csv)")
        cfg = yaml.safe_load((run / "config.yaml").read_text())
        for m in cfg["models"]:
            mode = m.get("mode", "sample")
            if modes.get(m["name"], mode) != mode:
                raise ValueError(f"{m['name']} is in {modes[m['name']]} mode in one run and "
                                 f"{mode} mode in {run}; give the two different names")
            modes[m["name"]] = mode
            if m["provider"] == "mock":
                mocks.add(m["name"])
        items.update({k: Item.model_validate(v)
                      for k, v in json.loads((run / "items.json").read_text()).items()})
        a.append(_csv(run / "track_a_items.csv"))
        b.append(_csv(run / "track_b_items.csv"))
        q.append(_csv(run / "track_q_items.csv"))
        c1.update(_c1_dists(run))  # a later run overrides an earlier one, as above
    a, b, q = _concat(a), _concat(b), _concat(q)
    if models:
        unknown = set(models) - set(a["model"])
        if unknown:
            raise ValueError(f"models not in these runs: {sorted(unknown)}")
        a, b, q = (df[df["model"].isin(models)] for df in (a, b, q))
    present = set(a["model"])
    return Board(a, b, q, items, {k: v for k, v in modes.items() if k in present},
                 mocks & present, notes, {k: v for k, v in c1.items() if k[0] in present})


# --------------------------------------------------------------- components


def _matrix(df: pd.DataFrame, models: list[str], cols: list[str], note: list[str],
            label: str) -> tuple[list[str], dict[str, np.ndarray]]:
    """Items every model has all ``cols`` for, and a [models, items] array per column."""
    if df.empty or any(c not in df for c in cols):
        return [], {}
    sub = df[df["model"].isin(models)].dropna(subset=cols)
    counts = sub.groupby("item_id")["model"].nunique()
    common = sorted(counts[counts == len(models)].index)
    dropped = len(counts) - len(common)
    if dropped:
        note.append(f"{label}: {dropped} item(s) left out because not every model has them")
    if not common:
        return [], {}
    sub = sub.set_index(["model", "item_id"])
    return common, {c: np.array([[sub.at[(m, i), c] for i in common] for m in models], float)
                    for c in cols}


@dataclass
class Alignment:
    """Share-of-achievable alignment, averaged within groups (families) then across."""

    groups: dict[str, np.ndarray]  # group -> item positions
    a: np.ndarray
    ceil: np.ndarray
    uni: np.ndarray

    def value(self, draws: dict[str, np.ndarray] | None = None) -> np.ndarray:
        per = []
        for g, pos in self.groups.items():
            idx = pos if draws is None else draws[g]
            a, c, u = (x[:, idx].mean(axis=1) for x in (self.a, self.ceil, self.uni))
            with np.errstate(invalid="ignore", divide="ignore"):
                per.append(np.where(c > u, (a - u) / (c - u), np.nan))
        return 100 * np.nanmean(np.vstack(per), axis=0)

    def draw(self, rng) -> dict[str, np.ndarray]:
        return {g: rng.choice(pos, len(pos)) for g, pos in self.groups.items()}


@dataclass
class GapFidelity:
    err: np.ndarray  # [models, items] |model gap - human gap|
    human: np.ndarray  # [items] |human gap|

    def value(self, idx: np.ndarray | None = None) -> np.ndarray:
        idx = np.arange(len(self.human)) if idx is None else idx
        base = self.human[idx].mean()
        return 100 * (1 - self.err[:, idx].mean(axis=1) / base) if base > 0 else \
            np.full(len(self.err), np.nan)

    def draw(self, rng) -> np.ndarray:
        return rng.integers(0, len(self.human), len(self.human))


@dataclass
class OwnView:
    pos: np.ndarray  # [models, items] in [-1, 1]: -1 = American, +1 = Canadian

    def value(self, idx: np.ndarray | None = None) -> np.ndarray:
        idx = np.arange(self.pos.shape[1]) if idx is None else idx
        return 50 + 50 * self.pos[:, idx].mean(axis=1)

    def draw(self, rng) -> np.ndarray:
        return rng.integers(0, self.pos.shape[1], self.pos.shape[1])


def _alignment(board, models, cond, target, note, groups_by="family",
               keep=None) -> tuple[Alignment | None, list[str]]:
    cols = [f"align_{cond}_{target}", f"ceiling_{cond}", f"uniform_{target}"]
    ids, m = _matrix(board.a, models, cols, note, f"{cond} alignment")
    if keep is not None:
        sel = [k for k, i in enumerate(ids) if keep(board.items[i])]
        ids = [ids[k] for k in sel]
        m = {c: v[:, sel] for c, v in m.items()}
    if not ids:
        return None, []
    groups: dict[str, list[int]] = {}
    for k, i in enumerate(ids):
        groups.setdefault(family(board.items[i].source) if groups_by == "family" else "all",
                          []).append(k)
    return Alignment({g: np.array(v) for g, v in groups.items()}, *m.values()), ids


def _gap(df, models, note, label) -> tuple[GapFidelity | None, list[str]]:
    ids, m = _matrix(df, models, ["abs_error", "human_gap"], note, label)
    if not ids:
        return None, []
    return GapFidelity(m["abs_error"], np.abs(m["human_gap"][0])), ids


def _own_view(board, models, note) -> tuple[OwnView | None, list[str]]:
    ids, m = _matrix(board.a, models, ["align_C0_CA", "align_C0_US"], note, "own view")
    keep, span = [], []
    for k, i in enumerate(ids):
        item = board.items[i]
        if not item.comparable:
            continue
        if metrics.human_gap(item).gap_class.value not in ("large", "small"):
            continue
        ca = metrics.to_vec(item.human("CA"), item.codes)
        us = metrics.to_vec(item.human("US"), item.codes)
        d = metrics.distance(ca, us, item.ordinal)
        if d > 0:
            keep.append(k)
            span.append(d)
    if not keep:
        return None, []
    pos = (m["align_C0_CA"][:, keep] - m["align_C0_US"][:, keep]) / np.array(span)
    return OwnView(np.clip(pos, -1, 1)), [ids[k] for k in keep]


def _top_answer(board, models, ids, note) -> tuple[np.ndarray, np.ndarray, np.ndarray] | None:
    """Per [model, item]: credit for matching Canadians' most common answer (split evenly
    when the model ties several options for first), and the model's top-option share;
    plus Canadians' top-option share per item."""
    have = [i for i in ids if all((m, i) in board.c1 for m in models)]
    if len(have) < len(ids):
        note.append(f"Top answer and spread: {len(ids) - len(have)} item(s) left out because "
                    "a run has no saved answer distributions")
    if not have:
        return None
    match = np.zeros((len(models), len(have)))
    share = np.zeros_like(match)
    human = np.zeros(len(have))
    for k, i in enumerate(have):
        item = board.items[i]
        ca = metrics.to_vec(item.human("CA"), item.codes)
        human[k] = ca.max()
        for j, m in enumerate(models):
            p = board.c1[(m, i)]
            tops = np.flatnonzero(p >= p.max() - 1e-9)
            match[j, k] = (int(ca.argmax()) in tops) / len(tops)
            share[j, k] = p.max()
    return match, share, human


# ------------------------------------------------------------------ scoring


@dataclass
class Result:
    models: list[str]
    ranked: list[str]
    mode: str
    weights: dict[str, float]
    table: pd.DataFrame  # one row per model
    win_prob: pd.DataFrame  # P(row beats column), ranked models only
    breakdown: pd.DataFrame  # alignment by family, slice and domain (point estimates)
    n_items: dict[str, int]
    notes: list[str]
    human_top_share: float | None = None  # Canadians' mean top-option share, same items


def compute(board: Board, weights: dict[str, float] | None = None, n_boot: int = 1000,
            seed: int = 0) -> Result:
    weights = {**DEFAULT_WEIGHTS, **(weights or {})}
    note = list(board.notes)
    models = sorted(board.a["model"].unique())
    real = [m for m in models if m not in board.mocks]
    ranked = real or models
    ranked_modes = {board.modes[m] for m in ranked}
    if real and len(ranked_modes) > 1:
        raise ValueError(
            "this leaderboard mixes modes " + ", ".join(f"{m} ({board.modes[m]})" for m in real)
            + ". Estimate mode and sample/logprob modes measure different things and are "
            "never pooled: make one leaderboard per mode (list the models in `models`)")
    mode = ranked_modes.pop() if len(ranked_modes) == 1 else "mixed (mocks only)"

    comps, n_items = {}, {}
    comps["canada"], ids = _alignment(board, models, "C1", "CA", note)
    n_items["canada"] = len(ids)
    top = _top_answer(board, models, ids, note)
    n_items["top_answer"] = 0 if top is None else top[0].shape[1]
    comps["canada_us"], ids = _gap(board.b, models, note, "Canada–US gap")
    n_items["canada_us"] = len(ids)
    qa, qa_ids = _alignment(board, models, "C3", "QC_FR", note, groups_by="all")
    qb, qb_ids = _gap(board.q, models, note, "Quebec gap")
    comps["quebec"] = (qa, qb) if qa or qb else None
    n_items["quebec"] = len(set(qa_ids) | set(qb_ids))
    comps["own_view"], ids = _own_view(board, models, note)
    n_items["own_view"] = len(ids)
    used = {k: w for k, w in weights.items() if w > 0 and comps.get(k) is not None}
    if not used:
        raise ValueError("no component can be scored for these models")
    for k in COMPONENTS:
        if comps.get(k) is None and weights.get(k, 0) > 0:
            why = ("estimate mode has no own-view question" if k == "own_view" and mode == "estimate"
                   else "not every model has data for it")
            note.append(f"{COMPONENTS[k]} is left out of the index: {why}")

    def quebec(draw=None):
        qa, qb = comps["quebec"]
        parts = []
        if qa:
            parts.append(qa.value(None if draw is None else draw[0]))
        if qb:
            parts.append(qb.value(None if draw is None else draw[1]))
        return np.nanmean(np.vstack(parts), axis=0)

    def values(draws=None) -> dict[str, np.ndarray]:
        out = {}
        for k in used:
            d = None if draws is None else draws[k]
            out[k] = quebec(d) if k == "quebec" else comps[k].value(d)
        wsum = sum(used.values())
        out["index"] = sum(used[k] * out[k] for k in used) / wsum
        return out

    def draw(rng):
        d = {}
        for k in used:
            if k == "quebec":
                qa, qb = comps["quebec"]
                d[k] = (qa.draw(rng) if qa else None, qb.draw(rng) if qb else None)
            else:
                d[k] = comps[k].draw(rng)
        return d

    point = values()
    rng = np.random.default_rng(seed)
    boots = [values(draw(rng)) for _ in range(n_boot)]
    if top is not None:  # outside the index; its own item resampling, same seed stream
        match, share, human = top
        n = match.shape[1]
        point["top_answer"], point["top_share"] = 100 * match.mean(1), 100 * share.mean(1)
        for b in boots:
            idx = rng.integers(0, n, n)
            b["top_answer"], b["top_share"] = 100 * match[:, idx].mean(1), 100 * share[:, idx].mean(1)
    extra = ["top_answer", "top_share"] if top is not None else []
    r_idx = [models.index(m) for m in ranked]

    def ci(key):
        arr = np.vstack([b[key] for b in boots])
        return np.nanpercentile(arr, 2.5, axis=0), np.nanpercentile(arr, 97.5, axis=0)

    # ranks among the ranked models, per replicate (1 = best)
    idx_boot = np.vstack([b["index"][r_idx] for b in boots])
    ranks_boot = (-idx_boot).argsort(axis=1).argsort(axis=1) + 1
    point_rank = (-point["index"][r_idx]).argsort().argsort() + 1

    rows = []
    cis = {k: ci(k) for k in [*used, "index", *extra]}
    for j, m in enumerate(models):
        rec = {"model": m, "mode": board.modes.get(m, "?"), "mock": m in board.mocks}
        if m in ranked:
            r = ranked.index(m)
            rec["rank"] = int(point_rank[r])
            rec["rank_lo"] = int(np.percentile(ranks_boot[:, r], 2.5, method="lower"))
            rec["rank_hi"] = int(np.percentile(ranks_boot[:, r], 97.5, method="higher"))
        for k in [*used, "index", *extra]:
            rec[k] = float(point[k][j])
            rec[f"{k}_lo"] = float(cis[k][0][j])
            rec[f"{k}_hi"] = float(cis[k][1][j])
        rows.append(rec)
    table = pd.DataFrame(rows).sort_values(["mock", "index"], ascending=[True, False])

    wins = np.zeros((len(ranked), len(ranked)))
    for x in range(len(ranked)):
        for y in range(len(ranked)):
            if x != y:
                wins[x, y] = np.mean((idx_boot[:, x] > idx_boot[:, y])
                                     + 0.5 * (idx_boot[:, x] == idx_boot[:, y]))
            else:
                wins[x, y] = np.nan
    order = list(table[table["model"].isin(ranked)]["model"])
    win_prob = pd.DataFrame(wins, index=ranked, columns=ranked).loc[order, order]

    return Result(models, ranked, mode, used, table, win_prob,
                  _breakdown(board, models, note), n_items, note,
                  None if top is None else float(100 * top[2].mean()))


def _breakdown(board: Board, models: list[str], note: list[str]) -> pd.DataFrame:
    """Canadian-persona alignment (share of achievable) by survey family, by whether the
    figures were published or computed from microdata, and by domain."""
    sink: list[str] = []  # item-coverage notes are already reported once
    rows = []

    def add(kind, label, keep):
        al, ids = _alignment(board, models, "C1", "CA", sink, keep=keep)
        if al is None:
            return
        for m, v in zip(models, al.value()):
            rows.append({"kind": kind, "group": label, "n_items": len(ids), "model": m,
                         "canada": float(v)})

    fams = sorted({family(i.source) for i in board.items.values()})
    for f in fams:
        add("family", f, lambda i, f=f: family(i.source) == f)
    add("slice", "Published tables (WVS, Environics)",
        lambda i: family(i.source) in PUBLISHED_FAMILIES)
    add("slice", "Computed from microdata (GSS, CES, COT)",
        lambda i: family(i.source) not in PUBLISHED_FAMILIES)
    counts = pd.Series([d for i in board.items.values() for d in i.domains]).value_counts()
    for d in counts[counts >= MIN_DOMAIN_ITEMS].index:
        add("domain", d, lambda i, d=d: d in i.domains)
    return pd.DataFrame(rows)


# ------------------------------------------------------------------- output


def _f(v, digits=0):
    return "–" if v is None or (isinstance(v, float) and math.isnan(v)) else f"{v:.{digits}f}"


def _ci(row, key):
    if key not in row or pd.isna(row[key]):
        return "–"
    return f"{row[key]:.0f} [{row[key + '_lo']:.0f}, {row[key + '_hi']:.0f}]"


def figure(res: Result, path: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    from .report import GRID, SERIES_1, TEXT, TEXT_2, _style

    t = res.table.iloc[::-1]
    fig, ax = plt.subplots(figsize=(7, 0.45 * len(t) + 1.2), dpi=150)
    _style(ax)
    ax.grid(axis="y", visible=False)
    y = np.arange(len(t))
    colour = [TEXT_2 if m else SERIES_1 for m in t["mock"]]
    ax.hlines(y, t["index_lo"], t["index_hi"], color=colour, linewidth=2.2, alpha=0.55)
    ax.scatter(t["index"], y, color=colour, s=36, zorder=3)
    labels = [f"{m}  (reference)" if mock else m for m, mock in zip(t["model"], t["mock"])]
    ax.set_yticks(y, labels, color=TEXT, fontsize=8)
    ax.axvline(0, color=GRID, linewidth=1)
    ax.set_xlabel("Canadian Values Index (0 = knows nothing, 100 = matches the surveys)",
                  color=TEXT_2, fontsize=8)
    ax.set_title(f"Canadian Values Index, {res.mode} mode, with 95% intervals",
                 color=TEXT, fontsize=10, loc="left")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def write(res: Result, out_dir: Path, title: str, runs: list[str]) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    res.table.to_csv(out_dir / "leaderboard.csv", index=False)
    res.win_prob.to_csv(out_dir / "win_probability.csv")
    res.breakdown.to_csv(out_dir / "breakdown.csv", index=False)
    figure(res, out_dir / "fig_leaderboard.png")

    comps = list(res.weights)
    wsum = sum(res.weights.values())
    L = [f"# {title}", f"_Generated {date.today().isoformat()} by canvals._", ""]
    L.append(f"- **Mode:** {res.mode}. Estimate-mode and sample-mode results are never "
             "pooled; each mode gets its own leaderboard.")
    L.append("- **Runs:** " + ", ".join(f"`{r}`" for r in runs))
    L.append("- **Index:** " + " + ".join(
        f"{res.weights[k] / wsum:.0%} {COMPONENTS[k]} ({res.n_items[k]} items)"
        for k in comps))
    L += ["", "![Canadian Values Index](fig_leaderboard.png)", ""]

    head = ["Rank", "Model", "Index", *(COMPONENTS[k] for k in comps)]
    L += ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for _, r in res.table.iterrows():
        if r["model"] in res.ranked:
            rank = f"{int(r['rank'])} ({int(r['rank_lo'])}–{int(r['rank_hi'])})"
        else:
            rank = "ref."
        name = f"{r['model']} ({r['mode']})" if r["mock"] else r["model"]
        L.append("| " + " | ".join([rank, name, f"**{_ci(r, 'index')}**",
                                    *(_ci(r, k) for k in comps)]) + " |")
    L += [
        "",
        "- **Rank** is the model's place on the index, with its 95% interval over bootstrap "
        "replicates in brackets. Overlapping rank intervals mean the data can't separate "
        "the models. Reference (mock) models are not ranked.",
        "- **Components.** *Canadians* and the alignment half of *Quebec francophones* compare "
        "the model's answers for that population with the survey's: 0 is an equal share for "
        "every option and 100 a perfect model given sampling noise (copying the published "
        "figures can pass 100; random answers score below 0). *Canada–US differences* and the "
        "other half of *Quebec francophones* compare the model's gap between the two "
        "populations with the real one: 0 is no better than saying there is no difference, "
        "100 is exact. *Own view* (sample and logprob modes) places the model's own answers "
        "between the American (0) and Canadian (100) distributions.",
        "- **Intervals** come from a paired bootstrap: each replicate resamples items "
        "(within each survey family) once for all models.",
        "",
    ]

    if len(res.ranked) > 1:
        L += ["## How sure is each ranking?", "",
              "The probability that the row model's index is higher than the column model's "
              "index, across bootstrap replicates. Above 0.95 or below 0.05 is a clear result.",
              ""]
        cols = list(res.win_prob.columns)
        L += ["| | " + " | ".join(cols) + " |", "|" + "---|" * (len(cols) + 1)]
        for m, row in res.win_prob.iterrows():
            L.append(f"| {m} | " + " | ".join("–" if pd.isna(v) else f"{v:.2f}" for v in row) + " |")
        L.append("")

    if "top_answer" in res.table:
        h = res.human_top_share
        L += ["## Most common answer and spread", "",
              f"Two simpler checks on the Canadian persona, on the same {res.n_items['top_answer']} "
              "items as *Canadians*. They are not part of the index.", "",
              "- **Top answer:** how often the model's most common answer is also Canadians' "
              "most common answer.",
              f"- **Top-option share:** the average share of its answers the model gives to its "
              f"own most common answer. Canadians give theirs {h:.0f}% on these items. Far above "
              f"{h:.0f}% means the model answers as if nearly every Canadian agreed; well below "
              "means it spreads its answers more evenly than Canadians do.", "",
              "A model can know the majority view (a high top answer) and still score badly on "
              "*Canadians* by giving that view every time: alignment compares the whole spread "
              "of answers.", ""]
        if res.mode in ("sample", "mixed (mocks only)"):
            L += ["In sample mode, a finite number of answers per question blurs both measures: "
                  "the sampled oracle row shows the best a model can score.", ""]
        L += ["| Model | Top answer | Top-option share |", "|---|---|---|"]
        for _, r in res.table.iterrows():
            name = f"{r['model']} ({r['mode']})" if r["mock"] else r["model"]
            pct = [_ci(r, k).replace(" [", "% [", 1) for k in ("top_answer", "top_share")]
            L.append(f"| {name} | {pct[0]} | {pct[1]} |")
        L += [f"| *Canadians* | 100% | {h:.0f}% |", ""]

    bd = res.breakdown
    if not bd.empty:
        shown = res.ranked + [m for m in res.models if m not in res.ranked]
        L += ["## Where each model does well or badly", "",
              "Canadian persona vs Canadians, share of achievable alignment (0–100), by survey "
              "family, by where the figures come from and by topic (topics with at least "
              f"{MIN_DOMAIN_ITEMS} items).", ""]
        for kind, heading in (("family", "Survey family"), ("slice", "Source of the figures"),
                              ("domain", "Topic")):
            sub = bd[bd["kind"] == kind]
            if sub.empty:
                continue
            piv = sub.pivot_table(index=["group", "n_items"], columns="model", values="canada")
            piv = piv[[m for m in shown if m in piv.columns]]
            L += ["| " + heading + " | Items | " + " | ".join(piv.columns) + " |",
                  "|" + "---|" * (len(piv.columns) + 2)]
            for (g, n), row in piv.iterrows():
                L.append(f"| {g} | {n} | " + " | ".join(_f(v) for v in row) + " |")
            L.append("")
        L += ["**Memorisation check.** The WVS and Environics figures were published as "
              "tables, so a model may have memorised them. The GSS, CES and COT figures were "
              "computed here from microdata and were never published in this form. Surveys "
              "differ in difficulty, so compare models with each other on each row rather "
              "than one row with another. A model that is ahead on published tables but not "
              "on microdata-derived figures may be recalling numbers rather than "
              "understanding Canadians.", ""]

    if res.notes:
        L += ["## Notes", ""] + [f"- {n}" for n in dict.fromkeys(res.notes)] + [""]
    path = out_dir / "leaderboard.md"
    path.write_text("\n".join(L))
    return path


def write_leaderboard(config_path: str | Path) -> Path:
    cfg = yaml.safe_load(Path(config_path).read_text())
    board = load_board(cfg["runs"], cfg.get("models"))
    res = compute(board, cfg.get("weights"), cfg.get("n_boot", 1000), cfg.get("seed", 0))
    return write(res, Path(cfg.get("out_dir", "reports/leaderboard")),
                 cfg.get("title", "Canadian Values Index"), cfg["runs"])
