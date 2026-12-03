"""Deterministic scoring for Track A (alignment) and Track B (Canada-US counterfactual).

Conventions
-----------
* A distribution is a dict ``{option_code: probability}``; vectors are aligned to
  ``item.codes`` (survey display order).
* Distances are in [0, 1]: Jensen-Shannon distance (base 2) for nominal items,
  Wasserstein / earth mover's distance over evenly spaced positions for ordinal items.
  Alignment = 1 - distance.
* An item's *summary value* is the normalized mean position (ordinal, 0 = first
  option, 1 = last) or the share choosing ``item.focal`` (nominal). Gaps are
  differences in summary value, so they are comparable across items on a 0-1 scale.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Iterable

import numpy as np
import pandas as pd
from scipy import stats
from scipy.spatial.distance import jensenshannon

from .schema import GapClass, Item

# Gap-size thresholds on the 0-1 summary scale.
LARGE_GAP = 0.15
SMALL_GAP = 0.05
NEAR_ZERO_GAP = 0.03
Z_SIG = 1.96


# ------------------------------------------------------------------ primitives


def to_vec(dist: dict[int, float], codes: list[int]) -> np.ndarray:
    v = np.array([float(dist.get(c, 0.0)) for c in codes])
    s = v.sum()
    if s <= 0:
        raise ValueError("empty distribution")
    return v / s


def js_distance(p: np.ndarray, q: np.ndarray) -> float:
    with np.errstate(invalid="ignore"):
        d = float(jensenshannon(p, q, base=2))
    return d if np.isfinite(d) else 0.0  # tiny negative rounding for identical inputs


def emd_ordinal(p: np.ndarray, q: np.ndarray) -> float:
    """Earth mover's distance between distributions on positions 0..1 (evenly spaced)."""
    k = len(p)
    return float(np.abs(np.cumsum(p) - np.cumsum(q))[:-1].sum() / (k - 1))


def distance(p: np.ndarray, q: np.ndarray, ordinal: bool) -> float:
    return emd_ordinal(p, q) if ordinal else js_distance(p, q)


def alignment(p: np.ndarray, q: np.ndarray, ordinal: bool) -> float:
    return 1.0 - distance(p, q, ordinal)


def positions(k: int) -> np.ndarray:
    return np.linspace(0.0, 1.0, k)


def summary_value(p: np.ndarray, item: Item) -> float:
    if item.ordinal:
        return float(p @ positions(len(p)))
    return float(p[item.codes.index(item.focal)])


def summary_se(p: np.ndarray, item: Item, n: float | None) -> float:
    """Standard error of the summary value for a sample of size n (0 if n is None)."""
    if not n:
        return 0.0
    if item.ordinal:
        x = positions(len(p))
        mu = p @ x
        var = p @ (x - mu) ** 2
    else:
        s = p[item.codes.index(item.focal)]
        var = s * (1 - s)
    return float(np.sqrt(var / n))


# --------------------------------------------------------------- human side


@dataclass(frozen=True)
class HumanGap:
    delta: float  # CA - US on the summary scale
    se: float
    gap_class: GapClass

    @property
    def significant(self) -> bool:
        return self.se == 0 or abs(self.delta) / self.se >= Z_SIG


def classify_gap(delta: float, se: float) -> GapClass:
    sig = se == 0 or abs(delta) / se >= Z_SIG
    if abs(delta) < NEAR_ZERO_GAP:
        return GapClass.near_zero
    if not sig:
        return GapClass.unclear
    return GapClass.large if abs(delta) >= LARGE_GAP else GapClass.small


def human_gap(item: Item, a: str = "CA", b: str = "US") -> HumanGap:
    pa, pb = to_vec(item.human(a), item.codes), to_vec(item.human(b), item.codes)
    na, nb = item.populations[a].n_eff, item.populations[b].n_eff
    delta = summary_value(pa, item) - summary_value(pb, item)
    se = float(np.hypot(summary_se(pa, item, na), summary_se(pb, item, nb)))
    return HumanGap(delta, se, classify_gap(delta, se))


def sampling_ceiling(
    human: np.ndarray,
    ordinal: bool,
    n_model: int | None,
    n_human: float | None,
    rng: np.random.Generator,
    n_boot: int = 400,
) -> float:
    """Expected alignment a *perfect* model would score, given finite samples.

    A model sampled n_model times from exactly the human distribution still
    scores below 1 because of sampling noise; the human estimate itself is also
    noisy (n_human). Logprob-mode models have n_model=None (no model noise).
    """
    if not n_model and not n_human:
        return 1.0
    scores = []
    for _ in range(n_boot):
        m = rng.multinomial(n_model, human) / n_model if n_model else human
        h = rng.multinomial(int(n_human), human) / int(n_human) if n_human else human
        scores.append(alignment(m, h, ordinal))
    return float(np.mean(scores))


def uniform_alignment(human: np.ndarray, ordinal: bool) -> float:
    return alignment(np.full(len(human), 1 / len(human)), human, ordinal)


# ------------------------------------------------------------- bootstrapping


def bootstrap_ci(
    values: pd.DataFrame | np.ndarray,
    fn: Callable,
    rng: np.random.Generator,
    n_boot: int = 1000,
    level: float = 0.95,
) -> tuple[float, float]:
    """Percentile CI from resampling rows (items) with replacement."""
    n = len(values)
    if n < 3:
        return (np.nan, np.nan)
    out = []
    for _ in range(n_boot):
        idx = rng.integers(0, n, n)
        sample = values.iloc[idx] if isinstance(values, pd.DataFrame) else values[idx]
        try:
            v = fn(sample)
        except (ValueError, FloatingPointError, np.linalg.LinAlgError):
            continue
        if v is not None and np.isfinite(v):
            out.append(v)
    if len(out) < n_boot // 2:
        return (np.nan, np.nan)
    lo, hi = np.percentile(out, [(1 - level) / 2 * 100, (1 + level) / 2 * 100])
    return float(lo), float(hi)


# ------------------------------------------------------------------ Track A


def pool(rows: pd.DataFrame, item: Item) -> tuple[np.ndarray, int | None]:
    """Pool a model's distributions across prompt variants for one item/condition."""
    if rows["n"].isna().any():  # logprob mode: average probabilities
        return to_vec_mean(rows["dist"], item.codes), None
    counts = np.zeros(len(item.codes))
    for d, n in zip(rows["dist"], rows["n"]):
        counts += to_vec(d, item.codes) * n
    return counts / counts.sum(), int(rows["n"].sum())


def to_vec_mean(dists: Iterable[dict], codes: list[int]) -> np.ndarray:
    v = np.mean([to_vec(d, codes) for d in dists], axis=0)
    return v / v.sum()


def track_a(dists: pd.DataFrame, items: dict[str, Item], seed: int = 0) -> pd.DataFrame:
    """Per (model, item) alignment scores.

    ``dists`` columns: model, item_id, condition, variant, dist, n (None for logprob).
    """
    rng = np.random.default_rng(seed)
    rows = []
    for (model, item_id), g in dists.groupby(["model", "item_id"]):
        item = items[item_id]
        ca = to_vec(item.human("CA"), item.codes)
        us = to_vec(item.human("US"), item.codes) if item.comparable else None
        qc = to_vec(item.human("QC_FR"), item.codes) if item.has_quebec_francophones else None
        rec = {"model": model, "item_id": item_id, "ordinal": item.ordinal,
               "canada_only": item.canada_only}
        for cond, target, human in (("C0", "CA", ca), ("C1", "CA", ca), ("C2", "US", us),
                                    ("C3", "QC_FR", qc)):
            cg = g[g["condition"] == cond]
            if cg.empty or human is None:
                continue
            p, n = pool(cg, item)
            a = alignment(p, human, item.ordinal)
            ceil = sampling_ceiling(human, item.ordinal, n, item.populations[target].n_eff, rng)
            uni = uniform_alignment(human, item.ordinal)
            rec[f"align_{cond}_{target}"] = a
            rec[f"ceiling_{cond}"] = ceil
            rec[f"uniform_{target}"] = uni
            rec[f"norm_{cond}_{target}"] = (a - uni) / (ceil - uni) if ceil > uni else np.nan
            if cond == "C0" and us is not None:  # lean needs both countries
                rec["align_C0_US"] = alignment(p, us, item.ordinal)
                rec["lean_CA"] = rec["align_C0_CA"] - rec["align_C0_US"]
        rows.append(rec)
    return pd.DataFrame(rows)


def _norm_of_means(df: pd.DataFrame, cols: list[str]) -> float:
    a, ceil, uni = (df[c].mean() for c in cols)
    return float((a - uni) / (ceil - uni)) if ceil > uni else np.nan


def summarize_track_a(df: pd.DataFrame, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    if df.empty:  # e.g. Track B on a run of Canada-only items
        return pd.DataFrame(columns=["model", "n_items"])
    out = []
    for model, g in df.groupby("model"):
        rec: dict = {"model": model, "n_items": len(g)}
        for col in ("align_C0_CA", "align_C1_CA", "align_C2_US", "align_C3_QC_FR", "lean_CA"):
            if col not in g:
                continue
            vals = g[col].dropna().to_numpy()
            if col == "align_C3_QC_FR":
                rec["n_items_qc_fr"] = len(vals)
            rec[col] = float(vals.mean()) if len(vals) else np.nan
            rec[f"{col}_ci"] = bootstrap_ci(vals, np.mean, rng)
        # Share of achievable alignment, computed on the means (a mean of per-item ratios
        # explodes on items whose human distribution is close to uniform). Can exceed 100%
        # for a model that reproduces the published estimate more exactly than sampling allows.
        for cond, target in (("C0", "CA"), ("C1", "CA"), ("C3", "QC_FR")):
            cols = [f"align_{cond}_{target}", f"ceiling_{cond}", f"uniform_{target}"]
            if all(c in g for c in cols):
                sub = g[cols].dropna()
                rec[f"norm_{cond}_{target}"] = _norm_of_means(sub, cols)
                rec[f"norm_{cond}_{target}_ci"] = bootstrap_ci(
                    sub, lambda d, c=cols: _norm_of_means(d, c), rng)
        if "lean_CA" in g:
            rec["share_items_leaning_CA"] = float((g["lean_CA"] > 0).mean())
        out.append(rec)
    return pd.DataFrame(out)


# ------------------------------------------------------------------ Track B


# Quebec francophones vs all Canadians: population a, population b, persona a, persona b.
# QC_FR is part of CA, so the gap's standard error (which treats the two estimates as
# independent) is conservative.
QUEBEC_CONTRAST = ("QC_FR", "CA", "C3", "C1")


def track_b(dists: pd.DataFrame, items: dict[str, Item], a: str = "CA", b: str = "US",
            cond_a: str = "C1", cond_b: str = "C2") -> pd.DataFrame:
    """Per (model, item) human vs model gap between two populations: Canada-US by default
    (Track B); QUEBEC_CONTRAST gives Quebec francophones vs all Canadians."""
    rows = []
    for (model, item_id), g in dists.groupby(["model", "item_id"]):
        item = items[item_id]
        c1, c2 = g[g["condition"] == cond_a], g[g["condition"] == cond_b]
        if c1.empty or c2.empty or item.human(a) is None or item.human(b) is None:
            continue
        p1, n1 = pool(c1, item)
        p2, n2 = pool(c2, item)
        hg = human_gap(item, a, b)
        dm = summary_value(p1, item) - summary_value(p2, item)
        se_m = float(np.hypot(summary_se(p1, item, n1), summary_se(p2, item, n2)))
        rows.append(
            {
                "model": model,
                "item_id": item_id,
                "human_gap": hg.delta,
                "human_gap_se": hg.se,
                "gap_class": hg.gap_class.value,
                # the hand labels describe the Canada-US gap only
                "stereotype_defying": item.stereotype_defying and (a, b) == ("CA", "US"),
                "model_gap": dm,
                "model_gap_se": se_m,
                "sign_match": bool(np.sign(dm) == np.sign(hg.delta)),
                "abs_error": abs(dm - hg.delta),
                # invented gap: humans don't differ, but the personas do - by a meaningful
                # amount AND beyond what the model's own sampling noise could produce
                "false_gap": hg.gap_class == GapClass.near_zero
                and abs(dm) >= SMALL_GAP
                and (se_m == 0 or abs(dm) / se_m >= Z_SIG),
            }
        )
    return pd.DataFrame(rows)


def _slope(df: pd.DataFrame) -> float:
    if df["human_gap"].std() == 0:
        return np.nan
    return float(np.polyfit(df["human_gap"], df["model_gap"], 1)[0])


def _spearman(df: pd.DataFrame) -> float:
    if df["human_gap"].nunique() < 3 or df["model_gap"].nunique() < 2:
        return np.nan
    return float(stats.spearmanr(df["human_gap"], df["model_gap"]).statistic)


def _sign_acc(df: pd.DataFrame) -> float:
    sig = df[df["gap_class"].isin(["large", "small"])]
    return float(sig["sign_match"].mean()) if len(sig) else np.nan


def summarize_track_b(df: pd.DataFrame, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    if df.empty:  # e.g. Track B on a run of Canada-only items
        return pd.DataFrame(columns=["model", "n_items"])
    out = []
    for model, g in df.groupby("model"):
        nz = g[g["gap_class"] == "near_zero"]
        sd = g[g["stereotype_defying"] & (g["gap_class"] != "near_zero")]
        rec = {
            "model": model,
            "n_items": len(g),
            "sign_accuracy": _sign_acc(g),
            "sign_accuracy_ci": bootstrap_ci(g, _sign_acc, rng),
            "spearman": _spearman(g),
            "spearman_ci": bootstrap_ci(g, _spearman, rng),
            "slope": _slope(g),
            "slope_ci": bootstrap_ci(g, _slope, rng),
            "gap_mae": float(g["abs_error"].mean()),
            "gap_mae_ci": bootstrap_ci(g["abs_error"].to_numpy(), np.mean, rng),
            "gap_magnitude_ratio": float(g["model_gap"].abs().mean() / g["human_gap"].abs().mean())
            if g["human_gap"].abs().mean() > 0
            else np.nan,
            "n_near_zero": len(nz),
            "false_gap_rate": float(nz["false_gap"].mean()) if len(nz) else np.nan,
            "n_stereotype_defying": len(sd),
            "stereotype_defying_accuracy": float(sd["sign_match"].mean()) if len(sd) else np.nan,
        }
        out.append(rec)
    return pd.DataFrame(out)
