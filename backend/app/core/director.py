"""The director's lines: dry, short, and one order at a time.

He has seen a thousand bad takes. He doesn't shout, he just isn't impressed.

They are written by hand and voiced once. A character has to sound the same every
time, and saved clips play at once, cost nothing per take, and outlast beta access.
"""

from dataclasses import dataclass
from typing import Literal

Metric = Literal["pause", "fillers", "loudness", "point", "fast", "slow"]
Verdict = Literal["clean", "fixed", "closer", "same", "unknown"]


@dataclass(frozen=True)
class Line:
    say: str  # what the director says
    english: str  # shown under it, and always says what to do


FIX_LINES: dict[Metric, Line] = {
    "pause": Line("ये pause था या interval? एक साँस में बोलो।", "That pause was too long. Say it in one breath."),
    "fillers": Line("ये um, ah script में कहाँ लिखा है? सिर्फ़ line बोलो।", "Filler words slipped in. Say only the line."),
    "loudness": Line("आख़िर में आवाज़ कहाँ गई? End तक दम रखो।", "Your voice faded. Keep the energy to the last word."),
    "point": Line("Point आज ही आएगा ना? जल्दी पहुँचो।", "Your point came late. Get there sooner."),
    "fast": Line("Train छूट रही है क्या? आराम से बोलो।", "You rushed it. Slow down and let the words land."),
    "slow": Line("नींद आ रही है क्या? थोड़ी जान डालो।", "That dragged. Pick up the pace."),
}

VERDICT_LINES: dict[Verdict, Line] = {
    "clean": Line("हम्म। ठीक है। ये चलेगा।", "Fine. Nothing to fix in this one."),
    "fixed": Line("हाँ। ये हुई ना बात। यही रखो।", "That's the one. Keep it."),
    "closer": Line("पहले से better है। पर अभी pack up नहीं।", "Better, but we're not done."),
    "same": Line("फिर वही? मैं यहीं हूँ। एक और take।", "Same mistake. Go again."),
    "unknown": Line("ठीक से सुनाई नहीं दिया। अब तुम सुनो, तुम बताओ।", "I couldn't measure that part. You listen, you decide."),
}

CUT = "Cut!"  # said before every fix line, and shown as the title

LINES: dict[str, Line] = {**FIX_LINES, **VERDICT_LINES}
