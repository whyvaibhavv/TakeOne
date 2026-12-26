"""Did the voice follow the style it was asked for? Measured like any other take.

Two things can fairly be expected of pace: tired is the slowest of the three and
hype is the fastest. Skeptic has no check, because we found no measurement it
should clearly change.
"""

from dataclasses import dataclass

from .audio import read_wav
from .measure import measure
from .speech import Style, Word


@dataclass(frozen=True)
class Clip:
    name: str
    language: str
    style: Style
    text: str
    wav: bytes


def measure_clip(clip: Clip) -> dict:
    """The script is known, so its words can be counted without a transcript."""
    words = [Word(word, 0, 0) for word in clip.text.split()]
    metrics = measure(*read_wav(clip.wav), words)
    return {
        "name": clip.name,
        "style": clip.style,
        "words_per_min": metrics.words_per_min,
        "longest_pause_s": metrics.longest_pause_s,
    }


def report_line(clips: list[Clip]) -> dict:
    """One line in all three styles."""
    results = [measure_clip(clip) for clip in clips]
    pace = {result["style"]: result["words_per_min"] for result in results}
    return {
        "language": clips[0].language,
        "text": clips[0].text,
        "clips": results,
        "checks": {
            "tired_slowest": pace["tired"] == min(pace.values()),
            "hype_fastest": pace["hype"] == max(pace.values()),
        },
    }


def build_report(clips: list[Clip]) -> dict:
    languages = dict.fromkeys(clip.language for clip in clips)
    lines = [report_line([clip for clip in clips if clip.language == language]) for language in languages]
    checks = [passed for line in lines for passed in line["checks"].values()]
    return {"passed": sum(checks), "total": len(checks), "lines": lines}
