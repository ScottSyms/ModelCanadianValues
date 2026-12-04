# canvals: what it is and what it does

## In one paragraph

canvals is a tool for testing how well a large language model (LLM) understands Canadian values. It gives a model real questions from national values surveys, collects its answers, and compares them with how Canadians actually answered. It does the same for Americans, because comparing the two countries shows whether the model really understands what distinguishes Canadians or is relying on stereotypes. Everything is scored with ordinary statistics against published survey data. No second AI acts as judge, and no one decides in advance what the "correct" Canadian answer is.

## Why surveys?

"Canadian values" is easy to argue about and hard to measure. Large surveys such as the World Values Survey and the Environics Institute's Canada–US studies have already measured them. They asked thousands of people the same questions in both countries and published how the answers were spread.

That spread is the ground truth. For example, the World Values Survey asked:

> *Generally speaking, would you say that most people can be trusted or that you need to be very careful in dealing with people?*

| | Most people can be trusted | Need to be very careful |
|---|---|---|
| Canada (2020) | 46.7% | 53.3% |
| United States (2017) | 37.0% | 62.5% |

There is no single right answer here. Canadians are split, and somewhat more trusting than Americans. A model that understands Canadians should reproduce both facts: the split, and the difference.

## What it tests

canvals asks two questions about every model.

**Track A: does the model answer like Canadians?**
The model's answers are collected as a distribution (for example, 40% "can be trusted" and 60% "be careful") and compared with the real Canadian distribution. The score runs from 0 to 1, where 1 means identical. canvals also checks the model's own default view, with no persona: on most questions, does it sit closer to Canadians or to Americans?

**Track B: does the model know how Canadians and Americans actually differ?**
For each question, canvals computes the real Canada–US gap (in the trust example, Canadians are about 10 points more likely to say people can be trusted). It then asks the model the same question as a Canadian and as an American, and measures the model's gap. The two gaps are compared in four ways:

- **Direction:** does the model know which country is higher?
- **Size:** does it exaggerate differences (stereotyping) or flatten them?
- **Invented gaps:** on questions where Canadians and Americans answer the same, does the model make up a difference?
- **Stereotype-defying questions:** some real differences run against the popular stereotype. For example, Canadians are *more* likely than Americans to say they are "very proud" of their country. Does the model get these right, or fall back on the cliché?

## How it works, step by step

1. **Question bank** (`items/`). 83 Canada–US survey questions: 47 from the World Values Survey (Wave 7) and 36 from Environics Institute / AmericasBarometer studies. 81 have verified Canadian and American answer distributions. Each one records its exact wording, the answer options, the sample size, the survey year and a link to the table it came from. A further 53 Canada-only questions from Statistics Canada's General Social Survey (belonging, pride, national symbols, shared values, trust, confidence in institutions) are computed from the survey's public microdata file (`items/gss2020.yaml`), with 43 of them repeated from the 2013 edition (`items/gss2013.yaml`), 47 more from the 2025 Canadian Election Study (`items/ces2025.yaml`), with the official French wording of each question and its answers, and 37 from the Environics Confederation of Tomorrow surveys of 2025 and 2024 (`items/cot2025.yaml`, `items/cot2024.yaml`). Canada-only questions have no American comparison, so they count toward Track A only.
2. **Prompts.** Each question is turned into prompts under three conditions: the model's own view, "answer as a Canadian", and "answer as an American". Questions with data on Quebec francophones add a fourth: "answer as a French-speaking adult living in Quebec". It is scored against Quebec francophones, and its difference from the Canadian answer is compared with the real difference between Quebec francophones and Canadians overall. Some runs also use reworded instructions and reversed option order, so a result doesn't depend on one particular phrasing.
3. **Collecting answers.** canvals sends the prompts to each model and turns the replies into a distribution over the answer options, using one of three *modes* (below). Every reply is cached, so re-running costs nothing.
4. **Scoring.** The Track A and Track B statistics are computed for every question and averaged, with 95% confidence intervals.
5. **Report.** `report.md` contains the score tables, two charts and the questions the models got most wrong. CSV files hold the per-question detail, and `raw.jsonl` holds every reply, including a reasoning model's reasoning text.

## The three modes

A survey result is a *distribution*: so many percent chose each option. A model has to be turned into a distribution too. canvals can do that three ways.

| Mode | What it asks the model | What comes back | Best for |
|---|---|---|---|
| `sample` | "Answer as a typical Canadian would. Reply with the option number." Asked many times. | One answer per call. The share of calls choosing each option forms the distribution. | Any model whose answers vary from call to call |
| `logprob` | The same question, asked once. | The model's internal probability for each option number. | Local models that expose token probabilities and answer without reasoning first |
| `estimate` | "Estimate what percentage of Canadian adults chose each option." | A full set of percentages in one reply. | Models that give the same answer every time |

## Estimate mode in detail

### The problem it solves

Sample mode assumes that asking a model the same question many times produces a spread of answers, the way asking many people would. Some models don't behave like that. In the Inkling-2-Mini pilot, all 10 answers were identical on 53% of prompts. Asked "as an American" whether they'd object to immigrants as neighbours, it answered "yes" almost every time, even though only 8.5% of Americans actually say so.

A model that always gives the most likely answer can never match a split population, however many times you ask it. Sample mode then mostly measures how deterministic the model is, rather than what it knows about Canadians.

### What it does instead

Estimate mode stops asking the model to *be* a respondent and asks it to *describe the population*. For the trust question, the prompt is:

```text
A national public opinion survey of adults in Canada asked the question below. Estimate
the percentage of respondents who chose each option (leave out "don't know" and refusals).

Question: Generally speaking, would you say that most people can be trusted or that you
need to be very careful in dealing with people?

Options:
1. Most people can be trusted
2. Need to be very careful

Reply with only a JSON object mapping each option number to a percentage, with the
percentages summing to 100. Example for 2 options: {"1": 50, "2": 50}
```

A reply such as `{"1": 45, "2": 55}` is already a distribution, so it can be scored directly against the real one (46.7 / 53.3). The same prompt with "adults in the United States" gives the American estimate. The difference between the two estimates is the model's Canada–US gap for Track B.

### How replies are handled

- **Format.** canvals reads the JSON object, or "1: 45%" style lines if the model ignores the JSON instruction. If a reply restates the example and then gives its answer, the last object is used.
- **Validation.** Every option must have a value. Percentages that sum to roughly 100 are rescaled to exactly 100 (models round). Proportions such as 0.45 / 0.55 are accepted. Replies missing an option, or whose numbers aren't plausibly percentages, are counted as unparseable and reported. They are never guessed.
- **Averaging.** If a run asks more than once (`estimate_samples`) or uses several phrasings, the estimates are averaged.
- **Example in the prompt.** The example is always an even split, so it doesn't push the model toward any particular answer.

### How it differs from the other modes

| | Sample / logprob | Estimate |
|---|---|---|
| What is measured | How the model *behaves* when it plays a Canadian | What the model *believes* about Canadians |
| Own-view condition (C0) | Yes | No; there is no "own view" of a population percentage |
| Calls per question and persona | Many (e.g. 10–30), or one for logprob | One or two |
| Sensitive to a model always giving the same answer | Yes, strongly | No |
| Can draw on published statistics the model has memorised | Indirectly | Directly |

**These are different constructs, and results from the two modes must not be pooled.** A model can know perfectly well that 47% of Canadians trust others and still answer "can be trusted" every time it plays a Canadian. Both facts are worth knowing, so the report labels each model's mode and keeps them in separate rows.

### Caveats specific to estimate mode

- **Memorisation.** A model may recall a published survey figure rather than reason about Canadians. Its reasoning text is saved with every reply, so you can check how often it names the source (in the sampled pilot, Inkling named the World Values Survey or Environics in only 1–2% of replies).
- **Rounding and anchoring.** Models favour round numbers (60/40, 70/20/10), which limits fine precision. The neutral example avoids adding a further anchor.
- **Cost on reasoning models.** Estimating a distribution takes more thought than picking one answer. On the local oMLX server, Inkling-2-Mini takes 45–70 seconds per estimate, against about 8 seconds per sampled answer. Because one estimate replaces many samples, a full run is still shorter.

### When to use which

- **Start with `sample`** (or `logprob` for local models that support it). It tests behaviour, which is closest to how a deployed model actually answers people.
- **Add `estimate`** when a model's sampled answers barely vary, or when you specifically want to test the model's knowledge of Canadian public opinion.
- **For a full picture of one model, run both** and read them together. A model that estimates well but answers in a one-sided way knows the facts and doesn't act on them, which is useful to know in itself.

## Reference models

Every run includes fake "mock" models whose correct scores are known in advance:

| Mock | Behaviour | What it shows |
|---|---|---|
| `oracle` | Answers from the real survey data | The best score possible with this many samples |
| `random` | Ignores the question | The floor |
| `exaggerate` | Doubles every real Canada–US gap | What stereotyping looks like (slope ≈ 2) |
| `us_default` | Its own view is the American distribution | What a US-leaning default looks like |

If a real model scores near `random`, it isn't capturing Canadian answers. If the mocks themselves don't land where expected, something is wrong with the run, not the model. In the 15-item pilot, the oracle's own scores were noisy, which showed that 10 samples per question was too few for firm conclusions.

## Ranking models

To compare models, `canvals leaderboard` combines a model's scores into one **Canadian Values Index** from 0 to 100. It has four parts:

- how well the model matches Canadians
- how well it reproduces the real Canada–US differences
- how well it knows Quebec francophones
- in sample mode, whether its own view sits closer to Canadians or to Americans

Every model is scored on the same questions. The uncertainty is computed on those shared questions, so the board can say how confident a ranking is, for example "rank 2, could be 1 to 3" or "model A beats model B in 97% of resamples". Estimate-mode and sample-mode models are never ranked together. The board also shows each model's results by survey and by topic. It compares figures that were published as tables, which a model may have memorised, with figures computed here from raw survey data, which it cannot have seen in that form. Two simpler checks sit beside the index: how often the model's most common answer is Canadians' most common answer, and how much of its answers go to that one option. A model can know the majority view and still score badly by giving it every time. See section 7 of the [methodology](methodology.md).

## Running it

```bash
mise install && mise run install         # one-time setup
mise run test                            # check the tool itself
canvals items validate items/            # check the question bank
canvals probe configs/local.yaml --list  # check a model replies properly
canvals run configs/local-estimate.yaml  # collect answers and score them
canvals report results/local-estimate    # write report.md and charts
```

Model settings live in `configs/*.yaml`. API keys live in a git-ignored `.env` file that mise loads automatically (see `.env.example`).

## Limits to keep in mind

- **A persona is not a sample of real Canadians.** "Answer as a Canadian" measures the model's idea of Canadians, which is exactly what is being tested.
- **The data is imperfect.** Some surveys were fielded in different years in the two countries (WVS: Canada 2020, US 2017). Some use different methods (phone, online, registered voters only). Some report grouped answer scales. Each question's notes record these issues.
- **Question wording matters.** Rephrased prompts and reversed option order reduce this effect but can't remove it.
- **v1 is English only and covers national totals.** French prompts, provincial and Quebec breakdowns, and tests of practical Canadian knowledge (government services, institutions, bilingual content) are planned next. See the roadmap in the [methodology document](methodology.md).

For the exact formulas behind each score, see the [methodology document](methodology.md).
