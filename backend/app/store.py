"""Takes in memory, audio in a temp folder. A restart forgets everything, so
nobody's voice is kept."""

from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from .core.coach import Fix
from .core.measure import TakeMetrics
from .core.speech import Style


@dataclass
class Take:
    id: str
    script: str
    style: Style
    metrics: TakeMetrics
    fix: Fix | None = None
    fix_ready: bool = False  # tells "no fix needed" apart from "not worked out yet"


class Store:
    def __init__(self) -> None:
        self.takes: dict[str, Take] = {}
        self.performances: dict[tuple[str, Style], str] = {}  # saves paying twice for a line
        self.voice_clips: dict[str, bytes] = {}  # only used if the speaker agrees to a clone
        self.clones: dict[tuple[str, str], str] = {}  # (line, voice clip) -> audio
        self._folder = TemporaryDirectory(prefix="takeone-")
        self._audio: dict[str, Path] = {}

    def save_audio(self, wav: bytes) -> str:
        audio_id = uuid4().hex
        path = Path(self._folder.name) / f"{audio_id}.wav"
        path.write_bytes(wav)
        self._audio[audio_id] = path
        return audio_id

    def add_voice_clip(self, wav: bytes) -> str:
        """Kept apart from other audio, so it can't be fetched from the server."""
        clip_id = uuid4().hex
        self.voice_clips[clip_id] = wav
        return clip_id

    def audio_path(self, audio_id: str) -> Path | None:
        """Looked up, never built from the request, so an ID can't be used as a path."""
        return self._audio.get(audio_id)

    def add_take(self, script: str, style: Style, metrics: TakeMetrics) -> Take:
        take = Take(uuid4().hex, script, style, metrics)
        self.takes[take.id] = take
        return take
