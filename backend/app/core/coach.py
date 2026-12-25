"""TakeMetrics -> one Fix.

A fixed rule picks the worst problem and where it happened. The LLM only words
it, and its wording is thrown away if it brings in a number of its own.
"""

import re
from dataclasses import dataclass
from typing import Literal

from .measure import TakeMetrics
from .speech import AskJson, ServiceError

Metric = Literal["pause", "fillers", "loudness", "point", "fast", "slow"]

# Starting guesses for a short spoken hook. Tune them on real takes.
MAX_PAUSE_S = 1.0
MAX_SECONDS_TO_POINT = 3.0
MAX_WORDS_PER_MIN = 210
MIN_WORDS_PER_MIN = 110

PLAIN_ADVICE: dict[Metric, str] = {
    "pause": "You stopped for too long here. Carry the line straight through.",
    "fillers": "A filler word slipped in here. Leave it out and keep moving.",
    "loudness": "Your voice faded from here on. Hold your energy to the last word.",
    "point": "Your main point came late. Get to it sooner.",
    "fast": "You rushed this. Slow down so each word lands.",
    "slow": "This dragged. Pick up the pace.",
}

WORDING_PROMPT = """You coach people who record short videos. You get one delivery problem.
Tell the speaker what happened and what to do instead, in one friendly sentence of
at most 20 words. Never use numbers, times or measurements. Mention only this problem."""

WORDING_SCHEMA = {
    "type": "object",
    "properties": {"sentence": {"type": "string"}},
    "required": ["sentence"],
    "additionalProperties": False,
}


@dataclass(frozen=True)
class Problem:
    metric: Metric
    at_s: float
    severity: float  # 1.0 is right at the limit


@dataclass(frozen=True)
class Fix:
    metric: Metric  # lets the page show this same number before and after
    problem: str
    at_s: float
    say_it_like: str  # the line the voice performs


def find_problems(m: TakeMetrics) -> list[Problem]:
    """Everything over its limit, worst first. Ties keep the order written here."""
    found = [Problem("pause", m.longest_pause_at_s, m.longest_pause_s / MAX_PAUSE_S)]
    if m.fillers:
        found.append(Problem("fillers", m.fillers[0][1], 1 + len(m.fillers) * 0.25))
    if m.loudness_drop_at_s is not None:
        found.append(Problem("loudness", m.loudness_drop_at_s, 1.2))
    if m.seconds_to_point is not None:
        found.append(Problem("point", 0.0, m.seconds_to_point / MAX_SECONDS_TO_POINT))
    if m.words_per_min:
        found.append(Problem("fast", 0.0, m.words_per_min / MAX_WORDS_PER_MIN))
        found.append(Problem("slow", 0.0, MIN_WORDS_PER_MIN / m.words_per_min))
    over = [problem for problem in found if problem.severity > 1]
    return sorted(over, key=lambda problem: -problem.severity)


def word_problem(metric: Metric, ask: AskJson) -> str:
    """The LLM's sentence, or our plain one if the call fails or breaks the rules."""
    try:
        sentence = ask(WORDING_PROMPT, PLAIN_ADVICE[metric], WORDING_SCHEMA)["sentence"].strip()
    except (ServiceError, KeyError, AttributeError):
        return PLAIN_ADVICE[metric]
    usable = 0 < len(sentence) <= 180 and not re.search(r"\d", sentence)
    return sentence if usable else PLAIN_ADVICE[metric]


def pick_fix(metrics: TakeMetrics, script: str, ask: AskJson) -> Fix | None:
    """None when nothing is over its limit. We don't invent a fault to fill the slot."""
    problems = find_problems(metrics)
    if not problems:
        return None
    worst = problems[0]
    return Fix(worst.metric, word_problem(worst.metric, ask), worst.at_s, script)
