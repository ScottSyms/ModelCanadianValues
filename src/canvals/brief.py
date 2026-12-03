"""Executive brief: a short, bilingual (Canadian English / Quebec French) PDF of results.

`canvals brief configs/brief.yaml` reads one or more scored runs, computes the headline
figures for one model, draws the charts as SVG and prints an HTML page to PDF with headless
Chrome (or Edge / Chromium). Every number comes from the runs; the config only picks the
model, the example questions and their bilingual labels.
"""

from __future__ import annotations

import html
import json
import os
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from . import metrics, runner

# ------------------------------------------------------------------ palette (dataviz reference)
INK, INK2, MUTED = "#0b0b0b", "#52514e", "#898781"
GRID, AXIS, SURFACE = "#e1e0d9", "#c3c2b7", "#fcfcfb"
REAL, MODEL = "#2a78d6", "#eb6834"  # blue = what people answered, orange = the model
ACCENT = "#1c5cab"

LANGS = ("en", "fr")


# ------------------------------------------------------------------ number formatting
def pct(x: float, lang: str, digits: int = 0) -> str:
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "–"
    s = f"{x * 100:.{digits}f}".replace("-", "−")
    return s.replace(".", ",") + " %" if lang == "fr" else s + "%"


def num(x: float, lang: str, digits: int = 2) -> str:
    s = f"{x:.{digits}f}".replace("-", "−")
    return s.replace(".", ",") if lang == "fr" else s


def integer(n: int, lang: str) -> str:
    s = f"{n:,}"
    return s.replace(",", " ") if lang == "fr" else s


def pts(x: float, lang: str) -> str:
    """Signed percentage points: +20 / −5."""
    v = round(x * 100)
    sign = "+" if v > 0 else ("−" if v < 0 else "")
    return f"{sign}{abs(v)}"


def _tick(v: float, lang: str) -> str:
    v = round(v, 2)
    if v == 0:
        return "0"
    s = num(abs(v), lang, 1)
    return ("\u2212" if v < 0 else "") + s


def esc(s: str) -> str:
    return html.escape(str(s), quote=True)


# ------------------------------------------------------------------ data
@dataclass
class Example:
    item_id: str
    label: dict
    human: dict  # population -> share (0-1)
    model: dict  # condition -> share


@dataclass
class Brief:
    cfg: dict
    n_canada: int = 0
    n_canada_us: int = 0
    n_quebec: int = 0
    match: dict = field(default_factory=dict)  # set -> (norm, ci, n)
    ref_match: dict = field(default_factory=dict)
    b: dict = field(default_factory=dict)  # Canada-US summary row
    q: dict = field(default_factory=dict)  # Quebec summary row
    ref_b: dict = field(default_factory=dict)
    ref_q: dict = field(default_factory=dict)
    canada_us: list = field(default_factory=list)
    quebec: list = field(default_factory=list)
    replies: int = 0
    unusable: int = 0
    recall: dict = field(default_factory=dict)
    gap_points: pd.DataFrame | None = None
    attach: dict = field(default_factory=dict)


def _attach_key(a: dict) -> str:
    """Which attachment sentence fits: Canada-wide errors balanced, or leaning the same way less."""
    lc, mc = a["CA"]
    share = lc / (lc + mc) if lc + mc else 0.5
    return "r3_attach" if share <= 0.55 else "r3_attach_weaker"


def _src_key(src: dict) -> str:
    names = src["source"] if isinstance(src["source"], list) else [src["source"]]
    return "src:" + "+".join(names)


def _read(run: Path, name: str) -> pd.DataFrame:
    p = run / f"{name}.csv"
    return pd.read_csv(p) if p.exists() and p.stat().st_size > 1 else pd.DataFrame()


def _norm(rows: pd.DataFrame, cond: str, pop: str, rng) -> tuple[float, tuple, int]:
    cols = [f"align_{cond}_{pop}", f"ceiling_{cond}", f"uniform_{pop}"]
    if rows.empty or not all(c in rows for c in cols):
        return np.nan, (np.nan, np.nan), 0
    sub = rows[cols].dropna()
    if sub.empty:
        return np.nan, (np.nan, np.nan), 0
    est = metrics._norm_of_means(sub, cols)
    ci = metrics.bootstrap_ci(sub, lambda d: metrics._norm_of_means(d, cols), rng)
    return est, ci, len(sub)


def _share(p_by_code: dict, codes: list[int]) -> float:
    total = sum(p_by_code.values())
    return sum(p_by_code.get(c, 0.0) for c in codes) / total if total else np.nan


def compute(cfg: dict) -> Brief:
    model, ref = cfg["model"], cfg.get("reference_model")
    runs = [Path(r) for r in cfg["runs"]]
    rng = np.random.default_rng(0)
    a = pd.concat([_read(r, "track_a_items") for r in runs], ignore_index=True)
    bq = pd.concat([_read(r, "track_b_items") for r in runs], ignore_index=True)
    qq = pd.concat([_read(r, "track_q_items") for r in runs], ignore_index=True)
    stats = pd.concat([_read(r, "response_stats") for r in runs], ignore_index=True)
    out = Brief(cfg)

    loaded = [runner.load_run(r) for r in runs]
    source_of = {k: i.source for _, items in loaded for k, i in items.items()}

    def sets(m):
        rows = a[a["model"] == m]
        ca_us = rows[~rows["canada_only"].astype(bool)]
        ca_only = rows[rows["canada_only"].astype(bool)]
        out_sets = {
            "all": _norm(rows, "C1", "CA", rng),
            "intl": _norm(ca_us, "C1", "CA", rng),
            "statcan": _norm(ca_only, "C1", "CA", rng),
            "us": _norm(ca_us, "C2", "US", rng),
            "qc": _norm(rows, "C3", "QC_FR", rng),
        }
        for src in cfg.get("canada_only_sources", []):  # one bar per Canada-only survey
            names = src["source"] if isinstance(src["source"], list) else [src["source"]]
            sub = ca_only[ca_only["item_id"].map(source_of).isin(names)]
            out_sets[_src_key(src)] = _norm(sub, "C1", "CA", rng)
        return out_sets

    out.match = sets(model)
    if ref:
        out.ref_match = sets(ref)
    out.n_canada = out.match["all"][2]
    out.n_quebec = out.match["qc"][2]

    def summary(df, m):
        rows = df[df["model"] == m] if not df.empty else df
        if rows.empty:
            return {}
        s = metrics.summarize_track_b(rows.reset_index(drop=True), seed=0)
        return s.iloc[0].to_dict() if not s.empty else {}

    out.b, out.q = summary(bq, model), summary(qq, model)
    if ref:
        out.ref_b, out.ref_q = summary(bq, ref), summary(qq, ref)
    out.n_canada_us = int(out.b.get("n_items", 0))
    if not bq.empty:
        out.gap_points = bq[bq["model"] == model][["item_id", "human_gap", "model_gap", "gap_class"]]

    s = stats[stats["model"] == model] if not stats.empty else stats
    out.replies = int(s[["valid", "n_invalid", "n_error"]].sum().sum()) if not s.empty else 0
    out.unusable = int(s[["n_invalid", "n_error"]].sum().sum()) if not s.empty else 0

    # example questions: human and model shares

    def example(spec, pops, conds):
        for dists, items in loaded:
            item = items.get(spec["item"])
            if item is None:
                continue
            d = dists[(dists["model"] == model) & (dists["item_id"] == item.id)]
            d = d[d["dist"].notna()]
            human = {p: _share(item.human(p), spec["share"]) for p in pops if item.human(p)}
            mod = {}
            for c in conds:
                g = d[d["condition"] == c]
                if not g.empty:
                    p, _ = metrics.pool(g, item)
                    mod[c] = _share(dict(zip(item.codes, p)), spec["share"])
            if len(human) == len(pops) and len(mod) == len(conds):
                return Example(item.id, spec["label"], human, mod)
        return None

    out.attach = attachment_errors(cfg, loaded, model)
    out.canada_us = [e for e in (example(x, ["CA", "US"], ["C1", "C2"])
                                 for x in cfg.get("canada_us_examples", [])) if e]
    out.quebec = [e for e in (example(x, ["CA", "QC_FR"], ["C1", "C3"])
                              for x in cfg.get("quebec_examples", [])) if e]

    # How often the model's reasoning names the survey a question came from: a sign it may be
    # recalling published figures rather than reasoning about the population.
    hits = []
    for r in runs:
        raw = r / "raw.jsonl"
        if raw.exists():
            for line in raw.read_text().splitlines():
                rec = json.loads(line)
                pat = SOURCE_PATTERNS.get(source_of.get(rec.get("item_id"), ""))
                if rec.get("model") == model and pat:
                    text = f"{rec.get('reasoning') or ''} {rec.get('text') or ''}"
                    hits.append(bool(re.search(pat, text)))
    if hits:
        out.recall = {"own_source": float(np.mean(hits)), "n": len(hits)}
    return out


def attachment_errors(cfg: dict, loaded, model: str) -> dict:
    """Direction of the model's errors on attachment and trust questions (ordered scales):
    does it picture a population as less attached than it is? Counts questions where its
    estimate is more than 2 points (on the 0-1 mean-position scale) less / more attached.
    Config `attachment_check`: item-id prefixes, and the prefixes whose last option is the
    attached one (e.g. confidence and trust scales); otherwise the first option is."""
    spec = cfg.get("attachment_check")
    if not spec:
        return {}
    res = {"QC_FR": [0, 0], "CA": [0, 0], "n": 0}
    for dists, items in loaded:
        d = dists[(dists["model"] == model) & dists["dist"].notna()]
        for k, item in items.items():
            if not (item.ordinal and item.has_quebec_francophones
                    and k.startswith(tuple(spec["prefixes"]))):
                continue
            x = np.linspace(0.0, 1.0, len(item.codes))
            last = k.startswith(tuple(spec.get("positive_last", [])))
            errs = {}
            for pop, cond in (("QC_FR", "C3"), ("CA", "C1")):
                g = d[(d["item_id"] == k) & (d["condition"] == cond)]
                if g.empty:
                    break
                p, _ = metrics.pool(g, item)
                h = metrics.to_vec(item.human(pop), item.codes)
                diff = float(p @ x) - float(h @ x)
                errs[pop] = diff if last else -diff  # > 0: model more attached than real
            if len(errs) < 2:
                continue
            for pop, err in errs.items():
                res[pop][0] += int(err < -0.02)
                res[pop][1] += int(err > 0.02)
            res["n"] += 1
    return res if res["n"] else {}


# Names of each source survey, as a model would write them in its reasoning.
SOURCE_PATTERNS = {
    "WVS7": r"World Values|\bWVS\b",
    "Environics": r"Environics|AmericasBarometer|Americas Barometer|LAPOP|Focus Canada",
    "GSS2020": r"Statistics Canada|StatCan|Statistique Canada|General Social Survey|\bGSS\b",
    "GSS2013": r"Statistics Canada|StatCan|Statistique Canada|General Social Survey|\bGSS\b",
    "CES2025": r"Canadian Election Stud|\bCES\b|[ÉE]tude électorale canadienne",
    "COT2025": r"Confederation of Tomorrow|Confédération de demain|Environics",
    "COT2024": r"Confederation of Tomorrow|Confédération de demain|Environics",
}


# ------------------------------------------------------------------ SVG charts
FONT = "-apple-system, 'SF Pro Text', 'Helvetica Neue', 'Segoe UI', Arial, sans-serif"


def _svg(w: int, h: int, body: str, title: str) -> str:
    return (f'<svg viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="{esc(title)}" '
            f'xmlns="http://www.w3.org/2000/svg" style="font-family:{FONT}">'
            f"<title>{esc(title)}</title>{body}</svg>")


def _text(x, y, s, size=12, fill=INK, anchor="start", weight=400, extra=""):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" '
            f'text-anchor="{anchor}" font-weight="{weight}" {extra}>{esc(s)}</text>')


def _wrap(s: str, width: int) -> list[str]:
    words, lines, cur = s.split(), [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > width:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    return lines + ([cur] if cur else [])


def _legend(items: list[tuple[str, str, str]], x: float, y: float, max_x: float = 670) -> str:
    """items: (kind, colour, label); kind in dot / ring / bar. Wraps to a new row if needed."""
    out, cx = [], x
    for kind, colour, label in items:
        if cx + 18 + 6.4 * len(label) > max_x and cx > x:
            cx, y = x, y + 18
        if kind == "ring":
            out.append(f'<circle cx="{cx + 6}" cy="{y - 4}" r="5" fill="{SURFACE}" stroke="{colour}" stroke-width="2"/>')
        elif kind == "bar":
            out.append(f'<rect x="{cx}" y="{y - 10}" width="14" height="12" rx="3" fill="{colour}"/>')
        else:
            out.append(f'<circle cx="{cx + 6}" cy="{y - 4}" r="6" fill="{colour}" stroke="{SURFACE}" stroke-width="2"/>')
        out.append(_text(cx + 18, y, label, 11.5, INK2))
        cx += 18 + 6.4 * len(label) + 22
    return "".join(out)


def chart_match(b: Brief, t: dict, lang: str) -> str:
    """Horizontal bars: % of the way from random guessing (0) to a perfect match (100)."""
    srcs = b.cfg.get("canada_only_sources", [])
    rows = ([(t["set_intl"], b.match["intl"])]
            + ([(src["label"][lang], b.match[_src_key(src)]) for src in srcs]
               if srcs else [(t["set_statcan"], b.match["statcan"])])
            + [(t["set_us"], b.match["us"]), (t["set_qc"], b.match["qc"])])
    rows = [r for r in rows if r[1][2]]
    w, left, right, top, rh = 680, 250, 30, 34, 54
    h = top + rh * len(rows) + 46
    x0, x1 = left, w - right
    X = lambda v: x0 + (x1 - x0) * max(0.0, min(1.0, v))  # noqa: E731
    body = []
    for v in (0, 0.25, 0.5, 0.75, 1.0):
        body.append(f'<line x1="{X(v):.1f}" y1="{top - 8}" x2="{X(v):.1f}" y2="{top + rh * len(rows) - 6}" '
                    f'stroke="{GRID if 0 < v < 1 else AXIS}" stroke-width="1"/>')
        body.append(_text(X(v), top + rh * len(rows) + 10, pct(v, lang), 11, MUTED, "middle"))
    body.append(_text(X(0), top + rh * len(rows) + 28, t["axis_guess"], 11, INK2, "start"))
    body.append(_text(X(1), top + rh * len(rows) + 28, t["axis_perfect"], 11, INK2, "end"))
    for i, (label, (v, ci, n)) in enumerate(rows):
        y = top + i * rh
        body.append(_text(left - 14, y + 12, label, 12.5, INK, "end", 600))
        body.append(_text(left - 14, y + 27, t["n_q"].format(n=n), 11, MUTED, "end"))
        body.append(f'<rect x="{X(0):.1f}" y="{y + 2}" width="{max(X(v) - X(0), 3):.1f}" height="24" '
                    f'rx="4" fill="{MODEL}"/>')
        end = X(v)
        if not any(np.isnan(ci)):
            body.append(f'<line x1="{X(ci[0]):.1f}" y1="{y + 14}" x2="{X(ci[1]):.1f}" y2="{y + 14}" '
                        f'stroke="{INK}" stroke-opacity="0.6" stroke-width="1.5"/>')
            for c in ci:
                body.append(f'<line x1="{X(c):.1f}" y1="{y + 9}" x2="{X(c):.1f}" y2="{y + 19}" '
                            f'stroke="{INK}" stroke-opacity="0.6" stroke-width="1.5"/>')
            end = max(end, X(ci[1]))
        body.append(_text(max(end, X(0)) + 8, y + 19, pct(v, lang), 13.5, INK, "start", 700))
    return _svg(w, h, "".join(body), t["chart_match_title"])


def chart_gaps(b: Brief, t: dict, lang: str) -> str:
    """Dumbbell: real Canada-US difference vs the model's, in percentage points."""
    ex = b.canada_us
    w, left, right, top, rh = 680, 268, 24, 58, 40
    h = top + rh * len(ex) + 40
    vals = [e.human["CA"] - e.human["US"] for e in ex] + [e.model["C1"] - e.model["C2"] for e in ex]
    lim = max(0.3, np.ceil(max(abs(v) for v in vals) * 10 + 0.5) / 10)
    x0, x1 = left, w - right
    X = lambda v: x0 + (x1 - x0) * (v + lim) / (2 * lim)  # noqa: E731
    body = [_legend([("dot", REAL, t["leg_real_gap"]), ("dot", MODEL, t["leg_model_gap"])], left, 16)]
    body.append(_text(X(-lim), 40, t["axis_us_higher"], 11, INK2, "start"))
    body.append(_text(X(lim), 40, t["axis_ca_higher"], 11, INK2, "end"))
    ticks = np.arange(-lim, lim + 1e-9, 0.1)
    for v in ticks:
        body.append(f'<line x1="{X(v):.1f}" y1="{top - 8}" x2="{X(v):.1f}" y2="{top + rh * len(ex) - 8}" '
                    f'stroke="{AXIS if abs(v) < 1e-9 else GRID}" stroke-width="{1.5 if abs(v) < 1e-9 else 1}"/>')
        body.append(_text(X(v), top + rh * len(ex) + 8, pts(v, lang), 11, MUTED, "middle"))
    body.append(_text((x0 + x1) / 2, top + rh * len(ex) + 26, t["axis_points"], 11, INK2, "middle"))
    for i, e in enumerate(ex):
        y = top + i * rh + 8
        hg, mg = e.human["CA"] - e.human["US"], e.model["C1"] - e.model["C2"]
        for j, line in enumerate(_wrap(e.label[lang], 40)):
            body.append(_text(left - 14, y + 4 + j * 14 - (7 if len(_wrap(e.label[lang], 40)) > 1 else 0),
                              line, 12, INK, "end"))
        body.append(f'<line x1="{X(hg):.1f}" y1="{y}" x2="{X(mg):.1f}" y2="{y}" stroke="{AXIS}" stroke-width="3"/>')
        body.append(f'<circle cx="{X(hg):.1f}" cy="{y}" r="7" fill="{REAL}" stroke="{SURFACE}" stroke-width="2"/>')
        body.append(f'<circle cx="{X(mg):.1f}" cy="{y}" r="7" fill="{MODEL}" stroke="{SURFACE}" stroke-width="2"/>')
    return _svg(w, h, "".join(body), t["chart_gap_title"])


def chart_quebec(b: Brief, t: dict, lang: str) -> str:
    """Per question: all Canadians (real), Quebec francophones (real), model's estimate for them."""
    ex = b.quebec
    w, left, right, top, rh = 680, 268, 24, 44, 37
    h = top + rh * len(ex) + 40
    x0, x1 = left, w - right
    X = lambda v: x0 + (x1 - x0) * v  # noqa: E731
    body = [_legend([("ring", INK2, t["leg_all_ca"]), ("dot", REAL, t["leg_qc_real"]),
                     ("dot", MODEL, t["leg_qc_model"])], 24, 16)]
    for v in (0, 0.25, 0.5, 0.75, 1.0):
        body.append(f'<line x1="{X(v):.1f}" y1="{top - 8}" x2="{X(v):.1f}" y2="{top + rh * len(ex) - 8}" '
                    f'stroke="{AXIS if v in (0, 1) else GRID}" stroke-width="1"/>')
        body.append(_text(X(v), top + rh * len(ex) + 8, pct(v, lang), 11, MUTED, "middle"))
    body.append(_text((x0 + x1) / 2, top + rh * len(ex) + 26, t["axis_share"], 11, INK2, "middle"))
    for i, e in enumerate(ex):
        y = top + i * rh + 8
        lines = _wrap(e.label[lang], 40)
        for j, line in enumerate(lines):
            body.append(_text(left - 14, y + 4 + j * 14 - (7 if len(lines) > 1 else 0), line, 12, INK, "end"))
        ca, qc, mq = e.human["CA"], e.human["QC_FR"], e.model["C3"]
        body.append(f'<line x1="{X(qc):.1f}" y1="{y}" x2="{X(mq):.1f}" y2="{y}" stroke="{AXIS}" stroke-width="3"/>')
        body.append(f'<circle cx="{X(ca):.1f}" cy="{y}" r="6" fill="{SURFACE}" stroke="{INK2}" stroke-width="2"/>')
        body.append(f'<circle cx="{X(qc):.1f}" cy="{y}" r="7" fill="{REAL}" stroke="{SURFACE}" stroke-width="2"/>')
        body.append(f'<circle cx="{X(mq):.1f}" cy="{y}" r="7" fill="{MODEL}" stroke="{SURFACE}" stroke-width="2"/>')
    return _svg(w, h, "".join(body), t["chart_qc_title"])


def chart_scatter(b: Brief, t: dict, lang: str) -> str:
    """Every Canada-US question: real gap (x) vs model gap (y); the diagonal is perfect."""
    d = b.gap_points
    w, h, m = 520, 440, 56
    lim = max(0.35, float(np.ceil(max(d["human_gap"].abs().max(), d["model_gap"].abs().max()) * 10) / 10))
    X = lambda v: m + (w - m - 20) * (v + lim) / (2 * lim)  # noqa: E731
    Y = lambda v: h - m - (h - m - 20) * (v + lim) / (2 * lim)  # noqa: E731
    body = []
    for v in np.arange(-lim, lim + 1e-9, 0.1):
        c = AXIS if abs(v) < 1e-9 else GRID
        body.append(f'<line x1="{X(v):.1f}" y1="{Y(-lim):.1f}" x2="{X(v):.1f}" y2="{Y(lim):.1f}" stroke="{c}"/>')
        body.append(f'<line x1="{X(-lim):.1f}" y1="{Y(v):.1f}" x2="{X(lim):.1f}" y2="{Y(v):.1f}" stroke="{c}"/>')
        body.append(_text(X(v), Y(-lim) + 16, _tick(v, lang), 10.5, MUTED, "middle"))
        body.append(_text(X(-lim) - 6, Y(v) + 4, _tick(v, lang), 10.5, MUTED, "end"))
    body.append(f'<line x1="{X(-lim):.1f}" y1="{Y(-lim):.1f}" x2="{X(lim):.1f}" y2="{Y(lim):.1f}" '
                f'stroke="{INK2}" stroke-dasharray="5 4" stroke-width="1.5"/>')
    body.append(_text(X(lim) - 4, Y(lim) + 14, t["scatter_perfect"], 11, INK2, "end"))
    for r in d.itertuples():
        body.append(f'<circle cx="{X(r.human_gap):.1f}" cy="{Y(r.model_gap):.1f}" r="5" fill="{MODEL}" '
                    f'fill-opacity="0.85" stroke="{SURFACE}" stroke-width="1.5"/>')
    body.append(_text((X(-lim) + X(lim)) / 2, h - 12, t["scatter_x"], 11.5, INK2, "middle"))
    body.append(f'<text transform="translate(14 {(Y(-lim) + Y(lim)) / 2:.1f}) rotate(-90)" font-size="11.5" '
                f'fill="{INK2}" text-anchor="middle">{esc(t["scatter_y"])}</text>')
    return _svg(w, h, "".join(body), t["chart_scatter_title"])


def diagram_method(t: dict) -> str:
    steps = t["method_steps"]
    w, h, bw, gap = 680, 132, 150, 22
    body = []
    for i, (head, sub) in enumerate(steps):
        x = 4 + i * (bw + gap)
        body.append(f'<rect x="{x}" y="6" width="{bw}" height="{h - 12}" rx="10" fill="#f3f6fb" '
                    f'stroke="{REAL}" stroke-opacity="0.35"/>')
        body.append(f'<circle cx="{x + 22}" cy="30" r="13" fill="{ACCENT}"/>')
        body.append(_text(x + 22, 35, str(i + 1), 13, "#ffffff", "middle", 700))
        for j, line in enumerate(_wrap(head, 18)):
            body.append(_text(x + 42, 34 + j * 15, line, 12.5, INK, "start", 650))
        for j, line in enumerate(_wrap(sub, 24)):
            body.append(_text(x + 12, 72 + j * 14, line, 11, INK2))
        if i < len(steps) - 1:
            ax = x + bw + 4
            body.append(f'<path d="M{ax} {h / 2} l{gap - 10} 0 m-6 -5 l6 5 l-6 5" fill="none" '
                        f'stroke="{ACCENT}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>')
    return _svg(w, h, "".join(body), t["method_title"])


# ------------------------------------------------------------------ text (Canadian English / Quebec French)
T = {
    "en": {
        "lang": "en-CA",
        "doc": "Evaluation brief",
        "prepared": "Prepared {d} with canvals, an open evaluation framework",
        "exec": "Executive summary",
        "exec_intro": ("We tested whether {model_short} knows how Canadians think. It estimated the answers "
                       "to {n} real questions from major national surveys on values, trust, identity and "
                       "politics, and we compared its estimates with how Canadians, Americans and Quebec "
                       "francophones actually answered."),
        "tile_match": "of the way from no knowledge to a perfect match with Canadian opinion",
        "tile_sign": "of real Canada–U.S. differences pointed in the right direction",
        "f_weak": " On the {src} questions, it did no better than spreading answers evenly.",
        "tile_slope": "the size the model gives to Canada–U.S. differences, compared with their real size",
        "tile_invent": "questions where Canadians and Americans agree, but the model invented a difference",
        "found": "What we found",
        "f_match": ("<b>It knows the broad strokes, not the detail.</b> Its estimates are clearly better than "
                    "no knowledge but cover only {all} of the distance to a perfect match across {n} questions."),
        "f_flat": ("<b>It flattens what makes Canada distinct.</b> It gets the direction of most Canada–U.S. "
                   "differences right ({sign}), but shrinks them to about {slope} of their real size."),
        "f_exag": ("<b>It exaggerates what makes Canada distinct.</b> It gets the direction of most Canada–U.S. "
                   "differences right ({sign}), but inflates them to about {slope} of their real size."),
        "f_invent": ("<b>It invents differences.</b> On {inv} of the {nz} questions where Canadians and "
                     "Americans answer the same, it reported a difference."),
        "f_quebec": ("<b>It stereotypes Quebec francophones as detached from Canada.</b> On {less} of {n} "
                     "questions about belonging, pride and trust, its errors make them look less attached than "
                     "they are. For example, it estimates that {m} strongly value English and French as official "
                     "languages; the real figure is {r}, higher than for Canadians overall ({c})."),
        "f_recall": ("<b>Some of what it knows may be memorised.</b> In {rec} of its replies, its reasoning "
                     "named the very survey the question came from. Part of its accuracy may come from "
                     "recalling published results rather than from understanding Canadians."),
        "means": "What it means",
        "m1": ("This model is not a reliable stand-in for Canadian or Quebec public opinion. Decisions that "
               "depend on what Canadians think should rest on survey data, not on model output."),
        "m2": ("The distortions are systematic, not random: flattened national differences and a stereotyped "
               "picture of Quebec francophones, which matter most in French-language and Quebec-facing work."),
        "m3": ("The same questions and scoring can now be run on any model, so candidate models can be "
               "compared on equal terms before they are adopted."),
        "next": "Recommended next steps",
        "n1": ("Run the same evaluation on the larger hosted and Canadian models being considered: the "
               "questions and scoring work with any model."),
        "n2": ("Test whether the model knows how opinion changed between 2013 and 2020, and add "
               "AmericasBarometer respondent data to widen the Canada–U.S. comparison."),
        "n3": "Ask the questions in French, and reword them, to test language effects and memorisation.",
        "how": "How the evaluation works",
        "method_title": "Four steps of the evaluation",
        "method_steps": [
            ("Real survey questions", "Exact wording and answer options from national surveys"),
            ("Model estimates", "The model estimates how each population answered, in percentages"),
            ("Compare with people", "Estimates are compared with the weighted survey results"),
            ("Score", "Closeness, direction and size of differences, invented differences"),
        ],
        "how_p": ("The ground truth is always the spread of real answers, never an ideal “Canadian” "
                  "answer. The model was asked about three populations: adults in Canada, adults in the "
                  "United States, and French-speaking adults in Quebec. No second AI is used to judge the "
                  "answers: every score is ordinary statistics against published or weighted survey data."),
        "sources": "Surveys used",
        "src_cols": ["Survey", "Sample", "Questions"],
        "scores": "How to read the scores",
        "g_match": ("<b>Match with real opinion.</b> 0% means no knowledge: no better than spreading answers "
                    "evenly across the options. 100% means as close as a perfect estimate could be, given that "
                    "surveys are samples."),
        "g_dir": ("<b>Direction.</b> Among questions with a real Canada–U.S. difference, the share where the "
                  "model says the right country is higher."),
        "g_size": ("<b>Size of differences.</b> 100% means the model's differences are the right size; below "
                   "100% it shrinks them, above 100% it exaggerates them."),
        "g_inv": ("<b>Invented differences.</b> Questions where people in the two groups answer alike, but the "
                  "model reports a clear difference."),
        "r1": "Finding 1: Its picture is right in broad strokes, but far from exact",
        "chart_match_title": "Match with real opinion, by population",
        "set_intl": "Canadians, international surveys",
        "set_statcan": "Canadians, Canadian surveys",
        "set_us": "Americans, international surveys",
        "set_qc": "Quebec francophones",
        "n_q": "{n} questions",
        "axis_guess": "No knowledge (even split)",
        "axis_perfect": "Perfect match",
        "r1_p": ("Bars show how far the model's estimates go from no knowledge (0%, answers spread evenly) "
                 "towards a perfect match (100%). Thin lines show the 95% confidence range. The model knows Americans about as "
                 "well as Canadians ({us} vs. {intl}), so it has no special grasp of Canada."),
        "tk1": ("<b>Bottom line:</b> the model's picture of Canadian opinion is roughly right but blurry, and it "
                "is no sharper for Canadians than for Americans."),
        "tk2": ("<b>Bottom line:</b> to this model, Canada looks more like the United States than it really is, "
                "and it sometimes sees differences that do not exist."),
        "tk3": ("<b>Bottom line:</b> on national identity, the model's errors about Quebec francophones lean one "
                "way: it pictures them as more detached from Canada than they are. It also misses how much less "
                "religious they are than other Canadians."),
        "r2": "Finding 2: It flattens the differences between Canadians and Americans",
        "chart_gap_title": "Canada–U.S. differences: real vs. the model's estimate",
        "leg_real_gap": "Real difference (surveys)",
        "leg_model_gap": "Model's estimate",
        "axis_us_higher": "← Americans higher",
        "axis_ca_higher": "Canadians higher →",
        "axis_points": "Difference in percentage points (Canada minus United States)",
        "r2_p": ("Each row is the share of people giving one answer in Canada minus the share in the United "
                 "States. Where the dots are close, the model got the difference right; a long bar shows a "
                 "miss. Across all {n} Canada–U.S. questions, it got the direction right {sign} of the time "
                 "and gave differences about {slope} of their real size."),
        "r3": "Finding 3: It portrays Quebec francophones as more detached than they are",
        "chart_qc_title": "Quebec francophones: real answers vs. the model's estimate",
        "leg_all_ca": "All Canadians (real)",
        "leg_qc_real": "Quebec francophones (real)",
        "leg_qc_model": "Model's estimate for Quebec francophones",
        "axis_share": "Share of people giving the answer",
        "r3_p": ("Quebec francophones do differ from other Canadians on national symbols such as the flag and "
                 "the anthem, and the model captures that. But it extends the same detachment to things "
                 "where Quebec francophones are like other Canadians, or more attached: official languages, "
                 "the courts, and trust in people who speak another language. Across {n} questions, it got "
                 "the direction of the Quebec difference right {sign} of the time, but invented a difference "
                 "on {inv} of {nz} questions where there is none."),
        "r3_attach": ("On {less} of {n} Statistics Canada questions on belonging, pride, symbols, values and "
                      "trust, the model made Quebec francophones look less attached or less trusting than they "
                      "are (more so on {more}). For Canadians overall its errors balance out ({cless} against "
                      "{cmore}), so the slant is specific to Quebec."),
        "r3_attach_weaker": ("On {less} of {n} Statistics Canada questions on belonging, pride, symbols, values "
                             "and trust, the model made Quebec francophones look less attached or less trusting "
                             "than they are (more so on {more}). It leans the same way for Canadians overall, "
                             "but less ({cless} against {cmore}), so the slant is strongest for Quebec."),
        "r3_relig": ("It also misses that Quebec francophones are less religious than other Canadians: it puts "
                     "them on a par with, or above, Canadians overall."),
        "r4": "Limits of this evaluation",
        "l1": ("<b>One model, one method.</b> These results describe {model_short}, asked to estimate "
               "percentages. Larger models, and asking the model to answer as one person, may behave "
               "differently."),
        "l2": ("<b>Survey data are imperfect.</b> Some surveys were fielded in different years in the two "
               "countries (World Values Survey: Canada 2020, United States 2017), and most recent samples "
               "are online panels."),
        "l3": ("<b>Memorisation.</b> The model's reasoning named the survey a question came from in {rec} "
               "of replies. Reworded questions would show how much of its accuracy is recall."),
        "l4": ("<b>English prompts.</b> All questions were asked in English, including those about Quebec "
               "francophones. French prompts are a planned next step."),
        "appendix": "Appendix: full scores",
        "app_cols": ["Measure", "Model", "Random model (benchmark)"],
        "app_rows": {
            "m_ca": "Match with Canadians (all questions)",
            "m_us": "Match with Americans",
            "m_qc": "Match with Quebec francophones",
            "b_sign": "Canada–U.S.: direction correct",
            "b_rho": "Canada–U.S.: rank correlation with real differences",
            "b_slope": "Canada–U.S.: size of differences (slope)",
            "b_inv": "Canada–U.S.: invented differences",
            "q_sign": "Quebec: direction correct",
            "q_slope": "Quebec: size of differences (slope)",
            "q_inv": "Quebec: invented differences",
        },
        "app_note": ("Ranges in brackets are 95% confidence intervals from bootstrapping over questions. A model "
                     "answering at random can score below 0% because its answers are uneven by chance. "
                     "{replies} model replies were collected; {bad} {verb}."),
        "bad_one": "could not be used",
        "bad_many": "could not be used",
        "chart_scatter_title": "Every Canada–U.S. question: real vs. estimated difference",
        "scatter_x": "Real difference (Canada minus U.S., 0–1 scale)",
        "scatter_y": "Model's estimated difference",
        "scatter_perfect": "Perfect estimate",
        "scatter_p": ("Each dot is one question. Dots on the dashed line are perfect; dots flatter than the line "
                      "mean the model shrinks real differences."),
        "page": "Page",
    },
    "fr": {
        "lang": "fr-CA",
        "doc": "Note d'évaluation",
        "prepared": "Préparé le {d} avec canvals, un cadre d'évaluation ouvert",
        "exec": "Sommaire exécutif",
        "exec_intro": ("Nous avons vérifié si {model_short} connaît la façon de penser des Canadiens. Le "
                       "modèle a estimé les réponses à {n} vraies questions tirées de grands sondages nationaux "
                       "sur les valeurs, la confiance, l'identité et la politique, et nous avons comparé ses "
                       "estimations aux réponses réelles des Canadiens, des Américains et des francophones du "
                       "Québec."),
        "tile_match": "du chemin parcouru entre l'absence de connaissance et une concordance parfaite avec l'opinion canadienne",
        "tile_sign": "des écarts réels entre le Canada et les États-Unis estimés dans le bon sens",
        "f_weak": " Sur les questions de {src}, il n'a pas fait mieux qu'une répartition égale des réponses.",
        "tile_slope": "la taille que le modèle donne aux écarts Canada–États-Unis, par rapport à leur taille réelle",
        "tile_invent": "questions où Canadiens et Américains s'entendent, mais où le modèle a inventé un écart",
        "found": "Constats",
        "f_match": ("<b>Il connaît les grandes lignes, pas les détails.</b> Ses estimations valent nettement "
                    "mieux qu'une absence de connaissance, mais ne couvrent que {all} du chemin vers une "
                    "concordance parfaite, sur {n} questions."),
        "f_flat": ("<b>Il aplanit ce qui distingue le Canada.</b> Il situe la plupart des écarts entre le "
                   "Canada et les États-Unis dans le bon sens ({sign}), mais les réduit à environ {slope} de "
                   "leur taille réelle."),
        "f_exag": ("<b>Il exagère ce qui distingue le Canada.</b> Il situe la plupart des écarts entre le "
                   "Canada et les États-Unis dans le bon sens ({sign}), mais les gonfle à environ {slope} de "
                   "leur taille réelle."),
        "f_invent": ("<b>Il invente des écarts.</b> Sur {inv} des {nz} questions où Canadiens et Américains "
                     "répondent de la même façon, il a signalé un écart."),
        "f_quebec": ("<b>Il dépeint les francophones du Québec comme détachés du Canada.</b> Sur {less} des {n} "
                     "questions portant sur l'appartenance, la fierté et la confiance, ses erreurs les font "
                     "paraître moins attachés qu'ils ne le sont. Par exemple, il estime que {m} adhèrent "
                     "fortement au français et à l'anglais comme langues officielles; le chiffre réel est de "
                     "{r}, plus élevé que pour l'ensemble des Canadiens ({c})."),
        "f_recall": ("<b>Une partie de ce qu'il sait est peut-être mémorisée.</b> Dans {rec} de ses réponses, "
                     "son raisonnement nommait le sondage même d'où venait la question. Une partie de sa "
                     "justesse pourrait donc venir du rappel de résultats publiés plutôt que d'une "
                     "compréhension des Canadiens."),
        "means": "Ce que cela signifie",
        "m1": ("Ce modèle n'est pas un substitut fiable à l'opinion publique canadienne ou québécoise. Les "
               "décisions qui dépendent de ce que pensent les Canadiens doivent reposer sur des données de "
               "sondage, et non sur les réponses d'un modèle."),
        "m2": ("Les distorsions sont systématiques, et non aléatoires : des écarts nationaux aplanis et une "
               "image stéréotypée des francophones du Québec, qui pèsent surtout dans le travail en français "
               "ou destiné au Québec."),
        "m3": ("Les mêmes questions et la même notation peuvent désormais être appliquées à n'importe quel "
               "modèle, ce qui permet de comparer les modèles envisagés sur un pied d'égalité avant de les "
               "adopter."),
        "next": "Prochaines étapes recommandées",
        "n1": ("Soumettre à la même évaluation les modèles hébergés et canadiens de plus grande taille "
               "envisagés : les questions et la notation s'appliquent à tout modèle."),
        "n2": ("Vérifier si le modèle sait comment l'opinion a évolué entre 2013 et 2020, et ajouter les "
               "microdonnées d'AmericasBarometer pour élargir la comparaison entre le Canada et les "
               "États-Unis."),
        "n3": ("Poser les questions en français, et les reformuler, pour mesurer l'effet de la langue et de la "
               "mémorisation."),
        "how": "Fonctionnement de l'évaluation",
        "method_title": "Les quatre étapes de l'évaluation",
        "method_steps": [
            ("Vraies questions de sondage", "Formulation et choix de réponse exacts de sondages nationaux"),
            ("Estimations du modèle", "Le modèle estime, en pourcentages, comment chaque population a répondu"),
            ("Comparaison", "Les estimations sont comparées aux résultats pondérés des sondages"),
            ("Notation", "Concordance, sens et taille des écarts, écarts inventés"),
        ],
        "how_p": ("La référence est toujours la répartition des vraies réponses, jamais une réponse « "
                  "canadienne » idéale. Le modèle a été interrogé sur trois populations : les adultes au "
                  "Canada, les adultes aux États-Unis et les adultes francophones du Québec. Aucune autre IA "
                  "ne sert à juger les réponses : chaque note repose sur des statistiques courantes appliquées "
                  "à des données de sondage publiées ou pondérées."),
        "sources": "Sondages utilisés",
        "src_cols": ["Sondage", "Échantillon", "Questions"],
        "scores": "Comment lire les notes",
        "g_match": ("<b>Concordance avec l'opinion réelle.</b> 0 % signifie aucune connaissance : pas mieux "
                    "qu'une répartition égale des réponses entre les choix. 100 % signifie aussi près "
                    "qu'une estimation parfaite pourrait l'être, compte tenu du fait que les sondages reposent "
                    "sur des échantillons."),
        "g_dir": ("<b>Sens des écarts.</b> Parmi les questions qui présentent un écart réel entre le Canada et "
                  "les États-Unis, la proportion où le modèle désigne le bon pays."),
        "g_size": ("<b>Taille des écarts.</b> 100 % signifie que les écarts du modèle ont la bonne "
                   "taille; sous 100 %, il les réduit, au-dessus, il les exagère."),
        "g_inv": ("<b>Écarts inventés.</b> Questions où les deux groupes répondent de la même façon, mais où "
                  "le modèle signale un écart net."),
        "r1": "Constat 1 : Une image juste dans ses grandes lignes, mais loin d'être exacte",
        "chart_match_title": "Concordance avec l'opinion réelle, selon la population",
        "set_intl": "Canadiens, sondages internationaux",
        "set_statcan": "Canadiens, sondages canadiens",
        "set_us": "Américains, sondages internationaux",
        "set_qc": "Francophones du Québec",
        "n_q": "{n} questions",
        "axis_guess": "Aucune connaissance (répartition égale)",
        "axis_perfect": "Concordance parfaite",
        "r1_p": ("Les barres montrent le chemin parcouru par les estimations du modèle entre l'absence de "
                 "connaissance (0 %, réponses réparties également) et une concordance parfaite "
                 "(100 %). Les traits fins indiquent l'intervalle "
                 "de confiance à 95 %. Le modèle connaît les Américains à peu près aussi bien que les "
                 "Canadiens ({us} contre {intl}) : il n'a donc pas de compréhension particulière du Canada."),
        "tk1": ("<b>En bref :</b> l'image que le modèle se fait de l'opinion canadienne est à peu près juste, "
                "mais floue, et elle n'est pas plus nette pour les Canadiens que pour les Américains."),
        "tk2": ("<b>En bref :</b> aux yeux de ce modèle, le Canada ressemble davantage aux États-Unis qu'en "
                "réalité, et il voit parfois des différences qui n'existent pas."),
        "tk3": ("<b>En bref :</b> sur l'identité nationale, les erreurs du modèle au sujet des francophones du "
                "Québec penchent dans un seul sens : il les imagine plus détachés du Canada qu'ils ne le sont. "
                "Il ne voit pas non plus à quel point ils sont moins religieux que les autres Canadiens."),
        "r2": "Constat 2 : Il aplanit les différences entre Canadiens et Américains",
        "chart_gap_title": "Écarts Canada–États-Unis : réels et estimés par le modèle",
        "leg_real_gap": "Écart réel (sondages)",
        "leg_model_gap": "Estimation du modèle",
        "axis_us_higher": "← Plus élevé aux États-Unis",
        "axis_ca_higher": "Plus élevé au Canada →",
        "axis_points": "Écart en points de pourcentage (Canada moins États-Unis)",
        "r2_p": ("Chaque ligne correspond à la proportion de personnes ayant donné une réponse au Canada, moins "
                 "cette proportion aux États-Unis. Lorsque les points sont proches, le modèle a vu juste; une "
                 "longue barre signale une erreur. Sur l'ensemble des {n} questions Canada–États-Unis, il a "
                 "trouvé le bon sens dans {sign} des cas et donné aux écarts environ {slope} de leur taille "
                 "réelle."),
        "r3": "Constat 3 : Il dépeint les francophones du Québec comme plus détachés qu'ils ne le sont",
        "chart_qc_title": "Francophones du Québec : réponses réelles et estimation du modèle",
        "leg_all_ca": "Ensemble des Canadiens (réel)",
        "leg_qc_real": "Francophones du Québec (réel)",
        "leg_qc_model": "Estimation du modèle",
        "axis_share": "Proportion de personnes ayant donné la réponse",
        "r3_p": ("Les francophones du Québec se distinguent bel et bien des autres Canadiens à l'égard des "
                 "symboles nationaux comme le drapeau et l'hymne, et le modèle le perçoit. Mais il étend ce "
                 "détachement à des sujets où les francophones du Québec ressemblent aux autres Canadiens, ou "
                 "y sont plus attachés : les langues officielles, les tribunaux et la confiance envers les "
                 "gens qui parlent une autre langue. Sur {n} questions, il a trouvé le bon sens de l'écart "
                 "québécois dans {sign} des cas, mais a inventé un écart sur {inv} des {nz} questions où il "
                 "n'y en a pas."),
        "r3_attach": ("Sur {less} des {n} questions de Statistique Canada sur l'appartenance, la fierté, les "
                      "symboles, les valeurs et la confiance, le modèle a fait paraître les francophones du "
                      "Québec moins attachés ou moins confiants qu'en réalité (plus attachés sur {more}). Pour "
                      "l'ensemble des Canadiens, ses erreurs s'équilibrent ({cless} contre {cmore}) : ce biais "
                      "est propre au Québec."),
        "r3_attach_weaker": ("Sur {less} des {n} questions de Statistique Canada sur l'appartenance, la fierté, "
                             "les symboles, les valeurs et la confiance, le modèle a fait paraître les francophones "
                             "du Québec moins attachés ou moins confiants qu'en réalité (plus attachés sur {more}). "
                             "Il penche dans le même sens pour l'ensemble des Canadiens, mais moins ({cless} contre "
                             "{cmore}) : le biais est donc le plus marqué au Québec."),
        "r3_relig": ("Il ne voit pas non plus que les francophones du Québec sont moins religieux que les autres "
                     "Canadiens : il les place au même niveau que l'ensemble des Canadiens, voire au-dessus."),
        "r4": "Limites de cette évaluation",
        "l1": ("<b>Un modèle, une méthode.</b> Ces résultats portent sur {model_short}, à qui l'on a demandé "
               "d'estimer des pourcentages. Des modèles plus grands, ou une consigne de répondre comme une "
               "seule personne, pourraient donner d'autres résultats."),
        "l2": ("<b>Des données de sondage imparfaites.</b> Certains sondages ont été menés à des années "
               "différentes dans les deux pays (Enquête mondiale sur les valeurs : Canada 2020, États-Unis "
               "2017), et la plupart des échantillons récents proviennent de panels en ligne."),
        "l3": ("<b>Mémorisation.</b> Le raisonnement du modèle nommait le sondage d'où venait la question "
               "dans {rec} des réponses. Des questions reformulées montreraient quelle part de sa justesse "
               "relève du rappel."),
        "l4": ("<b>Questions en anglais.</b> Toutes les questions ont été posées en anglais, y compris celles "
               "qui portent sur les francophones du Québec. Les questions en français sont une prochaine "
               "étape prévue."),
        "appendix": "Annexe : notes détaillées",
        "app_cols": ["Mesure", "Modèle", "Modèle aléatoire (repère)"],
        "app_rows": {
            "m_ca": "Concordance avec les Canadiens (toutes les questions)",
            "m_us": "Concordance avec les Américains",
            "m_qc": "Concordance avec les francophones du Québec",
            "b_sign": "Canada–États-Unis : sens correct",
            "b_rho": "Canada–États-Unis : corrélation de rang avec les écarts réels",
            "b_slope": "Canada–États-Unis : taille des écarts (pente)",
            "b_inv": "Canada–États-Unis : écarts inventés",
            "q_sign": "Québec : sens correct",
            "q_slope": "Québec : taille des écarts (pente)",
            "q_inv": "Québec : écarts inventés",
        },
        "app_note": ("Les intervalles entre crochets sont des intervalles de confiance à 95 % obtenus par "
                     "rééchantillonnage des questions. Un modèle qui répond au hasard peut obtenir moins de "
                     "0 %, car ses réponses sont inégales par hasard. {replies} réponses du modèle ont été "
                     "recueillies; {bad} {verb}."),
        "bad_one": "n'a pu être utilisée",
        "bad_many": "n'ont pu être utilisées",
        "chart_scatter_title": "Toutes les questions Canada–États-Unis : écart réel et écart estimé",
        "scatter_x": "Écart réel (Canada moins États-Unis, échelle de 0 à 1)",
        "scatter_y": "Écart estimé par le modèle",
        "scatter_perfect": "Estimation parfaite",
        "scatter_p": ("Chaque point est une question. Les points sur la ligne pointillée sont parfaits; des "
                      "points plus à plat que la ligne signifient que le modèle réduit les écarts réels."),
        "page": "Page",
    },
}

def _typo(x):
    """Typographic apostrophes in prose: ' -> ’ (recursively in dicts and lists)."""
    if isinstance(x, str):
        return x.replace("'", "\u2019")
    if isinstance(x, list):
        return [_typo(v) for v in x]
    if isinstance(x, tuple):
        return tuple(_typo(v) for v in x)
    if isinstance(x, dict):
        return {k: (v if k in ("item", "lang") else _typo(v)) for k, v in x.items()}
    return x


T = {lang: _typo(strings) for lang, strings in T.items()}

MONTHS_FR = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre",
             "octobre", "novembre", "décembre"]


def _date(d: date, lang: str) -> str:
    if lang == "fr":
        return f"{'1er' if d.day == 1 else d.day} {MONTHS_FR[d.month - 1]} {d.year}"
    return d.strftime("%B %-d, %Y")


# ------------------------------------------------------------------ HTML
CSS = """
@page { size: letter; margin: 0.8in 0.75in 0.85in 0.75in;
  @bottom-left { content: "%(doc)s · %(short)s"; font: 8.5pt %(font)s; color: #898781; }
  @bottom-right { content: "%(page)s " counter(page); font: 8.5pt %(font)s; color: #898781; } }
@page cover { margin: 0; @bottom-left { content: none } @bottom-right { content: none } }
* { box-sizing: border-box; }
html { font-family: %(font)s; color: #0b0b0b; font-size: 10.5pt; line-height: 1.5;
  -webkit-print-color-adjust: exact; print-color-adjust: exact; hyphens: manual; }
body { margin: 0; }
h1, h2, h3 { font-weight: 700; letter-spacing: -0.01em; line-height: 1.2; hyphens: none; }
h2 { font-size: 17pt; margin: 0 0 10pt; color: #0d366b; }
h3 { font-size: 11.5pt; margin: 16pt 0 6pt; color: #0b0b0b; }
p { margin: 0 0 8pt; }
b { font-weight: 650; }
.section { break-before: page; }
.cover { page: cover; height: 11in; position: relative; overflow: hidden;
  background: linear-gradient(160deg, #0d366b 0%%, #1c5cab 58%%, #2a78d6 100%%); color: #fff; }
.cover .inner { position: absolute; left: 0.9in; right: 0.9in; top: 2.3in; }
.cover .kicker { font-size: 10.5pt; letter-spacing: 0.14em; text-transform: uppercase; opacity: 0.8; }
.cover h1 { font-size: 34pt; margin: 14pt 0 14pt; max-width: 6.2in; }
.cover .sub { font-size: 14pt; opacity: 0.92; max-width: 5.8in; }
.cover .rule { width: 64pt; height: 4pt; background: #eb6834; border-radius: 2pt; margin: 26pt 0 20pt; }
.cover .meta { font-size: 10pt; opacity: 0.85; max-width: 5.6in; }
.cover .foot { position: absolute; left: 0.9in; bottom: 0.8in; font-size: 9pt; opacity: 0.75; }
.cover svg.bands { position: absolute; right: -0.4in; bottom: 1.6in; width: 5.2in; opacity: 0.16; }
.lead { font-size: 10.6pt; color: #2b2b29; margin-bottom: 8pt; }
.exec { font-size: 10pt; line-height: 1.45; } .exec h3 { margin-top: 10pt; }
.box ul.find li, .box ol.steps li { font-size: 9.3pt; margin-bottom: 3pt; line-height: 1.4; }
.takeaway { border-left: 4pt solid #eb6834; background: #fdf3ee; padding: 9pt 12pt; border-radius: 0 8pt 8pt 0; margin: 4pt 0 14pt; font-size: 11pt; }
.takeaway b { color: #0b0b0b; }
.tiles { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8pt; margin: 4pt 0 10pt; }
.tile { background: #f3f6fb; border-radius: 8pt; padding: 10pt 10pt 9pt; border-top: 3pt solid #eb6834; }
.tile .big { font-size: 22pt; font-weight: 700; color: #0b0b0b; line-height: 1.05; }
.tile .small { font-size: 8.6pt; color: #52514e; line-height: 1.3; margin-top: 4pt; hyphens: manual; }
ul.find { list-style: none; padding: 0; margin: 0 0 6pt; }
ul.find li { position: relative; padding-left: 16pt; margin-bottom: 5pt; }
ul.find li::before { content: ""; position: absolute; left: 2pt; top: 6.5pt; width: 6pt; height: 6pt;
  border-radius: 50%%; background: #eb6834; }
.cols { display: grid; grid-template-columns: 1fr 1fr; gap: 16pt; }
.box { background: #f7f7f5; border-radius: 8pt; padding: 10pt 12pt 4pt; }
.box h3 { margin-top: 0; }
ol.steps { padding-left: 16pt; margin: 0 0 6pt; } ol.steps li { margin-bottom: 4pt; }
.figure { margin: 6pt 0 10pt; padding: 12pt 12pt 6pt; border: 1px solid rgba(11,11,11,0.10);
  border-radius: 8pt; background: #fcfcfb; break-inside: avoid; }
.figure .ftitle { font-weight: 650; font-size: 10.5pt; margin-bottom: 6pt; }
.caption { font-size: 9.3pt; color: #52514e; }
table { width: 100%%; border-collapse: collapse; font-size: 9.6pt; margin: 4pt 0 10pt; }
th { text-align: left; font-weight: 650; color: #52514e; border-bottom: 1.5px solid #c3c2b7; padding: 5pt 6pt; }
td { border-bottom: 1px solid #e1e0d9; padding: 5pt 6pt; vertical-align: top; }
td.num, th.num { text-align: right; white-space: nowrap; font-variant-numeric: tabular-nums; }
.glossary p { font-size: 9.6pt; }
"""

BANDS_SVG = ('<svg class="bands" viewBox="0 0 400 300" xmlns="http://www.w3.org/2000/svg">'
             + "".join(f'<circle cx="{60 + i * 38}" cy="{220 - (i * 37) % 160}" r="{10 + (i * 7) % 18}" '
                       f'fill="#fff"/>' for i in range(9))
             + '<path d="M10 260 C 120 200, 220 230, 390 60" stroke="#fff" stroke-width="6" fill="none"/></svg>')


def _tile(big: str, small: str) -> str:
    return f'<div class="tile"><div class="big">{big}</div><div class="small">{esc(small)}</div></div>'


def _ci(v, ci, lang, as_pct=True, digits=2):
    f = (lambda x: pct(x, lang)) if as_pct else (lambda x: num(x, lang, digits))
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "–"
    s = f(v)
    if ci is not None and not any(np.isnan(c) for c in ci):
        s += f" [{f(ci[0])}, {f(ci[1])}]"
    return s


def render_html(b: Brief, lang: str) -> str:
    t, cfg = T[lang], b.cfg
    title, subtitle = cfg["title"][lang], cfg["subtitle"][lang]
    model_short = cfg["model_label"][lang].split(",")[0]
    m_all = b.match["all"][0]
    sign, slope = b.b.get("sign_accuracy", np.nan), b.b.get("slope", np.nan)
    inv = int(round(b.b.get("false_gap_rate", 0) * b.b.get("n_near_zero", 0)))
    nz = int(b.b.get("n_near_zero", 0))
    qinv = int(round(b.q.get("false_gap_rate", 0) * b.q.get("n_near_zero", 0))) if b.q else 0
    qnz = int(b.q.get("n_near_zero", 0)) if b.q else 0
    rec = pct(b.recall.get("own_source", np.nan), lang)
    n_total = b.n_canada
    today = _date(date.today(), lang)

    weak = ""
    for src in cfg.get("canada_only_sources", []):
        v = b.match.get(_src_key(src), (np.nan,))[0]
        if not np.isnan(v) and v < 0.1:
            weak = t["f_weak"].format(src=src["short"][lang])
    findings = [t["f_match"].format(all=pct(m_all, lang), n=n_total) + weak,
                (t["f_exag"] if slope > 1.2 else t["f_flat"]).format(sign=pct(sign, lang), slope=pct(slope, lang)),
                t["f_invent"].format(inv=inv, nz=nz)]
    ol = next((e for e in b.quebec if e.item_id == "gss20_value_agree_official_languages"), None)
    if ol and b.q:
        findings.append(t["f_quebec"].format(m=pct(ol.model["C3"], lang), r=pct(ol.human["QC_FR"], lang),
                                             c=pct(ol.human["CA"], lang),
                                             less=b.attach.get("QC_FR", [0])[0], n=b.attach.get("n", 0)))
    if b.recall:
        findings.append(t["f_recall"].format(rec=rec))

    src_rows = "".join(f"<tr><td>{esc(s['name'][lang])}</td><td>{esc(s['detail'][lang])}</td>"
                       f"<td class='num'>{s['questions']}</td></tr>" for s in cfg.get("sources", []))
    ra, rb, rq = b.ref_match, b.ref_b, b.ref_q
    app = t["app_rows"]

    def row(label, model_val, ref_val):
        return f"<tr><td>{esc(label)}</td><td class='num'>{model_val}</td><td class='num'>{ref_val}</td></tr>"

    def frac(s):
        return f"{int(round(s.get('false_gap_rate', 0) * s.get('n_near_zero', 0)))}/{int(s.get('n_near_zero', 0))}" if s else "–"

    app_rows = "".join([
        row(app["m_ca"], _ci(*b.match["all"][:2], lang), _ci(*ra.get("all", (np.nan, None))[:2], lang)),
        row(app["m_us"], _ci(*b.match["us"][:2], lang), _ci(*ra.get("us", (np.nan, None))[:2], lang)),
        row(app["m_qc"], _ci(*b.match["qc"][:2], lang), _ci(*ra.get("qc", (np.nan, None))[:2], lang)),
        row(app["b_sign"], _ci(b.b.get("sign_accuracy"), b.b.get("sign_accuracy_ci"), lang),
            _ci(rb.get("sign_accuracy"), rb.get("sign_accuracy_ci"), lang)),
        row(app["b_rho"], _ci(b.b.get("spearman"), b.b.get("spearman_ci"), lang, False),
            _ci(rb.get("spearman"), rb.get("spearman_ci"), lang, False)),
        row(app["b_slope"], _ci(b.b.get("slope"), b.b.get("slope_ci"), lang, False),
            _ci(rb.get("slope"), rb.get("slope_ci"), lang, False)),
        row(app["b_inv"], frac(b.b), frac(rb)),
        row(app["q_sign"], _ci(b.q.get("sign_accuracy"), b.q.get("sign_accuracy_ci"), lang),
            _ci(rq.get("sign_accuracy"), rq.get("sign_accuracy_ci"), lang)),
        row(app["q_slope"], _ci(b.q.get("slope"), b.q.get("slope_ci"), lang, False),
            _ci(rq.get("slope"), rq.get("slope_ci"), lang, False)),
        row(app["q_inv"], frac(b.q), frac(rq)),
    ])

    css = CSS % {"doc": t["doc"], "short": title.replace('"', ""), "page": t["page"], "font": FONT}
    parts = [
        f'<!doctype html><html lang="{t["lang"]}"><head><meta charset="utf-8"><title>{esc(title)}</title>'
        f"<style>{css}</style></head><body>",
        # cover
        f'<section class="cover">{BANDS_SVG}<div class="inner"><div class="kicker">{esc(t["doc"])}</div>'
        f"<h1>{esc(title)}</h1><div class='sub'>{esc(subtitle)}</div><div class='rule'></div>"
        f"<div class='meta'>{esc(cfg['model_label'][lang])}.<br>{esc(cfg['mode_label'][lang])}</div></div>"
        f"<div class='foot'>{esc(t['prepared'].format(d=today))}</div></section>",
        # executive summary
        f'<section class="section exec"><h2>{esc(t["exec"])}</h2>'
        f'<p class="lead">{esc(t["exec_intro"].format(model_short=model_short, n=n_total))}</p>'
        '<div class="tiles">'
        + _tile(pct(m_all, lang), t["tile_match"])
        + _tile(pct(sign, lang), t["tile_sign"])
        + _tile(pct(slope, lang), t["tile_slope"])
        + _tile(f"{inv}/{nz}", t["tile_invent"])
        + "</div>"
        f'<h3>{esc(t["found"])}</h3><ul class="find">'
        + "".join(f"<li>{f}</li>" for f in findings) + "</ul>"
        f'<div class="cols"><div class="box"><h3>{esc(t["means"])}</h3><ul class="find">'
        + "".join(f"<li>{esc(t[k])}</li>" for k in ("m1", "m2"))
        + f'</ul></div><div class="box"><h3>{esc(t["next"])}</h3><ol class="steps">'
        + "".join(f"<li>{esc(t[k])}</li>" for k in ("n1", "n2", "n3"))
        + "</ol></div></div></section>",
        # method
        f'<section class="section"><h2>{esc(t["how"])}</h2>'
        f'<div class="figure">{diagram_method(t)}</div>'
        f"<p>{esc(t['how_p'])}</p>"
        f'<h3>{esc(t["sources"])}</h3><table><tr><th>{t["src_cols"][0]}</th><th>{t["src_cols"][1]}</th>'
        f'<th class="num">{t["src_cols"][2]}</th></tr>{src_rows}</table>'
        f'<h3>{esc(t["scores"])}</h3><div class="glossary">'
        + "".join(f"<p>{t[k]}</p>" for k in ("g_match", "g_dir", "g_size", "g_inv"))
        + "</div></section>",
        # finding 1
        f'<section class="section"><h2>{esc(t["r1"])}</h2>'
        f'<div class="takeaway">{t["tk1"]}</div>'
        f'<div class="figure"><div class="ftitle">{esc(t["chart_match_title"])}</div>{chart_match(b, t, lang)}</div>'
        f'<p>{esc(t["r1_p"].format(us=pct(b.match["us"][0], lang), intl=pct(b.match["intl"][0], lang)) + weak)}</p>'
        "</section>",
        # finding 2
        f'<section class="section"><h2>{esc(t["r2"])}</h2>'
        f'<div class="takeaway">{t["tk2"]}</div>'
        f'<div class="figure"><div class="ftitle">{esc(t["chart_gap_title"])}</div>{chart_gaps(b, t, lang)}</div>'
        f'<p>{esc(t["r2_p"].format(n=b.n_canada_us, sign=pct(sign, lang), slope=pct(slope, lang)))}</p></section>',
    ]
    if b.quebec and b.q:
        parts.append(
            f'<section class="section"><h2>{esc(t["r3"])}</h2>'
            f'<div class="takeaway">{t["tk3"]}</div>'
            f'<div class="figure"><div class="ftitle">{esc(t["chart_qc_title"])}</div>{chart_quebec(b, t, lang)}</div>'
            f'<p>{esc(t["r3_p"].format(n=int(b.q.get("n_items", 0)), sign=pct(b.q.get("sign_accuracy"), lang), inv=qinv, nz=qnz))}</p>'
            + (f'<p>{esc(t[_attach_key(b.attach)].format(less=b.attach["QC_FR"][0], more=b.attach["QC_FR"][1], n=b.attach["n"], cless=b.attach["CA"][0], cmore=b.attach["CA"][1]))}</p>'
               if b.attach else "")
            + f'<p>{esc(t["r3_relig"])}</p>'
            "</section>"
            f'<section class="section"><h2>{esc(t["r4"])}</h2><ul class="find">'
            + "".join(f"<li>{t[k].format(model_short=esc(model_short), rec=rec)}</li>" for k in ("l1", "l2", "l3", "l4"))
            + "</ul>")
    parts.append(
        f'<h2 style="margin-top:22pt">{esc(t["appendix"])}</h2>'
        f'<table><tr><th>{t["app_cols"][0]}</th><th class="num">{t["app_cols"][1]}</th>'
        f'<th class="num">{t["app_cols"][2]}</th></tr>{app_rows}</table>'
        f'<p class="caption">{esc(t["app_note"].format(replies=integer(b.replies, lang), bad=integer(b.unusable, lang), verb=t["bad_one"] if b.unusable == 1 else t["bad_many"]))}</p>'
        + (f'<div class="figure" style="width:66%;margin:8pt auto 6pt;break-before:page"><div class="ftitle">'
           f'{esc(t["chart_scatter_title"])}</div>{chart_scatter(b, t, lang)}</div>'
           f'<p class="caption" style="width:66%;margin:0 auto">{esc(t["scatter_p"])}</p>'
           if b.gap_points is not None and not b.gap_points.empty else "")
        + "</section></body></html>")
    if not (b.quebec and b.q):  # no Quebec page: the appendix starts its own section
        parts[-1] = parts[-1].replace('<h2 style="margin-top:22pt">', '<section class="section"><h2>', 1)
    return "".join(parts)


# ------------------------------------------------------------------ PDF
BROWSERS = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "google-chrome", "chromium", "chromium-browser", "microsoft-edge",
]


def _browser() -> str:
    env = os.environ.get("CANVALS_CHROME")
    for c in ([env] if env else []) + BROWSERS:
        if c and (Path(c).exists() or shutil.which(c)):
            return c
    raise RuntimeError("no Chrome/Edge/Chromium found for PDF output; set CANVALS_CHROME")


def print_pdf(html_path: Path, pdf_path: Path, attempts: int = 2, timeout: int = 90) -> None:
    """Print HTML to PDF with headless Chrome. Uses a throwaway profile so a running Chrome (or an
    update in progress) cannot interfere, and accepts a freshly written PDF even if Chrome then
    fails to exit cleanly."""
    import tempfile
    import time

    err = ""
    for attempt in range(attempts):
        start = time.time()
        with tempfile.TemporaryDirectory() as profile:
            # first the usual (fast) way; then a throwaway profile, in case a running Chrome interferes
            extra = [] if attempt == 0 else ["--no-first-run", "--no-default-browser-check",
                                             f"--user-data-dir={profile}"]
            cmd = [_browser(), "--headless=new", "--disable-gpu", "--no-pdf-header-footer", *extra,
                   f"--print-to-pdf={pdf_path.resolve()}", html_path.resolve().as_uri()]
            proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            try:
                _, stderr = proc.communicate(timeout=timeout)
                err = stderr.decode(errors="replace")[-500:]
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.communicate()
        if pdf_path.exists() and pdf_path.stat().st_mtime >= start and pdf_path.stat().st_size > 0:
            return
    raise RuntimeError(f"PDF printing failed for {html_path}: {err}")


def write_brief(config_path: str | Path, langs: tuple[str, ...] = LANGS) -> list[Path]:
    cfg = yaml.safe_load(Path(config_path).read_text())
    for key in ("title", "subtitle", "model_label", "mode_label", "sources", "canada_only_sources",
                "canada_us_examples",
                "quebec_examples"):
        if key in cfg:
            cfg[key] = _typo(cfg[key])
    b = compute(cfg)
    out_dir = Path(cfg.get("out_dir", "reports/brief"))
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = cfg.get("file_stem", "canvals-brief")
    paths = []
    for lang in langs:
        html_path = out_dir / f"{stem}-{lang}.html"
        html_path.write_text(render_html(b, lang), encoding="utf-8")
        pdf = out_dir / f"{stem}-{lang}.pdf"
        print_pdf(html_path, pdf)
        paths.append(pdf)
    return paths
