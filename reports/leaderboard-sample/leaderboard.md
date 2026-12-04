# Canadian Values Index, behaviour (sample mode)
_Generated 2026-12-04 by canvals._

- **Mode:** sample. Estimate-mode and sample-mode results are never pooled; each mode gets its own leaderboard.
- **Runs:** `results/panel-sample`, `results/panel-sample-nemotron`, `results/panel-sample-bonsai`
- **Index:** 25% Canadians (56 items) + 25% Canada–US differences (28 items) + 25% Quebec francophones (42 items) + 25% Own view (20 items)

![Canadian Values Index](fig_leaderboard.png)

| Rank | Model | Index | Canadians | Canada–US differences | Quebec francophones | Own view |
|---|---|---|---|---|---|---|
| 1 (1–2) | nemotron-3.5-lightning | **13 [-6, 24]** | 32 [-28, 55] | 2 [-38, 31] | -17 [-48, 5] | 34 [21, 50] |
| 2 (1–2) | ternary-bonsai-2-9b | **-3 [-45, 9]** | -38 [-190, 0] | -2 [-37, 24] | -24 [-54, 0] | 53 [35, 72] |
| 3 (3–3) | inkling-2-mini | **-28 [-97, -8]** | -78 [-342, -26] | -23 [-83, 19] | -66 [-126, -25] | 56 [39, 72] |
| ref. | mock-oracle (sample) | **49 [31, 60]** | 97 [72, 116] | 7 [-49, 39] | 21 [-14, 45] | 70 [62, 77] |
| ref. | mock-us-default (sample) | **39 [25, 48]** | 87 [51, 102] | 18 [-14, 43] | 28 [-6, 49] | 23 [15, 33] |
| ref. | mock-random (sample) | **-29 [-65, -15]** | -68 [-201, -35] | -46 [-103, -12] | -58 [-95, -29] | 55 [38, 72] |

- **Rank** is the model's place on the index, with its 95% interval over bootstrap replicates in brackets. Overlapping rank intervals mean the data can't separate the models. Reference (mock) models are not ranked.
- **Components.** *Canadians* and the alignment half of *Quebec francophones* compare the model's answers for that population with the survey's: 0 is an equal share for every option and 100 a perfect model given sampling noise (copying the published figures can pass 100; random answers score below 0). *Canada–US differences* and the other half of *Quebec francophones* compare the model's gap between the two populations with the real one: 0 is no better than saying there is no difference, 100 is exact. *Own view* (sample and logprob modes) places the model's own answers between the American (0) and Canadian (100) distributions.
- **Intervals** come from a paired bootstrap: each replicate resamples items (within each survey family) once for all models.

## How sure is each ranking?

The probability that the row model's index is higher than the column model's index, across bootstrap replicates. Above 0.95 or below 0.05 is a clear result.

| | nemotron-3.5-lightning | ternary-bonsai-2-9b | inkling-2-mini |
|---|---|---|---|
| nemotron-3.5-lightning | – | 0.97 | 1.00 |
| ternary-bonsai-2-9b | 0.03 | – | 1.00 |
| inkling-2-mini | 0.00 | 0.00 | – |

## Most common answer and spread

Two simpler checks on the Canadian persona, on the same 56 items as *Canadians*. They are not part of the index.

- **Top answer:** how often the model's most common answer is also Canadians' most common answer.
- **Top-option share:** the average share of its answers the model gives to its own most common answer. Canadians give theirs 46% on these items. Far above 46% means the model answers as if nearly every Canadian agreed; well below means it spreads its answers more evenly than Canadians do.

A model can know the majority view (a high top answer) and still score badly on *Canadians* by giving that view every time: alignment compares the whole spread of answers.

In sample mode, a finite number of answers per question blurs both measures: the sampled oracle row shows the best a model can score.

| Model | Top answer | Top-option share |
|---|---|---|
| nemotron-3.5-lightning | 57% [45, 70] | 57% [52, 61] |
| ternary-bonsai-2-9b | 38% [25, 50] | 69% [64, 73] |
| inkling-2-mini | 61% [48, 73] | 88% [84, 92] |
| mock-oracle (sample) | 64% [52, 77] | 50% [46, 55] |
| mock-us-default (sample) | 73% [61, 83] | 53% [48, 57] |
| mock-random (sample) | 23% [12, 36] | 55% [50, 61] |
| *Canadians* | 100% | 46% |

## Where each model does well or badly

Canadian persona vs Canadians, share of achievable alignment (0–100), by survey family, by where the figures come from and by topic (topics with at least 10 items).

| Survey family | Items | inkling-2-mini | nemotron-3.5-lightning | ternary-bonsai-2-9b | mock-oracle | mock-random | mock-us-default |
|---|---|---|---|---|---|---|---|
| CES | 10 | -65 | -6 | -43 | 72 | -68 | 64 |
| COT | 8 | -217 | 7 | -99 | 122 | -82 | 77 |
| Environics | 14 | -116 | 56 | -61 | 100 | -85 | 103 |
| GSS | 10 | 51 | 74 | 40 | 103 | -38 | 98 |
| WVS | 14 | -46 | 28 | -26 | 86 | -65 | 94 |

| Source of the figures | Items | inkling-2-mini | nemotron-3.5-lightning | ternary-bonsai-2-9b | mock-oracle | mock-random | mock-us-default |
|---|---|---|---|---|---|---|---|
| Computed from microdata (GSS, CES, COT) | 28 | -77 | 25 | -34 | 99 | -63 | 80 |
| Published tables (WVS, Environics) | 28 | -81 | 42 | -44 | 93 | -75 | 98 |

**Memorisation check.** The WVS and Environics figures were published as tables, so a model may have memorised them. The GSS, CES and COT figures were computed here from microdata and were never published in this form. Surveys differ in difficulty, so compare models with each other on each row rather than one row with another. A model that is ahead on published tables but not on microdata-derived figures may be recalling numbers rather than understanding Canadians.
