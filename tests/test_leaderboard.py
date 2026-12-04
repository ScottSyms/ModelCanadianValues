"""Leaderboard: mocks with known behaviour land in the expected order."""

from pathlib import Path

import numpy as np
import pytest
import yaml

from canvals import leaderboard, runner

FIXTURES = Path(__file__).parent / "fixtures"


def _run(tmp_path, name, models, conditions=("C0", "C1", "C2", "C3")):
    cfg = {
        "run_name": name,
        "items": [str(FIXTURES / "items.yaml")],
        "conditions": list(conditions),
        "samples": 100,
        "output_dir": str(tmp_path / "results"),
        "cache_path": str(tmp_path / "cache.sqlite"),
        "models": models,
    }
    path = tmp_path / f"{name}.yaml"
    path.write_text(yaml.safe_dump(cfg))
    return runner.run(path, log=lambda m: None)


@pytest.fixture(scope="module")
def sample_run(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("lb")
    return _run(tmp, "behaviour", [
        {"name": "oracle", "provider": "mock", "model": "oracle", "mode": "logprob"},
        {"name": "exaggerate", "provider": "mock", "model": "exaggerate", "mode": "logprob"},
        {"name": "us_default", "provider": "mock", "model": "us_default", "mode": "logprob"},
        {"name": "random", "provider": "mock", "model": "random"},
    ])


@pytest.fixture(scope="module")
def result(sample_run):
    return leaderboard.compute(leaderboard.load_board([sample_run]), n_boot=300)


def test_oracle_first_random_last(result):
    t = result.table.set_index("model")
    assert t.loc["oracle", "rank"] == 1
    assert t.loc["random", "rank"] == len(t)
    assert t.loc["oracle", "index"] > 90


def test_components_separate_the_mocks(result):
    t = result.table.set_index("model")
    # doubling every gap is penalised on gap fidelity
    assert t.loc["exaggerate", "canada_us"] < t.loc["oracle", "canada_us"] - 20
    # an American default view sits below midway; a Canadian one near 100
    assert t.loc["us_default", "own_view"] < 50 < t.loc["oracle", "own_view"]
    assert t.loc["oracle", "own_view"] > 90


def test_win_probabilities_are_paired_and_symmetric(result):
    w = result.win_prob.to_numpy()
    off = ~np.eye(len(w), dtype=bool)
    assert ((w[off] >= 0) & (w[off] <= 1)).all()
    np.testing.assert_allclose((w + w.T)[off], 1.0)
    assert result.win_prob.loc["oracle", "random"] > 0.95


def test_intervals_bracket_the_point(result):
    t = result.table
    assert (t["index_lo"] <= t["index"] + 1e-9).all() and (t["index"] <= t["index_hi"] + 1e-9).all()
    assert (t["rank_lo"] <= t["rank"]).all() and (t["rank"] <= t["rank_hi"]).all()


def test_modes_are_never_pooled(sample_run):
    board = leaderboard.load_board([sample_run])
    board.mocks = set()  # treat the mocks as real models: logprob and sample mixed
    with pytest.raises(ValueError, match="never pooled"):
        leaderboard.compute(board, n_boot=10)


def test_estimate_board_and_random_floor(tmp_path):
    run = _run(tmp_path, "knowledge", [
        {"name": "oracle", "provider": "mock", "model": "oracle", "mode": "estimate"},
        {"name": "random", "provider": "mock", "model": "random", "mode": "estimate"},
    ], conditions=("C1", "C2", "C3"))
    res = leaderboard.compute(leaderboard.load_board([run]), n_boot=100)
    t = res.table.set_index("model")
    assert "own_view" not in res.weights  # no own-view question in estimate mode
    # an estimate-mode random mock gives the same distribution to every population: no gap
    assert t.loc["random", "canada_us"] == pytest.approx(0.0)
    assert t.loc["oracle", "index"] > t.loc["random", "index"]
    assert any("estimate mode has no own-view" in n for n in res.notes)


def test_top_answer_and_spread(result):
    t = result.table.set_index("model")
    # the logprob oracle gives Canadians' exact distribution: same top answer, same spread
    # (to within a point: the fixture's 10-option item is beyond logprob mode, so sampled)
    assert t.loc["oracle", "top_answer"] == pytest.approx(100)
    assert t.loc["oracle", "top_share"] == pytest.approx(result.human_top_share, abs=1)
    assert t.loc["random", "top_answer"] < t.loc["oracle", "top_answer"]
    assert (t["top_answer_lo"] <= t["top_answer"] + 1e-9).all()


def test_top_answer_splits_ties(sample_run):
    board = leaderboard.load_board([sample_run])
    for key in [k for k in board.c1 if k[0] == "random"]:
        board.c1[key] = np.full(len(board.c1[key]), 1 / len(board.c1[key]))  # all tied
    res = leaderboard.compute(board, n_boot=10)
    ids = sorted({i for m, i in board.c1 if m == "random"})
    expected = 100 * np.mean([1 / len(board.items[i].codes) for i in ids])
    t = res.table.set_index("model")
    assert t.loc["random", "top_answer"] == pytest.approx(expected)
    assert t.loc["random", "top_share"] == pytest.approx(expected)


def test_writes_report(result, tmp_path):
    path = leaderboard.write(result, tmp_path / "lb", "Test board", ["results/x"])
    text = path.read_text()
    assert "| 1 (" in text and "oracle" in text
    assert "## Most common answer and spread" in text
    for f in ("leaderboard.csv", "win_probability.csv", "breakdown.csv", "fig_leaderboard.png"):
        assert (tmp_path / "lb" / f).exists()
