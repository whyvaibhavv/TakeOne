"""Measure sounds built here, so every right answer is known in advance."""

import numpy as np
import pytest

from app.core.audio import BadAudio, read_wav, split_at_quiet, write_wav
from app.core.measure import find_fillers, find_point, measure
from app.core.speech import Word

RATE = 16000


def voice(seconds: float, level: float = 0.5) -> np.ndarray:
    t = np.arange(int(seconds * RATE)) / RATE
    return level * sum(np.sin(2 * np.pi * 150 * k * t) / k for k in range(1, 5)) / 2


def silence(seconds: float) -> np.ndarray:
    return np.zeros(int(seconds * RATE))


def words(text: str, start: float = 0.0, step: float = 0.4) -> list[Word]:
    return [Word(w, start + i * step, start + i * step + 0.3) for i, w in enumerate(text.split())]


def test_finds_the_longest_pause_and_ignores_silence_at_the_ends():
    take = np.concatenate(
        [silence(2), voice(1), silence(0.3), voice(1), silence(1.5), voice(1), silence(3)]
    )
    m = measure(take, RATE, [])
    assert m.longest_pause_s == pytest.approx(1.5, abs=0.05)
    assert m.longest_pause_at_s == pytest.approx(4.3, abs=0.05)
    assert m.duration_s == pytest.approx(4.8, abs=0.05)


def test_pause_is_found_over_background_noise():
    take = np.concatenate([voice(1.5), silence(1.2), voice(1.5)])
    noise = np.random.default_rng(1).normal(0, 0.01, len(take))
    m = measure(take + noise, RATE, [])
    assert m.longest_pause_s == pytest.approx(1.2, abs=0.05)


def test_a_click_does_not_split_a_pause():
    click = voice(0.01)
    take = np.concatenate([voice(1), silence(0.7), click, silence(0.7), voice(1)])
    assert measure(take, RATE, []).longest_pause_s == pytest.approx(1.4, abs=0.05)


def test_steady_speech_has_no_pause_and_no_drop():
    m = measure(voice(4), RATE, [])
    assert m.longest_pause_s == 0
    assert m.loudness_drop_at_s is None


def test_finds_where_the_voice_fades():
    m = measure(np.concatenate([voice(3, 0.6), voice(3, 0.2)]), RATE, [])
    assert m.loudness_drop_at_s == pytest.approx(3.0, abs=0.6)


def test_a_dip_that_recovers_is_not_a_fade():
    take = np.concatenate([voice(2, 0.6), voice(1.5, 0.2), voice(2, 0.6)])
    assert measure(take, RATE, []).loudness_drop_at_s is None


def test_pace_leaves_out_filler_words():
    m = measure(voice(3), RATE, words("one um two three four five six"))
    assert m.words_per_min == pytest.approx(120, abs=2)


def test_pace_is_unknown_without_a_transcript():
    assert measure(voice(3), RATE, []).words_per_min is None


def test_fillers_in_both_scripts_with_punctuation():
    assert find_fillers(words("Um, यह हम्म... अच्छा है")) == [("um", 0.0), ("हम्म", 0.8)]


def test_point_is_found_through_fillers_and_case():
    spoken = words("One small change and um People watch, till the end")
    assert find_point(spoken, "people watch") == pytest.approx(2.0)
    assert find_point(spoken, "never said") is None
    assert find_point(spoken, "") is None


def test_same_take_same_numbers():
    take = np.concatenate([voice(1), silence(0.5), voice(1.3, 0.3)])
    assert measure(take, RATE, []) == measure(take, RATE, [])


def test_silence_and_junk_are_refused():
    with pytest.raises(BadAudio):
        measure(silence(2), RATE, [])
    with pytest.raises(BadAudio):
        read_wav(b"not audio")


def test_cut_off_files_still_load_and_very_low_rates_are_refused():
    samples, rate = read_wav(write_wav(voice(1), RATE)[:-1])
    assert (len(samples), rate) == (RATE - 1, RATE)
    with pytest.raises(BadAudio):
        read_wav(write_wav(voice(1), 50))


def test_long_audio_is_cut_at_a_quiet_moment():
    take = np.concatenate([voice(27), silence(0.5), voice(30)])
    pieces = split_at_quiet(take, RATE, 29)
    assert [round(start) for start, _ in pieces] == [0, 27, 56][: len(pieces)]
    assert all(len(piece) / RATE <= 29 for _, piece in pieces)
    assert sum(len(piece) for _, piece in pieces) == len(take)


def test_wav_round_trip():
    samples, rate = read_wav(write_wav(voice(0.5), RATE))
    assert rate == RATE
    assert np.allclose(samples, voice(0.5), atol=1e-3)
