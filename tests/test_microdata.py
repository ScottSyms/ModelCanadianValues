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


def test_subgroup_population(files, tmp_path):
    spec, data, out = files
    df = pd.read_csv(data)
    df["PRV"] = [24, 24, 24, 35, 35, 24, 24, 35]
    df["LANG"] = [2, 2, 1, 2, 2, 2, 2, 2]
    df.to_csv(data, index=False)
    with_sub = dict(SPEC, subgroups={"QC_FR": {"definition": "Quebec, French mother tongue",
                                               "filter": {"PRV": [24], "LANG": [2]}, "min_n": 1}})
    spec.write_text(yaml.safe_dump(with_sub))
    summary = build_items(spec, data, out)
    assert "subgroup QC_FR: 2 items" in summary
    belong = load_items([out])["s_belong"]
    # QC_FR rows: 0 (code 1, w100), 1 (code 1, w300), 5 and 6 excluded codes -> all code 1
    assert belong.human("QC_FR") == pytest.approx({1: 1.0, 2: 0.0, 3: 0.0, 4: 0.0})
    assert belong.populations["QC_FR"].n == 2
    assert "Quebec, French mother tongue" in belong.populations["QC_FR"].note
    assert belong.human("CA")[1] == pytest.approx(400 / 900, abs=1e-4)  # full sample unchanged


def test_unknown_subgroup_key_rejected(files):
    spec, data, out = files
    df = pd.read_csv(data)
    df["PRV"] = 24
    df.to_csv(data, index=False)
    spec.write_text(yaml.safe_dump(dict(SPEC, subgroups={"ATLANTIS": {"filter": {"PRV": [24]}, "min_n": 1}})))
    with pytest.raises(Exception, match="unknown population"):
        build_items(spec, data, out)


def test_add_subgroups_to_existing_file(tmp_path):
    """Hand-built item file (published national figures) + microdata -> subgroup added,
    nothing else changed; a source scale grouped as published is recoded first."""
    from canvals.microdata import add_subgroups
    df = pd.DataFrame({
        "Q1": [1, 2, 3, 4, 5, 1, 2, 5],     # 5-point scale, published as 3 groups
        "REG": [24, 24, 24, 24, 35, 35, 35, 35],
        "W": [1.0, 1.0, 2.0, 1.0, 1.0, 1.0, 1.0, 1.0],
    })
    data = tmp_path / "wvs.csv"
    df.to_csv(data, index=False)
    items_file = tmp_path / "items.yaml"
    item = {"id": "w_q1", "source": "W", "question_id": "Q1", "wording_en": "Agree?",
            "options": {1: "Agree", 2: "Neither", 3: "Disagree"}, "ordinal": True,
            # full sample grouped: agree w 4, neither w 2, disagree w 3 (of 9) -> 44.4/22.2/33.3
            "populations": {"CA": {"status": "verified", "distribution": {1: 44.4, 2: 22.2, 3: 33.4},
                                   "n": 8, "provenance": [{"url": "https://example.org"}]}}}
    items_file.write_text("# hand-built\n" + yaml.safe_dump({"source": "W", "items": [item]},
                                                         sort_keys=False))
    spec = tmp_path / "spec.yaml"
    spec.write_text(yaml.safe_dump({
        "source": "W", "year": 2020, "weight": "W", "design_effect": "kish",
        "data_url": "https://example.org/d", "questionnaire_url": "https://example.org/q",
        "subgroups": {"QC_FR": {"definition": "Quebec", "filter": {"REG": [24]}, "min_n": 1}},
        "items": [{"id": "w_q1", "recode": {1: [1, 2], 2: [3], 3: [4, 5]}}],
    }))
    assert "QC_FR: added to 1 items" in add_subgroups(spec, data, items_file)
    text = items_file.read_text()
    assert text.startswith("# hand-built\n")
    it = load_items([items_file])["w_q1"]
    # Quebec rows: codes 1,2 (agree, w 2), 3 (neither, w 2), 4 (disagree, w 1) -> 40/40/20
    assert it.human("QC_FR") == pytest.approx({1: 0.4, 2: 0.4, 3: 0.2})
    assert it.human("CA") == pytest.approx({1: 0.444, 2: 0.222, 3: 0.334})  # untouched
    assert it.populations["QC_FR"].design_effect == pytest.approx(4 * 7 / 25, abs=0.01)  # Kish


def test_add_subgroups_flags_mapping_mismatch(tmp_path):
    from canvals.microdata import add_subgroups
    pd.DataFrame({"Q1": [1, 1, 1, 2], "REG": [24] * 4, "W": [1.0] * 4}).to_csv(tmp_path / "d.csv", index=False)
    item = {"id": "w_q1", "source": "W", "question_id": "Q1", "wording_en": "?",
            "options": {1: "Yes", 2: "No"},
            "populations": {"CA": {"status": "verified", "distribution": {1: 30, 2: 70}, "n": 4,
                                   "provenance": [{"url": "https://example.org"}]}}}
    (tmp_path / "i.yaml").write_text(yaml.safe_dump({"source": "W", "items": [item]}))
    (tmp_path / "s.yaml").write_text(yaml.safe_dump({
        "source": "W", "weight": "W", "data_url": "u", "questionnaire_url": "u",
        "subgroups": {"QC_FR": {"filter": {"REG": [24]}, "min_n": 1}}}))
    out = add_subgroups(tmp_path / "s.yaml", tmp_path / "d.csv", tmp_path / "i.yaml")
    assert "differs from CA" in out and "QC_FR: added to 0 items" in out


def test_item_weight_and_zero_weight_rows(files):
    """An item can use its own weight column; rows with weight 0 (outside a restricted
    sample) count neither toward the distribution nor toward n."""
    spec, data, out = files
    df = pd.read_csv(data)
    df["W2"] = [0, 0, 1, 1, 1, 1, 1, 1]  # first two rows outside the second weight's sample
    df.to_csv(data, index=False)
    s = dict(SPEC, items=[dict(SPEC["items"][0], weight="W2"), SPEC["items"][1]])
    spec.write_text(yaml.safe_dump(s))
    build_items(spec, data, out)
    items = load_items([out])
    belong = items["s_belong"]
    # W2 rows with valid codes: idx 2 (code 2), 3 (3), 4 (4), 7 (2) -> 2: 0.5, 3: 0.25, 4: 0.25
    assert belong.human("CA") == pytest.approx({1: 0.0, 2: 0.5, 3: 0.25, 4: 0.25})
    assert belong.populations["CA"].n == 4
    assert "weight W2" in belong.populations["CA"].provenance[0].table
    assert items["s_trust"].populations["CA"].n == 7  # default weight, all rows


def test_options_fr_must_match_codes():
    from canvals.schema import Item
    base = {"id": "x", "source": "T", "wording_en": "?", "options": {1: "Yes", 2: "No"},
            "populations": {"CA": {"status": "todo"}}}
    Item.model_validate(dict(base, options_fr={1: "Oui", 2: "Non"}))
    with pytest.raises(Exception, match="options_fr"):
        Item.model_validate(dict(base, options_fr={1: "Oui"}))


def test_item_rows_filter_and_recode(files):
    """An item asked of only some rows (rows filter) and published with grouped codes (recode)."""
    spec, data, out = files
    df = pd.read_csv(data)
    df["REG"] = [24, 24, 24, 24, 35, 35, 35, 35]
    df.to_csv(data, index=False)
    item = dict(SPEC["items"][0], options={1: "Strong", 2: "Weak"}, ordinal=True,
                rows={"REG": [24]}, recode={1: [1, 2], 2: [3, 4]})
    spec.write_text(yaml.safe_dump(dict(SPEC, items=[item])))
    build_items(spec, data, out)
    belong = load_items([out])["s_belong"]
    # REG 24 rows: codes 1 (w100), 1 (w300), 2 (w100), 3 (w100) -> strong 500, weak 100
    assert belong.human("CA") == pytest.approx({1: 5 / 6, 2: 1 / 6}, abs=1e-4)
    assert belong.populations["CA"].n == 4


def test_convert_fixed_width(tmp_path):
    from canvals.microdata import convert_fixed_width
    sps = tmp_path / "layout.sps"
    sps.write_text("FILE HANDLE MICRO1 /NAME = 'x.txt'.\nDATA LIST FILE=MICRO1\n/RECID 1 - 3\n    Q1 4 - 4\n"
                   "    WGHT 5 - 10 (2)\n    .\nVARIABLE LABELS\n    Q1 \"Question\"\n    .\n")
    data = tmp_path / "data.txt"
    data.write_text("0012001234\n0021012.50\n")  # second weight has an explicit decimal point
    out = tmp_path / "out.dta"
    assert "2 rows x 3 variables" in convert_fixed_width(sps, data, out)
    df = pd.read_stata(out)
    assert list(df.columns) == ["RECID", "Q1", "WGHT"]
    assert df.Q1.tolist() == [2, 1] and df.WGHT.tolist() == pytest.approx([12.34, 12.5])
