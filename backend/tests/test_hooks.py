"""Hooks must come from what the speaker said."""

import pytest

from app.core.hooks import Hook, adds_number, share_said, sounds_right, write_hooks
from app.core.speech import ServiceError

NOTE = "यार मेरा पहला take हमेशा bekaar होता है and I say the same line 10 times"
OWN = ("मेरा पहला take हमेशा bekaar", "I say the same line 10 times", "यार the same line?")
WRITTEN = ("Unlock your creative potential", "Transform every video today", "Is perfection a myth?")


def reply(texts):
    return {"answer": "one extra space", "hooks": [{"style": s, "text": t, "point": ""} for s, t in zip(("tired", "hype", "skeptic"), texts)]}


def asker(*sets):
    """Answers with each set in turn and counts the calls."""
    prompts = []

    def ask(prompt, *_):
        prompts.append(prompt)
        return reply(sets[len(prompts) - 1])

    return ask, prompts


def texts(hooks):
    return tuple(hook.text for hook in hooks)


def test_share_counts_the_speakers_words_with_vowel_signs():
    assert share_said("मेरा पहला take!", NOTE) == 1
    assert share_said("मेरी take", NOTE) == 0.5
    assert share_said("...", NOTE) == 0


def test_only_new_numbers_are_flagged():
    assert not adds_number("the same line 10 times", NOTE)
    assert adds_number("the same line 100 times", NOTE)


def test_own_words_pass_first_time():
    ask, prompts = asker(OWN)
    assert texts(write_hooks(NOTE, ask)) == OWN
    assert len(prompts) == 1


def test_written_hooks_are_retried():
    ask, prompts = asker(WRITTEN, OWN)
    assert texts(write_hooks(NOTE, ask)) == OWN
    assert len(prompts) == 2


def test_written_hooks_are_better_than_an_error():
    ask, _ = asker(WRITTEN, WRITTEN)
    assert texts(write_hooks(NOTE, ask)) == WRITTEN


def test_invented_numbers_are_never_shown():
    invented = (*OWN[:2], "यार the same line 100 times?")
    ask, _ = asker(invented, invented)
    with pytest.raises(ServiceError):
        write_hooks(NOTE, ask)


def test_long_hooks_and_leaked_answers_do_not_sound_right():
    note = "I lost the whole evening to a bug and it was one extra space"
    answer = "one extra space"
    assert sounds_right(Hook("tired", "I lost the whole evening to a bug", ""), note, answer)
    assert not sounds_right(Hook("tired", "it was one extra space", ""), note, answer)
    assert not sounds_right(Hook("tired", "I lost the whole evening " * 4, ""), note, answer)
