from shelfrecall_api.limits import RateLimiter


def test_limit_is_per_visitor_and_wears_off():
    now = [0.0]
    limiter = RateLimiter(limit=2, seconds=60, clock=lambda: now[0])
    assert [limiter.allow("a") for _ in range(3)] == [True, True, False]
    assert limiter.allow("b")
    now[0] = 60
    assert limiter.allow("a")
