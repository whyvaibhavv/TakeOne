"""Record the director's lines. Every line is one paid Sarvam call.

From backend/:  uv run python -m scripts.director_voice SPEAKER [cue ...]

Clips land in out/director/SPEAKER/. Listen first, then copy the keepers to
app/providers/samples/, where the app picks them up by name.
"""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from app.core.budget import Budget
from app.core.director import FIX_LINES, LINES
from app.providers.sarvam import Sarvam, Voice

ROOT = Path(__file__).resolve().parents[2]


def mood_tag(cue: str) -> str:
    """Strict when something is wrong, warm only when it's earned."""
    if cue in FIX_LINES or cue == "same":
        return "<angry>"
    return "<happy>" if cue == "fixed" else ""


def main(speaker: str, cues: list[str]) -> None:
    load_dotenv(ROOT / ".env")
    voice = Voice(os.environ["TTS_MODEL"], speaker)
    # The cap equals the number of lines, so a retry can never overspend.
    sarvam = Sarvam(os.environ["SARVAM_API_KEY"], voice, Budget(len(cues)))
    folder = ROOT / "backend" / "out" / "director" / speaker
    folder.mkdir(parents=True, exist_ok=True)
    for cue in cues:
        clip = sarvam._speak(voice, mood_tag(cue) + LINES[cue].say, "hi-IN")
        (folder / f"director_{cue}.wav").write_bytes(clip)
        print(f"{cue}: saved")


if __name__ == "__main__":
    if len(sys.argv) < 2 or not set(sys.argv[2:]) <= set(LINES):
        sys.exit(f"Usage: director_voice SPEAKER [cue ...]\nCues: {', '.join(LINES)}")
    main(sys.argv[1], sys.argv[2:] or list(LINES))
