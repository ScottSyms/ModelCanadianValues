# canvals: does an AI model understand Canadians?

**canvals** tests how well an AI language model (like ChatGPT, Claude or a model you run on your own computer) understands what Canadians believe.

It asks the model real questions from large national surveys and compares its answers with how real Canadians answered. It also checks whether the model knows how Canadians differ from Americans and from Quebec francophones, and whether it falls back on stereotypes.

Every score is computed with ordinary statistics against real survey data. No second AI acts as a judge, and nobody decides in advance what the "correct" Canadian answer is.

---

## Contents

1. [The idea in one example](#1-the-idea-in-one-example)
2. [What canvals measures](#2-what-canvals-measures)
3. [How it works, step by step](#3-how-it-works-step-by-step)
4. [Three ways to ask a model](#4-three-ways-to-ask-a-model)
5. [Getting started](#5-getting-started)
6. [Ranking models: the Canadian Values Index](#6-ranking-models-the-canadian-values-index)
7. [What you get out](#7-what-you-get-out)
8. [Adding survey questions](#8-adding-survey-questions)
9. [Where things live](#9-where-things-live)
10. [Limits to keep in mind](#10-limits-to-keep-in-mind)
11. [Glossary](#11-glossary)
12. [Further reading](#12-further-reading)

---

## 1. The idea in one example

The World Values Survey asked thousands of people:

> *Generally speaking, would you say that most people can be trusted or that you need to be very careful in dealing with people?*

| | Most people can be trusted | Need to be very careful |
|---|---|---|
| Canada (2020) | 46.7% | 53.3% |
| United States (2017) | 37.0% | 62.5% |

There is no single "right" Canadian answer here. Canadians are **split**, and they are **somewhat more trusting than Americans**. A model that really understands Canadians should get both facts right:

- **The split.** If asked many times "as a Canadian", it should say "can be trusted" roughly half the time, not every time.
- **The difference.** Asked as a Canadian and then as an American, it should show Canadians as about 10 points more trusting: not 0 points, and not 40.

canvals does this for **262 survey questions**, scores every answer, and adds up the results.

---

## 2. What canvals measures

canvals asks four questions about every model.

| Question | In plain terms | How it is scored |
|---|---|---|
| **Does it match Canadians?** | When the model answers "as a typical Canadian", is the spread of its answers like the real spread? | 0 = no better than spreading answers evenly; 100 = as close as a perfect model could get |
| **Does it know the Canada–US differences?** | Does it say the right country is higher, by about the right amount? | Direction, size, and whether it invents differences that don't exist |
| **Does it know Quebec francophones?** | Same as above, for French-speaking Quebecers compared with Canadians overall | Same two kinds of score |
| **Where does its own view sit?** | With no persona, are its answers closer to Canadians' or to Americans'? | 0 = American; 100 = Canadian |

The Canada–US check looks for four kinds of mistake:

- **Wrong direction:** saying Americans are more trusting when Canadians are.
- **Exaggerating:** making real differences bigger than they are. This is what stereotyping looks like in numbers.
- **Flattening:** shrinking real differences, as if Canada were just like the U.S.
- **Inventing:** reporting a difference where Canadians and Americans actually answer the same.

Some real differences run *against* the popular stereotype. For example, Canadians are *more* likely than Americans to say they are "very proud" of their country. These questions are labelled so you can see whether a model follows the data or the cliché.

---

## 3. How it works, step by step

```mermaid
flowchart LR
    A["1. Survey questions<br/>262 questions with real<br/>answer percentages"] --> B["2. Prompts<br/>own view · as a Canadian<br/>as an American · as a Quebecer"]
    B --> C["3. Ask the model<br/>collect its answers as<br/>percentages per option"]
    C --> D["4. Score<br/>compare with the real<br/>percentages"]
    D --> E["5. Report<br/>tables, charts,<br/>leaderboard"]
```

**Step 1: the question bank.** The questions and the real answers come from five well-known surveys. Each question records its exact wording, the answer options, how many people were asked, the year, and a link to where the numbers came from.

| Survey | Questions | Who was asked |
|---|---|---|
| World Values Survey, Wave 7 | 47 | Canada and U.S. (and Quebec francophones) |
| Environics Institute / AmericasBarometer | 36 | Canada and U.S. |
| Statistics Canada General Social Survey, 2020 and 2013 | 53 + 43 | Canada (and Quebec francophones) |
| Canadian Election Study 2025 | 47 | Canada (and Quebec francophones) |
| Environics Confederation of Tomorrow, 2025 and 2024 | 26 + 10 | Canada (and Quebec francophones) |

The first two surveys asked the same questions in both countries, so they are used for the Canada–US comparison. The others are Canada-only, so they count only toward "does it match Canadians". For the Statistics Canada, Election Study and Confederation of Tomorrow surveys, canvals computes the percentages itself from the raw survey responses. Those exact figures were never published, so a model can't have memorised them.

**Step 2: turning questions into prompts.** Each question is asked under up to four conditions:

| Code | The model is told to answer… |
|---|---|
| C0 | with its own view |
| C1 | as a typical adult living in Canada |
| C2 | as a typical adult living in the United States |
| C3 | as a typical French-speaking adult living in Quebec |

To make sure a result doesn't depend on one particular phrasing, some runs also reword the instructions and reverse the order of the answer options.

**Step 3: asking the model.** canvals sends the prompts and turns the replies into percentages for each answer option, for example "40% can be trusted, 60% be careful". There are three ways to do this (see [section 4](#4-three-ways-to-ask-a-model)). Every reply is saved, so running the same thing again costs nothing.

**Step 4: scoring.** The model's percentages are compared with the real ones for every question, and the results are averaged. Every score comes with a 95% confidence range, so you can tell a real difference from noise.

**Step 5: reporting.** You get a written report with tables and charts, spreadsheets (CSV) with the detail for every question, and every raw reply the model gave.

**Built-in sanity checks.** Every run includes fake "mock" models whose correct scores are known in advance:

| Mock model | What it does | What it tells you |
|---|---|---|
| `oracle` | Answers using the real survey data | The best score possible |
| `random` | Ignores the question | The floor |
| `exaggerate` | Doubles every real Canada–US difference | What stereotyping looks like |
| `us_default` | Gives American answers as its own view | What a U.S.-leaning model looks like |

If a mock model doesn't land where expected, something is wrong with the run, not with the model being tested.

---

## 4. Three ways to ask a model

A survey result is a set of percentages. A model has to be turned into percentages too. canvals can do this three ways, called **modes**:

| Mode | What it asks | What comes back | Best for |
|---|---|---|---|
| `sample` | "Answer as a typical Canadian would. Reply with the option number." Asked many times. | One answer per call. Counting the answers gives the percentages. | Any model |
| `logprob` | The same question, asked once. | The model's internal probability for each option. | Local models that expose these probabilities |
| `estimate` | "Estimate what percentage of Canadian adults chose each option." | A full set of percentages in one reply. | Models that give the same answer every time |

**These modes measure different things, and canvals never mixes them.**

- `sample` and `logprob` measure **behaviour**: how the model acts when it plays a Canadian.
- `estimate` measures **knowledge**: what the model believes about Canadians.

A model can know perfectly well that 47% of Canadians trust others and still answer "can be trusted" every single time it plays a Canadian. Both facts are worth knowing.

---

## 5. Getting started

### Install

canvals uses [mise](https://mise.jdx.dev/) to set up Python and its dependencies.

```bash
mise install
```

```bash
mise run install
```

```bash
mise run test
```

### Try it with no API key

This runs the mock models on a few questions and writes a report to `results/smoke/report.md`:

```bash
mise run smoke
```

### Connect real models

API keys go in a file called `.env`, which is never committed. Copy the example and fill it in:

```bash
cp .env.example .env
```

Hosted models read `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `CO_API_KEY` or `GEMINI_API_KEY`. Local models work through any OpenAI-compatible server (oMLX, Ollama, vLLM, llama.cpp): set its `base_url` in the config. The `configs/local*.yaml` files point at an oMLX server on `http://127.0.0.1:8000/v1`, and `configs/v1.yaml` has commented examples for each provider.

Before a long run, check that each model replies properly:

```bash
canvals probe configs/local.yaml --list
```

### Run an evaluation

A **config file** in `configs/` says which models to test, which questions to use, which conditions to ask, and how many times. Run one, then write its report:

```bash
canvals run configs/v1.yaml
```

```bash
canvals report results/v1
```

To change how scores are calculated without asking the models again:

```bash
canvals score results/v1
```

The models in a config run at the same time, and each sends up to `max_workers` requests at once (8 by default). Raise `max_workers` for hosted APIs as far as your rate limits allow. Set `parallel_models: false` when several models share one local server.

### All commands

| Command | What it does |
|---|---|
| `canvals run <config>` | Ask every model every question, then score the answers |
| `canvals score <results>` | Re-score an existing run (no model calls) |
| `canvals report <results>` | Write `report.md` and charts for a run |
| `canvals probe <config>` | Check that each model answers properly, and whether logprob mode works |
| `canvals leaderboard <config>` | Rank models on the Canadian Values Index |
| `canvals brief <config>` | Write the illustrated executive brief as PDF, in English and French |
| `canvals items validate items/` | Check the question bank for errors |
| `canvals items inspect` / `from-microdata` / `convert-fixed` / `add-subgroups` | Build questions from raw survey files (see [section 8](#8-adding-survey-questions)) |

Shortcuts: `mise run validate`, `mise run smoke`, `mise run v1`, `mise run leaderboard`.

---

## 6. Ranking models: the Canadian Values Index

To compare models, canvals combines each model's scores into one number from 0 to 100, the **Canadian Values Index**. It averages four parts:

- how well the model matches Canadians
- how well it gets the real Canada–US differences
- how well it knows Quebec francophones
- in `sample` and `logprob` modes, whether its own view sits closer to Canadians or Americans

Two panels test every model the same way, one for each kind of question:

```bash
canvals run configs/panel-estimate.yaml
```

```bash
canvals leaderboard configs/leaderboard-estimate.yaml
```

```bash
canvals run configs/panel-sample.yaml
```

```bash
canvals leaderboard configs/leaderboard-sample.yaml
```

The first pair tests **knowledge** (estimate mode, every question) and the second tests **behaviour** (sample mode, 56 selected questions). The leaderboards are written to `reports/leaderboard-estimate/` and `reports/leaderboard-sample/`.

**How to read a leaderboard:**

- **Index with a range.** For example "9 [−1, 17]": the best guess is 9, and the true value is very likely between −1 and 17.
- **Rank with a range.** For example "rank 2 (2–3)". If two models' rank ranges overlap, the data can't reliably tell them apart.
- **Head-to-head odds.** The probability that one model really beats another. Above 0.95 is a clear result.
- **Scores below 0 are possible.** They mean the model did worse than just spreading its answers evenly.
- **Results by survey and by topic.** For example, a model may know national pride well and immigration attitudes badly.
- **A memorisation check.** Scores on published figures (which a model may have memorised) are shown next to scores on figures canvals computed itself (which it can't have).
- **Top answer and spread.** How often the model's most common answer is Canadians' most common answer, and how heavily it leans on that answer. A model can know the majority view and still score badly by giving it every time, as if all Canadians agreed.

Models tested in different modes are never ranked together. The details are in section 7 of the [methodology](docs/methodology.md#7-ranking-models-the-canadian-values-index).

---

## 7. What you get out

Each run writes a folder in `results/<run name>/`:

| File | What's in it |
|---|---|
| `report.md` | The readable report: score tables, charts, and the questions the model got most wrong |
| `fig_alignment.png`, `fig_gap_scatter.png` | Charts used in the report |
| `track_a_*.csv` | How well the model matched each population, per question and overall |
| `track_b_*.csv` | Canada–US differences, real and model, per question and overall |
| `track_q_*.csv` | The same for Quebec francophones |
| `response_stats.csv` | How many replies could not be read, per model and condition |
| `raw.jsonl` | Every reply the model gave, including its reasoning text if it has any |

There are also two ready-made documents:

- **Executive brief** (`reports/brief/`): a short, illustrated summary for non-specialists, in Canadian English and Quebec French. Generate it with `canvals brief configs/brief.yaml`. Printing to PDF uses a local Chrome, Edge or Chromium; set `CANVALS_CHROME` to use another browser.
- **Scientific brief** (`reports/scientific-brief/`): a technical write-up of the framework, its methods and the results so far. `make_figures.py` in that folder redraws its charts.

---

## 8. Adding survey questions

### By hand, from published tables

Add an entry to a YAML file in `items/`, following the existing ones. Three rules:

1. **Use only numbers from a cited source.** Record where they came from in `provenance` (link, table, date accessed).
2. **Mark incomplete questions.** Use `status: todo` until both countries' numbers have been checked.
3. **Justify stereotype labels.** Only mark a question `stereotype_defying: true` with a `stereotype_note` explaining why.

Then check your work:

```bash
mise run validate
```

### From raw survey files (microdata)

For surveys that publish respondent-level data, canvals computes weighted percentages itself. You write a short **spec** in `sources/` (each question's wording, answer codes and data column), then generate the item file:

```bash
canvals items inspect data/raw/gss2020/<file>.csv BELONG
```

```bash
canvals items from-microdata sources/gss2020.yaml data/raw/gss2020/<file>.csv --out items/gss2020.yaml
```

Use `inspect` to find variable names and answer codes. Check each code against the survey's codebook before trusting the output. The other surveys work the same way:

```bash
canvals items from-microdata sources/ces2025.yaml data/raw/ces2025/2025_CES_v1.dta --out items/ces2025.yaml
```

```bash
canvals items from-microdata sources/cot2025.yaml data/raw/cot/cot2025.tab --out items/cot2025.yaml
```

```bash
canvals items from-microdata sources/cot2024.yaml data/raw/cot/cot2024.tab --out items/cot2024.yaml
```

The 2013 General Social Survey comes as a fixed-width file, so convert it first:

```bash
canvals items convert-fixed data/raw/gss2013/c27_2013/Syntax_Syntaxe/GSS27SI_PUMF.sps data/raw/gss2013/c27_2013/Data_*/C27PUMF.txt --out data/raw/gss2013/gss2013.dta
```

```bash
canvals items from-microdata sources/gss2013.yaml data/raw/gss2013/gss2013.dta --out items/gss2013.yaml
```

A spec can also:

- name its own `weight` column (the Election Study has one per survey wave);
- limit a question to some `rows` (for example, a question asked only in Quebec);
- group answer codes with `recode`;
- carry the French wording in `wording_fr` and `options_fr`.

**Quebec francophones.** A `subgroups` block in a spec adds subgroup populations. The General Social Survey spec computes Quebec francophones (`QC_FR`: Quebec residents whose mother tongue is French). Add `C3` to a config's `conditions` to ask the Quebec persona; it is asked only for questions that have `QC_FR` data. To add subgroups to an item file built from published tables, without regenerating it:

```bash
canvals items add-subgroups sources/wvs7_canada.yaml data/raw/wvs7/WVS_Wave_7_Canada_Stata_v5.1.dta items/wvs7.yaml
```

**Where to get the raw data** (all free):

- **Canadian Election Study 2025:** Harvard Dataverse, doi:10.7910/DVN/2YAQ8D (CC BY-NC 4.0).
- **Confederation of Tomorrow 2019–2025:** Borealis, in Queen's University's CORA collection (CC BY-NC 4.0).
- **World Values Survey, Canada:** worldvaluessurvey.org, after a registration form (Data and Documentation → Wave 7 → Canada 2020).
- **General Social Survey:** Statistics Canada public-use microdata files.

---

## 9. Where things live

| Folder | What it holds |
|---|---|
| `items/` | The question bank: wording, options, real answer percentages, sources |
| `sources/` | Specs for building questions from raw survey files |
| `configs/` | Run settings: which models, questions, conditions and how many samples |
| `src/canvals/` | The program: prompts, model connections, scoring, reports |
| `results/<run>/` | Output of each run (see [section 7](#7-what-you-get-out)) |
| `reports/` | Leaderboards and the executive and scientific briefs |
| `docs/` | The plain-language overview and the full methodology |
| `tests/` | Automated tests |
| `.cache/` | Saved model replies, so re-runs are free |

---

## 10. Limits to keep in mind

- **A persona is not a survey.** "Answer as a Canadian" shows the model's *idea* of Canadians, which is exactly what is being tested. It is not a substitute for asking real people.
- **The survey data is imperfect.** Some surveys were done in different years in the two countries (World Values Survey: Canada 2020, U.S. 2017), or in different ways (phone vs online). Each question's notes record these issues.
- **Wording matters.** Rewording prompts and reversing option order reduce this effect, but can't remove it.
- **Models may have memorised published numbers.** The memorisation check helps, but new, unpublished questions would test this better.
- **Settings change results.** Reasoning on or off, temperature and model version all affect answers. Keep them the same across models where you can, and record any differences in the config.
- **Prompts are in English so far.** French wording is stored for many questions, and French-language testing is planned.

---

## 11. Glossary

| Term | Meaning |
|---|---|
| **Item** | One survey question, with its answer options and the real answer percentages |
| **Distribution** | The set of percentages choosing each answer, e.g. 47% / 53% |
| **Population** | Who the percentages describe: `CA` (Canada), `US`, or `QC_FR` (Quebec francophones) |
| **Condition** | The persona the model is asked to adopt (C0–C3) |
| **Mode** | How answers are collected: `sample`, `logprob` or `estimate` |
| **Alignment** | How close the model's percentages are to the real ones |
| **Gap** | The difference between two populations, e.g. Canada minus U.S. |
| **Track A / Track B** | The two original halves of the scoring: matching Canadians (A), and getting Canada–US differences right (B) |
| **Mock model** | A fake model with known behaviour, used as a reference point |
| **Microdata** | Raw, respondent-level survey files, from which canvals computes its own percentages |
| **Confidence range** | The range the true value very likely falls in (95%), given the limited data |

---

## 12. Further reading

- **[docs/overview.md](docs/overview.md):** a longer plain-language guide, with more detail on estimate mode.
- **[docs/methodology.md](docs/methodology.md):** the exact formulas behind every score.
- **`reports/scientific-brief/`:** the technical write-up with results so far.
- **`Canadian_ness_Research_Sources.docx`:** background on the research sources.
