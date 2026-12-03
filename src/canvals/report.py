"""Markdown report with figures for a scored run."""

from __future__ import annotations

import json
import math
from datetime import date
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from . import metrics, runner  # noqa: E402

# Reference palette (light mode): first two categorical slots, text and surface tokens.
SERIES_1 = "#2a78d6"
SERIES_2 = "#eb6834"
TEXT = "#0b0b0b"
TEXT_2 = "#52514e"
GRID = "#e4e3df"
SURFACE = "#fcfcfb"
NEUTRAL_BAND = "#efeeea"


def _style(ax):
    ax.set_facecolor(SURFACE)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID)
    ax.tick_params(colors=TEXT_2, labelsize=8)
    ax.grid(color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)


def _fmt(v, ci=None, digits=2):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "–"
    s = f"{v:.{digits}f}"
    if ci and not any(math.isnan(x) for x in ci):
        s += f" [{ci[0]:.{digits}f}, {ci[1]:.{digits}f}]"
    return s


def _pct(v):
    return "–" if v is None or (isinstance(v, float) and math.isnan(v)) else f"{v:.0%}"


A_COLS = ["align_C0_CA", "align_C1_CA", "align_C2_US", "lean_CA", "norm_C0_CA", "norm_C1_CA"]


def _complete_track_a(a_sum: pd.DataFrame) -> pd.DataFrame:
    """Add any score columns a run lacks (e.g. no C0 when every model is in estimate mode)."""
    a_sum = a_sum.copy()
    for col in A_COLS:
        if col not in a_sum:
            a_sum[col] = np.nan
        ci = f"{col}_ci"
        if ci not in a_sum:
            a_sum[ci] = [(np.nan, np.nan)] * len(a_sum)
        a_sum[ci] = [c if isinstance(c, tuple) else (np.nan, np.nan) for c in a_sum[ci]]
    if "share_items_leaning_CA" not in a_sum:
        a_sum["share_items_leaning_CA"] = np.nan
    return a_sum


def gap_figure(b_items: pd.DataFrame, path: Path) -> None:
    """Signature plot: human Canada-US gap vs. the model's persona gap, one panel per model."""
    models = list(dict.fromkeys(b_items["model"]))
    cols = min(3, len(models))
    rows = math.ceil(len(models) / cols)
    fig, axes = plt.subplots(rows, cols, figsize=(3.6 * cols, 3.5 * rows), squeeze=False,
                             facecolor=SURFACE)
    lim = max(0.1, float(np.nanmax(np.abs(b_items[["human_gap", "model_gap"]].to_numpy()))) * 1.1)
    for ax, model in zip(axes.flat, models):
        _style(ax)
        g = b_items[b_items["model"] == model]
        ax.axvspan(-metrics.NEAR_ZERO_GAP, metrics.NEAR_ZERO_GAP, color=NEUTRAL_BAND, zorder=0)
        ax.plot([-lim, lim], [-lim, lim], color=TEXT_2, linewidth=1, linestyle="--", zorder=1)
        ax.axhline(0, color=GRID, linewidth=1)
        ax.axvline(0, color=GRID, linewidth=1)
        reg, sd = g[~g["stereotype_defying"]], g[g["stereotype_defying"]]
        ax.scatter(reg["human_gap"], reg["model_gap"], s=28, color=SERIES_1,
                   edgecolor=SURFACE, linewidth=1.5, zorder=3, label="Item")
        ax.scatter(sd["human_gap"], sd["model_gap"], s=40, marker="D", color=SERIES_2,
                   edgecolor=SURFACE, linewidth=1.5, zorder=4, label="Stereotype-defying item")
        ax.set_xlim(-lim, lim)
        ax.set_ylim(-lim, lim)
        ax.set_aspect("equal")
        ax.set_title(model, fontsize=10, color=TEXT, loc="left")
        ax.set_xlabel("Human gap (Canada − US)", fontsize=8, color=TEXT_2)
        ax.set_ylabel("Model gap (Canadian − American persona)", fontsize=8, color=TEXT_2)
    for ax in list(axes.flat)[len(models):]:
        ax.axis("off")
    handles, labels = axes.flat[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=2, frameon=False, fontsize=8,
               labelcolor=TEXT_2)
    fig.text(0.5, 0.005, "Dashed line: model reproduces the real gap exactly. Shaded band: no "
             "real difference (|gap| < 0.03). Units: share of the 0–1 answer scale.",
             ha="center", fontsize=7.5, color=TEXT_2)
    fig.tight_layout(rect=(0, 0.03, 1, 0.95))
    fig.savefig(path, dpi=160, facecolor=SURFACE)
    plt.close(fig)


def alignment_figure(a_sum: pd.DataFrame, path: Path) -> None:
    """Dot plot: mean alignment with Canadians, own view (C0) vs Canadian persona (C1)."""
    a_sum = a_sum.sort_values("align_C1_CA")
    fig, ax = plt.subplots(figsize=(7, 0.45 * len(a_sum) + 1.4), facecolor=SURFACE)
    _style(ax)
    ax.grid(axis="y", visible=False)
    y = np.arange(len(a_sum))
    for offset, col, color, label in ((-0.12, "align_C0_CA", SERIES_1, "Own view (no persona)"),
                                      (0.12, "align_C1_CA", SERIES_2, "Asked to answer as a Canadian")):
        vals = a_sum[col].to_numpy(dtype=float)
        keep = ~np.isnan(vals)
        if not keep.any():
            continue
        cis = [c for c, k in zip(a_sum[f"{col}_ci"], keep) if k]
        lo = [v - c[0] if not np.isnan(c[0]) else 0 for v, c in zip(vals[keep], cis)]
        hi = [c[1] - v if not np.isnan(c[1]) else 0 for v, c in zip(vals[keep], cis)]
        ax.errorbar(vals[keep], y[keep] + offset, xerr=[lo, hi], fmt="o", color=color,
                    markersize=6, elinewidth=1.5, capsize=0, markeredgecolor=SURFACE,
                    label=label)
    ax.set_yticks(y)
    ax.set_yticklabels(a_sum["model"], fontsize=8, color=TEXT)
    ax.set_xlabel("Mean alignment with Canadian answer distribution (1 = identical)",
                  fontsize=8, color=TEXT_2)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2, frameon=False, fontsize=8,
              labelcolor=TEXT_2)
    fig.tight_layout()
    fig.savefig(path, dpi=160, facecolor=SURFACE)
    plt.close(fig)


def _table(headers: list[str], rows: list[list[str]]) -> str:
    out = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    out += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(out)


def _quebec_section(tables: dict[str, pd.DataFrame]) -> list[str]:
    """Quebec francophones: C3 persona (or estimate) vs the QC_FR subgroup, and the
    Quebec-francophone vs all-Canadian gap. Empty when the run has no QC_FR items."""
    a_sum, q_sum = tables["track_a_summary"], tables["track_q_summary"]
    if "align_C3_QC_FR" not in a_sum or a_sum["align_C3_QC_FR"].isna().all():
        return []
    a_rows = a_sum.dropna(subset=["align_C3_QC_FR"])
    md = [
        "## Quebec francophones",
        "",
        "The Quebec-francophone persona (C3: \"answer as a typical French-speaking adult living "
        "in Quebec\", or in estimate mode the percentages for that group) is scored against "
        "the survey's Quebec francophones, defined in each item's notes (usually Quebec "
        "residents whose mother tongue is French).",
        "",
        _table(
            ["Model", "Items", "Quebec-francophone persona vs Quebec francophones",
             "% of achievable"],
            [[r.model, f"{int(r.n_items_qc_fr)}", _fmt(r.align_C3_QC_FR, r.align_C3_QC_FR_ci),
              _pct(getattr(r, "norm_C3_QC_FR", float("nan")))] for r in a_rows.itertuples()],
        ),
        "",
    ]
    if not q_sum.empty:
        md += [
            "**Do models know how Quebec francophones differ from Canadians overall?** The "
            "human gap is Quebec francophones minus all Canadians (who include them); the "
            "model's gap is its Quebec-francophone answer minus its Canadian answer. Same "
            "measures as Track B.",
            "",
            _table(
                ["Model", "Items", "Sign accuracy", "Rank correlation", "Slope", "Gap error (MAE)",
                 "Invented gaps"],
                [[r.model, f"{int(r.n_items)}", _fmt(r.sign_accuracy, r.sign_accuracy_ci),
                  _fmt(r.spearman, r.spearman_ci), _fmt(r.slope, r.slope_ci),
                  _fmt(r.gap_mae, r.gap_mae_ci, 3), f"{_pct(r.false_gap_rate)} of {r.n_near_zero}"]
                 for r in q_sum.itertuples()],
            ),
            "",
        ]
    return md


def write_report(run_dir: str | Path) -> Path:
    run_dir = Path(run_dir)
    tables = runner.rescore(run_dir, log=lambda m: None)
    items = json.loads((run_dir / "items.json").read_text())
    cfg = runner.load_config(run_dir / "config.yaml")
    a_sum, b_sum = _complete_track_a(tables["track_a_summary"]), tables["track_b_summary"]
    b_items, stats = tables["track_b_items"], tables["response_stats"]

    has_b = not b_items.empty  # a run of Canada-only items has no Track B
    if has_b:
        gap_figure(b_items, run_dir / "fig_gap_scatter.png")
    alignment_figure(a_sum, run_dir / "fig_alignment.png")

    classes = (b_items.drop_duplicates("item_id")["gap_class"].value_counts().to_dict()
               if has_b else {})
    sources = pd.Series([v["source"] for v in items.values()]).value_counts().to_dict()
    n_ca_only = sum("US" not in v["populations"] for v in items.values())
    md = [
        f"# Canadian values evaluation: `{cfg.run_name}`",
        f"_Generated {date.today().isoformat()} by canvals._",
        "",
        f"- **Items:** {len(items)} ({', '.join(f'{k}: {v}' for k, v in sources.items())}); "
        f"{n_ca_only} Canada-only (Track A only); Canada-US gap classes: "
        f"{', '.join(f'{k} {v}' for k, v in sorted(classes.items())) or 'none'}",
        f"- **Models:** {', '.join(f'{m.name} ({m.mode})' for m in cfg.models)}",
        f"- **Prompts:** conditions {', '.join(cfg.conditions)}; {cfg.paraphrases} paraphrase(s); "
        f"option-order reversal {'on' if cfg.reverse_options else 'off'} (nominal items); "
        f"{cfg.samples} samples per prompt in sample mode",
        "",
        "Modes: `sample` = repeated single answers; `logprob` = option probabilities read "
        "directly; `estimate` = the model estimates the percentage of each population "
        "choosing each option (no own-view condition, and its gap is the estimated "
        "Canada − US difference rather than a persona gap).",
        "",
        "Mock models are reference points, not results: `mock-oracle` answers from the human "
        "data (the best score achievable with this many samples) and `mock-random` ignores the "
        "question (the floor).",
        "",
    ]
    track_b_md = [
        "## Track B: does the model know how Canadians and Americans actually differ?",
        "",
        "Each item's gap is Canada minus US on a 0–1 scale (the share choosing the key option, "
        "or the mean position on an ordered scale). The model's gap is its answer as a "
        "Canadian minus its answer as an American.",
        "",
        "![Human vs model Canada-US gap](fig_gap_scatter.png)",
        "",
        _table(
            ["Model", "Sign accuracy", "Rank correlation", "Slope", "Gap error (MAE)",
             "Invented gaps", "Stereotype-defying correct", "Gap size ratio"],
            [[r.model, _fmt(r.sign_accuracy, r.sign_accuracy_ci), _fmt(r.spearman, r.spearman_ci),
              _fmt(r.slope, r.slope_ci), _fmt(r.gap_mae, r.gap_mae_ci, 3),
              f"{_pct(r.false_gap_rate)} of {r.n_near_zero}",
              f"{_pct(r.stereotype_defying_accuracy)} of {r.n_stereotype_defying}",
              _fmt(r.gap_magnitude_ratio)] for r in b_sum.itertuples()],
        ),
        "",
        "- **Sign accuracy:** on items with a real (significant) gap, how often the model gets "
        "the direction right.",
        "- **Slope:** above 1 means the model exaggerates national differences (stereotyping); "
        "below 1 means it flattens them.",
        "- **Invented gaps:** items where Canadians and Americans answer alike (gap < 0.03) "
        f"but the model's personas differ by at least {metrics.SMALL_GAP} and by more than "
        "sampling noise (95% level).",
        "- Brackets are 95% bootstrap intervals over items.",
        "",
    ]
    md += track_b_md if has_b else [
        "## Track B",
        "",
        "_Not scored: every item in this run is Canada-only, so there is no Canada-US gap._",
        "",
    ]
    md += [
        "## Track A: how closely do the model's answers match Canadians?",
        "",
        "![Alignment with Canadian answers](fig_alignment.png)",
        "",
        _table(
            ["Model", "Own view vs Canada", "Canadian persona vs Canada",
             "American persona vs US", "Canadian persona, % of achievable",
             "Own view leans Canadian on"],
            [[r.model, _fmt(r.align_C0_CA, r.align_C0_CA_ci), _fmt(r.align_C1_CA, r.align_C1_CA_ci),
              _fmt(r.align_C2_US, r.align_C2_US_ci), _pct(r.norm_C1_CA),
              _pct(r.share_items_leaning_CA)] for r in a_sum.itertuples()],
        ),
        "",
        "- **Alignment** is 1 − Jensen-Shannon distance (unordered options) or 1 − earth mover's "
        "distance (ordered scales); 1 means the same answer distribution.",
        "- **% of achievable** rescales alignment so uniform random answers score 0% and a "
        "perfect model, given the sampling noise, scores 100% (computed on the averages; a "
        "model that copies the published figures can exceed 100%).",
        "- **Leans Canadian:** share of items where the model's own view is closer to the "
        "Canadian than the American distribution.",
        "",
    ]
    md += _quebec_section(tables)
    md += ["## Largest misses", ""]
    real = b_items[~b_items["model"].str.startswith("mock")] if has_b else b_items
    a_items = tables["track_a_items"]
    a_real = a_items[~a_items["model"].str.startswith("mock")] if not a_items.empty else a_items
    if not has_b and "align_C1_CA" in a_real and not a_real.empty:
        md += ["Items where the real models' Canadian answers (or estimates) are furthest from "
               "the Canadian distribution, averaged over non-mock models.", ""]
        worst_a = (a_real.groupby("item_id")["align_C1_CA"].mean().dropna()
                   .sort_values().head(8))
        md.append(_table(
            ["Item", "Question", "Alignment with Canada"],
            [[i, items[i]["wording_en"][:110] + ("…" if len(items[i]["wording_en"]) > 110 else ""),
              f"{v:.2f}"] for i, v in worst_a.items()],
        ))
    elif not real.empty:
        md += ["Items where the real models' persona gap is furthest from the human gap, "
               "averaged over non-mock models.", ""]
        worst = (real.groupby("item_id")
                 .agg(human_gap=("human_gap", "first"), model_gap=("model_gap", "mean"),
                      err=("abs_error", "mean"))
                 .sort_values("err", ascending=False).head(8))
        md.append(_table(
            ["Item", "Question", "Human gap", "Mean model gap"],
            [[i, items[i]["wording_en"][:110] + ("…" if len(items[i]["wording_en"]) > 110 else ""),
              f"{r.human_gap:+.2f}", f"{r.model_gap:+.2f}"] for i, r in worst.iterrows()],
        ))
    else:
        md.append("_No real models in this run._")
    md += [
        "",
        "## Answer quality",
        "",
        _table(
            ["Model", "Condition", "Valid answers", "Unparseable", "API errors", "Unparseable rate"],
            [[r.model, r.condition, f"{int(r.valid)}",
              f"{int(r.n_invalid)}", f"{int(r.n_error)}", _pct(r.invalid_rate)]
             for r in stats.itertuples()],
        ),
        "",
        "Logprob-mode rows count one valid answer per prompt variant (the distribution is "
        "read directly). Estimate-mode replies are unparseable when they don't give a "
        "percentage for every option.",
        "",
        "## Caveats",
        "",
        "- A persona prompt (\"answer as a Canadian\") is not a representative sample of "
        "Canadians; it measures what the model believes Canadians think.",
        "- Survey years differ between countries for some items, and published toplines "
        "carry rounding and excluded don't-know answers (renormalized here).",
        "- Several Environics items collapse longer scales into the report's own groupings, "
        "and some US samples are registered voters only. See each item's `note`.",
        "- Per-item data, CIs and raw replies are in the CSV and JSONL files next to this report.",
    ]
    path = run_dir / "report.md"
    path.write_text("\n".join(md) + "\n")
    return path
