"""Audio + word timings -> TakeMetrics.

No model is involved, so the same take always gets the same numbers. Pauses and
loudness come from the sound itself, not from word timings, so they hold up even
when the transcript is wrong.
"""

import re
from dataclasses import dataclass

import numpy as np

from .audio import FRAME_S, BadAudio, loudness_db
from .speech import Word

# Only sounds that are never real words. "Like" and "matlab" can be either, and a
# wrong accusation is worse than a missed one.
FILLERS = {
    "um", "umm", "uhm", "uh", "uhh", "er", "erm", "hmm", "hm",
    "उम", "उम्म", "अम्म", "हम्म", "उह", "अं",
}  # fmt: skip

MIN_SPEECH_FRAMES = 5  # shorter bursts are clicks or breaths, not speech
LOUDNESS_DROP_DB = 6.0
DROP_WINDOW_FRAMES = 100  # one second


@dataclass(frozen=True)
class TakeMetrics:
    """All times are seconds from the start of the file, so a player can seek to them."""

    duration_s: float  # first sound to last sound, so slow button presses don't count
    words_per_min: float | None  # None when there is no transcript
    longest_pause_s: float
    longest_pause_at_s: float
    fillers: list[tuple[str, float]]  # word, second
    seconds_to_point: float | None  # None when it can't be found
    loudness_drop_at_s: float | None


def plain(word: str) -> str:
    """Lowercase, without punctuation. The range keeps Hindi vowel signs."""
    return re.sub(r"[^\w\u0900-\u0963]+", "", word.lower())


def speech_mask(loudness: np.ndarray) -> np.ndarray:
    """Which frames are speech, judged against this take's own loud and quiet
    levels, so neither a quiet speaker nor a humming fan breaks it."""
    loud, floor = np.percentile(loudness, 95), np.percentile(loudness, 5)
    threshold = min(max(loud - 25, floor + 6), loud - 10)
    return loudness > threshold


def speech_segments(mask: np.ndarray) -> list[tuple[int, int]]:
    """Runs of speech as (first frame, frame after the last)."""
    edges = np.flatnonzero(np.diff(np.concatenate([[0], mask.astype(int), [0]])))
    runs = zip(edges[::2].tolist(), edges[1::2].tolist())
    return [(start, end) for start, end in runs if end - start >= MIN_SPEECH_FRAMES]


def longest_pause(segments: list[tuple[int, int]]) -> tuple[float, float]:
    """(length, start). Only gaps between speech, so silence at the ends is ignored."""
    gaps = [(nxt[0] - cur[1], cur[1]) for cur, nxt in zip(segments, segments[1:])]
    length, start = max(gaps, default=(0, segments[0][0]), key=lambda gap: gap[0])
    return length * FRAME_S, start * FRAME_S


def loudness_drop(loudness: np.ndarray, segments: list[tuple[int, int]]) -> float | None:
    """When the voice drops well below its opening level and stays there.

    'Stays there' matters: every sentence dips at the end, and that isn't a fault.
    """
    frames = np.concatenate([np.arange(start, end) for start, end in segments])
    if len(frames) < 2 * DROP_WINDOW_FRAMES:
        return None
    levels = loudness[frames]
    limit = np.median(levels[: len(levels) // 3]) - LOUDNESS_DROP_DB
    starts = range(0, len(levels) - DROP_WINDOW_FRAMES + 1, 10)
    quiet = [np.median(levels[s : s + DROP_WINDOW_FRAMES]) <= limit for s in starts]
    if not quiet[-1]:
        return None
    last_loud = max((i for i, is_quiet in enumerate(quiet) if not is_quiet), default=-1)
    return float(frames[starts[last_loud + 1]] * FRAME_S)


def find_fillers(words: list[Word]) -> list[tuple[str, float]]:
    return [(plain(w.text), w.start_s) for w in words if plain(w.text) in FILLERS]


def find_point(words: list[Word], point: str) -> float | None:
    """When the key phrase starts. Filler words in the middle of it are skipped."""
    target = [plain(word) for word in point.split() if plain(word)]
    spoken = [(plain(w.text), w.start_s) for w in words if plain(w.text) not in FILLERS]
    for i in range(len(spoken) - len(target) + 1):
        if target and [text for text, _ in spoken[i : i + len(target)]] == target:
            return spoken[i][1]
    return None


def measure(samples: np.ndarray, rate: int, words: list[Word], point: str = "") -> TakeMetrics:
    loudness = loudness_db(samples, rate)
    if not loudness.size or np.percentile(loudness, 95) < -55:
        raise BadAudio("We couldn't hear anything. Check your mic and try again.")
    segments = speech_segments(speech_mask(loudness))
    if not segments:
        raise BadAudio("We couldn't find any speech in that take. Try again.")

    start_s, end_s = segments[0][0] * FRAME_S, segments[-1][1] * FRAME_S
    pause_s, pause_at_s = longest_pause(segments)
    point_at_s = find_point(words, point)
    fillers = find_fillers(words)
    spoken_words = len(words) - len(fillers)
    return TakeMetrics(
        duration_s=round(end_s - start_s, 2),
        words_per_min=round(spoken_words / (end_s - start_s) * 60, 1) if words else None,
        longest_pause_s=round(pause_s, 2),
        longest_pause_at_s=round(pause_at_s, 2),
        fillers=fillers,
        seconds_to_point=None if point_at_s is None else round(max(point_at_s - start_s, 0), 2),
        loudness_drop_at_s=loudness_drop(loudness, segments),
    )
