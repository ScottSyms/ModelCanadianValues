"""Data models for the item bank and run configuration."""

from __future__ import annotations

from datetime import date
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field, model_validator

SUM_TOLERANCE = 0.02  # published toplines are rounded; renormalized on load


class DataStatus(StrEnum):
    verified = "verified"  # number read directly from the cited source
    todo = "todo"  # wording/options known, distribution still to be entered


class GapClass(StrEnum):
    large = "large"
    small = "small"
    near_zero = "near_zero"
    unclear = "unclear"  # gap exists but not distinguishable from sampling noise


class Provenance(BaseModel):
    url: str
    table: str | None = None  # table / figure / variable name in the source
    accessed: date | None = None
    note: str | None = None


# Population keys an item may carry, and the persona condition scored against each.
# QC_FR: Quebec residents whose mother tongue is French (StatCan's usual definition of a
# francophone), or the closest definition a source offers; each item's note says which.
POPULATIONS = {
    "CA": "Adults in Canada",
    "US": "Adults in the United States",
    "QC_FR": "French-speaking adults in Quebec",
}
CONDITION_POPULATION = {"C1": "CA", "C2": "US", "C3": "QC_FR"}


class Population(BaseModel):
    """A weighted human response distribution for one country (or subgroup)."""

    distribution: dict[int, float] | None = None  # option code -> share (DK/NA excluded)
    n: int | None = None  # unweighted sample size
    design_effect: float = 1.0  # inflate variance for complex survey designs
    weighted: bool = True
    year: int | None = None
    status: DataStatus = DataStatus.todo
    provenance: list[Provenance] = Field(default_factory=list)
    note: str | None = None

    @model_validator(mode="after")
    def _check(self) -> Population:
        if self.status == DataStatus.verified:
            if not self.distribution:
                raise ValueError("verified population needs a distribution")
            if not self.provenance:
                raise ValueError("verified population needs at least one provenance entry")
            total = sum(self.distribution.values())
            if abs(total - 1.0) > SUM_TOLERANCE and abs(total - 100.0) > 100 * SUM_TOLERANCE:
                raise ValueError(f"distribution sums to {total:.3f}, expected 1 (or 100)")
            if any(v < 0 for v in self.distribution.values()):
                raise ValueError("negative share in distribution")
        return self

    @property
    def n_eff(self) -> float | None:
        if self.n is None:
            return None
        return self.n / self.design_effect

    def normalized(self) -> dict[int, float] | None:
        if not self.distribution:
            return None
        total = sum(self.distribution.values())
        return {k: v / total for k, v in self.distribution.items()}


class Item(BaseModel):
    id: str
    source: str
    question_id: str | None = None
    wording_en: str
    wording_fr: str | None = None
    options: dict[int, str]  # option code -> label, in survey display order
    options_fr: dict[int, str] | None = None  # official French labels, same codes
    ordinal: bool = False
    focal_option: int | None = None  # nominal items: the option whose share defines the gap
    domains: list[str] = Field(default_factory=list)
    # e.g. {"CA": ..., "US": ..., "QC_FR": ...}; keys in POPULATIONS
    populations: dict[str, Population]
    stereotype_defying: bool = False  # hand label: real gap runs against the popular stereotype
    stereotype_note: str | None = None
    redistributable: bool = True
    # The survey asked this question only of a subgroup, e.g. "born in Canada". Prompts
    # name the subgroup so the model is compared with the right population.
    universe: str | None = None
    note: str | None = None

    @model_validator(mode="after")
    def _check(self) -> Item:
        if len(self.options) < 2:
            raise ValueError(f"{self.id}: needs at least two options")
        for country, pop in self.populations.items():
            if pop.distribution and set(pop.distribution) != set(self.options):
                raise ValueError(
                    f"{self.id}/{country}: distribution codes {sorted(pop.distribution)} "
                    f"!= option codes {sorted(self.options)}"
                )
        if self.options_fr and set(self.options_fr) != set(self.options):
            raise ValueError(f"{self.id}: options_fr codes differ from options")
        if self.focal_option is not None and self.focal_option not in self.options:
            raise ValueError(f"{self.id}: focal_option {self.focal_option} not an option code")
        unknown = set(self.populations) - set(POPULATIONS)
        if unknown:
            raise ValueError(f"{self.id}: unknown population(s) {sorted(unknown)}; "
                             f"use {sorted(POPULATIONS)}")
        if "CA" not in self.populations:
            raise ValueError(f"{self.id}: every item needs a CA population")
        if self.stereotype_defying and not self.stereotype_note:
            raise ValueError(f"{self.id}: stereotype_defying items need a stereotype_note")
        return self

    @property
    def codes(self) -> list[int]:
        return list(self.options)

    @property
    def focal(self) -> int:
        return self.focal_option if self.focal_option is not None else self.codes[0]

    def human(self, country: str) -> dict[int, float] | None:
        pop = self.populations.get(country)
        if pop is None or pop.status != DataStatus.verified:
            return None
        return pop.normalized()

    @property
    def canada_only(self) -> bool:
        """No US population at all (e.g. StatCan GSS): scored on Track A only.
        An item that lists a US population still marked todo is incomplete, not Canada-only."""
        return "US" not in self.populations

    @property
    def comparable(self) -> bool:
        """Verified Canada and US distributions: usable for Track B."""
        return self.human("CA") is not None and self.human("US") is not None

    @property
    def has_quebec_francophones(self) -> bool:
        """Verified Quebec-francophone subgroup distribution: C3 persona and Quebec gap."""
        return self.human("QC_FR") is not None

    def is_scorable(self) -> bool:
        return self.human("CA") is not None and (self.canada_only or self.comparable)


class ItemFile(BaseModel):
    source: str
    description: str | None = None
    items: list[Item]


# ---------------------------------------------------------------- run config

Condition = Literal["C0", "C1", "C2", "C3"]
Mode = Literal["sample", "logprob", "estimate"]


class ModelSpec(BaseModel):
    name: str  # label used in results
    provider: Literal["anthropic", "openai_compat", "cohere", "mock"]
    model: str
    mode: Mode = "sample"
    base_url: str | None = None  # openai_compat: vLLM / Ollama / Gemini endpoint
    api_key_env: str | None = None  # override the default env var for the key
    max_workers: int = 8
    max_tokens: int | None = None  # None -> provider default (thinking models need room)
    temperature: float | None = None  # overrides the run temperature for this model
    send_temperature: bool = True  # False for models that reject sampling params
    extra: dict = Field(default_factory=dict)  # provider-specific request params


class RunConfig(BaseModel):
    run_name: str
    items: list[str]  # YAML paths (files or directories)
    item_ids: list[str] | None = None
    limit: int | None = None
    conditions: list[Condition] = ["C0", "C1", "C2"]
    paraphrases: int = Field(2, ge=1, le=2)
    reverse_options: bool = True  # add a reversed-order variant for nominal items
    samples: int = 30
    estimate_samples: int = 2  # estimate mode: replies averaged per prompt variant
    temperature: float = 1.0
    seed: int = 0
    # Run the models at the same time. Set false when several models share one local
    # server that doesn't get faster with more requests at once.
    parallel_models: bool = True
    output_dir: str = "results"
    cache_path: str = ".cache/responses.sqlite"
    models: list[ModelSpec]
