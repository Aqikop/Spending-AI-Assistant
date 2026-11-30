"""DailyBudget: hard cap on gateway calls per day."""

from __future__ import annotations

import threading
from collections.abc import Callable
from datetime import UTC, date, datetime


def _utc_today() -> date:
    return datetime.now(UTC).date()


class DailyBudget:
    """One unit = one gateway call (a provider failover still costs one unit).

    The counter resets when the UTC date changes. It lives in memory, so a restart
    resets it too. FastAPI runs sync routes in a thread pool, hence the lock.
    """

    def __init__(self, limit: int, today: Callable[[], date] = _utc_today) -> None:
        if limit < 0:
            raise ValueError("limit must be >= 0")
        self._limit = limit
        self._today = today
        self._day = today()
        self._used = 0
        self._lock = threading.Lock()

    def try_consume(self) -> bool:
        """True and one unit spent, or False when the cap is reached."""
        with self._lock:
            self._roll_day()
            if self._used >= self._limit:
                return False
            self._used += 1
            return True

    @property
    def remaining(self) -> int:
        with self._lock:
            self._roll_day()
            return self._limit - self._used

    def _roll_day(self) -> None:
        """Caller holds the lock."""
        day = self._today()
        if day != self._day:
            self._day, self._used = day, 0