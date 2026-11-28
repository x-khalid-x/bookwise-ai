"""Bounded concurrency for the expensive recommendation computations.

Public hosts have very little memory; several simultaneous content
recommendations each allocate large temporary arrays. This gate runs at most
HEAVY_CONCURRENCY of them at once, lets a bounded number of requests wait and
answers 503 (Retry-After) beyond that. It never touches what is computed.

Disabled (no limit) unless HEAVY_CONCURRENCY is set, so local use is unchanged.
"""

import os
import threading
from contextlib import contextmanager

from fastapi import HTTPException

_limit = int(os.getenv("HEAVY_CONCURRENCY", "0") or 0)
_max_waiting = int(os.getenv("HEAVY_QUEUE_MAX", "8") or 8)
_timeout = float(os.getenv("HEAVY_TIMEOUT_S", "90") or 90)

_slots = threading.BoundedSemaphore(_limit) if _limit > 0 else None
_lock = threading.Lock()
_waiting = 0


@contextmanager
def heavy():
    """Hold one slot of the gate for the duration of an expensive operation."""
    global _waiting
    if _slots is None:
        yield
        return
    with _lock:
        if _waiting >= _max_waiting:
            raise HTTPException(status_code=503, detail="Server busy",
                                headers={"Retry-After": "10"})
        _waiting += 1
    try:
        acquired = _slots.acquire(timeout=_timeout)
    finally:
        with _lock:
            _waiting -= 1
    if not acquired:
        raise HTTPException(status_code=503, detail="Server busy",
                            headers={"Retry-After": "10"})
    try:
        yield
    finally:
        _slots.release()
