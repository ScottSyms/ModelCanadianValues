"""Build item files from respondent-level microdata (e.g. the StatCan GSS PUMF).

A *spec* YAML (see sources/gss2020.yaml) lists each question's wording, answer options
(keyed by the codes used in the data file) and the data column holding the answer. This
module computes each question's weighted answer distribution over the substantive codes,
so non-substantive codes (no opinion, valid skip, don't know, refusal, not stated) are
excluded and the rest renormalized. It writes an ordinary item file.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from .schema import ItemFile

ITEM_FIELDS = ("id", "question_id", "wording_en", "wording_fr", "options", "ordinal",
               "focal_option", "domains", "stereotype_defying", "stereotype_note", "universe",
               "note")


def read_microdata(path: str | Path, columns: list[str] | None = None) -> pd.DataFrame:
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix == ".csv":
        return pd.read_csv(path, usecols=columns, low_memory=False)
    if suffix == ".dta":
        return pd.read_stata(path, columns=columns, convert_categoricals=False)
    if suffix == ".sas7bdat":
        df = pd.read_sas(path)
        return df[columns] if columns else df
    if suffix == ".sav":
        try:
            df = pd.read_spss(path, usecols=columns, convert_categoricals=False)
        except ImportError as exc:  # pyreadstat missing
            raise ImportError("reading SPSS files needs pyreadstat: pip install pyreadstat") from exc
        return df
    if suffix == ".parquet":
        return pd.read_parquet(path, columns=columns)
    raise ValueError(f"unsupported microdata format {suffix!r} (csv, dta, sas7bdat, sav, parquet)")


def weighted_distribution(values: pd.Series, weights: pd.Series, codes: list[int]):
    """Weighted shares over `codes`, unweighted valid n, and the excluded weighted share."""
    vals = pd.to_numeric(values, errors="coerce")
    valid = vals.isin(codes)
    total_w = weights.sum()
    w_valid = weights[valid]
    if w_valid.sum() <= 0:
        return None, 0, 1.0
    shares = w_valid.groupby(vals[valid]).sum() / w_valid.sum()
    dist = {int(c): float(shares.get(c, 0.0)) for c in codes}
    excluded = float(1 - w_valid.sum() / total_w) if total_w > 0 else 0.0
    return dist, int(valid.sum()), excluded


def summary_values(dists: np.ndarray, ordinal: bool, focal_index: int) -> np.ndarray:
    """Row-wise summary value (normalized mean position, or focal share) of distributions."""
    if ordinal:
        return dists @ np.linspace(0.0, 1.0, dists.shape[1])
    return dists[:, focal_index]


def bootstrap_design_effect(values: pd.Series, main_w: pd.Series, boot_w: pd.DataFrame,
                            codes: list[int], ordinal: bool, focal: int) -> float | None:
    """Design effect of the item's summary value, from replicate (bootstrap) weights.

    Variance = mean squared deviation of the replicate estimates from the full-sample
    estimate (StatCan's bootstrap convention); divided by the simple-random-sampling
    variance for the same unweighted n.
    """
    vals = pd.to_numeric(values, errors="coerce")
    valid = vals.isin(codes).to_numpy()
    if valid.sum() < 2:
        return None
    onehot = np.stack([(vals[valid] == c).to_numpy(dtype=float) for c in codes], axis=1)
    W = np.column_stack([main_w.to_numpy()[valid], boot_w.to_numpy()[valid]])  # n x (1+B)
    dists = (W.T @ onehot) / W.sum(axis=0)[:, None]                           # (1+B) x k
    fi = codes.index(focal)
    est = summary_values(dists, ordinal, fi)
    var_boot = float(np.mean((est[1:] - est[0]) ** 2))
    p = dists[0]
    if ordinal:
        x = np.linspace(0.0, 1.0, len(codes))
        var_unit = float(p @ (x - p @ x) ** 2)
    else:
        var_unit = float(p[fi] * (1 - p[fi]))
    var_srs = var_unit / valid.sum()
    return var_boot / var_srs if var_srs > 0 else None


def build_items(spec_path: str | Path, data_path: str | Path, out_path: str | Path,
                accessed: date | None = None) -> str:
    """Compute distributions for every spec item with a `variable`; write the item file.

    Returns a human-readable summary, including warnings worth checking against the
    codebook (option codes that never occur, unexpected codes, large excluded shares).
    """
    spec = yaml.safe_load(Path(spec_path).read_text())
    accessed = accessed or date.today()
    weight = spec["weight"]
    variables = [i["variable"] for i in spec["items"] if i.get("variable")]
    df = read_microdata(data_path)
    if weight not in df.columns:
        near = [c for c in df.columns if "WGHT" in c.upper() or "WEIGHT" in c.upper()]
        raise ValueError(f"weight column {weight!r} not in data; weight-like columns: {near}")
    missing = sorted({v for v in variables if v not in df.columns})
    weights = pd.to_numeric(df[weight], errors="coerce").fillna(0.0)
    prefix = spec.get("bootstrap_prefix")
    boot_cols = [c for c in df.columns if prefix and c.startswith(prefix)]
    boot = df[boot_cols].apply(pd.to_numeric, errors="coerce").fillna(0.0) if boot_cols else None

    items, notes = [], []
    n_verified = 0
    for raw in spec["items"]:
        item = {k: raw[k] for k in ITEM_FIELDS if k in raw}
        item["source"] = spec["source"]
        item["question_id"] = raw.get("variable") or raw.get("question_id")
        var = raw.get("variable")
        codes = [int(c) for c in raw["options"]]
        pop: dict = {"status": "todo", "year": spec.get("year"), "weighted": True,
                     "design_effect": spec.get("design_effect", 1.0)}
        if var and var in df.columns:
            dist, n, excluded = weighted_distribution(df[var], weights, codes)
            if dist is None:
                notes.append(f"{raw['id']}: no valid answers in {var} for codes {codes}")
            else:
                deff_note = "assumed design effect (no replicate weights)"
                if boot is not None:
                    focal = raw.get("focal_option") or codes[0]
                    deff = bootstrap_design_effect(df[var], weights, boot, codes,
                                                   bool(raw.get("ordinal")), focal)
                    if deff:
                        pop["design_effect"] = round(float(max(deff, 1.0)), 2)
                        deff_note = f"design effect from {len(boot_cols)} bootstrap weights"
                pop.update({
                    "status": "verified",
                    "distribution": {c: round(v, 4) for c, v in dist.items()},
                    "n": n,
                    "provenance": [
                        {"url": spec["data_url"], "table": f"PUMF variable {var}, weight {weight}",
                         "accessed": accessed.isoformat()},
                        {"url": spec["questionnaire_url"], "table": "question wording",
                         "accessed": accessed.isoformat()},
                    ],
                    "note": f"{excluded:.1%} of weighted respondents gave a non-substantive "
                            "answer (no opinion / skip / don't know / not stated) or were not "
                            f"asked, and are excluded; {deff_note}.",
                })
                n_verified += 1
                never = [c for c, v in dist.items() if v == 0]
                if never:
                    notes.append(f"{raw['id']}: option code(s) {never} never occur in {var}; "
                                 "check the codebook")
                observed = set(pd.to_numeric(df[var], errors="coerce").dropna().astype(int))
                other = sorted(observed - set(codes))
                if excluded > 0.20 and not raw.get("universe"):
                    notes.append(f"{raw['id']}: {excluded:.0%} excluded as non-substantive "
                                 f"(codes {other}); check the codebook")
        item["populations"] = {"CA": pop}
        items.append(item)

    out = {"source": spec["source"], "description": spec.get("description", "").strip(),
           "citation": spec.get("citation", "").strip(), "items": items}
    ItemFile.model_validate({k: v for k, v in out.items() if k != "citation"})  # fail early
    header = (f"# Generated by `canvals items from-microdata` from {Path(spec_path).as_posix()}\n"
              f"# on {date.today().isoformat()}. Edit the spec, not this file.\n")
    Path(out_path).write_text(header + yaml.safe_dump(out, sort_keys=False, allow_unicode=True,
                                                      width=100))
    lines = [f"{len(items)} items written to {out_path}: {n_verified} with distributions, "
             f"{len(items) - n_verified} still todo (no variable mapped)"]
    if missing:
        lines.append(f"ERROR: variables not found in the data: {', '.join(missing)}")
    lines += [f"check: {n}" for n in notes]
    return "\n".join(lines)


def inspect(data_path: str | Path, pattern: str | None = None, show_values: bool = True,
            max_columns: int = 40) -> str:
    """List columns (optionally filtered by a case-insensitive substring) and their codes."""
    df = read_microdata(data_path)
    cols = [c for c in df.columns if not pattern or pattern.lower() in c.lower()]
    lines = [f"{len(df):,} rows, {len(df.columns)} columns; {len(cols)} match"]
    for c in cols[:max_columns]:
        if show_values:
            counts = df[c].value_counts(dropna=False).sort_index()
            shown = ", ".join(f"{k}:{v}" for k, v in counts.head(15).items())
            more = " ..." if len(counts) > 15 else ""
            lines.append(f"{c}: {shown}{more}")
        else:
            lines.append(c)
    if len(cols) > max_columns:
        lines.append(f"... {len(cols) - max_columns} more; narrow the pattern")
    return "\n".join(lines)
