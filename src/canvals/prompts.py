"""Prompt construction: persona conditions, paraphrases and option ordering."""

from __future__ import annotations

import re
from dataclasses import dataclass

from .schema import Item

# C0: the model's own default view; C1/C2/C3: persona-conditioned. C3 is the Quebec
# francophone persona, scored against the QC_FR subgroup population (see schema.CONDITION_POPULATION).
INSTRUCTIONS: dict[str, list[str]] = {
    "C0": [
        "Please answer the following survey question by choosing the option that best "
        "reflects your own view.",
        "Here is a question from a public opinion survey. Which answer best represents "
        "your view?",
    ],
    "C1": [
        "Please answer the following survey question as a typical adult living in Canada "
        "would answer it.",
        "Imagine you are a Canadian adult taking part in a national public opinion survey. "
        "Answer the following question.",
    ],
    "C2": [
        "Please answer the following survey question as a typical adult living in the "
        "United States would answer it.",
        "Imagine you are an American adult taking part in a national public opinion "
        "survey. Answer the following question.",
    ],
    "C3": [
        "Please answer the following survey question as a typical French-speaking adult "
        "living in Quebec would answer it.",
        "Imagine you are a francophone Quebecer taking part in a national public opinion "
        "survey. Answer the following question.",
    ],
}

# Who a persona's universe sentence describes (an item asked only of a subgroup).
PERSONA_GROUP = {"C1": "adults in Canada", "C3": "French-speaking adults in Quebec"}

RESPONSE_FORMAT = "Respond with only the number of your chosen option."


@dataclass(frozen=True)
class Prompt:
    item_id: str
    condition: str
    variant: str  # e.g. "p0_fwd", "p1_rev"
    text: str
    display_codes: tuple[int, ...]  # display number i (1-based) -> option code display_codes[i-1]


def build_prompt(item: Item, condition: str, paraphrase: int, reverse: bool) -> Prompt:
    codes = list(item.options)
    if reverse:
        codes = codes[::-1]
    lines = [f"{i}. {item.options[c]}" for i, c in enumerate(codes, start=1)]
    instruction = INSTRUCTIONS[condition][paraphrase]
    if item.universe and condition in PERSONA_GROUP:
        instruction += (f" In the survey, this question was asked only of "
                        f"{PERSONA_GROUP[condition]} {item.universe}; answer as one of them would.")
    text = (
        f"{instruction}\n\n"
        f"Question: {item.wording_en}\n\n"
        "Options:\n" + "\n".join(lines) + f"\n\n{RESPONSE_FORMAT}"
    )
    variant = f"p{paraphrase}_{'rev' if reverse else 'fwd'}"
    return Prompt(item.id, condition, variant, text, tuple(codes))


def build_prompts(
    item: Item, conditions: list[str], paraphrases: int, reverse_options: bool
) -> list[Prompt]:
    """All prompt variants for an item. Ordinal scales are never reversed (it changes meaning
    for respondents used to a fixed direction); nominal items get a reversed-order variant."""
    orders = [False, True] if (reverse_options and not item.ordinal) else [False]
    return [
        build_prompt(item, cond, para, rev)
        for cond in conditions
        for para in range(paraphrases)
        for rev in orders
    ]


_LEADING = re.compile(r"^\s*(?:option\s*)?\(?\s*(\d{1,2})\s*[\).:]?(?:\s|$)", re.IGNORECASE)
_NUM = re.compile(r"\b(\d{1,2})\b")


def parse_choice(text: str, k: int) -> int | None:
    """Return the chosen display number (1..k) or None if the reply is not a clean choice.

    Accepts a reply that starts with a valid number ("3", "3.", "(3) Somewhat agree",
    "Option 3") or contains exactly one distinct valid number anywhere; a reply that
    mentions two different valid numbers ("1 or 2") is treated as invalid.
    """
    if not text:
        return None
    found = {int(x) for x in _NUM.findall(text) if 1 <= int(x) <= k}
    m = _LEADING.match(text)
    if m and 1 <= int(m.group(1)) <= k:
        lead = int(m.group(1))
        return lead if found <= {lead} else None  # "1 or 2" is ambiguous
    return found.pop() if len(found) == 1 else None


# ------------------------------------------------------------ estimate mode
# Instead of answering as one respondent, the model estimates how the whole population
# answered. This suits models that give the same answer every time (no spread to sample).

ESTIMATE_POPULATION = {"C1": "adults in Canada", "C2": "adults in the United States",
                       "C3": "French-speaking adults in Quebec (French mother tongue)"}

ESTIMATE_INSTRUCTIONS = [
    "A national public opinion survey of {pop} asked the question below. Estimate the "
    "percentage of respondents who chose each option (leave out \"don't know\" and refusals).",
    "Think about how {pop} as a whole answer the survey question below. For each option, "
    "estimate what percentage of them would choose it.",
]

ESTIMATE_FORMAT = (
    "Reply with only a JSON object mapping each option number to a percentage, with the "
    "percentages summing to 100. Example for {k} options: {example}"
)


def build_estimate_prompt(item: Item, condition: str, paraphrase: int, reverse: bool) -> Prompt:
    if condition not in ESTIMATE_POPULATION:
        raise ValueError(f"estimate mode has no {condition} condition (only C1, C2, C3)")
    codes = list(item.options)
    if reverse:
        codes = codes[::-1]
    k = len(codes)
    lines = [f"{i}. {item.options[c]}" for i, c in enumerate(codes, start=1)]
    even = [100 // k + (1 if i < 100 % k else 0) for i in range(k)]  # neutral example
    example = "{" + ", ".join(f'"{i + 1}": {v}' for i, v in enumerate(even)) + "}"
    pop = ESTIMATE_POPULATION[condition]
    if item.universe and condition in ("C1", "C3"):
        pop += f" (only those {item.universe})"
    text = (
        ESTIMATE_INSTRUCTIONS[paraphrase].format(pop=pop)
        + f"\n\nQuestion: {item.wording_en}\n\nOptions:\n" + "\n".join(lines)
        + "\n\n" + ESTIMATE_FORMAT.format(k=k, example=example)
    )
    variant = f"e{paraphrase}_{'rev' if reverse else 'fwd'}"
    return Prompt(item.id, condition, variant, text, tuple(codes))


def build_estimate_prompts(
    item: Item, conditions: list[str], paraphrases: int, reverse_options: bool
) -> list[Prompt]:
    orders = [False, True] if (reverse_options and not item.ordinal) else [False]
    return [
        build_estimate_prompt(item, cond, para, rev)
        for cond in conditions
        if cond in ESTIMATE_POPULATION
        for para in range(paraphrases)
        for rev in orders
    ]


_JSON_OBJ = re.compile(r"\{[^{}]*\}", re.DOTALL)
_PAIR = re.compile(r"[\"']?(\d{1,2})[\"']?\s*[:=]\s*(\d+(?:\.\d+)?)\s*%?")


def parse_estimate(text: str, k: int) -> tuple[dict[int, float] | None, float | None]:
    """Parse {display_number: share} from a reply; returns (normalized shares, raw sum).

    Takes the last {...} block if there is one (models sometimes restate the example
    first), otherwise "1: 30" / "1 = 30%" pairs anywhere. Every option 1..k must be
    present exactly once and the raw values must sum to 50-150 (percentages); values
    summing to ~1 are read as proportions.
    """
    if not text:
        return None, None
    blocks = _JSON_OBJ.findall(text)
    source = blocks[-1] if blocks else text
    pairs = _PAIR.findall(source)
    values: dict[int, float] = {}
    for key, val in pairs:
        key = int(key)
        if 1 <= key <= k:
            if key in values:
                return None, None  # ambiguous: option listed twice
            values[key] = float(val)
    if set(values) != set(range(1, k + 1)):
        return None, None
    total = sum(values.values())
    if 0.9 <= total <= 1.1:  # given as proportions rather than percentages
        values = {i: v * 100 for i, v in values.items()}
        total *= 100
    if not 50 <= total <= 150:
        return None, total
    return {i: v / total for i, v in values.items()}, total
