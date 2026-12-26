"""Voice note -> the short clip a cloned voice is made from.

The clone copies the pace and pauses of its clip as well as the voice, so we send
the steadiest stretch of the note, not simply its start.
"""

import numpy as np

from .audio import FRAME_S, loudness_db, read_wav, write_wav
from .measure import speech_mask

CLIP_S = 12.0  # Sarvam suggests 10 to 15, and refuses more than 15
STEP_FRAMES = 25
MAX_QUIET_S = 1.5  # a longer gap would teach the clone to pause

# Sarvam's suggested recording level.
TARGET_DB = -20.0
MAX_PEAK = 10 ** (-3 / 20)


def longest_quiet(speaking: np.ndarray) -> int:
    """Length of the longest run of frames without speech, ends included."""
    edges = np.flatnonzero(np.concatenate([[True], speaking, [True]]))
    return int(np.diff(edges).max()) - 1


def at_good_level(samples: np.ndarray) -> np.ndarray:
    rms, peak = np.sqrt(np.mean(samples**2)), np.abs(samples).max()
    return samples * min(10 ** (TARGET_DB / 20) / rms, MAX_PEAK / peak)


def pick_reference(wav: bytes) -> bytes | None:
    """None when the note is too short or too broken up to copy a voice from."""
    samples, rate = read_wav(wav)
    if len(samples) < CLIP_S * rate:
        return None
    speaking = speech_mask(loudness_db(samples, rate))
    size = int(CLIP_S / FRAME_S)
    starts = range(0, max(len(speaking) - size, 0) + 1, STEP_FRAMES)
    quiet, start = min((longest_quiet(speaking[s : s + size]), s) for s in starts)
    if quiet * FRAME_S > MAX_QUIET_S:
        return None
    first = int(start * FRAME_S * rate)
    return write_wav(at_good_level(samples[first : first + int(CLIP_S * rate)]), rate)
