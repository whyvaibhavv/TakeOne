"""Sample mode: saved clips and fixed text instead of Sarvam calls.

It costs nothing and keeps working after beta access ends. It never pretends to
have heard a real recording: anything it can't know is left empty.
"""

from pathlib import Path

from ..core.director import LINES
from ..core.hooks import STYLES, Hook
from ..core.report import Clip
from ..core.speech import ServiceError, Style, Transcript, Word

FOLDER = Path(__file__).resolve().parent / "samples"

# The voice test: one line in three languages and three styles.
TEST_LINES = {
    "hindi": "बस एक छोटा सा बदलाव और लोग आख़िर तक देखते हैं",
    "hinglish": "बस एक छोटा सा change और लोग video end तक देखते हैं",
    "english": "One small change and people watch till the end",
}

# Sample mode uses some of those clips under its own names.
ALIASES = {
    "tired": "hinglish_tired",
    "hype": "english_hype",
    "skeptic": "hindi_skeptic",
    "take_2": "english_hype",
}

# What the page may ask for by name.
PLAYABLE = (
    {"take_1", "take_2"}
    | {f"{language}_{style}" for language in TEST_LINES for style in STYLES}
    | {f"director_{cue}" for cue in LINES}
)

DUMP_TEXT = (
    "I post reels after work and people drop off in the first few seconds. "
    "Then I changed one small thing in how I start, and they stayed till the end."
)

# The three lines that have a saved performance.
HOOKS = [
    Hook("tired", "बस एक छोटा सा change, और लोग video end तक देखते हैं", "end तक देखते हैं"),
    Hook("hype", "One small change, and people watch till the end", "people watch"),
    Hook("skeptic", "बस एक छोटा सा बदलाव, और लोग आख़िर तक देखते हैं", "आख़िर तक देखते हैं"),
]

# Both sample takes are the "hype" clip; take 1 has 1.6 s of silence added in the
# middle. The times come from a real transcript of each half.
_FIRST_HALF = [("One", 0.03), ("small", 0.35), ("change", 0.75)]
_SECOND_HALF = [
    ("and", 1.51), ("people", 1.73), ("watch", 2.09), ("till", 2.45), ("the", 2.69), ("end.", 2.87),
]  # fmt: skip


def _take_words(added_silence_s: float) -> list[Word]:
    late = [(text, start + added_silence_s) for text, start in _SECOND_HALF]
    return [Word(text, start, start + 0.15) for text, start in _FIRST_HALF + late]


TAKE_WORDS = {"take_1": _take_words(1.6), "take_2": _take_words(0.0)}


def sample_file(name: str) -> bytes:
    return (FOLDER / f"{ALIASES.get(name, name)}.wav").read_bytes()


def has_sample(name: str) -> bool:
    return name in PLAYABLE and (FOLDER / f"{ALIASES.get(name, name)}.wav").is_file()


def report_clips() -> list[Clip]:
    return [
        Clip(f"{language}_{style}", language, style, text, sample_file(f"{language}_{style}"))
        for language, text in TEST_LINES.items()
        for style in STYLES
    ]


class SampleSpeechToText:
    def transcribe(self, wav: bytes) -> Transcript:
        return Transcript(DUMP_TEXT, [])

    def transcribe_verbatim(self, wav: bytes) -> Transcript:
        for name, words in TAKE_WORDS.items():
            if wav == sample_file(name):
                return Transcript(" ".join(word.text for word in words), words)
        return Transcript("", [])


class SampleTextToSpeech:
    def perform(self, text: str, style: Style) -> bytes:
        if any((hook.text, hook.style) == (text, style) for hook in HOOKS):
            return sample_file(style)
        raise ServiceError("Sample mode can only play the original lines, not edited ones.")


def sample_ask_json(system: str, user: str, schema: dict) -> dict:
    """The saved hooks. Finding hooks is the only thing the app asks a model for."""
    return {"hooks": [vars(hook) for hook in HOOKS]}
