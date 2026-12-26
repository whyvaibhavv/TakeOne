from datetime import date

import pytest

from app.core.budget import Budget
from app.core.speech import LimitReached


def test_the_limit_resets_the_next_day():
    day = [date(2026, 12, 28)]
    budget = Budget(2, today=lambda: day[0])
    budget.spend()
    budget.spend()
    assert budget.left() == 0
    with pytest.raises(LimitReached):
        budget.spend()
    day[0] = date(2026, 12, 29)
    budget.spend()
    assert budget.left() == 1
