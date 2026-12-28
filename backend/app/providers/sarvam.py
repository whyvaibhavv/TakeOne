"""Sarvam over plain HTTP: speech to text, the voice, and the language model.

Every call here spends credits. HTTP instead of the SDK, because the SDK version
that supports the voice is a pre-release, and one client means one retry rule.
"""

import base64
import json
import logging
import re
import time
from dataclasses import dataclass

import httpx

from ..core.audio import read_wav, split_at_quiet, write_wav
from ..core.budget import Budget
from ..core.hooks import clean_line
from ..core.speech import LimitReached, ServiceError, Style, Transcript, Word

log = logging.getLogger("uvicorn.error")

BASE_URL = "https://api.sarvam.ai"
STT_MODEL = "saaras:v4"
LLM_MODEL = "sarvam-105b"
STT_MAX_S = 29  # the limit is 30

TIMEOUT_S = 90  # the voice can take over a minute
MAX_ATTEMPTS = 3
RETRY_STATUSES = {429, 503, 504}

# Nearest supported tags to each style, and the punctuation that suits it.
STYLE_TAGS: dict[Style, tuple[str, str]] = {
    "tired": ("<sad>[SIGH] ", "."),
    "hype": ("<happy>", "!"),
    "skeptic": ("<confused>", "?"),
}


@dataclass(frozen=True)
class Voice:
    model: str  # never shown or logged
    speaker: str


# Steps in when the latest voice fails, for example once beta access ends.
# It has no emotion tags, so the styles come from pace alone.
PUBLIC_VOICE = Voice("bulbul:v3", "shubh")
PUBLIC_PACE: dict[Style, float] = {"tired": 0.85, "hype": 1.15, "skeptic": 1.0}


def redact(text: str, model: str) -> str:
    """Hide the voice model's name, however it is punctuated."""
    parts = [re.escape(part) for part in re.split(r"[\W_]+", model) if part]
    return re.sub(r"[\W_]*".join(parts), "[TTS model]", text, flags=re.IGNORECASE)


def styled_script(text: str, style: Style, with_tags: bool = True) -> str:
    tags, ending = STYLE_TAGS[style]
    return (tags if with_tags else "") + clean_line(text).rstrip(".!?।… ") + ending


def language_of(text: str) -> str:
    """Any Devanagari means Hindi or Hinglish, which the voice reads as Hindi."""
    return "hi-IN" if re.search(r"[\u0900-\u097F]", text) else "en-IN"


def timed_words(items: list[dict], offset_s: float) -> list[Word]:
    """A word without a time still counts towards pace, so it takes the time of
    the word before it instead of being dropped."""
    words, last_s = [], 0.0
    for item in items:
        start = last_s if item["start"] is None else item["start"]
        last_s = start if item["end"] is None else item["end"]
        words.append(Word(item["text"], start + offset_s, last_s + offset_s))
    return words


class Sarvam:
    """Implements SpeechToText, TextToSpeech and VoiceCloner, and provides ask_json."""

    def __init__(
        self,
        api_key: str,
        voice: Voice | None,  # None goes straight to the public voice
        budget: Budget,
        transport: httpx.BaseTransport | None = None,
    ):
        self.voice, self.budget = voice, budget
        self.client = httpx.Client(
            base_url=BASE_URL,
            headers={"api-subscription-key": api_key},
            timeout=TIMEOUT_S,
            transport=transport,  # lets tests run without the network
        )

    def _post(self, path: str, **request) -> dict:
        """Retry only 'busy' replies. A bad request fails the same way twice."""
        for attempt in range(1, MAX_ATTEMPTS + 1):
            self.budget.spend()  # retries count too
            try:
                response = self.client.post(path, **request)
            except httpx.HTTPError as error:
                raise ServiceError("Couldn't reach Sarvam. Try again in a moment.") from error
            if response.status_code not in RETRY_STATUSES or attempt == MAX_ATTEMPTS:
                break
            wait = response.headers.get("retry-after", "")
            time.sleep(min(float(wait), 10) if wait.isdigit() else 2.0**attempt)
        if response.is_error:
            detail = (redact(response.text, self.voice.model) if self.voice else response.text)[:300]
            raise ServiceError(f"Sarvam returned an error ({response.status_code}): {detail}")
        return response.json()

    def _transcribe(self, wav: bytes, options: dict) -> Transcript:
        samples, rate = read_wav(wav)
        texts, words = [], []
        for offset_s, piece in split_at_quiet(samples, rate, STT_MAX_S):
            reply = self._post(
                "/speech-to-text",
                data={"model": STT_MODEL, **options},
                files={"file": ("audio.wav", write_wav(piece, rate), "audio/wav")},
            )
            texts.append(reply["transcript"])
            words += timed_words(reply.get("words") or [], offset_s)
        return Transcript(" ".join(texts).strip(), words)

    def transcribe(self, wav: bytes) -> Transcript:
        return self._transcribe(wav, {"mode": "codemix"})

    def transcribe_verbatim(self, wav: bytes) -> Transcript:
        return self._transcribe(wav, {"mode": "verbatim", "timestamp_granularity": "word"})

    def _speak(self, voice: Voice, script: str, language: str, **settings) -> bytes:
        reply = self._post(
            "/text-to-speech",
            json={
                "text": script,
                "language_code": language,
                "model": voice.model,
                "speaker": voice.speaker,
                "output_audio_codec": "wav",
                **settings,
            },
        )
        return base64.b64decode(reply["audios"][0])

    def perform(self, text: str, style: Style) -> bytes:
        language = language_of(text)
        if self.voice:
            try:
                return self._speak(self.voice, styled_script(text, style), language)
            except LimitReached:
                raise
            except ServiceError as error:
                log.warning("Using the public voice instead. %s", error)
        script = styled_script(text, style, with_tags=False)
        return self._speak(PUBLIC_VOICE, script, language, pace=PUBLIC_PACE[style])

    def clone(self, text: str, reference: bytes) -> bytes:
        """The clip goes along with the request, so no saved voice is created."""
        line = clean_line(text)
        reply = self._post(
            "/voices/clone",
            data={
                "text": line,
                "language_code": language_of(line),
                "output_audio_codec": "wav",
                "remove_background_noise": "true",  # we record with the browser's cleanup off
            },
            files={"ref_audio": ("reference.wav", reference, "audio/wav")},
        )
        return base64.b64decode(reply["audio_b64"])

    def ask_json(self, system: str, user: str, schema: dict, **options) -> dict:
        """`options` replace the settings below, so the eval can try other models on the
        exact request the app sends."""
        reply = self._post(
            "/v2/chat/completions",
            json={
                "model": LLM_MODEL,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                # Short writing tasks. Thinking first would only add wait and cost.
                "reasoning_effort": "none",
                "response_format": {
                    "type": "json_schema",
                    "json_schema": {"name": "reply", "schema": schema, "strict": True},
                },
            }
            | options,
        )
        try:
            return json.loads(reply["choices"][0]["message"]["content"])
        except (KeyError, IndexError, TypeError, ValueError) as error:
            raise ServiceError("The language model sent back something unreadable.") from error
