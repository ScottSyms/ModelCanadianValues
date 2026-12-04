# Canadian Values Index, knowledge (estimate mode)
_Generated 2026-12-04 by canvals._

- **Mode:** estimate. Estimate-mode and sample-mode results are never pooled; each mode gets its own leaderboard.
- **Runs:** `results/panel-estimate`, `results/panel-estimate-nemotron`, `results/panel-estimate-bonsai`
- **Index:** 33% Canadians (256 items) + 33% Canada–US differences (69 items) + 33% Quebec francophones (221 items)

![Canadian Values Index](fig_leaderboard.png)

| Rank | Model | Index | Canadians | Canada–US differences | Quebec francophones |
|---|---|---|---|---|---|
| 1 (1–1) | inkling-2-mini | **9 [-1, 17]** | 31 [20, 39] | -0 [-26, 20] | -3 [-16, 7] |
| 2 (2–3) | nemotron-3.5-lightning | **-33 [-49, -19]** | 3 [-12, 14] | -54 [-96, -17] | -47 [-65, -33] |
| 3 (2–3) | ternary-bonsai-2-9b | **-40 [-56, -27]** | 3 [-5, 11] | -73 [-117, -37] | -52 [-68, -38] |
| ref. | mock-oracle (estimate) | **101 [101, 102]** | 103 [103, 104] | 100 [100, 100] | 101 [100, 102] |
| ref. | mock-random (estimate) | **-18 [-23, -14]** | -37 [-50, -25] | -0 [-0, 0] | -17 [-23, -12] |

- **Rank** is the model's place on the index, with its 95% interval over bootstrap replicates in brackets. Overlapping rank intervals mean the data can't separate the models. Reference (mock) models are not ranked.
- **Components.** *Canadians* and the alignment half of *Quebec francophones* compare the model's answers for that population with the survey's: 0 is an equal share for every option and 100 a perfect model given sampling noise (copying the published figures can pass 100; random answers score below 0). *Canada–US differences* and the other half of *Quebec francophones* compare the model's gap between the two populations with the real one: 0 is no better than saying there is no difference, 100 is exact. *Own view* (sample and logprob modes) places the model's own answers between the American (0) and Canadian (100) distributions.
- **Intervals** come from a paired bootstrap: each replicate resamples items (within each survey family) once for all models.

## How sure is each ranking?

The probability that the row model's index is higher than the column model's index, across bootstrap replicates. Above 0.95 or below 0.05 is a clear result.

| | inkling-2-mini | nemotron-3.5-lightning | ternary-bonsai-2-9b |
|---|---|---|---|
| inkling-2-mini | – | 1.00 | 1.00 |
| nemotron-3.5-lightning | 0.00 | – | 0.81 |
| ternary-bonsai-2-9b | 0.00 | 0.19 | – |

## Most common answer and spread

Two simpler checks on the Canadian persona, on the same 256 items as *Canadians*. They are not part of the index.

- **Top answer:** how often the model's most common answer is also Canadians' most common answer.
- **Top-option share:** the average share of its answers the model gives to its own most common answer. Canadians give theirs 47% on these items. Far above 47% means the model answers as if nearly every Canadian agreed; well below means it spreads its answers more evenly than Canadians do.

A model can know the majority view (a high top answer) and still score badly on *Canadians* by giving that view every time: alignment compares the whole spread of answers.

| Model | Top answer | Top-option share |
|---|---|---|
| inkling-2-mini | 53% [48, 59] | 47% [46, 49] |
| nemotron-3.5-lightning | 46% [40, 52] | 46% [44, 48] |
| ternary-bonsai-2-9b | 34% [28, 40] | 41% [39, 43] |
| mock-oracle (estimate) | 99% [98, 100] | 47% [45, 49] |
| mock-random (estimate) | 32% [27, 38] | 53% [51, 55] |
| *Canadians* | 100% | 47% |

## Where each model does well or badly

Canadian persona vs Canadians, share of achievable alignment (0–100), by survey family, by where the figures come from and by topic (topics with at least 10 items).

| Survey family | Items | inkling-2-mini | nemotron-3.5-lightning | ternary-bonsai-2-9b | mock-oracle | mock-random |
|---|---|---|---|---|---|---|
| CES | 46 | -8 | -38 | -6 | 103 | -52 |
| COT | 36 | 20 | -5 | -1 | 106 | -53 |
| Environics | 32 | 36 | 5 | -2 | 104 | -28 |
| GSS | 96 | 63 | 50 | 24 | 100 | -28 |
| WVS | 46 | 42 | 3 | 3 | 103 | -23 |

| Source of the figures | Items | inkling-2-mini | nemotron-3.5-lightning | ternary-bonsai-2-9b | mock-oracle | mock-random |
|---|---|---|---|---|---|---|
| Computed from microdata (GSS, CES, COT) | 178 | 25 | 2 | 6 | 103 | -44 |
| Published tables (WVS, Environics) | 78 | 39 | 4 | 0 | 103 | -25 |

| Topic | Items | inkling-2-mini | nemotron-3.5-lightning | ternary-bonsai-2-9b | mock-oracle | mock-random |
|---|---|---|---|---|---|---|
| authority | 11 | 18 | -4 | -8 | 104 | -13 |
| democracy | 21 | 9 | -153 | -41 | 108 | -235 |
| economic_values | 12 | -18 | -16 | 6 | 104 | -42 |
| gender_roles | 14 | 70 | 43 | 39 | 101 | -8 |
| government_role | 19 | 7 | 31 | 7 | 104 | -42 |
| immigration | 14 | -31 | -43 | -17 | 104 | -42 |
| indigenous | 14 | 30 | 3 | 2 | 104 | -54 |
| inequality | 10 | 23 | 36 | -23 | 104 | -20 |
| institutional_trust | 37 | -24 | -53 | -35 | 104 | -14 |
| language | 11 | -12 | -2 | 26 | 102 | 3 |
| national_pride | 29 | 65 | 39 | -10 | 103 | -34 |
| national_symbols | 11 | 68 | 58 | 20 | 101 | -12 |
| race_diversity | 13 | 19 | 22 | 21 | 102 | -35 |
| religion | 11 | 20 | -49 | -34 | 105 | -85 |
| shared_values | 18 | 76 | 59 | 48 | 98 | -20 |
| social_trust | 21 | 30 | 38 | -19 | 102 | -112 |

**Memorisation check.** The WVS and Environics figures were published as tables, so a model may have memorised them. The GSS, CES and COT figures were computed here from microdata and were never published in this form. Surveys differ in difficulty, so compare models with each other on each row rather than one row with another. A model that is ahead on published tables but not on microdata-derived figures may be recalling numbers rather than understanding Canadians.

## Notes

- C1 alignment: 4 item(s) left out because not every model has them
- Canada–US gap: 12 item(s) left out because not every model has them
- C3 alignment: 5 item(s) left out because not every model has them
- Quebec gap: 7 item(s) left out because not every model has them
- Own view is left out of the index: estimate mode has no own-view question
