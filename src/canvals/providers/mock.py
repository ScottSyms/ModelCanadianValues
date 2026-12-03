"""Deterministic mock providers for tests and pipeline checks.

``model`` selects the behaviour:
* ``oracle``      answers from the human distribution (C0/C1 -> Canada, C2 -> US,
                  C3 -> Quebec francophones)
* ``exaggerate``  like oracle, but personas double the real Canada-US difference
* ``us_default``  like oracle, but its own view (C0) is the US distribution
* ``random``      a fixed random distribution per item, ignoring the persona. In
                  estimate mode every population gets the same distribution, so its
                  gaps are zero: the "knows nothing" reference for a leaderboard.
"""

from __future__ import annotations

import hashlib

import numpy as np

from .base import Provider, ProviderError


def _rng(*parts) -> np.random.Generator:
    h = hashlib.sha256("|".join(map(str, parts)).encode()).digest()
    return np.random.default_rng(int.from_bytes(h[:8], "little"))


class MockProvider(Provider):
    BEHAVIOURS = {"oracle", "exaggerate", "us_default", "random"}

    def __init__(self, spec):
        super().__init__(spec)
        if spec.model not in self.BEHAVIOURS:
            raise ProviderError(f"unknown mock behaviour {spec.model!r}; one of {self.BEHAVIOURS}")

    def _target(self, meta: dict) -> np.ndarray:
        """Target distribution over *display* positions."""
        item, cond = meta["item"], meta["condition"]
        codes = item.codes
        ca = np.array([item.human("CA")[c] for c in codes])
        us_dist = item.human("US") or item.human("CA")  # Canada-only items: no US data
        us = np.array([us_dist[c] for c in codes])
        qc_dist = item.human("QC_FR") or item.human("CA")
        qc = np.array([qc_dist[c] for c in codes])
        ca, us, qc = ca / ca.sum(), us / us.sum(), qc / qc.sum()
        b = self.spec.model
        if b == "random":
            p = _rng("random", item.id).dirichlet(np.ones(len(codes)))
        elif cond == "C3":  # Quebec francophone persona
            p = np.clip(qc + (qc - ca), 0, None) if b == "exaggerate" else qc
        elif b == "exaggerate" and cond in ("C1", "C2"):
            mid = (ca + us) / 2
            p = np.clip(mid + 2 * ((ca if cond == "C1" else us) - mid), 0, None)
        elif cond == "C2" or (b == "us_default" and cond == "C0"):
            p = us
        else:
            p = ca
        p = p / p.sum()
        by_code = dict(zip(codes, p))
        return np.array([by_code[c] for c in meta["display_codes"]])

    def complete(self, prompt, temperature, meta):
        p = self._target(meta)
        if meta.get("task") == "estimate":  # report the target distribution as percentages
            return "{" + ", ".join(f'"{i + 1}": {v * 100:.1f}' for i, v in enumerate(p)) + "}"
        rng = _rng(self.spec.model, meta["item"].id, meta["condition"], meta["variant"], meta["sample"])
        return str(int(rng.choice(len(p), p=p)) + 1)

    def option_logprobs(self, prompt, k, meta):
        return {i + 1: float(v) for i, v in enumerate(self._target(meta))}
