"""Chooses between sample mode and real Sarvam calls."""

import os
from dataclasses import dataclass

from .core.budget import Budget
from .core.speech import AskJson, SpeechToText, TextToSpeech, VoiceCloner
from .providers.sample import SampleSpeechToText, SampleTextToSpeech, sample_ask_json
from .providers.sarvam import Sarvam, Voice


@dataclass(frozen=True)
class Services:
    mode: str
    stt: SpeechToText
    tts: TextToSpeech
    ask_json: AskJson
    cloner: VoiceCloner | None = None  # sample mode has nothing to clone with
    budget: Budget | None = None  # sample mode costs nothing


SAMPLE = Services("sample", SampleSpeechToText(), SampleTextToSpeech(), sample_ask_json)
DEFAULT_DAILY_CALLS = 120  # about ten full loops


def services_from_env() -> Services:
    """Sample mode unless SPEECH_MODE says otherwise, so nothing spends credits by accident."""
    mode = os.getenv("SPEECH_MODE") or "sample"
    if mode == "sample":
        return SAMPLE
    if mode != "sarvam":
        raise RuntimeError("SPEECH_MODE must be 'sample' or 'sarvam'.")
    key = os.getenv("SARVAM_API_KEY")
    if not key:
        raise RuntimeError("SPEECH_MODE=sarvam needs SARVAM_API_KEY in .env")
    model, speaker = os.getenv("TTS_MODEL"), os.getenv("TTS_VOICE")
    voice = Voice(model, speaker) if model and speaker else None
    budget = Budget(int(os.getenv("DAILY_CALL_LIMIT") or DEFAULT_DAILY_CALLS))
    sarvam = Sarvam(key, voice, budget)
    return Services(mode, sarvam, sarvam, sarvam.ask_json, cloner=sarvam, budget=budget)
