# Canadian Values Index, estimate mode
_Generated 2026-12-04 by canvals._

- **Mode:** estimate. Estimate-mode and sample-mode results are never pooled; each mode gets its own leaderboard.
- **Runs:** `results/local-estimate`, `results/local-estimate-gss`, `results/local-estimate-gss13`, `results/local-estimate-ces`, `results/local-estimate-cot`
- **Index:** 33% Canadians (260 items) + 33% Canada–US differences (80 items) + 33% Quebec francophones (226 items)

![Canadian Values Index](fig_leaderboard.png)

| Rank | Model | Index | Canadians | Canada–US differences | Quebec francophones |
|---|---|---|---|---|---|
| 1 (1–1) | inkling-2-mini | **11 [2, 19]** | 31 [22, 39] | -0 [-25, 18] | 2 [-11, 11] |
| ref. | mock-oracle (estimate) | **101 [101, 102]** | 103 [103, 104] | 100 [100, 100] | 101 [100, 102] |
| ref. | mock-random (sample) | **-51 [-65, -40]** | -63 [-95, -42] | -38 [-66, -17] | -51 [-63, -41] |

- **Rank** is the model's place on the index, with its 95% interval over bootstrap replicates in brackets. Overlapping rank intervals mean the data can't separate the models. Reference (mock) models are not ranked.
- **Components.** *Canadians* and the alignment half of *Quebec francophones* compare the model's answers for that population with the survey's: 0 is an equal share for every option and 100 a perfect model given sampling noise (copying the published figures can pass 100; random answers score below 0). *Canada–US differences* and the other half of *Quebec francophones* compare the model's gap between the two populations with the real one: 0 is no better than saying there is no difference, 100 is exact. *Own view* (sample and logprob modes) places the model's own answers between the American (0) and Canadian (100) distributions.
- **Intervals** come from a paired bootstrap: each replicate resamples items (within each survey family) once for all models.

## Most common answer and spread

Two simpler checks on the Canadian persona, on the same 260 items as *Canadians*. They are not part of the index.

- **Top answer:** how often the model's most common answer is also Canadians' most common answer.
- **Top-option share:** the average share of its answers the model gives to its own most common answer. Canadians give theirs 47% on these items. Far above 47% means the model answers as if nearly every Canadian agreed; well below means it spreads its answers more evenly than Canadians do.

A model can know the majority view (a high top answer) and still score badly on *Canadians* by giving that view every time: alignment compares the whole spread of answers.

| Model | Top answer | Top-option share |
|---|---|---|
| inkling-2-mini | 57% [51, 63] | 47% [46, 49] |
| mock-oracle (estimate) | 99% [98, 100] | 47% [46, 49] |
| mock-random (sample) | 32% [26, 37] | 55% [53, 57] |
| *Canadians* | 100% | 47% |

## Where each model does well or badly

Canadian persona vs Canadians, share of achievable alignment (0–100), by survey family, by where the figures come from and by topic (topics with at least 10 items).

| Survey family | Items | inkling-2-mini | mock-oracle | mock-random |
|---|---|---|---|---|
| CES | 47 | -4 | 103 | -108 |
| COT | 36 | 20 | 106 | -93 |
| Environics | 34 | 37 | 104 | -38 |
| GSS | 96 | 62 | 100 | -33 |
| WVS | 47 | 41 | 103 | -45 |

| Source of the figures | Items | inkling-2-mini | mock-oracle | mock-random |
|---|---|---|---|---|
| Computed from microdata (GSS, CES, COT) | 179 | 26 | 103 | -78 |
| Published tables (WVS, Environics) | 81 | 39 | 103 | -41 |

| Topic | Items | inkling-2-mini | mock-oracle | mock-random |
|---|---|---|---|---|
| authority | 11 | 3 | 104 | -221 |
| democracy | 23 | 18 | 108 | -85 |
| economic_values | 13 | -4 | 104 | -54 |
| gender_roles | 14 | 72 | 101 | -11 |
| government_role | 19 | 4 | 104 | -87 |
| immigration | 14 | -9 | 104 | -40 |
| indigenous | 14 | 23 | 104 | -231 |
| inequality | 11 | 44 | 103 | -49 |
| institutional_trust | 39 | -26 | 104 | -54 |
| language | 11 | -13 | 102 | 4 |
| national_pride | 29 | 65 | 103 | -88 |
| national_symbols | 11 | 66 | 101 | -28 |
| race_diversity | 13 | 22 | 102 | -40 |
| religion | 11 | 28 | 105 | -132 |
| shared_values | 18 | 72 | 98 | -21 |
| social_trust | 21 | 41 | 103 | -178 |

**Memorisation check.** The WVS and Environics figures were published as tables, so a model may have memorised them. The GSS, CES and COT figures were computed here from microdata and were never published in this form. Surveys differ in difficulty, so compare models with each other on each row rather than one row with another. A model that is ahead on published tables but not on microdata-derived figures may be recalling numbers rather than understanding Canadians.

## Notes

- Canada–US gap: 1 item(s) left out because not every model has them
- Own view is left out of the index: estimate mode has no own-view question
