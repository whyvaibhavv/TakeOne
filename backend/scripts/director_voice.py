"""Record the director's lines. Every line is one paid Sarvam call.

From backend/:  uv run python -m scripts.director_voice SPEAKER [--angry] [cue ...]

Clips land in out/director/SPEAKER/. Listen first, then copy the keepers to
app/providers/samples/, where the app picks them up by name.
"""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from app.core.budget import Budget
from app.core.director import CUT, FIX_LINES, LINES
from app.providers.sarvam import Sarvam, Voice

ROOT = Path(__file__).resolve().parents[2]


def script_for(cue: str, angry: bool) -> str:
    """Dry by default, so no emotion tag. --angry is there to compare against."""
    line = f"{CUT} {LINES[cue].say}" if cue in FIX_LINES else LINES[cue].say
    return f"<angry>{line}" if angry and cue in FIX_LINES else line


def main(speaker: str, cues: list[str], angry: bool) -> None:
    load_dotenv(ROOT / ".env")
    voice = Voice(os.environ["TTS_MODEL"], speaker)
    # The cap equals the number of lines, so a retry can never overspend.
    sarvam = Sarvam(os.environ["SARVAM_API_KEY"], voice, Budget(len(cues)))
    folder = ROOT / "backend" / "out" / "director" / (f"{speaker}_angry" if angry else speaker)
    folder.mkdir(parents=True, exist_ok=True)
    for cue in cues:
        clip = sarvam._speak(voice, script_for(cue, angry), "hi-IN")
        (folder / f"director_{cue}.wav").write_bytes(clip)
        print(f"{cue}: saved")


if __name__ == "__main__":
    args = [arg for arg in sys.argv[1:] if arg != "--angry"]
    if not args or not set(args[1:]) <= set(LINES):
        sys.exit(f"Usage: director_voice SPEAKER [--angry] [cue ...]\nCues: {', '.join(LINES)}")
    main(args[0], args[1:] or list(LINES), angry="--angry" in sys.argv)
