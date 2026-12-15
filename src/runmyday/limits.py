import time
from collections.abc import Callable


class RateLimiter:
    """A sliding window.

    ``acquire`` waits until a slot is free. Pass ``clock`` and ``sleep`` in tests
    so the wait can be simulated without pausing the suite. When a fake clock is
    used, ``sleep`` must move that clock forward.
    """

    def __init__(
        self,
        max_calls: int,
        period_seconds: float,
        *,
        clock: Callable[[], float] | None = None,
        sleep: Callable[[float], None] | None = None,
    ) -> None:
        if max_calls < 1:
            raise ValueError("max_calls must be at least 1")
        if period_seconds <= 0:
            raise ValueError("period_seconds must be positive")
        self.max_calls = max_calls
        self.period_seconds = period_seconds
        self._clock = clock or time.monotonic
        self._sleep = sleep or time.sleep
        self._hits: list[float] = []

    def acquire(self) -> None:
        while True:
            now = self._clock()
            self._hits = [hit for hit in self._hits if now - hit < self.period_seconds]
            if len(self._hits) < self.max_calls:
                self._hits.append(now)
                return
            wait = self.period_seconds - (now - self._hits[0])
            self._sleep(wait if wait > 0 else 0)
