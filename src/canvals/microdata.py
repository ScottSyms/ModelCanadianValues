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

ITEM_FIELDS = ("id", "question_id", "wording_en", "wording_fr", "options", "options_fr", "ordinal",
               "focal_option", "domains", "stereotype_defying", "stereotype_note", "universe",
               "note")


def read_microdata(path: str | Path, columns: list[str] | None = None) -> pd.DataFrame:
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix == ".csv":
        return pd.read_csv(path, usecols=columns, low_memory=False)
    if suffix in (".tab", ".tsv"):  # Dataverse tabular export
        return pd.read_csv(path, sep="\t", usecols=columns, low_memory=False)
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
    raise ValueError(f"unsupported microdata format {suffix!r} (csv, tab, dta, sas7bdat, sav, parquet)")


def convert_fixed_width(sps_path: str | Path, data_path: str | Path, out_path: str | Path) -> str:
    """Convert a fixed-width public-use file (e.g. older StatCan PUMFs) to a Stata file, using the
    column layout in its SPSS syntax (`DATA LIST`: NAME start - end, optional (decimals)).
    Implied decimals apply only to fields written without a decimal point."""
    import re

    sps = Path(sps_path).read_text(encoding="latin-1").replace("\r\n", "\n")
    block = re.split(r"DATA LIST[^\n]*\n", sps, maxsplit=1)[1].split("\n.", 1)[0]
    spec = [(m.group(1), int(m.group(2)) - 1, int(m.group(3)), int(m.group(4) or 0))
            for m in re.finditer(r"/?([A-Za-z0-9_]+)\s+(\d+)\s*-\s*(\d+)\s*(?:\((\d+)\))?", block)]
    if not spec:
        raise ValueError(f"no DATA LIST column layout found in {sps_path}")
    raw = pd.read_fwf(data_path, colspecs=[(a, b) for _, a, b, _ in spec], names=[n for n, *_ in spec],
                      dtype=str, header=None)
    cols = {}
    for name, _a, _b, dec in spec:
        s = raw[name].str.strip()
        num = pd.to_numeric(s, errors="coerce")
        if dec:  # implied decimals, for values written without a decimal point
            num = num.where(s.str.contains(r"\.", na=False), num / 10 ** dec)
        cols[name] = num.astype("float64") if (dec or num.isna().any()) else num.astype("int32")
    df = pd.DataFrame(cols)
    df.to_stata(out_path, write_index=False, version=118)
    return f"{len(df):,} rows x {len(spec)} variables written to {out_path}"


def weighted_distribution(values: pd.Series, weights: pd.Series, codes: list[int]):
    """Weighted shares over `codes`, unweighted valid n, and the excluded weighted share."""
    vals = pd.to_numeric(values, errors="coerce")
    valid = vals.isin(codes) & (weights > 0)  # weight 0: outside the weighted sample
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
    valid = (vals.isin(codes) & (main_w > 0)).to_numpy()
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


MIN_SUBGROUP_N = 100  # default: fewer valid answers than this and a subgroup is left out
                      # (a spec subgroup can set its own `min_n`)


def _population(values: pd.Series, weights: pd.Series, boot: pd.DataFrame | None, n_boot: int,
                codes: list[int], raw: dict, spec: dict, var: str, weight: str, accessed: date,
                pop: dict, subgroup: dict | None) -> dict:
    """Weighted distribution, n and bootstrap design effect for one population (all
    respondents, or a subgroup's rows). Returns `pop` unchanged if nothing is valid."""
    dist, n, excluded = weighted_distribution(values, weights, codes)
    if dist is None:
        return pop
    deff_note = "assumed design effect (no replicate weights)"
    if boot is None and spec.get("design_effect") == "kish":
        pop["design_effect"] = kish_design_effect(values, weights, codes)
        deff_note = "design effect from the weights' spread (Kish), no replicate weights"
    elif boot is not None:
        focal = raw.get("focal_option") or codes[0]
        deff = bootstrap_design_effect(values, weights, boot, codes, bool(raw.get("ordinal")), focal)
        if deff:
            pop["design_effect"] = round(float(max(deff, 1.0)), 2)
            deff_note = f"design effect from {n_boot} bootstrap weights"
    who = ""
    if subgroup:
        who = f"Subgroup: {subgroup.get('definition', subgroup['filter'])}. "
    pop.update({
        "status": "verified",
        "distribution": {c: round(v, 4) for c, v in dist.items()},
        "n": n,
        "provenance": [
            {"url": spec["data_url"], "table": f"PUMF variable {var}, weight {weight}"
             + (f", rows {subgroup['filter']}" if subgroup else ""),
             "accessed": accessed.isoformat()},
            {"url": spec["questionnaire_url"], "table": "question wording",
             "accessed": accessed.isoformat()},
        ],
        "note": f"{who}{excluded:.1%} of weighted respondents gave a non-substantive "
                "answer (no opinion / skip / don't know / not stated) or were not "
                f"asked, and are excluded; {deff_note}.",
        "_excluded": excluded,
    })
    return pop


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
    weight_cols = {weight} | {i["weight"] for i in spec["items"] if i.get("weight")}
    for w in weight_cols:
        if w not in df.columns:
            near = [c for c in df.columns if "WGHT" in c.upper() or "WEIGHT" in c.upper()]
            raise ValueError(f"weight column {w!r} not in data; weight-like columns: {near}")
    missing = sorted({v for v in variables if v not in df.columns})
    # rows without a weight (e.g. outside a "restricted" high-quality sample) get weight 0
    weight_series = {w: pd.to_numeric(df[w], errors="coerce").fillna(0.0) for w in weight_cols}
    weights = weight_series[weight]
    prefix = spec.get("bootstrap_prefix")
    boot_cols = [c for c in df.columns if prefix and c.startswith(prefix)]
    boot = df[boot_cols].apply(pd.to_numeric, errors="coerce").fillna(0.0) if boot_cols else None

    subgroups = spec.get("subgroups") or {}
    masks = {"CA": pd.Series(True, index=df.index), **_subgroup_masks(df, subgroups)}

    items, notes = [], []
    n_verified = 0
    sg_counts = {k: 0 for k in subgroups}
    for raw in spec["items"]:
        item = {k: raw[k] for k in ITEM_FIELDS if k in raw}
        item["source"] = spec["source"]
        item["question_id"] = raw.get("variable") or raw.get("question_id")
        var = raw.get("variable")
        codes = [int(c) for c in raw["options"]]
        item_weight = raw.get("weight", weight)
        weights = weight_series[item_weight]
        # optional: only some rows were asked (e.g. Quebec residents), and grouped source codes
        rows = _subgroup_masks(df, {"rows": {"filter": raw["rows"]}})["rows"] if raw.get("rows") else None
        values = recode(df[var], raw.get("recode")) if var and var in df.columns else None
        populations = {}
        for key, mask in masks.items():
            pop: dict = {"status": "todo", "year": spec.get("year"), "weighted": True,
                         "design_effect": spec.get("design_effect", 1.0)}
            if rows is not None:
                mask = mask & rows
            if var and var in df.columns:
                pop = _population(values[mask], weights[mask],
                                  boot[mask] if boot is not None else None, len(boot_cols),
                                  codes, raw, spec, var, item_weight, accessed, pop,
                                  None if key == "CA" else subgroups[key])
            if key == "CA":
                populations[key] = pop
                if pop["status"] != "verified":
                    if var and var in df.columns:
                        notes.append(f"{raw['id']}: no valid answers in {var} for codes {codes}")
                    continue
                n_verified += 1
                dist = pop["distribution"]
                never = [c for c, v in dist.items() if v == 0]
                if never:
                    notes.append(f"{raw['id']}: option code(s) {never} never occur in {var}; "
                                 "check the codebook")
                observed = set(pd.to_numeric(df[var], errors="coerce").dropna().astype(int))
                other = sorted(observed - set(codes))
                if pop["_excluded"] > 0.20 and not raw.get("universe"):
                    notes.append(f"{raw['id']}: {pop['_excluded']:.0%} excluded as non-substantive "
                                 f"(codes {other}); check the codebook")
            elif pop["status"] == "verified":
                min_n = subgroups[key].get("min_n", MIN_SUBGROUP_N)
                if pop["n"] < min_n:
                    notes.append(f"{raw['id']}: {key} has only {pop['n']} valid answers "
                                 f"(< {min_n}); left out")
                    continue
                populations[key] = pop
                sg_counts[key] += 1
        for pop in populations.values():
            pop.pop("_excluded", None)
        item["populations"] = populations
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
    lines += [f"subgroup {k}: {v} items ({subgroups[k].get('definition', '')})"
              for k, v in sg_counts.items()]
    if missing:
        lines.append(f"ERROR: variables not found in the data: {', '.join(missing)}")
    lines += [f"check: {n}" for n in notes]
    return "\n".join(lines)


def recode(values: pd.Series, mapping: dict | None) -> pd.Series:
    """Group source codes into item codes, e.g. {1: [1, 2], 2: [3], 3: [4, 5]} for a
    5-point scale published as 3 groups. Codes not listed become missing."""
    vals = pd.to_numeric(values, errors="coerce")
    if not mapping:
        return vals
    lookup = {int(src): int(dst) for dst, srcs in mapping.items() for src in srcs}
    return vals.map(lookup)


def kish_design_effect(values: pd.Series, weights: pd.Series, codes: list[int]) -> float:
    """Kish's weighting design effect n*sum(w^2)/sum(w)^2 over the valid answers (>= 1).
    Ignores clustering and stratification; used when a file has no replicate weights."""
    valid = pd.to_numeric(values, errors="coerce").isin(codes) & (weights > 0)
    w = weights[valid].to_numpy(dtype=float)
    if len(w) == 0 or w.sum() <= 0:
        return 1.0
    return round(float(max(len(w) * (w ** 2).sum() / w.sum() ** 2, 1.0)), 2)


def _subgroup_masks(df: pd.DataFrame, subgroups: dict) -> dict[str, pd.Series]:
    masks = {}
    for key, sg in subgroups.items():
        mask = pd.Series(True, index=df.index)
        for col, allowed in sg["filter"].items():
            if col not in df.columns:
                raise ValueError(f"subgroup {key}: filter column {col!r} not in data")
            mask &= pd.to_numeric(df[col], errors="coerce").isin([int(a) for a in allowed])
        masks[key] = mask
    return masks


def _yaml_width(data, text: str) -> int:
    """The line width that reproduces a file yaml.safe_dump wrote, so rewriting it changes
    only what was added; 120 if none does (a hand-edited file)."""
    body = "".join(line + "\n" for line in text.splitlines() if not line.startswith("#"))
    for width in range(60, 161):
        if yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=width) == body:
            return width
    return 120


def add_subgroups(spec_path: str | Path, data_path: str | Path, items_path: str | Path,
                  accessed: date | None = None, check_tolerance: float = 0.02) -> str:
    """Add subgroup populations (e.g. QC_FR) to an existing, hand-built item file.

    For sources whose national figures were entered from published tables (WVS), this
    computes only the subgroups from microdata and leaves everything else in the file as
    it is. As a check that variables and codes are mapped right, it also recomputes each
    item's full-sample distribution and compares it with the file's `check_population`.
    """
    spec = yaml.safe_load(Path(spec_path).read_text())
    accessed = accessed or date.today()
    weight = spec["weight"]
    df = read_microdata(data_path)
    weights = pd.to_numeric(df[weight], errors="coerce").fillna(0.0)
    masks = _subgroup_masks(df, spec["subgroups"])
    check = spec.get("check_population", "CA")
    text = Path(items_path).read_text()
    data = yaml.safe_load(text)
    width = _yaml_width(data, text)
    overrides = {i["id"]: i for i in spec.get("items") or []}
    lines, mismatches, added = [], [], {k: 0 for k in masks}
    for raw in data["items"]:
        ov = overrides.get(raw["id"], {})
        var = ov.get("variable", raw.get("question_id"))
        if not var or var not in df.columns:
            lines.append(f"skip {raw['id']}: no data column {var!r}")
            continue
        codes = [int(c) for c in raw["options"]]
        values = recode(df[var], ov.get("recode"))
        full, _, _ = weighted_distribution(values, weights, codes)
        ref = raw["populations"].get(check, {}).get("distribution")
        if full and ref:
            tot = sum(ref.values())
            diff = max(abs(full[c] - ref[c] / tot) for c in codes)
            if diff > check_tolerance:
                mismatches.append(f"{raw['id']}: full-sample distribution differs from {check} "
                                  f"by up to {diff:.3f}; check the variable and codes")
                continue
        for key, mask in masks.items():
            sg = spec["subgroups"][key]
            pop = {"status": "todo", "year": spec.get("year"), "weighted": True,
                   "design_effect": 1.0}
            pop = _population(values[mask], weights[mask], None, 0, codes, raw, spec, var,
                              weight, accessed, pop, sg)
            if ov.get("recode"):
                pop["note"] += f" Source codes grouped as {ov['recode']} (item code: source codes)."
            if pop["status"] != "verified" or pop["n"] < sg.get("min_n", MIN_SUBGROUP_N):
                lines.append(f"{raw['id']}: {key} left out (too few valid answers)")
                continue
            pop.pop("_excluded", None)
            pop["distribution"] = {c: round(v * 100, 1) for c, v in pop["distribution"].items()}
            raw["populations"][key] = pop
            added[key] += 1
    ItemFile.model_validate(data)  # fail before writing
    header = "".join(line + "\n" for line in text.splitlines() if line.startswith("#"))
    Path(items_path).write_text(header + yaml.safe_dump(data, sort_keys=False, allow_unicode=True,
                                                        width=width))
    out = [f"{k}: added to {v} items ({spec['subgroups'][k].get('definition', '')})"
           for k, v in added.items()]
    return "\n".join(out + mismatches + lines)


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
