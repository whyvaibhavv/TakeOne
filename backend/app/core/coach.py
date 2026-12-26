"""TakeMetrics -> one Fix.

A fixed rule picks the worst problem and where it happened. The director has a
written line for each one, so no model is involved and the same take always
gets the same note.
"""

from dataclasses import dataclass

from .director import FIX_LINES, Metric
from .measure import TakeMetrics

# Starting guesses for a short spoken hook. Tune them on real takes.
MAX_PAUSE_S = 1.0
MAX_SECONDS_TO_POINT = 3.0
MAX_WORDS_PER_MIN = 210
MIN_WORDS_PER_MIN = 110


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


def pick_fix(metrics: TakeMetrics, script: str) -> Fix | None:
    """None when nothing is over its limit. We don't invent a fault to fill the slot."""
    problems = find_problems(metrics)
    if not problems:
        return None
    worst = problems[0]
    return Fix(worst.metric, FIX_LINES[worst.metric].english, worst.at_s, script)
