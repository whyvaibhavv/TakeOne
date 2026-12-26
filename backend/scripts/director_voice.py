"""Record the director's lines. Every line is one paid Sarvam call.

From backend/:  uv run python -m scripts.director_voice SPEAKER [cue ...] [--tag angry] [--pace 1.25]

Clips land in out/director/, in a folder per voice, tag and pace. Listen first, then copy the keepers to
app/providers/samples/, where the app picks them up by name.
"""

import argparse
import os
from pathlib import Path

from dotenv import load_dotenv

from app.core.budget import Budget
from app.core.director import CUT, FIX_LINES, LINES
from app.providers.sarvam import Sarvam, Voice

ROOT = Path(__file__).resolve().parents[2]


def script_for(cue: str, tag: str) -> str:
    """Only the lines that call cut get the emotion. He approves in his normal voice."""
    if cue not in FIX_LINES:
        return LINES[cue].say
    return f"<{tag}>{CUT} {LINES[cue].say}" if tag else f"{CUT} {LINES[cue].say}"


def main(speaker: str, cues: list[str], tag: str, pace: float) -> None:
    load_dotenv(ROOT / ".env")
    voice = Voice(os.environ["TTS_MODEL"], speaker)
    # The cap equals the number of lines, so a retry can never overspend.
    sarvam = Sarvam(os.environ["SARVAM_API_KEY"], voice, Budget(len(cues)))
    folder = ROOT / "backend" / "out" / "director" / f"{speaker}_{tag or 'dry'}_{pace}"
    folder.mkdir(parents=True, exist_ok=True)
    for cue in cues:
        clip = sarvam._speak(voice, script_for(cue, tag), "hi-IN", pace=pace)
        (folder / f"director_{cue}.wav").write_bytes(clip)
        print(f"{cue}: saved")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("speaker")
    parser.add_argument("cues", nargs="*", help=", ".join(LINES))
    parser.add_argument("--tag", choices=["angry", "shout"], default="")
    parser.add_argument("--pace", type=float, default=1.0)
    args = parser.parse_args()
    if not set(args.cues) <= set(LINES):
        parser.error(f"Cues are: {', '.join(LINES)}")
    main(args.speaker, args.cues or list(LINES), args.tag, args.pace)
