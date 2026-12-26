"""What the app needs from a speech service.

These are protocols because the voice must be swappable when beta access ends,
and because tests and sample mode need stand-ins.
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal, Protocol

Style = Literal["tired", "hype", "skeptic"]

# system prompt, user prompt, JSON schema -> parsed reply
AskJson = Callable[[str, str, dict], dict]


class ServiceError(RuntimeError):
    """A speech or language call failed. The message is safe to show."""


class LimitReached(ServiceError):
    """Today's paid calls are used up."""

    def __init__(self) -> None:
        super().__init__("Today's live tries are used up. Reload the page to use sample mode.")


@dataclass(frozen=True)
class Word:
    text: str
    start_s: float
    end_s: float


@dataclass(frozen=True)
class Transcript:
    text: str
    words: list[Word]  # empty when timings weren't asked for or aren't known


class SpeechToText(Protocol):
    def transcribe(self, wav: bytes) -> Transcript:
        """Readable text for a voice dump. No timings."""

    def transcribe_verbatim(self, wav: bytes) -> Transcript:
        """Every word as spoken, filler words included, with timings."""


class TextToSpeech(Protocol):
    def perform(self, text: str, style: Style) -> bytes:
        """The line performed in a style, as WAV."""


class VoiceCloner(Protocol):
    def clone(self, text: str, reference: bytes) -> bytes:
        """The line in the voice heard in the reference clip, as WAV."""
