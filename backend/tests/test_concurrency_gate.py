"""Bounded concurrency gate for expensive recommendations."""

import importlib
import threading
import time

import pytest
from fastapi import HTTPException

from backend.app import concurrency


@pytest.fixture()
def gate(monkeypatch):
    def build(**env):
        for key, value in env.items():
            monkeypatch.setenv(key, value)
        return importlib.reload(concurrency)

    yield build
    for key in ("HEAVY_CONCURRENCY", "HEAVY_QUEUE_MAX", "HEAVY_TIMEOUT_S"):
        monkeypatch.delenv(key, raising=False)
    importlib.reload(concurrency)


def test_disabled_by_default(gate):
    module = gate()
    with module.heavy():
        with module.heavy():
            pass  # no limit, nesting is fine


def test_limits_parallel_work(gate):
    module = gate(HEAVY_CONCURRENCY="2", HEAVY_QUEUE_MAX="10",
                  HEAVY_TIMEOUT_S="5")
    active, peak, lock = 0, 0, threading.Lock()

    def work():
        nonlocal active, peak
        with module.heavy():
            with lock:
                active += 1
                peak = max(peak, active)
            time.sleep(0.05)
            with lock:
                active -= 1

    threads = [threading.Thread(target=work) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert peak == 2


def test_queue_is_bounded(gate):
    module = gate(HEAVY_CONCURRENCY="1", HEAVY_QUEUE_MAX="1",
                  HEAVY_TIMEOUT_S="5")
    release = threading.Event()
    started = threading.Event()

    def hold():
        with module.heavy():
            started.set()
            release.wait(5)

    holder = threading.Thread(target=hold)
    holder.start()
    started.wait(2)
    waiter = threading.Thread(target=lambda: module.heavy().__enter__())
    waiter.daemon = True
    waiter.start()
    time.sleep(0.2)  # one request is now waiting: the queue is full
    with pytest.raises(HTTPException) as busy:
        with module.heavy():
            pass
    assert busy.value.status_code == 503
    assert busy.value.headers["Retry-After"] == "10"
    release.set()
    holder.join()


def test_waiting_has_a_maximum_delay(gate):
    module = gate(HEAVY_CONCURRENCY="1", HEAVY_QUEUE_MAX="5",
                  HEAVY_TIMEOUT_S="0.2")
    release = threading.Event()
    started = threading.Event()

    def hold():
        with module.heavy():
            started.set()
            release.wait(5)

    holder = threading.Thread(target=hold)
    holder.start()
    started.wait(2)
    began = time.monotonic()
    with pytest.raises(HTTPException) as busy:
        with module.heavy():
            pass
    assert busy.value.status_code == 503
    assert time.monotonic() - began < 2
    release.set()
    holder.join()
