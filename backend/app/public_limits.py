"""Bound anonymous compute without retaining visitor identities or trusting proxy headers."""

from threading import Lock
from time import monotonic

from fastapi import HTTPException


class PublicBudget:
    def __init__(self, capacity=60, per_second=5, clock=monotonic):
        self.capacity = capacity
        self.rate = per_second
        self.clock = clock
        self.tokens = float(capacity)
        self.updated = clock()
        self.lock = Lock()

    def __call__(self):
        with self.lock:
            now = self.clock()
            self.tokens = min(
                self.capacity, self.tokens + (now - self.updated) * self.rate
            )
            self.updated = now
            if self.tokens < 1:
                raise HTTPException(
                    429,
                    "Public checks are busy.",
                    headers={"Retry-After": "1", "Cache-Control": "no-store"},
                )
            self.tokens -= 1
