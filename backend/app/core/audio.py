"""WAV reading and loudness. Everything that measures sound starts here."""

import io
import wave

import numpy as np

FRAME_S = 0.01
WINDOW_S = 0.03


class BadAudio(ValueError):
    """The upload can't be used. The message is written for the user."""


def read_wav(data: bytes) -> tuple[np.ndarray, int]:
    """Return mono samples from -1 to 1, and the sample rate."""
    try:
        with wave.open(io.BytesIO(data)) as wav:
            if wav.getsampwidth() != 2:
                raise BadAudio("The audio must be a 16-bit WAV file.")
            samples = np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2")
            channels, rate = wav.getnchannels(), wav.getframerate()
    except (wave.Error, EOFError) as error:
        raise BadAudio("That recording isn't a WAV file we can read.") from error
    return samples.reshape(-1, channels).mean(axis=1) / 32768, rate


def write_wav(samples: np.ndarray, rate: int) -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        wav.writeframes((np.clip(samples, -1, 1) * 32767).astype("<i2").tobytes())
    return buffer.getvalue()


def loudness_db(samples: np.ndarray, rate: int) -> np.ndarray:
    """Loudness of a 30 ms window, every 10 ms."""
    hop, window = int(rate * FRAME_S), int(rate * WINDOW_S)
    if len(samples) < window:
        return np.array([])
    power = np.concatenate([[0.0], np.cumsum(samples**2)])
    starts = np.arange(0, len(samples) - window + 1, hop)
    return 10 * np.log10((power[starts + window] - power[starts]) / window + 1e-10)


def split_at_quiet(samples: np.ndarray, rate: int, max_s: float) -> list[tuple[float, np.ndarray]]:
    """Cut long audio into pieces of at most max_s, each with its start time.

    Speech to text takes 30 seconds per request. Cutting at the quietest moment
    in the last 5 seconds keeps the cut from landing in the middle of a word.
    """
    pieces, start = [], 0
    while (len(samples) - start) / rate > max_s:
        end = start + int(max_s * rate)
        search_from = end - 5 * rate
        quietest = int(np.argmin(loudness_db(samples[search_from:end], rate)))
        cut = search_from + int((quietest * FRAME_S + WINDOW_S / 2) * rate)
        pieces.append((start / rate, samples[start:cut]))
        start = cut
    return [*pieces, (start / rate, samples[start:])]
