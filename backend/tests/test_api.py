"""The whole loop in sample mode, the way the page drives it."""

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.api import LOOP_CALLS, create_app
from app.core.audio import write_wav
from app.core.budget import Budget
from app.providers.sample import HOOKS, SampleSpeechToText, SampleTextToSpeech, sample_ask_json, sample_file
from app.services import Services, services_from_env
from app.store import Store

HYPE = HOOKS[1]


class CountingVoice(SampleTextToSpeech):
    calls = 0

    def perform(self, text, style):
        self.calls += 1
        return super().perform(text, style)


@pytest.fixture
def voice():
    return CountingVoice()


@pytest.fixture
def client(voice):
    services = Services("sample", SampleSpeechToText(), voice, sample_ask_json)
    return TestClient(create_app(services, Store()))


def send_take(client, wav, hook=HYPE):
    form = {"script": hook.text, "style": hook.style, "point": hook.point}
    return client.post("/api/takes", files={"audio": wav}, data=form)


def test_the_whole_loop(client, voice):
    dump = client.post("/api/dumps", files={"audio": sample_file("take_1")}).json()
    assert [hook["style"] for hook in dump["hooks"]] == ["tired", "hype", "skeptic"]

    hook = dump["hooks"][1]
    line = {"text": hook["text"], "style": hook["style"]}
    heard = client.post("/api/performances", json=line).json()
    assert client.get(heard["audio_url"]).content == sample_file("hype")

    first = send_take(client, sample_file("take_1")).json()
    assert first["problems"][0] == "pause"
    assert first["metrics"]["longest_pause_s"] == pytest.approx(1.9, abs=0.1)
    assert client.get(first["audio_url"]).content == sample_file("take_1")

    fix = client.get(f"/api/takes/{first['id']}/fix").json()
    assert fix["fix"]["metric"] == "pause"
    assert fix["fix"]["at_s"] == pytest.approx(1.2, abs=0.1)
    assert fix["audio_url"] == heard["audio_url"]
    assert voice.calls == 1  # the example reuses the performance already paid for

    second = send_take(client, sample_file("take_2")).json()
    assert "pause" not in second["problems"]


def test_a_real_recording_in_sample_mode_leaves_unknowns_blank(client):
    t = np.arange(48000) / 16000
    metrics = send_take(client, write_wav(0.4 * np.sin(2 * np.pi * 200 * t), 16000)).json()["metrics"]
    assert metrics["words_per_min"] is None and metrics["fillers"] == []


def test_bad_uploads_are_refused_with_a_reason(client):
    assert send_take(client, b"junk").status_code == 422
    assert "hear anything" in send_take(client, write_wav(np.zeros(16000), 16000)).json()["detail"]
    too_long = write_wav(np.zeros(16000 * 70), 16000)
    assert "60 seconds" in client.post("/api/dumps", files={"audio": too_long}).json()["detail"]


def test_edited_line_cannot_be_played_in_sample_mode(client):
    reply = client.post("/api/performances", json={"text": "Something else", "style": "hype"})
    assert reply.status_code == 502 and "Sample mode" in reply.json()["detail"]


def test_unknown_ids_are_404(client):
    assert client.get("/api/takes/nope/fix").status_code == 404
    assert client.get("/api/audio/nope").status_code == 404


def test_sample_mode_is_the_default(monkeypatch):
    monkeypatch.setenv("SARVAM_API_KEY", "present")
    monkeypatch.delenv("SPEECH_MODE", raising=False)
    assert services_from_env().mode == "sample"


class FakeCloner:
    calls = 0

    def clone(self, text, reference):
        self.calls += 1
        return b"my voice"


def test_own_voice_needs_consent_and_is_paid_for_once(voice):
    cloner = FakeCloner()
    services = Services("sarvam", SampleSpeechToText(), voice, sample_ask_json, cloner)
    client = TestClient(create_app(services, Store()))
    t = np.arange(13 * 16000) / 16000
    note = write_wav(0.3 * np.sin(2 * np.pi * 200 * t) * (t % 0.6 < 0.5), 16000)
    clip = client.post("/api/dumps", files={"audio": note}).json()["voice_clip"]
    take = send_take(client, sample_file("take_1")).json()["id"]
    url = f"/api/takes/{take}/own-voice"

    assert client.post(url, json={"voice_clip": clip}).status_code == 422
    assert client.post(url, json={"voice_clip": clip, "consent": False}).status_code == 422
    assert client.get(f"/api/audio/{clip}").status_code == 404
    assert cloner.calls == 0

    replies = [client.post(url, json={"voice_clip": clip, "consent": True}).json() for _ in range(2)]
    assert replies[0] == replies[1] and cloner.calls == 1
    assert client.get(replies[0]["audio_url"]).content == b"my voice"
    assert client.post(url, json={"voice_clip": "nope", "consent": True}).status_code == 404


def test_sample_mode_never_offers_a_clone(client):
    assert client.post("/api/dumps", files={"audio": sample_file("take_1")}).json()["voice_clip"] is None


class RefusingVoice:
    def perform(self, text, style):
        raise AssertionError("a page in sample mode must never reach the live voice")


def test_when_calls_run_low_new_ideas_move_to_sample_mode():
    budget = Budget(LOOP_CALLS)
    live = Services("sarvam", SampleSpeechToText(), RefusingVoice(), sample_ask_json, budget=budget)
    client = TestClient(create_app(live, Store()))
    dump = {"files": {"audio": sample_file("take_1")}}
    assert client.get("/api/health").json()["mode"] == "sarvam"

    budget.spend()
    assert client.get("/api/health").json()["mode"] == "sample"
    refused = client.post("/api/dumps", **dump)
    assert refused.status_code == 429 and "sample mode" in refused.json()["detail"]
    sample = {"X-Mode": "sample"}
    assert client.post("/api/dumps", headers=sample, **dump).status_code == 200
    line = {"text": HYPE.text, "style": HYPE.style}
    assert client.post("/api/performances", headers=sample, json=line).status_code == 200


def test_live_mode_only_needs_a_key(monkeypatch):
    for name in ("TTS_MODEL", "TTS_VOICE", "DAILY_CALL_LIMIT"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("SPEECH_MODE", "sarvam")
    monkeypatch.setenv("SARVAM_API_KEY", "present")
    assert services_from_env().tts.voice is None


def test_report_covers_every_clip_and_they_all_play(client):
    report = client.get("/api/report").json()
    clips = [clip for line in report["lines"] for clip in line["clips"]]
    assert len(clips) == 9 and report["total"] == 6
    assert all(client.get(f"/api/samples/{clip['name']}").status_code == 200 for clip in clips)
    assert client.get("/api/samples/sample.py").status_code == 404


def test_director_has_a_line_for_every_cue_and_only_links_audio_that_exists(client):
    lines = client.get("/api/director").json()
    assert {"pause", "fillers", "loudness", "point", "fast", "slow"} < set(lines)
    assert {"clean", "fixed", "closer", "same", "unknown"} < set(lines)
    for line in lines.values():
        assert line["say"] and line["english"]
        assert line["audio_url"] is None or client.get(line["audio_url"]).status_code == 200
