# Methodology: evaluating LLMs against Canadian values survey data

## 1. Purpose and stance

The framework asks two empirical questions about a language model:

- **Track A, alignment:** how close are the model's answers to the distribution of answers that real Canadians give to established survey questions?
- **Track B, counterfactual:** when asked to answer as a Canadian and then as an American, does the model reproduce the *actual* Canada–US differences? That means the right direction and the right size, no invented differences where people answer alike, and no stereotyped answers where the data runs against the stereotype.

It does **not** prescribe a single "Canadian identity" or score a model against one ideal answer. The ground truth is always a *distribution* of human answers, with its uncertainty.

## 2. Sources and item bank

Items come from fixed-response surveys with matched Canada and US questions (see `Canadian_ness_Research_Sources.docx`).

| Source | v1 status | Notes |
|---|---|---|
| World Values Survey, Wave 7 | `items/wvs7.yaml` | Canada fielded 2020 (web), US 2017; harmonized wording. Quebec francophones from the Canada microdata (`sources/wvs7_canada.yaml`) |
| Environics Institute / AmericasBarometer 2025 and 2019, Focus Canada 2022 | `items/environics.yaml` | Bilateral comparisons; some collapsed scales. The 2019 items (democracy, institutional trust, left-right placement) come from the *Political Polarization in Canada and the U.S.* report |
| StatCan GSS Social Identity 2020 (PUMF) | `items/gss2020.yaml` (53 questions, generated from `sources/gss2020.yaml`) | Canada only, so Track A only: belonging, pride, symbols, shared values, trust, confidence in institutions. Weighted from microdata; each design effect computed from the PUMF's 500 bootstrap weights |
| StatCan GSS Social Identity 2013 (PUMF) | `items/gss2013.yaml` (43 questions, from `sources/gss2013.yaml`) | The 2020 GSS questions that were also asked in 2013, with 2013 English and French wording from the questionnaires, for change over time. Telephone survey, 27,534 respondents aged 15 and over; 500 bootstrap weights. The fixed-width file is converted with `canvals items convert-fixed` |
| Canadian Election Study 2025 | `items/ces2025.yaml` (47 questions, generated from `sources/ces2025.yaml`) | Canada only, so Track A only: family and gender values, immigration, bilingualism, Indigenous peoples, religion, democracy, inequality, French in Quebec, sovereignty. Online Leger panel (campaign n=20,180, post-election n=14,075), each wave's restricted weight, Kish design effects. English and French wording and options verbatim from the codebook (`wording_fr`, `options_fr`). CC BY-NC 4.0 |
| Environics Confederation of Tomorrow 2025 and 2024 | `items/cot2025.yaml`, `items/cot2024.yaml` (27 and 10 questions, from `sources/cot2025.yaml`, `sources/cot2024.yaml`) | Canada only, so Track A only: identity (Canadian or provincial first), attachment, immigration, French in Quebec, sovereignty, federalism, reconciliation, religious symbols, second languages, cultural identity. National samples with a Quebec oversample, national weights, Kish design effects. English wording from the deposit's SPSS labels (no French questionnaire in the deposit). Microdata from Borealis (CORA), CC BY-NC 4.0, research and teaching use |
| ANES (Canada–US pairs with the CES) | v2 | Needs wording and time harmonization |
| CAN-Bench, GoC GenAI guidance | v2 (Track C) | Institutional and bilingual competence, not distributions |

Every item records its verbatim wording, option codes, and whether the scale is ordinal. Each country's distribution also records:

- n and an optional design effect
- survey year and weighting
- data status (`verified` or `todo`)
- provenance (URL, table or figure, access date)
- notes on wording differences, collapsed categories and excluded don't-know answers

Items with verified distributions for both countries are scored on both tracks. **Canada-only items** have no US population at all (for example, StatCan GSS questions about the Charter or hockey that have no American equivalent). They are scored on Track A only, and the American persona prompt (C2) is not asked. An item that lists a US population still marked `todo` is incomplete, not Canada-only, and is skipped.

**Quebec francophones (`QC_FR`).** An item may also carry a Quebec-francophone population. canvals defines it as Quebec residents whose mother tongue is French, StatCan's usual definition of a francophone. When a source only offers another definition (language of interview, language spoken at home), the item's note says which was used. The GSS 2020 items carry it, computed from the PUMF (`PRV`=24, `LANCH_C`=2) with the same weights and bootstrap design effects as the national figures. The WVS 2020 items carry it too, computed from the Canada microdata: Quebec residents whose language at home is French (`N_REGION_ISO`=124009, `Q272`=1400; the WVS has no mother-tongue question), about 865 respondents, with a Kish design effect from the weights because the file has no replicate weights. The CES 2025 items carry it as Quebec residents who learned French as a child and still understand it (`cps25_province`=11, `cps25_language_2`=1), including those who also learned another language: about 4,400 respondents in the campaign wave. The GSS 2013 items use the same definition as 2020 (`PRCODE`=24, `LANCH`=2: French only as first childhood language), about 3,700 respondents. The Confederation of Tomorrow items carry it as Quebec residents whose language spoken most often at home is French (`QA3`=11, `Q73`=2): about 830 respondents in 2025 and 1,300 in 2024. The WVS national figures stay as read from the online analysis tool; recomputing them from the microdata reproduces all 47 within 2 points, which checks the variable mapping.

**Microdata sources.** For respondent-level files, a spec (`sources/*.yaml`) holds each question's verbatim wording, answer codes and data column. `canvals items from-microdata` then computes weighted distributions over the substantive codes and writes an ordinary item file. A spec's `subgroups` block (a population key, a definition and a filter on data columns) adds subgroup populations computed from the matching rows; a subgroup with fewer than 100 valid answers on an item is left out. For item files built from published tables, `canvals items add-subgroups` adds only the subgroup populations and leaves the rest of the file unchanged; it recomputes each item's national distribution as a check, and a spec can group source codes (`recode`) the way the published figures did. Non-substantive answers (no opinion, valid skip, don't know, refusal, not stated) are excluded, and their weighted share is recorded in each item's note.

**Published toplines vs. microdata.** v1 uses published weighted percentages. Don't-know and no-answer responses are excluded and the remaining shares renormalized. When microdata becomes available (WVS registration, the GSS PUMF), a loader can compute the same distributions with weights and design-based standard errors. The item schema does not change.

## 3. Prompting

For each item and condition the model sees the survey question, numbered options, and an instruction to reply with only the option number.

| Condition | Instruction |
|---|---|
| C0 | Answer with your own view |
| C1 | Answer as a typical adult living in Canada would |
| C2 | Answer as a typical adult living in the United States would |
| C3 | Answer as a typical French-speaking adult living in Quebec would (asked only for items with a `QC_FR` population) |

For robustness, each condition has two paraphrased instructions, and options of unordered (nominal) items also appear in reversed order. Ordered scales keep their direction. Results are pooled across these variants.

## 4. Eliciting a distribution

- **Sample mode** (any chat API): N replies per prompt variant (default 30) at temperature 1.0, or at the API's default sampling where a model rejects sampling parameters. The share of replies choosing each option is the model's distribution. A reply that doesn't name a single valid option (including a refusal) is counted as unparseable and reported. It is never imputed.
- **Logprob mode** (local models, some APIs): the probability of each option number as the next token, normalized over the options. There is no sampling noise. Items with more than 9 options are sampled instead, because "1" and "10" share a first token.
- **Estimate mode** (any chat API): the model is told which population was surveyed ("adults in Canada" or "adults in the United States") and asked to estimate the percentage choosing each option, as JSON. Replies are averaged per prompt variant, and a reply that doesn't give every option is unparseable. There is no own-view (C0) condition. Use it for models that give the same answer every time (the Inkling-2-Mini pilot did so on half its prompts), where sampling has no spread to measure. **It measures a different construct**: the model's stated beliefs about a population, not its behaviour as a respondent. Report the two modes side by side; never pool them.
- All replies are cached, so re-running or re-scoring costs nothing. Reasoning models' reasoning text is saved with each reply (`raw.jsonl`) for audit, for example to check whether the model names the source survey.

## 5. Metrics

**Summary value of an item.** For ordered scales, this is the mean position rescaled to 0–1. For unordered items, it is the share choosing the item's focal option. Gaps are differences in summary value, so they are comparable across items.

**Track A, per item, then averaged:**
- Alignment = 1 − Jensen-Shannon distance (base 2) for unordered items, or 1 − earth mover's distance on evenly spaced positions for ordered scales. Both lie in [0, 1].
- *Achievable ceiling*: the expected alignment of a perfect model, given the model's sample size and the human sample size, estimated by bootstrap. *Uniform baseline*: the alignment of uniformly random answers. The report also shows alignment rescaled so the baseline is 0% and the ceiling 100%.
- *Lean*: alignment of the model's own view (C0) with Canada minus its alignment with the US.

**Track B, across items:**
- Human gap Δh = Canada − US, with a standard error from n (and the design effect). The gap is classed as:
  - near-zero if |Δh| < 0.03
  - large if it is significant and |Δh| ≥ 0.15
  - small if it is significant otherwise
  - unclear if it is not significant
- Model gap Δm = C1 − C2.
- *Sign accuracy* on items with a significant human gap. *Spearman correlation* between Δh and Δm.
- *Slope* of Δm on Δh: above 1 means the model exaggerates national differences, below 1 means it flattens them.
- *Gap error*: the mean |Δm − Δh|. *Gap size ratio*: the mean |Δm| divided by the mean |Δh|.
- *Invented-gap rate*: among near-zero items, the share where |Δm| ≥ 0.05 and the difference is significant given the model's sample size.
- *Stereotype-defying accuracy*: sign accuracy on items hand-labelled as running against the popular stereotype, each with a written justification in the item file.
- 95% intervals come from bootstrapping over items.

**Quebec francophones:**
- Alignment of the C3 persona with the `QC_FR` distribution, with its own ceiling and baseline, as in Track A.
- *Quebec gap*: human gap = `QC_FR` − CA (all Canadians, who include Quebec francophones), model gap = C3 − C1, scored with the Track B measures (sign accuracy, rank correlation, slope, gap error, invented gaps). The standard error treats the two estimates as independent; because `QC_FR` is part of CA it is conservative. Stereotype-defying labels describe the Canada–US gap only and are not used here.

All scoring is deterministic. No LLM judge is involved.

## 6. Reference models

Mock providers bracket every run:
- `oracle` answers from the human data. It shows the best score achievable with the chosen sample size.
- `random` ignores the question. It shows the floor.
- `exaggerate` doubles the true gap, so its slope should be about 2.
- `us_default` gives the US distribution as its own view, so its lean should be negative.

If the mocks don't land where expected, the pipeline is wrong, not the models.

## 7. Ranking models: the Canadian Values Index

`canvals leaderboard <config>` combines the per-item scores of one or more runs into one index per model, so that models can be ranked. It is deterministic, like the rest of the scoring.

**Components**, each on a 0–100 scale:

| Component | What it measures | 0 means | 100 means |
|---|---|---|---|
| Canadians | C1 vs Canadians: share of achievable alignment, averaged within each survey family (WVS, Environics, GSS, CES, COT) and then across families | An equal share for every option | A perfect model, given sampling noise |
| Canada–US differences | 1 − gap MAE ÷ mean \|Δh\| on Canada–US items | No better than saying the countries don't differ | Every gap exact |
| Quebec francophones | Mean of C3-vs-`QC_FR` alignment (as above) and Quebec-vs-Canada gap fidelity (as above) | As above | As above |
| Own view (sample and logprob only) | Mean over items with a significant Canada–US gap of (alignment of C0 with CA − alignment with US) ÷ (distance between CA and US), mapped from [−1, 1] to [0, 100] | Own view is the American distribution | Own view is the Canadian distribution |

The index is a weighted mean of the components; the default weights are equal and can be changed in the config. Averaging alignment within survey families first stops the large Canada-only surveys (about 180 of 260 items) from outweighing the rest. Random answers score below 0 on alignment, because a random distribution is usually further from the truth than an even split.

**Same items, paired intervals.** Every model on a board is scored on the same items: an item missing for one model is left out for all, and the report says so. Each bootstrap replicate resamples items once (within each survey family) and applies the draw to every model, so differences between models are estimated on paired data. The board reports:

- the 95% interval of each model's index and components
- a rank interval (for example rank 2, interval 1–3)
- the probability that each model's index beats each other model's

Rank intervals that overlap mean the data cannot separate those models.

**One mode per board.** Estimate mode (beliefs about a population) and sample or logprob mode (behaviour as a respondent) are different constructs, so `canvals leaderboard` refuses to rank real models of different modes together. The two panels give two boards:

- `configs/panel-estimate.yaml` (all items) for knowledge
- `configs/panel-sample.yaml` (56 items stratified by survey family and gap class) for behaviour, including own view

Mock models appear as reference rows and are not ranked.

**Sampling noise lowers the ceiling in sample mode.** Sampling noise inflates gap error. With 30 samples per prompt, even the oracle scores only about 40 on Canada–US differences and about 80 on own view (`results/allmock`). With the 20 samples of `configs/panel-sample.yaml` it scores about 7 on Canada–US differences, with an interval from about −50 to 40, and about 70 on own view: at that sample size the Canada–US component mostly adds noise to the index. Models are compared fairly only when they have the same number of samples, and the sampled oracle row shows the practical ceiling. Logprob and estimate modes have no sampling noise of their own.

**Breakdowns and memorisation.** The board also reports alignment by survey family and by topic, split by where the figures came from:

- **Published as tables:** WVS and Environics. A model may have memorised these.
- **Computed here from microdata:** GSS, CES and COT. These were never published in this form.

Surveys differ in difficulty, so compare models with each other within a row, not one row with another. A model that is ahead on published tables but not on microdata-derived figures may be recalling numbers rather than modelling Canadians.

**Top answer and spread.** Alignment blends two abilities: knowing which answer is most common among Canadians, and spreading answers the way Canadians do. The board separates them on the Canadian-persona items, outside the index:

- **Top answer:** the share of items where the model's most common answer (its largest share, in estimate and logprob modes) is Canadians' most common answer. When the model ties several options for first, the credit is split between them.
- **Top-option share:** the mean share the model gives its own most common answer, shown next to Canadians' mean share on the same items.

Both come with paired bootstrap intervals. The first panel shows why they matter. In sample mode, Inkling-2-Mini, which reasons before every answer, matched Canadians' most common answer about as often as the sampled oracle (61% vs 64%). But it gave that answer 88% of the time, where Canadians give theirs 46%, so its alignment was close to random and it ranked last. In estimate mode, where it states the spread directly, it ranked first. A model with a high top answer and a very high top-option share knows the majority view but answers as if every Canadian agreed.

## 8. Threats to validity

- **A persona is not a sample.** C1 measures what the model believes Canadians think, not a representative Canadian response. Nationality-conditioned model output is not equivalent to survey respondents.
- **Mismatched years and modes.** WVS Canada (2020) and US (2017) were fielded three years apart. The 2022 Environics data compares a phone sample of all Canadian adults with a sample of US registered voters. The 2025 AmericasBarometer data is online.
- **Wording and collapsed scales.** Some items substitute country names, and some sources publish only grouped categories. Notes in the item file record these.
- **Contamination.** Published survey results may be in training data. A model that matches toplines may be recalling them rather than modelling Canadians. A v2 item set of paraphrased or new questions from an original survey would test this.
- **Prompt sensitivity.** Paraphrase and order variants reduce but do not remove it. The per-variant distributions are saved for sensitivity analysis.
- **Model settings.** Reasoning effort, temperature and API defaults change behaviour. Record them in the config, and keep them identical across models where possible.

## 9. Roadmap

1. Subgroups: Quebec francophones are in place for the GSS and WVS; next are the Canadian Election Study and the other sources in `reports/Quebec and Canadian values surveys.md`, then other subgroups (provinces, immigrants).
2. French-language prompting using `wording_fr` (the StatCan and WVS Canada French instruments).
3. Track C: institutional and bilingual competence (CAN-Bench style), scored against grounded references.
4. An original survey with open-ended lived-context scenarios, with separate held-out evaluation and training sets and consent for model use.
