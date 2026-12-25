# /// script
# requires-python = ">=3.11"
# dependencies = ["httpx>=0.27", "numpy>=1.26", "praat-parselmouth>=0.4.5", "python-dotenv>=1.0"]
# ///
"""Step 0: can Sarvam's latest TTS model perform one hook in three styles?

Makes 9 clips (3 languages x 3 styles), prints four measurements for each, and
writes shuffled, unlabelled copies for a blind listening test.

Run from anywhere:  uv run backend/scripts/voice_test.py
"""

import base64
import os
import random
import re
import shutil
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import httpx
import numpy as np
import parselmouth
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "backend" / "out" / "voice_test"
API_URL = "https://api.sarvam.ai/text-to-speech"

FRAME_S = 0.01
SILENCE_BELOW_PEAK_DB = 25
PITCH_FLOOR_HZ, PITCH_CEILING_HZ = 75, 500
RETRY_STATUSES = {429, 503, 504}
MAX_ATTEMPTS = 4

# Same words in every style, so a listener can only go by the performance.
# {beat} is the one spot where styles may differ in punctuation.
# Hinglish keeps Hindi words in Devanagari because the voice reads those better.
HOOKS = {
    "hindi": ("hi-IN", "बस एक छोटा सा बदलाव{beat} और लोग आख़िर तक देखते हैं"),
    "hinglish": ("hi-IN", "बस एक छोटा सा change{beat} और लोग video end तक देखते हैं"),
    "english": ("en-IN", "One small change{beat} and people watch till the end"),
}


@dataclass(frozen=True)
class Style:
    """How a style is asked for: tags before the line, then its punctuation."""

    tags: str
    beat: str
    ending: str


# The voice has no "tired" or "skeptic" setting, so each style uses the nearest
# tags. Pace, pitch and loudness stay at their defaults: turning those knobs
# would make us measure our own settings instead of the performance.
STYLES = {
    "tired": Style(tags="<sad>[SIGH] ", beat="...", ending="."),
    "hype": Style(tags="<happy>", beat=",", ending="!"),
    "skeptic": Style(tags="<confused>", beat="...", ending="?"),
}


@dataclass(frozen=True)
class Config:
    api_key: str
    model: str
    voice: str


@dataclass(frozen=True)
class ClipMetrics:
    words_per_min: float
    longest_pause_s: float
    loudness_range_db: float
    pitch_range_st: float


# --- Setup ---------------------------------------------------------------


def load_config() -> Config:
    """Read settings from .env. The voice sits beside the model because voice
    IDs only work with certain models, so the two get swapped together."""
    load_dotenv(ROOT / ".env")
    names = ("SARVAM_API_KEY", "TTS_MODEL", "TTS_VOICE")
    missing = [name for name in names if not os.getenv(name)]
    if missing:
        sys.exit(f"Fill in {', '.join(missing)} in {ROOT / '.env'}")
    return Config(*(os.environ[name] for name in names))


def redact(text: str, model: str) -> str:
    """Hide the model name in API messages, however it is punctuated."""
    parts = [re.escape(part) for part in re.split(r"[\W_]+", model) if part]
    return re.sub(r"[\W_]*".join(parts), "[TTS model]", text, flags=re.IGNORECASE)


# --- Making a clip -------------------------------------------------------


def script_for(hook: str, style: Style) -> str:
    return style.tags + hook.format(beat=style.beat) + style.ending


def retry_delay(response: httpx.Response, attempt: int) -> float:
    """Wait as long as the API asks, or 2, 4, 8 seconds if it doesn't say."""
    header = response.headers.get("retry-after", "")
    return float(header) if header.isdigit() else 2.0**attempt


def post_with_retry(client: httpx.Client, body: dict) -> httpx.Response:
    """Retry only 'busy' replies. A bad key or bad text fails the same way twice."""
    for attempt in range(1, MAX_ATTEMPTS + 1):
        response = client.post(API_URL, json=body)
        if response.status_code not in RETRY_STATUSES or attempt == MAX_ATTEMPTS:
            break
        time.sleep(retry_delay(response, attempt))
    return response


def synthesize(client: httpx.Client, config: Config, text: str, language: str) -> bytes:
    """One request, one take. The app will play first takes, so we judge those."""
    body = {
        "text": text,
        "language_code": language,
        "model": config.model,
        "speaker": config.voice,
        "output_audio_codec": "wav",
    }
    response = post_with_retry(client, body)
    if response.is_error:
        message = redact(response.text, config.model)
        sys.exit(f"Voice request failed ({response.status_code}): {message}")
    payload = response.json()
    if payload.get("warnings"):
        warning = redact(str(payload["warnings"]), config.model)
        print(f"  warning (request {payload.get('request_id')}): {warning}")
    return base64.b64decode(payload["audios"][0])


# --- Measuring a clip ----------------------------------------------------


def loudness_curve(sound: parselmouth.Sound) -> tuple[np.ndarray, np.ndarray]:
    """Loudness in dB every 10 ms, with the time of each value."""
    curve = sound.to_intensity(minimum_pitch=PITCH_FLOOR_HZ, time_step=FRAME_S)
    return curve.xs(), curve.values[0]


def find_speech(loudness: np.ndarray) -> np.ndarray:
    """Mark frames near the clip's own peak, so a quiet clip isn't all 'pause'."""
    return loudness > np.percentile(loudness, 95) - SILENCE_BELOW_PEAK_DB


def longest_pause(times: np.ndarray) -> float:
    """Biggest gap between speech frames. Silence at either end never counts."""
    gap = float(np.max(np.diff(times), initial=0.0))
    return gap if gap > 2 * FRAME_S else 0.0


def spread(values: np.ndarray, low: int, high: int) -> float:
    """Percentiles instead of min and max, so one glitchy frame can't set it."""
    return float(np.percentile(values, high) - np.percentile(values, low))


def pitch_range(sound: parselmouth.Sound) -> float:
    """In semitones, which match how we hear pitch, so any two voices compare."""
    pitch = sound.to_pitch_ac(
        time_step=FRAME_S, pitch_floor=PITCH_FLOOR_HZ, pitch_ceiling=PITCH_CEILING_HZ
    )
    hertz = pitch.selected_array["frequency"]
    voiced = hertz[hertz > 0]
    return spread(12 * np.log2(voiced), 5, 95) if voiced.size else 0.0


def measure(path: Path, word_count: int) -> ClipMetrics:
    """Word count comes from the script we sent, so no transcription is needed."""
    sound = parselmouth.Sound(str(path))
    times, loudness = loudness_curve(sound)
    speech = find_speech(loudness)
    spoken = times[speech]
    return ClipMetrics(
        words_per_min=word_count / (spoken[-1] - spoken[0]) * 60,
        longest_pause_s=longest_pause(spoken),
        loudness_range_db=spread(loudness[speech], 10, 95),
        pitch_range_st=pitch_range(sound),
    )


# --- Output --------------------------------------------------------------


def print_header() -> None:
    print(f"{'clip':<18}{'words/min':>10}{'pause s':>9}{'loud dB':>9}{'pitch st':>10}")


def print_row(name: str, m: ClipMetrics) -> None:
    print(
        f"{name:<18}{m.words_per_min:>10.0f}{m.longest_pause_s:>9.2f}"
        f"{m.loudness_range_db:>9.1f}{m.pitch_range_st:>10.1f}"
    )


def write_blind_copies(clips: list[Path], folder: Path) -> None:
    """Shuffled copies for the friend test. The key sits outside their folder."""
    blind = folder / "blind"
    blind.mkdir()
    shuffled = random.sample(clips, len(clips))
    for number, clip in enumerate(shuffled, start=1):
        shutil.copy(clip, blind / f"clip_{number}.wav")
    key = [f"clip_{number}: {clip.stem}" for number, clip in enumerate(shuffled, start=1)]
    (folder / "answer_key.txt").write_text("\n".join(key) + "\n")


def make_clip(
    client: httpx.Client, config: Config, folder: Path, language: str, style: str
) -> Path:
    code, hook = HOOKS[language]
    path = folder / f"{language}_{style}.wav"
    path.write_bytes(synthesize(client, config, script_for(hook, STYLES[style]), code))
    print_row(path.stem, measure(path, len(hook.split())))
    return path


def main() -> None:
    config = load_config()
    # A new folder per run, so a failed rerun can't cost us clips we already have.
    folder = OUT / time.strftime("%Y%m%d-%H%M%S")
    folder.mkdir(parents=True)
    print_header()
    # One at a time: slower, but nine quick requests can't trip a rate limit.
    headers = {"api-subscription-key": config.api_key}
    with httpx.Client(headers=headers, timeout=90) as client:
        clips = [
            make_clip(client, config, folder, language, style)
            for language in HOOKS
            for style in STYLES
        ]
    write_blind_copies(clips, folder)
    print(f"\nLabelled clips: {folder}\nFor the blind test: {folder / 'blind'}")


if __name__ == "__main__":
    main()
