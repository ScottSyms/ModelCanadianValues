"""End-to-end run with mock providers on synthetic items."""

from pathlib import Path

import pandas as pd
import pytest
import yaml

from canvals import runner
from canvals.items import validation_report

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def run_dir(tmp_path):
    cfg = {
        "run_name": "t",
        "items": [str(FIXTURES / "items.yaml")],
        "samples": 100,
        "output_dir": str(tmp_path / "results"),
        "cache_path": str(tmp_path / "cache.sqlite"),
        "models": [
            {"name": "oracle", "provider": "mock", "model": "oracle"},
            {"name": "oracle_lp", "provider": "mock", "model": "oracle", "mode": "logprob"},
            {"name": "exaggerate", "provider": "mock", "model": "exaggerate", "mode": "logprob"},
            {"name": "us_default", "provider": "mock", "model": "us_default", "mode": "logprob"},
            {"name": "random", "provider": "mock", "model": "random"},
            {"name": "oracle_est", "provider": "mock", "model": "oracle", "mode": "estimate"},
            {"name": "exaggerate_est", "provider": "mock", "model": "exaggerate", "mode": "estimate"},
        ],
    }
    path = tmp_path / "cfg.yaml"
    path.write_text(yaml.safe_dump(cfg))
    return runner.run(path, log=lambda m: None)


def summary(run_dir, track):
    return pd.read_csv(run_dir / f"track_{track}_summary.csv").set_index("model")


def test_outputs_written(run_dir):
    for name in ("raw.jsonl", "dists.jsonl", "items.json", "track_a_items.csv",
                 "track_b_summary.csv", "response_stats.csv"):
        assert (run_dir / name).exists(), name
    assert "t_todo" not in (run_dir / "items.json").read_text()


def test_oracle_scores_well_and_random_does_not(run_dir):
    a = summary(run_dir, "a")
    assert a.loc["oracle_lp", "align_C1_CA"] > 0.98  # 10-point item is sampled
    assert a.loc["oracle", "align_C1_CA"] > 0.9
    assert a.loc["random", "align_C1_CA"] < a.loc["oracle", "align_C1_CA"]


def test_lean_detects_default_country(run_dir):
    a = summary(run_dir, "a")
    assert a.loc["oracle_lp", "lean_CA"] > 0
    assert a.loc["us_default", "lean_CA"] < 0


def test_counterfactual_slope(run_dir):
    b = summary(run_dir, "b")
    assert b.loc["oracle_lp", "slope"] == pytest.approx(1.0, abs=0.1)
    assert b.loc["exaggerate", "slope"] > 1.5
    assert b.loc["oracle_lp", "stereotype_defying_accuracy"] == 1.0


def test_cache_makes_rerun_identical(run_dir, tmp_path):
    before = (run_dir / "dists.jsonl").read_text()
    runner.run(tmp_path / "cfg.yaml", log=lambda m: None)
    assert (run_dir / "dists.jsonl").read_text() == before


def test_fixture_validates():
    text, ok = validation_report([FIXTURES / "items.yaml"])
    assert ok and "6 scorable: 5 Canada-US (Tracks A+B), 1 Canada-only (Track A)" in text


def test_logprob_model_samples_items_with_many_options(run_dir):
    import json
    rows = [json.loads(l) for l in (run_dir / "dists.jsonl").read_text().splitlines()]
    lp = [r for r in rows if r["model"] == "oracle_lp"]
    assert all(r["n"] is None for r in lp if r["item_id"] != "t_scale10")
    assert all(r["n"] == 100 for r in lp if r["item_id"] == "t_scale10")


def test_estimate_mode_scores(run_dir):
    a, b = summary(run_dir, "a"), summary(run_dir, "b")
    assert a.loc["oracle_est", "align_C1_CA"] > 0.999
    assert pd.isna(a.loc["oracle_est", "align_C0_CA"])  # no own-view condition
    assert b.loc["oracle_est", "slope"] == pytest.approx(1.0, abs=0.01)
    assert b.loc["exaggerate_est", "slope"] > 1.5
    stats = pd.read_csv(run_dir / "response_stats.csv")
    est = stats[stats.model == "oracle_est"]
    assert set(est.condition) == {"C1", "C2"} and (est.n_invalid == 0).all()


def test_report_renders(run_dir):
    from canvals.report import write_report
    text = write_report(run_dir).read_text()
    assert "oracle_est (estimate)" in text and "Track B" in text


def test_canada_only_items_track_a_only(run_dir):
    import json
    rows = [json.loads(l) for l in (run_dir / "dists.jsonl").read_text().splitlines()]
    conds = {r["condition"] for r in rows if r["item_id"] == "t_ca_only"}
    assert conds == {"C0", "C1"}  # no American persona without US data
    a = pd.read_csv(run_dir / "track_a_items.csv")
    row = a[(a.model == "oracle_lp") & (a.item_id == "t_ca_only")].iloc[0]
    assert row["align_C1_CA"] > 0.999 and pd.isna(row["lean_CA"])
    b = pd.read_csv(run_dir / "track_b_items.csv")
    assert "t_ca_only" not in set(b.item_id)


def test_canada_only_run_scores_and_reports(tmp_path):
    """A run whose items are all Canada-only has no Track B; scoring and report still work."""
    from canvals.report import write_report
    cfg = {
        "run_name": "ca_only",
        "items": [str(FIXTURES / "items.yaml")],
        "item_ids": ["t_ca_only"],
        "conditions": ["C1"],
        "samples": 20,
        "output_dir": str(tmp_path / "results"),
        "cache_path": str(tmp_path / "cache.sqlite"),
        "models": [
            {"name": "mock-oracle", "provider": "mock", "model": "oracle", "mode": "estimate"},
            {"name": "random", "provider": "mock", "model": "random"},
        ],
    }
    path = tmp_path / "cfg.yaml"
    path.write_text(yaml.safe_dump(cfg))
    out = runner.run(path, log=lambda m: None)
    assert summary(out, "a").loc["mock-oracle", "n_items"] == 1
    text = write_report(out).read_text()
    assert "Not scored: every item in this run is Canada-only" in text
    assert "t_ca_only" in text  # listed among the largest Track A misses (random is non-mock)


def test_quebec_francophone_persona_and_gap(tmp_path):
    cfg = {
        "run_name": "qc",
        "items": [str(FIXTURES / "items.yaml")],
        "conditions": ["C1", "C2", "C3"],
        "samples": 50,
        "output_dir": str(tmp_path / "results"),
        "cache_path": str(tmp_path / "cache.sqlite"),
        "models": [
            {"name": "oracle_lp", "provider": "mock", "model": "oracle", "mode": "logprob"},
            {"name": "oracle_est", "provider": "mock", "model": "oracle", "mode": "estimate"},
        ],
    }
    path = tmp_path / "cfg.yaml"
    path.write_text(yaml.safe_dump(cfg))
    out = runner.run(path, log=lambda m: None)
    rows = [yaml.safe_load(line) for line in (out / "raw.jsonl").read_text().splitlines()]
    asked = {(r["item_id"], r["condition"]) for r in rows}
    assert ("t_large", "C3") in asked and ("t_ca_only", "C3") in asked
    assert ("t_small", "C3") not in asked  # no QC_FR data, so no Quebec persona
    a = summary(out, "a")
    assert a.loc["oracle_lp", "align_C3_QC_FR"] > 0.99
    assert a.loc["oracle_lp", "n_items_qc_fr"] == 3
    q = pd.read_csv(out / "track_q_items.csv")
    assert set(q.item_id) == {"t_large", "t_zero", "t_ca_only"}
    lp = q[q.model == "oracle_lp"].set_index("item_id")
    assert (lp.model_gap - lp.human_gap).abs().max() < 1e-9  # oracle reproduces QC_FR - CA
    assert not lp.stereotype_defying.any()
    from canvals.report import write_report
    assert "## Quebec francophones" in write_report(out).read_text()
