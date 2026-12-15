from runmyday.limits import RateLimiter


def test_limiter_waits_until_the_window_moves():
    now = {"t": 0.0}
    slept = []

    def clock():
        return now["t"]

    def sleep(seconds):
        slept.append(seconds)
        now["t"] += seconds

    limiter = RateLimiter(2, 10, clock=clock, sleep=sleep)
    limiter.acquire()
    limiter.acquire()
    limiter.acquire()
    assert slept == [10]
    assert now["t"] == 10
