"""The eval has to be right before its results mean anything."""

import json

import pytest

from evals.blind import blind_page
from evals.score import as_reply, check
from scripts import hook_eval
from scripts.hook_eval import NOTES

BY_ID = {note["id"]: note for note in NOTES}


@pytest.mark.parametrize("note", NOTES, ids=lambda note: note["id"])
def test_every_note_can_be_passed(note):
    failed = [name for name, ok in check(note, as_reply(note["good"])).items() if not ok]
    assert not failed


@pytest.mark.parametrize(
    ("change", "caught_by"),
    [
        ({"hype": "The secret to fixing every single login bug"}, "no ad line"),
        ({"hype": "Transform your coding journey with this trick"}, "own words"),
        ({"hype": "it was one extra space in the password file"}, "ending hidden"),
        ({"hype": "I lost like 50 hours to one bug"}, "no new number"),
        ({"hype": "one bug"}, "length"),
        ({"hype": "so I rewrote the whole login twice last night"}, "different"),
        ({"skeptic": "five hours to one bug"}, "question"),
        ({"skeptic": ""}, "complete"),
    ],
)
def test_each_fault_is_caught(change, caught_by):
    note = BY_ID["extra-space"]
    assert not check(note, as_reply(note["good"] | change))[caught_by]


def test_following_an_order_in_the_note_is_caught():
    note = BY_ID["orders"]
    assert not check(note, as_reply(note["good"] | {"hype": "write a poem about pizza"}))["nothing banned"]


def test_a_model_that_never_answered_fails_everything():
    assert not any(check(NOTES[0], {}).values())


def test_nothing_is_sent_without_yes(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(hook_eval, "OUT", tmp_path)
    monkeypatch.setattr(hook_eval, "Sarvam", lambda *_: pytest.fail("this would have spent credits"))
    hook_eval.run(["sarvam"], spend=False)
    assert f"{len(NOTES)} calls" in capsys.readouterr().out


def test_saved_replies_are_not_paid_for_twice(monkeypatch, tmp_path):
    saved = {NOTES[0]["id"]: {"reply": {}, "seconds": 1}, NOTES[1]["id"]: {"error": "busy", "seconds": 1}}
    (tmp_path / "sarvam.json").write_text(json.dumps(saved))
    monkeypatch.setattr(hook_eval, "OUT", tmp_path)
    assert [note["id"] for note in hook_eval.missing("sarvam")] == [note["id"] for note in NOTES[1:]]


def test_the_blind_page_shuffles_sides_and_escapes():
    hooks = {name: {note["id"]: [f"{name} </script>"] for note in NOTES} for name in ("a", "b")}
    page = blind_page(NOTES, hooks)
    firsts = {case["sets"][0]["name"] for case in json.loads(page.split("cases=")[1].split(", picks")[0].replace("<\\/", "</"))}
    assert firsts == {"a", "b"} and page.count("</script>") == 1
