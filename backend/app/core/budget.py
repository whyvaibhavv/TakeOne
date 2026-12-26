"""A daily cap on paid calls, so one visitor can't use up the credits."""

from collections.abc import Callable
from datetime import date, datetime, timedelta, timezone
from threading import Lock

from .speech import LimitReached

IST = timezone(timedelta(hours=5, minutes=30))


def today_in_india() -> date:
    return datetime.now(IST).date()


class Budget:
    """Counted in memory, so a restart starts the day again."""

    def __init__(self, daily_calls: int, today: Callable[[], date] = today_in_india):
        self.daily_calls, self.today = daily_calls, today
        self._day, self._used = today(), 0
        self._lock = Lock()  # requests run in several threads

    def _start_new_day(self) -> None:
        if self._day != self.today():
            self._day, self._used = self.today(), 0

    def left(self) -> int:
        with self._lock:
            self._start_new_day()
            return self.daily_calls - self._used

    def spend(self) -> None:
        with self._lock:
            self._start_new_day()
            if self._used >= self.daily_calls:
                raise LimitReached
            self._used += 1
