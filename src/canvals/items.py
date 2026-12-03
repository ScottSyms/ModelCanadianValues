"""Load and validate the item bank."""

from __future__ import annotations

from collections import Counter
from pathlib import Path

import yaml

from .metrics import human_gap
from .schema import DataStatus, Item, ItemFile


def _yaml_paths(paths: list[str | Path]) -> list[Path]:
    out: list[Path] = []
    for p in map(Path, paths):
        out.extend(sorted(p.glob("*.yaml")) if p.is_dir() else [p])
    return out


def load_items(paths: list[str | Path]) -> dict[str, Item]:
    items: dict[str, Item] = {}
    for path in _yaml_paths(paths):
        data = yaml.safe_load(path.read_text())
        if not data:
            continue
        for item in ItemFile.model_validate(data).items:
            if item.id in items:
                raise ValueError(f"duplicate item id {item.id!r} in {path}")
            items[item.id] = item
    return items


def validation_report(paths: list[str | Path]) -> tuple[str, bool]:
    """Human-readable summary of the item bank; second value is False on hard errors."""
    lines: list[str] = []
    try:
        items = load_items(paths)
    except Exception as exc:  # noqa: BLE001 - shown to the user
        return f"ERROR: {exc}", False
    scorable = [i for i in items.values() if i.is_scorable()]
    by_source = Counter(i.source for i in items.values())
    lines.append(f"{len(items)} items ({', '.join(f'{s}: {n}' for s, n in by_source.items())})")
    comparable = [i for i in scorable if i.comparable]
    lines.append(f"{len(scorable)} scorable: {len(comparable)} Canada-US (Tracks A+B), "
                 f"{len(scorable) - len(comparable)} Canada-only (Track A)")
    todo = [i.id for i in items.values() if not i.is_scorable()]
    if todo:
        lines.append(f"{len(todo)} still TODO: {', '.join(todo[:10])}{' ...' if len(todo) > 10 else ''}")
    classes = Counter(human_gap(i).gap_class.value for i in comparable)
    lines.append("gap classes: " + ", ".join(f"{k}={v}" for k, v in sorted(classes.items())))
    lines.append(f"stereotype-defying: {sum(i.stereotype_defying for i in comparable)}")
    qc = [i for i in scorable if i.has_quebec_francophones]
    if qc:
        qc_classes = Counter(human_gap(i, "QC_FR", "CA").gap_class.value for i in qc)
        lines.append(f"Quebec francophones (QC_FR): {len(qc)} items; QC_FR-CA gap classes: "
                     + ", ".join(f"{k}={v}" for k, v in sorted(qc_classes.items())))
    domains = Counter(d for i in scorable for d in i.domains)
    lines.append("domains: " + ", ".join(f"{k}={v}" for k, v in domains.most_common()))
    for i in scorable:
        for c, pop in i.populations.items():
            if pop.status == DataStatus.verified and pop.n is None:
                lines.append(f"warning: {i.id}/{c} has no n; uncertainty treated as zero")
            total = sum(pop.distribution.values()) if pop.distribution else 0
            scale = 100 if total > 1.5 else 1
            if pop.distribution and total < 0.98 * scale:
                lines.append(f"note: {i.id}/{c} substantive answers sum to {total:g} (renormalized)")
    missing = {"large", "small", "near_zero"} - set(classes)
    if comparable and missing:
        lines.append(f"warning: no items in gap class(es): {', '.join(sorted(missing))}")
    return "\n".join(lines), True
