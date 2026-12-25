from dataclasses import replace

import pytest

from app.core.coach import PLAIN_ADVICE, find_problems, pick_fix
from app.core.hooks import write_hooks
from app.core.measure import TakeMetrics
from app.core.speech import ServiceError

GOOD = TakeMetrics(4.0, 160, 0.3, 1.0, [], 1.5, None)


def says(sentence):
    return lambda system, user, schema: {"sentence": sentence}


def test_a_good_take_gets_no_invented_fix():
    assert pick_fix(GOOD, "line", says("unused")) is None


@pytest.mark.parametrize(
    ("change", "metric", "at_s"),
    [
        ({"longest_pause_s": 1.8, "longest_pause_at_s": 2.2}, "pause", 2.2),
        ({"fillers": [("um", 0.9)]}, "fillers", 0.9),
        ({"loudness_drop_at_s": 3.1}, "loudness", 3.1),
        ({"seconds_to_point": 5.0}, "point", 0.0),
        ({"words_per_min": 260}, "fast", 0.0),
        ({"words_per_min": 80}, "slow", 0.0),
    ],
)
def test_each_problem_is_caught_where_it_happened(change, metric, at_s):
    fix = pick_fix(replace(GOOD, **change), "line", says("Try it again."))
    assert (fix.metric, fix.at_s, fix.problem) == (metric, at_s, "Try it again.")


def test_worst_problem_comes_first():
    bad = replace(GOOD, longest_pause_s=2.5, fillers=[("um", 0.5)])
    assert [p.metric for p in find_problems(bad)] == ["pause", "fillers"]


def test_wording_with_its_own_number_is_thrown_away():
    bad = replace(GOOD, longest_pause_s=2.5)
    assert pick_fix(bad, "line", says("You paused 9 seconds.")).problem == PLAIN_ADVICE["pause"]


def test_fix_survives_a_failed_model_call():
    def broken(system, user, schema):
        raise ServiceError("down")

    bad = replace(GOOD, longest_pause_s=2.5)
    assert pick_fix(bad, "line", broken).problem == PLAIN_ADVICE["pause"]


def test_hooks_are_cleaned_and_put_in_order():
    items = [
        {"style": "skeptic", "text": "<happy>Really? [LAUGH] Prove it", "point": "Prove it"},
        {"style": "tired", "text": "Long day", "point": "not in it"},
        {"style": "hype", "text": "Big news", "point": "Big news"},
    ]
    hooks = write_hooks("note", lambda *_: {"hooks": items})
    assert [h.style for h in hooks] == ["tired", "hype", "skeptic"]
    assert hooks[2].text == "Really? Prove it"
    assert hooks[0].point == ""


def test_missing_style_is_an_error():
    with pytest.raises(ServiceError):
        write_hooks("note", lambda *_: {"hooks": []})


def hooks_saying(*texts):
    return {"hooks": [{"style": s, "text": t, "point": ""} for s, t in zip(("tired", "hype", "skeptic"), texts)]}


def test_repeated_hooks_get_one_more_try():
    replies = iter([hooks_saying("Same line", "Same line!", "same line."), hooks_saying("One", "Two", "Three")])
    assert [h.text for h in write_hooks("note", lambda *_: next(replies))] == ["One", "Two", "Three"]


def test_hooks_that_stay_repeated_are_refused_after_two_tries():
    asked = []

    def ask(*request):
        asked.append(request)
        return hooks_saying("बस एक", "बस एक।", "Other")

    with pytest.raises(ServiceError):
        write_hooks("note", ask)
    assert len(asked) == 2
