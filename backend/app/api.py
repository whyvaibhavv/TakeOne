"""FastAPI routes. Kept thin: real work belongs in app/core."""

from typing import Annotated, Literal

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, Response
from pydantic import BaseModel, Field

from .core.audio import BadAudio, read_wav
from .core.coach import find_problems, pick_fix
from .core.hooks import MAX_HOOK_CHARS, clean_line, write_hooks
from .core.measure import measure
from .core.reference import pick_reference
from .core.speech import ServiceError, Style
from .providers.sample import sample_file
from .services import Services, services_from_env
from .store import Store

MAX_RECORDING_S = 62  # 60, plus a little for a late stop
MAX_UPLOAD_BYTES = 12_000_000  # 62 s of 48 kHz stereo

Line = Annotated[str, Field(min_length=1, max_length=MAX_HOOK_CHARS)]


class PerformanceRequest(BaseModel):
    text: Line
    style: Style


class OwnVoiceRequest(BaseModel):
    voice_clip: str
    consent: Literal[True]  # anything else is refused before we touch the clip


def read_upload(upload: UploadFile) -> bytes:
    data = upload.file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise BadAudio("That recording is too large.")
    samples, rate = read_wav(data)
    if len(samples) / rate > MAX_RECORDING_S:
        raise BadAudio("Recordings can be up to 60 seconds.")
    return data


def create_app(services: Services, store: Store) -> FastAPI:
    app = FastAPI(title="Take One")

    def audio_url(audio_id: str) -> str:
        return f"/api/audio/{audio_id}"

    def perform(text: str, style: Style) -> str:
        """Each line is only ever paid for once per style."""
        key = (clean_line(text), style)
        if key not in store.performances:
            store.performances[key] = store.save_audio(services.tts.perform(*key))
        return audio_url(store.performances[key])

    @app.exception_handler(BadAudio)
    def bad_audio(_: Request, error: BadAudio) -> JSONResponse:
        return JSONResponse({"detail": str(error)}, status_code=422)

    @app.exception_handler(ServiceError)
    def service_error(_: Request, error: ServiceError) -> JSONResponse:
        return JSONResponse({"detail": str(error)}, status_code=502)

    @app.get("/api/health")
    def health() -> dict[str, str]:
        """Shows the page whether we're up, and in which mode. Never calls Sarvam."""
        return {"status": "ok", "mode": services.mode}

    @app.post("/api/dumps")
    def create_dump(audio: Annotated[UploadFile, File()]) -> dict:
        wav = read_upload(audio)
        transcript = services.stt.transcribe(wav).text
        if not transcript:
            raise BadAudio("We couldn't make out any words. Try again, a bit closer to the mic.")
        hooks = write_hooks(transcript, services.ask_json)
        clip = pick_reference(wav) if services.cloner else None
        return {
            "transcript": transcript,
            "hooks": hooks,
            "voice_clip": store.add_voice_clip(clip) if clip else None,
        }

    @app.post("/api/performances")
    def create_performance(request: PerformanceRequest) -> dict[str, str]:
        return {"audio_url": perform(request.text, request.style)}

    @app.post("/api/takes")
    def create_take(
        audio: Annotated[UploadFile, File()],
        script: Annotated[str, Form(min_length=1, max_length=MAX_HOOK_CHARS)],
        style: Annotated[Style, Form()],
        point: Annotated[str, Form(max_length=MAX_HOOK_CHARS)] = "",
    ) -> dict:
        wav = read_upload(audio)
        measure(*read_wav(wav), [])  # refuse a silent take before paying to transcribe it
        words = services.stt.transcribe_verbatim(wav).words
        take = store.add_take(script, style, measure(*read_wav(wav), words, point))
        return {
            "id": take.id,
            "metrics": take.metrics,
            "problems": [problem.metric for problem in find_problems(take.metrics)],
            "audio_url": audio_url(store.save_audio(wav)),
        }

    @app.get("/api/takes/{take_id}/fix")
    def get_fix(take_id: str) -> dict:
        take = store.takes.get(take_id)
        if take is None:
            raise HTTPException(404, "That take is gone. Record it again.")
        if not take.fix_ready:
            take.fix = pick_fix(take.metrics, take.script, services.ask_json)
            take.fix_ready = True
        if take.fix is None:
            return {"fix": None, "audio_url": None}
        try:
            example = perform(take.fix.say_it_like, take.style)
        except ServiceError:
            example = None  # the advice is still useful without the example
        return {"fix": take.fix, "audio_url": example}

    @app.post("/api/takes/{take_id}/own-voice")
    def own_voice(take_id: str, request: OwnVoiceRequest) -> dict[str, str]:
        """The take's line in the speaker's own voice. Only runs when they ask for it."""
        take, clip = store.takes.get(take_id), store.voice_clips.get(request.voice_clip)
        if take is None or clip is None or services.cloner is None:
            raise HTTPException(404, "We don't have your voice note any more. Start a new idea to try this.")
        key = (take.script, request.voice_clip)
        if key not in store.clones:
            store.clones[key] = store.save_audio(services.cloner.clone(take.script, clip))
        return {"audio_url": audio_url(store.clones[key])}

    @app.get("/api/audio/{audio_id}")
    def get_audio(audio_id: str) -> FileResponse:
        path = store.audio_path(audio_id)
        if path is None:
            raise HTTPException(404, "That audio is gone.")
        return FileResponse(path, media_type="audio/wav")

    @app.get("/api/samples/{name}")
    def get_sample(name: Literal["take_1", "take_2"]) -> Response:
        """Sample takes, for trying the loop without a mic."""
        return Response(sample_file(name), media_type="audio/wav")

    return app


app = create_app(services_from_env(), Store())
