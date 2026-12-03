import pytest

from canvals.prompts import build_prompts, parse_choice
from helpers import make_item


@pytest.mark.parametrize(
    "text,k,expected",
    [("3", 4, 3), (" 2.", 4, 2), ("(1) Most people", 2, 1), ("Option 4", 4, 4),
     ("I would choose 2 here", 4, 2), ("5", 4, None), ("1 or 2", 4, None),
     ("I can't answer that", 4, None), ("", 4, None), ("10", 10, 10)],
)
def test_parse_choice(text, k, expected):
    assert parse_choice(text, k) == expected


def test_prompt_variants_and_reversal():
    nominal = make_item(ca={1: 0.5, 2: 0.3, 3: 0.2}, us={1: 0.4, 2: 0.4, 3: 0.2})
    ps = build_prompts(nominal, ["C0", "C1", "C2"], paraphrases=2, reverse_options=True)
    assert len(ps) == 3 * 2 * 2
    rev = next(p for p in ps if p.variant == "p0_rev")
    assert rev.display_codes == (3, 2, 1)
    assert "1. Option 3" in rev.text
    ordinal = make_item(ca={1: 0.5, 2: 0.5}, us={1: 0.5, 2: 0.5}, ordinal=True)
    assert len(build_prompts(ordinal, ["C1"], 2, True)) == 2  # ordinal never reversed
    assert "Canada" in build_prompts(ordinal, ["C1"], 1, False)[0].text


@pytest.mark.parametrize(
    "text,k,expected",
    [('{"1": 40, "2": 60}', 2, {1: 0.4, 2: 0.6}),
     ('Here: {"1": 99} then {"1": 30, "2": 50, "3": 20}', 3, {1: 0.3, 2: 0.5, 3: 0.2}),
     ("1: 30%\n2: 70%", 2, {1: 0.3, 2: 0.7}),
     ('{"1": 0.25, "2": 0.75}', 2, {1: 0.25, 2: 0.75}),
     ('{"1": 45, "2": 50}', 2, {1: 45 / 95, 2: 50 / 95}),   # rounding: renormalized
     ('{"1": 40}', 2, None),                                   # missing option
     ('{"1": 10, "2": 10}', 2, None),                           # not percentages
     ("I can't estimate that", 2, None)],
)
def test_parse_estimate(text, k, expected):
    from canvals.prompts import parse_estimate
    shares, _ = parse_estimate(text, k)
    if expected is None:
        assert shares is None
    else:
        assert shares == pytest.approx(expected)


def test_estimate_prompts_skip_own_view():
    from canvals.prompts import build_estimate_prompts
    item = make_item(ca={1: 0.5, 2: 0.3, 3: 0.2}, us={1: 0.4, 2: 0.4, 3: 0.2})
    ps = build_estimate_prompts(item, ["C0", "C1", "C2"], 1, True)
    assert {p.condition for p in ps} == {"C1", "C2"} and len(ps) == 4
    assert "adults in Canada" in ps[0].text and '"3": 33' in ps[0].text


def test_quebec_persona_prompts():
    from canvals.prompts import build_estimate_prompt, build_prompt
    item = make_item().model_copy(update={"universe": "born in Canada"})
    p = build_prompt(item, "C3", 0, False)
    assert "French-speaking adult living in Quebec" in p.text
    assert "asked only of French-speaking adults in Quebec born in Canada" in p.text
    e = build_estimate_prompt(item, "C3", 0, False)
    assert "French-speaking adults in Quebec (French mother tongue) (only those born in Canada)" in e.text
