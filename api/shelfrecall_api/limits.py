"""Limit how often one visitor can send a list."""

import threading
import time
from collections import deque


class RateLimiter:
    """Allow a number of requests per visitor in any window of time.

    Counts live in memory, so they reset on restart and aren't shared between
    servers. That is enough for one small server, and no addresses are stored.
    """

    def __init__(self, limit: int, seconds: float, clock=time.monotonic):
        self.limit = limit
        self.seconds = seconds
        self._clock = clock
        self._requests: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def allow(self, visitor: str) -> bool:
        now = self._clock()
        with self._lock:
            if len(self._requests) > 10_000:
                self._forget_idle(now)
            times = self._requests.setdefault(visitor, deque())
            while times and now - times[0] >= self.seconds:
                times.popleft()
            if len(times) >= self.limit:
                return False
            times.append(now)
            return True

    def _forget_idle(self, now: float) -> None:
        self._requests = {
            visitor: times
            for visitor, times in self._requests.items()
            if times and now - times[-1] < self.seconds
        }
