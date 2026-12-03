"""Executive brief: figures and bilingual HTML from a mock run (PDF printing not tested)."""

from pathlib import Path

import yaml

from canvals import runner
from canvals.brief import compute, num, pct, render_html

FIXTURES = Path(__file__).parent / "fixtures"


def test_number_formats():
    assert pct(0.493, "en") == "49%" and pct(0.493, "fr") == "49 %"
    assert pct(-0.38, "en") == "−38%"
    assert num(0.53, "fr") == "0,53"


def test_brief_html_both_languages(tmp_path):
    cfg = {
        "run_name": "brief",
        "items": [str(FIXTURES / "items.yaml")],
        "conditions": ["C1", "C2", "C3"],
        "samples": 50,
        "output_dir": str(tmp_path / "results"),
        "cache_path": str(tmp_path / "cache.sqlite"),
        "models": [
            {"name": "oracle_est", "provider": "mock", "model": "oracle", "mode": "estimate"},
            {"name": "random", "provider": "mock", "model": "random"},
        ],
    }
    path = tmp_path / "cfg.yaml"
    path.write_text(yaml.safe_dump(cfg))
    run = runner.run(path, log=lambda m: None)
    label = {"en": "Example", "fr": "Exemple"}
    brief_cfg = {
        "model": "oracle_est", "reference_model": "random", "runs": [str(run)],
        "title": {"en": "Title", "fr": "Titre"}, "subtitle": {"en": "Sub", "fr": "Sous"},
        "model_label": {"en": "Oracle, a mock", "fr": "Oracle, un faux modèle"},
        "mode_label": {"en": "Estimates", "fr": "Estimations"},
        "canada_us_examples": [{"item": "t_large", "share": [1], "label": label}],
        "quebec_examples": [{"item": "t_large", "share": [1], "label": label}],
    }
    b = compute(brief_cfg)
    assert b.match["all"][0] > 0.95  # the oracle matches the human data
    assert b.canada_us[0].model["C1"] - b.canada_us[0].model["C2"] == \
        b.canada_us[0].human["CA"] - b.canada_us[0].human["US"]
    en, fr = render_html(b, "en"), render_html(b, "fr")
    assert "Executive summary" in en and 'lang="en-CA"' in en
    assert "Sommaire exécutif" in fr and 'lang="fr-CA"' in fr
    assert "Exemple" in fr and "<svg" in fr
