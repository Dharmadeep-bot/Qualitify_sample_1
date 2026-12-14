"""A sliding-window limit on attempts per client, with bounded memory."""

from __future__ import annotations

import threading
import time
from collections import OrderedDict, deque
from typing import Callable


class RateLimiter:
    def __init__(
        self, max_attempts: int, window_seconds: float, max_clients: int = 10_000,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._max_attempts = max_attempts
        self._window = window_seconds
        self._max_clients = max_clients
        self._clock = clock
        self._attempts: OrderedDict[str, deque] = OrderedDict()
        self._lock = threading.Lock()

    def allow(self, client: str) -> bool:
        """Count one attempt for `client`; False once it has used up its attempts in the window."""
        now = self._clock()
        with self._lock:
            recent = self._attempts.pop(client, None) or deque()
            while recent and now - recent[0] > self._window:
                recent.popleft()
            allowed = len(recent) < self._max_attempts
            if allowed:
                recent.append(now)
            self._attempts[client] = recent
            while len(self._attempts) > self._max_clients:
                self._attempts.popitem(last=False)  # forget the client seen longest ago
            return allowed
