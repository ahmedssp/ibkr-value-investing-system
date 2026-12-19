import threading

import pytest

from ibkr_value.rate_limiter import MinIntervalPacer, RateLimiter
from ibkr_value.request_ids import BLOCK_SIZE, RequestIdExhausted, RequestIdManager


def test_ids_stay_in_their_block_and_are_described():
    m = RequestIdManager()
    a, b = m.next_id("scanner", "core"), m.next_id("historical", "NVDA")
    assert RequestIdManager.kind_of(a) == "scanner" and RequestIdManager.kind_of(b) == "historical"
    assert m.describe(a) == "scanner:core"


def test_unknown_kind_and_exhaustion():
    m = RequestIdManager()
    with pytest.raises(KeyError):
        m.next_id("nope")
    for _ in range(BLOCK_SIZE):
        m.next_id("misc")
    with pytest.raises(RequestIdExhausted):
        m.next_id("misc")


def test_ids_unique_across_threads():
    m = RequestIdManager()
    out, lock = [], threading.Lock()

    def work():
        ids = [m.next_id("market_data") for _ in range(100)]
        with lock:
            out.extend(ids)

    threads = [threading.Thread(target=work) for _ in range(8)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert len(out) == len(set(out)) == 800


class FakeTime:
    def __init__(self):
        self.now, self.slept = 0.0, []

    def clock(self):
        return self.now

    def sleep(self, s):
        self.slept.append(s)
        self.now += s


def test_rate_limiter_blocks_after_the_limit():
    t = FakeTime()
    rl = RateLimiter(3, 1.0, clock=t.clock, sleep=t.sleep)
    for _ in range(3):
        rl.acquire()
    assert t.slept == []
    rl.acquire()
    assert t.slept and sum(t.slept) >= 1.0 - 1e-9


def test_rate_limiter_validates_arguments():
    with pytest.raises(ValueError):
        RateLimiter(0)


def test_min_interval_pacer():
    t = FakeTime()
    p = MinIntervalPacer(2.5, clock=t.clock, sleep=t.sleep)
    p.wait()
    assert t.slept == []
    t.now += 1.0
    p.wait()
    assert t.slept == [1.5]
