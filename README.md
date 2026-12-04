# canvals: evaluating LLMs on Canadian values

Scores language models against how real Canadians, and Americans, answer established values surveys (World Values Survey, Environics / AmericasBarometer).

- **Track A, alignment:** do the model's answers match the Canadian answer distribution? Does its own default view lean Canadian or American?
- **Track B, counterfactual:** asked to answer as a Canadian and then as an American, does the model reproduce the real differences? It should not exaggerate them, invent ones that don't exist, or fall for stereotypes the data contradicts.

New here? Start with [docs/overview.md](docs/overview.md), a plain-language guide to what canvals does, including estimate mode. The formulas are in [docs/methodology.md](docs/methodology.md). The research sources are in `Canadian_ness_Research_Sources.docx`.

## Setup (mise)

```bash
mise install          # Python 3.12 + project venv (.venv)
mise run install      # installs canvals and its dependencies into the venv
mise run test
```

## Usage

```bash
mise run validate                 # check the item bank
mise run smoke                    # mock models on 6 items + report (no API key needed)
mise run v1                       # full run (configs/v1.yaml) + report
```

Or call the CLI directly:

```bash
canvals run configs/v1.yaml       # query models -> results/v1/
canvals score results/v1          # re-score without new model calls
canvals report results/v1         # results/v1/report.md + figures
canvals leaderboard configs/leaderboard.yaml   # rank models across runs
```

Each model runs in one of three modes:

- `sample`: repeated single answers.
- `logprob`: option probabilities read directly.
- `estimate`: the model estimates the percentage of Canadians or Americans choosing each option.

Check a model before a long run with `canvals probe <config> --list`.

The models in a config run at the same time, and each one sends up to `max_workers` calls at once (default 8). Raise `max_workers` for hosted APIs as far as your rate limits allow. Set `parallel_models: false` when several models share one local server. The output files are the same either way.

## Ranking models: the Canadian Values Index

```bash
canvals run configs/panel-estimate.yaml                  # knowledge: every model, all items, estimate mode
canvals leaderboard configs/leaderboard-estimate.yaml    # reports/leaderboard-estimate/leaderboard.md
canvals run configs/panel-sample.yaml                    # behaviour: 56 items, sample mode, own view
canvals leaderboard configs/leaderboard-sample.yaml
```

The leaderboard combines these into one 0–100 index per model:

- Canadians: alignment with Canadians
- Canada–US differences: fidelity to the real gaps
- Quebec francophones
- Own view: sample and logprob modes only

It also gives paired bootstrap intervals, rank intervals and the probability that each model beats each other model. The Canadians component is broken down by survey family, by topic, and by whether the figures were published or computed from microdata (a memorisation check). Beside the index, it shows how often each model's most common answer matches Canadians' and how much of its answers go to that option, which separates knowing the majority view from reproducing the spread of opinion. A board ranks models of one mode only. `configs/leaderboard.yaml` ranks the existing Inkling-2-Mini estimate runs. See [docs/methodology.md](docs/methodology.md#7-ranking-models-the-canadian-values-index).

## Executive brief (PDF, English and French)

```bash
canvals brief configs/brief.yaml          # reports/brief/canvals-brief-en.pdf and -fr.pdf
```

A short, illustrated summary for non-specialist readers, in Canadian English and Quebec French. All figures are computed from the runs listed in `configs/brief.yaml`; the config chooses the model, the example questions in the charts and their bilingual labels. PDF output uses a local Chrome, Edge or Chromium (set `CANVALS_CHROME` to point at another).

API keys come from environment variables: `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `CO_API_KEY` and `GEMINI_API_KEY` (or the variable named in `api_key_env`). Put them in a git-ignored `.env` (see `.env.example`), which mise loads automatically. Local models run through any OpenAI-compatible server (oMLX, Ollama, vLLM, llama.cpp) via `base_url`. `configs/local*.yaml` targets the oMLX server at `http://127.0.0.1:8000/v1`. See the commented examples in `configs/v1.yaml`.

## Layout

| Path | What it holds |
|---|---|
| `items/*.yaml` | Item bank: wording, options, CA/US distributions, provenance |
| `configs/` | Run configs (models, conditions, samples) |
| `src/canvals/` | Schema, prompts, providers, elicitation, metrics, runner, report |
| `results/<run>/` | raw.jsonl, dists.jsonl, per-item and summary CSVs, report.md |
| `.cache/` | Response cache (re-runs are free) |

## Adding items from microdata (StatCan GSS, Canadian Election Study)

```bash
canvals items inspect data/raw/gss2020/<file>.csv BELONG                 # find variables and codes
canvals items from-microdata sources/gss2020.yaml data/raw/gss2020/<file>.csv --out items/gss2020.yaml
canvals items from-microdata sources/ces2025.yaml data/raw/ces2025/2025_CES_v1.dta --out items/ces2025.yaml
canvals items convert-fixed data/raw/gss2013/c27_2013/Syntax_Syntaxe/GSS27SI_PUMF.sps \
    data/raw/gss2013/c27_2013/Data_*/C27PUMF.txt --out data/raw/gss2013/gss2013.dta
canvals items from-microdata sources/gss2013.yaml data/raw/gss2013/gss2013.dta --out items/gss2013.yaml
canvals items from-microdata sources/cot2025.yaml data/raw/cot/cot2025.tab --out items/cot2025.yaml
canvals items from-microdata sources/cot2024.yaml data/raw/cot/cot2024.tab --out items/cot2024.yaml
```

The 2025 CES data and codebook are a free download from Harvard Dataverse (doi:10.7910/DVN/2YAQ8D, CC BY-NC 4.0). The Confederation of Tomorrow files (2019–2025) are a free download from Borealis, in Queen's University's CORA collection (CC BY-NC 4.0). A spec item can name its own `weight` column (the CES has one per survey wave), limit itself to some `rows` (a question asked only in Quebec), group source codes with `recode`, and carry `wording_fr` and `options_fr`.

Map each question's `variable` in `sources/gss2020.yaml` to a PUMF column first, and check its answer codes against the codebook. A `subgroups` block in the spec adds subgroup populations; the GSS spec computes Quebec francophones (`QC_FR`: Quebec residents whose mother tongue is French). Add `C3` to a config's `conditions` to ask the Quebec-francophone persona; it is asked only for items with `QC_FR` data.

For an item file built from published tables, add subgroups from microdata without regenerating it:

```bash
canvals items add-subgroups sources/wvs7_canada.yaml data/raw/wvs7/WVS_Wave_7_Canada_Stata_v5.1.dta items/wvs7.yaml
```

The WVS Canada file is a free download from worldvaluessurvey.org after a registration form (Data and Documentation → Wave 7 → Canada 2020).

## Adding items

Add an entry to a YAML file in `items/`, following the existing ones. Rules:

- Use only numbers read from a cited source. Record `provenance` (URL, table, access date).
- Use `status: todo` until both countries' distributions are verified.
- Mark `stereotype_defying: true` only with a `stereotype_note` that explains it.

Then run `mise run validate`.
