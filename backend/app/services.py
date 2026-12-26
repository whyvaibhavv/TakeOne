"""Chooses between sample mode and real Sarvam calls."""

import os
from dataclasses import dataclass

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


def services_from_env() -> Services:
    """Sample mode unless SPEECH_MODE says otherwise, so nothing spends credits by accident."""
    mode = os.getenv("SPEECH_MODE") or "sample"
    if mode == "sample":
        return Services(mode, SampleSpeechToText(), SampleTextToSpeech(), sample_ask_json)
    if mode != "sarvam":
        raise RuntimeError("SPEECH_MODE must be 'sample' or 'sarvam'.")
    names = ("SARVAM_API_KEY", "TTS_MODEL", "TTS_VOICE")
    missing = [name for name in names if not os.getenv(name)]
    if missing:
        raise RuntimeError(f"SPEECH_MODE=sarvam needs {', '.join(missing)} in .env")
    sarvam = Sarvam(os.environ["SARVAM_API_KEY"], Voice(os.environ["TTS_MODEL"], os.environ["TTS_VOICE"]))
    return Services(mode, sarvam, sarvam, sarvam.ask_json, cloner=sarvam)
