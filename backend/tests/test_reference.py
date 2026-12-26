"""Which part of a voice note gets used for the clone."""

import numpy as np
import pytest

from app.core.audio import loudness_db, read_wav, write_wav
from app.core.measure import longest_pause, speech_mask, speech_segments
from app.core.reference import CLIP_S, pick_reference

RATE = 16000


def talk(seconds, level=0.1):
    """Half-second words with short gaps."""
    t = np.arange(int(seconds * RATE)) / RATE
    return level * np.sin(2 * np.pi * 180 * t) * (t % 0.6 < 0.5)


def quiet(seconds):
    return np.zeros(int(seconds * RATE))


def test_picks_the_steady_part_at_a_good_level():
    note = np.concatenate([talk(5), quiet(3), talk(5), quiet(3), talk(14)])
    samples, rate = read_wav(pick_reference(write_wav(note, RATE)))
    assert len(samples) / rate == pytest.approx(CLIP_S)
    segments = speech_segments(speech_mask(loudness_db(samples, rate)))
    assert longest_pause(segments)[0] < 0.3
    assert 20 * np.log10(np.sqrt(np.mean(samples**2))) == pytest.approx(-20, abs=0.5)


def test_loud_notes_are_not_pushed_into_clipping():
    samples, _ = read_wav(pick_reference(write_wav(talk(13, level=1.0), RATE)))
    assert np.abs(samples).max() < 0.71


def test_short_or_broken_up_notes_are_not_used():
    assert pick_reference(write_wav(talk(11), RATE)) is None
    halting = np.concatenate([np.concatenate([talk(2), quiet(2.5)]) for _ in range(6)])
    assert pick_reference(write_wav(halting, RATE)) is None
