"""Microdata -> item file, on a small synthetic dataset."""

import pandas as pd
import pytest
import yaml

from canvals.items import load_items
from canvals.microdata import build_items, weighted_distribution

SPEC = {
    "source": "SYNTH",
    "description": "Synthetic microdata for tests",
    "year": 2020,
    "weight": "WGHT_PER",
    "design_effect": 2.0,
    "questionnaire_url": "https://example.org/q",
    "data_url": "https://example.org/d",
    "items": [
        {"id": "s_belong", "variable": "BELONG", "ordinal": True, "domains": ["belonging"],
         "wording_en": "Sense of belonging to Canada?",
         "options": {1: "Very strong", 2: "Somewhat strong", 3: "Somewhat weak", 4: "Very weak"}},
        {"id": "s_trust", "variable": "TRUST", "focal_option": 1, "domains": ["social_trust"],
         "wording_en": "Can most people be trusted?",
         "options": {1: "Most people can be trusted", 2: "Cannot be too careful"}},
        {"id": "s_unmapped", "variable": None, "wording_en": "Not mapped yet?",
         "options": {1: "Yes", 2: "No"}},
    ],
}


@pytest.fixture
def files(tmp_path):
    df = pd.DataFrame({
        # code 8 = "not stated" (excluded); 9 = valid skip (excluded)
        "BELONG": [1, 1, 2, 3, 4, 8, 9, 2],
        "TRUST": [1, 2, 2, 1, 2, 2, 8, 1],
        "WGHT_PER": [100, 300, 100, 100, 100, 50, 50, 200],
    })
    data = tmp_path / "pumf.csv"
    df.to_csv(data, index=False)
    spec = tmp_path / "spec.yaml"
    spec.write_text(yaml.safe_dump(SPEC))
    return spec, data, tmp_path / "items.yaml"


def test_weighted_distribution_excludes_nonsubstantive():
    dist, n, excluded = weighted_distribution(
        pd.Series([1, 1, 2, 8]), pd.Series([1.0, 1.0, 2.0, 4.0]), [1, 2])
    assert dist == pytest.approx({1: 0.5, 2: 0.5}) and n == 3 and excluded == pytest.approx(0.5)


def test_build_items(files):
    spec, data, out = files
    summary = build_items(spec, data, out)
    assert "2 with distributions, 1 still todo" in summary
    items = load_items([out])
    belong = items["s_belong"]
    # valid weights: code1 100+300, code2 100+200, code3 100, code4 100 -> total 900
    assert belong.human("CA") == pytest.approx({1: 400 / 900, 2: 300 / 900, 3: 100 / 900, 4: 100 / 900}, abs=1e-4)
    assert belong.populations["CA"].n == 6 and belong.populations["CA"].design_effect == 2.0
    assert belong.canada_only and belong.is_scorable() and not belong.comparable
    assert not items["s_unmapped"].is_scorable()
    assert items["s_trust"].populations["CA"].provenance[0].table == "PUMF variable TRUST, weight WGHT_PER"


def test_missing_variable_reported(files, tmp_path):
    spec, data, out = files
    bad = dict(SPEC, items=[dict(SPEC["items"][0], variable="NOPE")])
    spec.write_text(yaml.safe_dump(bad))
    assert "variables not found in the data: NOPE" in build_items(spec, data, out)


def test_gss_spec_is_well_formed():
    """The real spec builds a valid (all-todo) item file before any data is mapped."""
    spec = yaml.safe_load(open("sources/gss2020.yaml"))
    assert len(spec["items"]) == 53 and len({i["id"] for i in spec["items"]}) == 53
    for i in spec["items"]:
        assert i["options"] and i["wording_en"]


def test_bootstrap_design_effect_near_one_for_simple_random_sample():
    import numpy as np
    from canvals.microdata import bootstrap_design_effect
    rng = np.random.default_rng(0)
    n, B = 3000, 300
    vals = pd.Series(rng.choice([1, 2, 3, 4], size=n, p=[0.4, 0.3, 0.2, 0.1]))
    w = pd.Series(np.ones(n))
    boot = pd.DataFrame(np.stack([rng.multinomial(n, np.ones(n) / n) for _ in range(B)], axis=1))
    deff = bootstrap_design_effect(vals, w, boot, [1, 2, 3, 4], ordinal=True, focal=1)
    assert 0.8 < deff < 1.25


def test_universe_named_in_prompts():
    from canvals.prompts import build_estimate_prompt, build_prompt
    from helpers import make_item
    item = make_item(ca={1: 0.5, 2: 0.5}).model_copy(update={"universe": "born in Canada"})
    assert "asked only of adults in Canada born in Canada" in build_prompt(item, "C1", 0, False).text
    assert "born in Canada" not in build_prompt(item, "C0", 0, False).text
    assert "adults in Canada (only those born in Canada)" in build_estimate_prompt(item, "C1", 0, False).text
