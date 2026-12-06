"""Figures for the canvals scientific brief. Usage: python figs.py <repo> <out_dir>"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("svg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)

INK, INK2, MUTED, GRID, SURF = "#0b0b0b", "#52514e", "#8a8984", "#e6e5e1", "#ffffff"
COL = {"inkling-2-mini": "#2a78d6", "nemotron-3.5-lightning": "#eb6834", "ternary-bonsai-2-9b": "#1baf7a"}
LAB = {"inkling-2-mini": "Inkling-2-Mini", "nemotron-3.5-lightning": "Nemotron-3.5-Lightning",
       "ternary-bonsai-2-9b": "Ternary-Bonsai-2 9B", "mock-oracle": "Oracle (ref.)",
       "mock-random": "Random (ref.)", "mock-us-default": "US-default (ref.)"}
REF = {"mock-oracle": "#52514e", "mock-random": "#a3a29c", "mock-us-default": "#a3a29c"}
MODELS = list(COL)

plt.rcParams.update({
    "font.family": ["Helvetica Neue", "Helvetica", "Arial", "sans-serif"], "font.size": 9,
    "text.color": INK, "axes.labelcolor": INK2, "axes.edgecolor": GRID, "axes.linewidth": 0.8,
    "xtick.color": INK2, "ytick.color": INK2, "xtick.major.size": 0, "ytick.major.size": 0,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
    "svg.fonttype": "none", "figure.facecolor": SURF, "axes.facecolor": SURF,
})


def tidy(ax):
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)


def save(fig, name):
    fig.savefig(out / name, bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)


# ---- Figure 2: component forest plots, both boards ---------------------------------------------
def forest(board, comps, fname, refs):
    lb = pd.read_csv(repo / f"reports/leaderboard-{board}/leaderboard.csv")
    rows = MODELS + refs
    fig, axes = plt.subplots(1, len(comps), figsize=(1.75 * len(comps) + 1.2, 0.36 * len(rows) + 0.9),
                             sharey=True)
    for ax, (key, title) in zip(axes, comps):
        for i, m in enumerate(rows):
            r = lb[lb.model == m].iloc[0]
            c = COL.get(m, REF.get(m))
            y = len(rows) - 1 - i
            lo, hi = max(r[f"{key}_lo"], -128), min(r[f"{key}_hi"], 123)
            ax.hlines(y, lo, hi, color=c, lw=2, zorder=2)
            if r[f"{key}_lo"] < -128:
                ax.plot(-128, y, marker="<", ms=5, color=c, ls="none", zorder=2)
            ax.plot(max(r[key], -128), y, ms=6.5, ls="none", color=c, mec=SURF, mew=0.8,
                    marker="o" if m in COL else "D", zorder=3)
        ax.axvline(0, color=MUTED, lw=0.8, zorder=0)
        ax.axvline(100, color=MUTED, lw=0.8, ls=(0, (2, 2)), zorder=0)
        ax.set_title(title, fontsize=9, color=INK, loc="left", fontweight="bold")
        ax.set_xlim(-130, 125)
        ax.set_xticks([-100, 0, 100])
        ax.grid(axis="y", visible=False)
        tidy(ax)
    axes[0].set_yticks(range(len(rows)))
    axes[0].set_yticklabels([LAB[m] for m in reversed(rows)])
    for t, m in zip(axes[0].get_yticklabels(), reversed(rows)):
        t.set_color(INK if m in COL else INK2)
    fig.text(0.5, -0.02, "Score (0 = uninformative baseline, 100 = sampling-limited ceiling); bars are 95% paired-bootstrap intervals",
             ha="center", color=INK2, fontsize=8)
    # clip display of very wide intervals
    for ax in axes:
        ax.set_xlim(-130, 125)
    save(fig, fname)


forest("estimate", [("index", "Index"), ("canada", "Canadians"), ("canada_us", "Canada–US gaps"),
                    ("quebec", "Quebec francophones")], "fig2a_estimate.svg", ["mock-oracle", "mock-random"])
forest("sample", [("index", "Index"), ("canada", "Canadians"), ("canada_us", "Canada–US gaps"),
                  ("quebec", "Quebec francophones"), ("own_view", "Own view")], "fig2b_sample.svg",
       ["mock-oracle", "mock-us-default", "mock-random"])

# ---- Figure 3: human vs model Canada–US gap, estimate mode ---------------------------------------
runs = {"inkling-2-mini": "panel-estimate", "nemotron-3.5-lightning": "panel-estimate-nemotron",
        "ternary-bonsai-2-9b": "panel-estimate-bonsai"}
summ = {}
fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.7), sharex=True, sharey=True)
for ax, m in zip(axes, MODELS):
    d = pd.read_csv(repo / f"results/{runs[m]}/track_b_items.csv")
    d = d[d.model == m]
    s = pd.read_csv(repo / f"results/{runs[m]}/track_b_summary.csv").iloc[0]
    lim = 0.55
    ax.plot([-lim, lim], [-lim, lim], color=MUTED, lw=1, ls=(0, (3, 2)), zorder=1)
    ax.axhline(0, color=GRID, lw=0.8)
    ax.axvline(0, color=GRID, lw=0.8)
    nz = d.gap_class == "near_zero"
    ax.scatter(d.human_gap[~nz], d.model_gap[~nz], s=18, color=COL[m], edgecolor=SURF, linewidth=0.8, zorder=3)
    ax.scatter(d.human_gap[nz], d.model_gap[nz], s=18, facecolor=SURF, edgecolor=COL[m], linewidth=1.1, zorder=3)
    x = np.linspace(-0.3, 0.3, 2)
    ax.plot(x, s.slope * x, color=COL[m], lw=2, zorder=2)
    ax.set_title(LAB[m], fontsize=9, loc="left", fontweight="bold")
    ax.text(0.03, 0.97, f"slope {s.slope:.2f}\nρ = {s.spearman:.2f}\nsign {s.sign_accuracy:.0%}",
            transform=ax.transAxes, va="top", fontsize=8, color=INK2)
    ax.set_xlim(-lim, lim); ax.set_ylim(-lim, lim)
    ax.set_xticks([-0.4, 0, 0.4]); ax.set_yticks([-0.4, 0, 0.4])
    ax.set_aspect("equal")
    tidy(ax); ax.spines["left"].set_visible(False)
axes[0].set_ylabel("Model gap Δm (C1 − C2)")
axes[1].set_xlabel("Human gap Δh (Canada − US), summary-value units")
save(fig, "fig3_gaps.svg")

# ---- Figure 4: top answer vs top-option share, both boards ---------------------------------------
fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.9), sharey=True)
for ax, board, title, canshare in ((axes[0], "estimate", "Estimate mode (256 items)", 47.1),
                                   (axes[1], "sample", "Sample mode (56 items, 20 draws)", 46.0)):
    lb = pd.read_csv(repo / f"reports/leaderboard-{board}/leaderboard.csv")
    ax.axvline(canshare, color=MUTED, lw=1, ls=(0, (3, 2)))
    ax.text(canshare + 1, 85 if board == "estimate" else 101, "Canadians' own\ntop-option share", fontsize=7.5, color=INK2, va="top")
    for _, r in lb.iterrows():
        m = r.model
        c = COL.get(m, REF.get(m, MUTED))
        mk = "o" if m in COL else "D"
        ax.plot([r.top_share_lo, r.top_share_hi], [r.top_answer, r.top_answer], color=c, lw=1.5, alpha=0.6)
        ax.plot([r.top_share, r.top_share], [r.top_answer_lo, r.top_answer_hi], color=c, lw=1.5, alpha=0.6)
        ax.plot(r.top_share, r.top_answer, marker=mk, ls="none", ms=7, color=c, mec=SURF, mew=1.5, zorder=3)
        dx, dy, ha = 2.2, -4.5, "left"
        if board == "estimate":
            dx, dy, ha = {"mock-oracle": (-2.2, -1.5, "right"), "ternary-bonsai-2-9b": (-3.5, -10, "left"),
                          "mock-random": (2.2, -1.5, "left")}.get(m, (dx, dy, ha))
        ax.text(r.top_share + dx, r.top_answer + dy, LAB[m].replace(" (ref.)", ""),
                fontsize=7.5, color=INK if m in COL else INK2, ha=ha)
    ax.set_xlim(35, 100); ax.set_ylim(15, 105)
    ax.set_title(title, fontsize=9, loc="left", fontweight="bold")
    ax.set_xlabel("Mean share given to own top option (%)")
    tidy(ax)
axes[0].set_ylabel("Top answer matches Canadians' (%)")
save(fig, "fig4_top_answer.svg")

# ---- Table data dumps for the brief ------------------------------------------------------------
bd = pd.read_csv(repo / "reports/leaderboard-estimate/breakdown.csv")
print(bd[bd.kind != "topic"].pivot_table(index=["kind", "group"], columns="model", values="canada").round(0))
