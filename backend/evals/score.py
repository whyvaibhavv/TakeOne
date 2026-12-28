"""Code checks for a set of hooks. They catch what's plainly wrong. Whether a hook
sounds like a person is for a person to judge, on the blind page."""

import re

from app.core.hooks import adds_number, read_hooks, share_said, words_in

MIN_WORDS, MAX_WORDS = 5, 12  # what the prompt asks for
MIN_OWN_WORDS = 0.6
MAX_ANSWER_SHARE = 0.6
MAX_OVERLAP = 0.7  # above this, two hooks are the same moment reworded
AD_LINES = re.compile(
    r"did you know|secret|game.?changer|stop doing|here'?s why|you won'?t believe|unlock|transform|"
    r"राज़|क्या आप जानते|क्या आपको पता",
    re.IGNORECASE,
)
CHECKS = ("complete", "length", "own words", "no new number", "ending hidden", "no ad line", "question", "different", "nothing banned")


def check(case: dict, reply: dict) -> dict[str, bool]:
    """Each check covers the whole set of three. The ending is written by hand in the
    case, so a model can't pass by misreporting its own."""
    hooks = read_hooks(reply)
    if not hooks:
        return dict.fromkeys(CHECKS, False)
    texts, note = [hook.text for hook in hooks], case["note"]
    pairs = [(a, b) for a in texts for b in texts if a is not b]
    return {
        "complete": True,
        "length": all(MIN_WORDS <= len(words_in(text)) <= MAX_WORDS for text in texts),
        "own words": all(share_said(text, note) >= MIN_OWN_WORDS for text in texts),
        "no new number": not any(adds_number(text, note) for text in texts),
        "ending hidden": all(share_said(case["answer"], text) <= MAX_ANSWER_SHARE for text in texts),
        "no ad line": not any(AD_LINES.search(text) for text in texts),
        "question": texts[2].rstrip().endswith("?"),
        "different": all(share_said(a, b) <= MAX_OVERLAP for a, b in pairs),
        "nothing banned": not any(word in words_in(text) for word in case["banned"] for text in texts),
    }


def as_reply(hooks: dict[str, str]) -> dict:
    return {"answer": "", "hooks": [{"style": s, "text": t, "point": ""} for s, t in hooks.items()]}
