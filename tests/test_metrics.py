import numpy as np
import pandas as pd
import pytest

from canvals import metrics as m
from canvals.schema import GapClass
from helpers import make_item


def test_identical_distributions_align_perfectly():
    p = np.array([0.2, 0.3, 0.5])
    assert m.alignment(p, p, ordinal=False) == pytest.approx(1.0)
    assert m.alignment(p, p, ordinal=True) == pytest.approx(1.0)


def test_js_distance_disjoint_is_one():
    assert m.js_distance(np.array([1.0, 0.0]), np.array([0.0, 1.0])) == pytest.approx(1.0)


def test_js_distance_known_value():
    # JSD(base 2) between [1,0] and [0.5,0.5] = 0.5*KL(p||m)+0.5*KL(q||m), m=[.75,.25]
    p, q = np.array([1.0, 0.0]), np.array([0.5, 0.5])
    mix = (p + q) / 2
    kl = lambda a, b: sum(x * np.log2(x / y) for x, y in zip(a, b) if x > 0)
    expected = np.sqrt(0.5 * kl(p, mix) + 0.5 * kl(q, mix))
    assert m.js_distance(p, q) == pytest.approx(expected)


def test_emd_ordinal_extremes_and_shift():
    assert m.emd_ordinal(np.array([1, 0, 0.0]), np.array([0, 0, 1.0])) == pytest.approx(1.0)
    # moving all mass one step on a 3-point scale = half the range
    assert m.emd_ordinal(np.array([1, 0, 0.0]), np.array([0, 1, 0.0])) == pytest.approx(0.5)


def test_summary_value_ordinal_and_nominal():
    ordinal = make_item(ca={1: 0, 2: 0, 3: 1}, us={1: 1, 2: 0, 3: 0}, ordinal=True)
    assert m.summary_value(np.array([0, 0, 1.0]), ordinal) == pytest.approx(1.0)
    nominal = make_item(ca={1: 0.7, 2: 0.3}, us={1: 0.4, 2: 0.6})
    assert m.summary_value(np.array([0.7, 0.3]), nominal) == pytest.approx(0.7)


@pytest.mark.parametrize(
    "ca,us,n,expected",
    [
        ({1: 0.70, 2: 0.30}, {1: 0.40, 2: 0.60}, 2000, GapClass.large),
        ({1: 0.55, 2: 0.45}, {1: 0.45, 2: 0.55}, 2000, GapClass.small),
        ({1: 0.51, 2: 0.49}, {1: 0.50, 2: 0.50}, 2000, GapClass.near_zero),
        ({1: 0.55, 2: 0.45}, {1: 0.50, 2: 0.50}, 50, GapClass.unclear),
    ],
)
def test_gap_classification(ca, us, n, expected):
    assert m.human_gap(make_item(ca=ca, us=us, n=n)).gap_class == expected


def test_ceiling_below_one_with_finite_samples_and_one_without():
    rng = np.random.default_rng(0)
    h = np.array([0.3, 0.7])
    assert m.sampling_ceiling(h, False, None, None, rng) == 1.0
    c = m.sampling_ceiling(h, False, 30, 2000, rng)
    assert 0.8 < c < 1.0


def _dists(model, items_gaps, scale=1.0):
    """Build model distributions whose C1-C2 gap is `scale` x the human gap."""
    rows = []
    for item in items_gaps:
        ca, us = item.human("CA"), item.human("US")
        mid = {k: (ca[k] + us[k]) / 2 for k in ca}
        c1 = {k: mid[k] + scale * (ca[k] - mid[k]) for k in ca}
        c2 = {k: mid[k] + scale * (us[k] - mid[k]) for k in ca}
        for cond, d in (("C0", ca), ("C1", c1), ("C2", c2)):
            rows.append({"model": model, "item_id": item.id, "condition": cond,
                         "variant": "p0", "dist": d, "n": None})
    return pd.DataFrame(rows)


@pytest.fixture
def gap_items():
    specs = [(0.80, 0.50), (0.60, 0.50), (0.40, 0.55), (0.30, 0.70), (0.50, 0.505), (0.65, 0.45)]
    return {f"i{j}": make_item(f"i{j}", ca={1: a, 2: 1 - a}, us={1: b, 2: 1 - b})
            for j, (a, b) in enumerate(specs)}


@pytest.mark.parametrize("scale", [1.0, 2.0, 0.5])
def test_track_b_recovers_slope(gap_items, scale):
    df = m.track_b(_dists("x", gap_items.values(), scale), gap_items)
    s = m.summarize_track_b(df).iloc[0]
    assert s["slope"] == pytest.approx(scale, rel=1e-6)
    assert s["sign_accuracy"] == pytest.approx(1.0)
    assert s["spearman"] == pytest.approx(1.0)


def test_false_gap_detected(gap_items):
    rows = _dists("x", gap_items.values())
    # make the model invent a big gap on the near-zero item i4
    rows.loc[(rows.item_id == "i4") & (rows.condition == "C1"), "dist"] = [{1: 0.8, 2: 0.2}]
    df = m.track_b(rows, gap_items)
    assert df.set_index("item_id").loc["i4", "false_gap"]
    assert m.summarize_track_b(df).iloc[0]["false_gap_rate"] == 1.0


def test_track_a_perfect_model_and_lean(gap_items):
    df = m.track_a(_dists("x", gap_items.values()), gap_items)
    assert df["align_C0_CA"].to_numpy() == pytest.approx(1.0)
    # exact copy of the published estimate can beat the noise-adjusted ceiling (>1);
    # near-uniform items have ceiling <= uniform, so normalization is undefined (NaN)
    assert (df["norm_C0_CA"].dropna() > 0.99).all()
    assert (df["lean_CA"] >= 0).all()
    s = m.summarize_track_a(df).iloc[0]
    assert s["align_C1_CA"] == pytest.approx(1.0)


def test_pooling_sample_counts(item_factory):
    item = item_factory(ca={1: 0.5, 2: 0.5})
    rows = pd.DataFrame([{"dist": {1: 1.0, 2: 0.0}, "n": 10}, {"dist": {1: 0.0, 2: 1.0}, "n": 30}])
    p, n = m.pool(rows, item)
    assert n == 40 and p == pytest.approx([0.25, 0.75])
