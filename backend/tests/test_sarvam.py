"""The real client against fake replies. Nothing here reaches the network."""

import base64
import json

import httpx
import numpy as np
import pytest

from app.core.audio import write_wav
from app.core.budget import Budget
from app.core.speech import LimitReached, ServiceError
from app.providers import sarvam

SECRET_MODEL = "foo:v9-max"


def client_for(handler, voice=sarvam.Voice(SECRET_MODEL, "someone"), calls=100) -> sarvam.Sarvam:
    return sarvam.Sarvam("key", voice, Budget(calls), transport=httpx.MockTransport(handler))


def noise(seconds: float) -> bytes:
    rng = np.random.default_rng(0)
    return write_wav(rng.normal(0, 0.1, int(seconds * 16000)), 16000)


def test_voice_gets_tags_and_language():
    sent = {}

    def handler(request):
        sent.update(json.loads(request.content))
        return httpx.Response(200, json={"audios": [base64.b64encode(b"wav").decode()]})

    assert client_for(handler).perform("बस एक change.", "tired") == b"wav"
    assert sent["text"] == "<sad>[SIGH] बस एक change."
    assert (sent["language_code"], sent["model"]) == ("hi-IN", SECRET_MODEL)


def test_long_audio_is_split_and_times_are_shifted():
    calls = []

    def handler(request):
        calls.append(request.content)
        words = [{"text": "hi", "start": 1.0, "end": 1.2}, {"text": "there", "start": None, "end": None}]
        return httpx.Response(200, json={"transcript": "hi there", "words": words})

    result = client_for(handler).transcribe_verbatim(noise(50))
    assert len(calls) == 2
    assert b"verbatim" in calls[0] and b"timestamp_granularity" in calls[0]
    assert result.text == "hi there hi there"
    assert result.words[0].start_s == 1.0
    assert result.words[1].start_s == 1.2  # untimed word follows the one before it
    assert 24 < result.words[2].start_s < 31


def test_clone_sends_the_clip_and_never_the_voice_model():
    sent = []

    def handler(request):
        sent.append((request.url.path, request.content))
        return httpx.Response(200, json={"audio_b64": base64.b64encode(b"mine").decode()})

    assert client_for(handler).clone("[SIGH] One change", b"my clip") == b"mine"
    path, body = sent[0]
    assert path == "/voices/clone"
    assert b"my clip" in body and b"One change" in body and b"en-IN" in body
    assert b"SIGH" not in body and SECRET_MODEL.encode() not in body


def test_errors_never_show_the_model_name():
    client = client_for(lambda _: httpx.Response(422, text="Foo v9 Max is not enabled"))
    with pytest.raises(ServiceError) as error:
        client.ask_json("s", "u", {})
    assert "[TTS model] is not enabled" in str(error.value)


def test_busy_is_retried_and_bad_requests_are_not(monkeypatch):
    waits = []
    monkeypatch.setattr(sarvam.time, "sleep", waits.append)
    replies = [
        httpx.Response(429, headers={"retry-after": "1"}),
        httpx.Response(200, json={"choices": [{"message": {"content": '{"a": 1}'}}]}),
        httpx.Response(400, text="bad"),
    ]
    client = client_for(lambda _: replies.pop(0))
    assert client.ask_json("s", "u", {}) == {"a": 1}
    with pytest.raises(ServiceError):
        client.ask_json("s", "u", {})
    assert waits == [1.0]


def test_unreadable_model_reply_is_a_service_error():
    reply = {"choices": [{"message": {"content": "not json"}}]}
    with pytest.raises(ServiceError):
        client_for(lambda _: httpx.Response(200, json=reply)).ask_json("s", "u", {})


def refuses_the_latest_voice(sent):
    def handler(request):
        sent.append(json.loads(request.content))
        if sent[-1]["model"] == SECRET_MODEL:
            return httpx.Response(422, text="Foo v9 Max is not enabled")
        return httpx.Response(200, json={"audios": [base64.b64encode(b"public").decode()]})

    return handler


def test_public_voice_steps_in_without_tags(caplog):
    sent = []
    assert client_for(refuses_the_latest_voice(sent)).perform("One change", "tired") == b"public"
    assert sent[1]["model"] == sarvam.PUBLIC_VOICE.model
    assert (sent[1]["text"], sent[1]["pace"]) == ("One change.", 0.85)
    assert "Using the public voice" in caplog.text and "v9" not in caplog.text.lower()


def test_without_a_latest_voice_the_public_one_is_used_directly():
    sent = []
    assert client_for(refuses_the_latest_voice(sent), voice=None).perform("One change", "hype") == b"public"
    assert len(sent) == 1


def test_calls_stop_at_the_daily_limit():
    sent = []
    client = client_for(refuses_the_latest_voice(sent), calls=1)
    with pytest.raises(LimitReached):
        client.perform("One change", "hype")
    assert len(sent) == 1
