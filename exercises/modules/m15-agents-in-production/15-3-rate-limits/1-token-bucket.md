---
title: "Code: a token bucket"
after: "**A token bucket on your side.**"
timeout: 8
---
Write a class `TokenBucket(rate, capacity, clock)`. It starts full. `rate` is how many tokens drip into the bucket each
second, `capacity` is the most it can hold, and `clock()` returns the current time in seconds (the tests pass a fake
one). Capacity is refilled continuously, not at fixed minutes: before every operation, add `elapsed * rate` tokens,
never above `capacity`.

- `try_take(n=1)` removes `n` tokens and returns `True` when the bucket holds at least `n`; otherwise it takes nothing
  and returns `False`.
- `wait_time(n=1)` returns the seconds until `n` tokens will be available: `0.0` when they are already there,
  otherwise the missing tokens divided by `rate`. It takes nothing.
- Asking for more than `capacity` can never succeed: both methods raise `ValueError`.

```python starter
class TokenBucket:
    def __init__(self, rate, capacity, clock):
        self.rate, self.capacity, self.clock = rate, capacity, clock

    def try_take(self, n=1):
        return True

    def wait_time(self, n=1):
        return 0.0
```

```python tests
class Clock:
    def __init__(self):
        self.now = 100.0
    def __call__(self):
        return self.now

def make(rate=2.0, capacity=10):
    c = Clock()
    try:
        return get("TokenBucket")(rate, capacity, c), c
    except Fail:
        raise
    except Exception as e:
        raise Fail(f"TokenBucket(...) raised {type(e).__name__}: {e}")

def test_starts_full_and_runs_dry():
    """A full bucket allows a burst, then says no"""
    b, c = make()
    expect([b.try_take(4), b.try_take(4), b.try_take(4)], [True, True, False], "A bucket of 10 allows 4, then 4, then refuses 4 (only 2 left). A refused take must take nothing.")
    expect(b.try_take(2), True, "The refused take must leave the 2 remaining tokens in place.")

def test_refills_over_time():
    """Tokens drip back at `rate` per second"""
    b, c = make()
    b.try_take(10)
    c.now += 3
    expect(b.try_take(6), True, "After 3 seconds at 2 tokens per second the bucket holds 6.")
    expect(b.try_take(1), False, "...and nothing is left after taking those 6.")

def test_never_above_capacity():
    """A long idle time does not store up more than the capacity"""
    b, c = make()
    c.now += 1000
    expect(b.try_take(10), True)
    expect(b.try_take(1), False, "Capacity is 10: after 1,000 idle seconds the bucket still holds only 10.")

def test_wait_time():
    """How long until it is worth trying again"""
    b, c = make()
    b.try_take(10)
    expect(b.wait_time(1), 0.5, "Empty bucket, 2 tokens per second: 1 token is 0.5 seconds away.")
    c.now += 1
    expect(b.wait_time(5), 1.5, "After 1 second the bucket holds 2; 3 are missing, 3 / 2 = 1.5 seconds.")
    expect(b.wait_time(2), 0.0, "Two tokens are already there.")

def test_too_big():
    """A request larger than the bucket can never be served"""
    b, c = make()
    expect_raises_ok = False
    try:
        b.try_take(11)
    except ValueError:
        expect_raises_ok = True
    except Exception as e:
        raise Fail(f"try_take(11) raised {type(e).__name__}, expected ValueError.")
    expect(expect_raises_ok, True, "try_take(11) on a bucket of 10 should raise ValueError.")
    try:
        b.wait_time(11)
    except ValueError:
        return
    raise Fail("wait_time(11) on a bucket of 10 should raise ValueError.")
```

```python solution
class TokenBucket:
    def __init__(self, rate, capacity, clock):
        self.rate, self.capacity, self.clock = rate, capacity, clock
        self.tokens = float(capacity)
        self.last = clock()

    def _refill(self):
        now = self.clock()
        self.tokens = min(self.capacity, self.tokens + (now - self.last) * self.rate)
        self.last = now

    def _check(self, n):
        if n > self.capacity:
            raise ValueError(f"{n} tokens can never fit in a bucket of {self.capacity}")

    def try_take(self, n=1):
        self._check(n)
        self._refill()
        if self.tokens >= n:
            self.tokens -= n
            return True
        return False

    def wait_time(self, n=1):
        self._check(n)
        self._refill()
        return 0.0 if self.tokens >= n else (n - self.tokens) / self.rate
```

```python wrong
# expect: Capacity is 10: after 1,000 idle seconds the bucket still holds only 10.
class TokenBucket:
    def __init__(self, rate, capacity, clock):
        self.rate, self.capacity, self.clock = rate, capacity, clock
        self.tokens = float(capacity)
        self.last = clock()

    def _refill(self):
        now = self.clock()
        self.tokens = self.tokens + (now - self.last) * self.rate
        self.last = now

    def try_take(self, n=1):
        if n > self.capacity:
            raise ValueError("too big")
        self._refill()
        if self.tokens >= n:
            self.tokens -= n
            return True
        return False

    def wait_time(self, n=1):
        if n > self.capacity:
            raise ValueError("too big")
        self._refill()
        return 0.0 if self.tokens >= n else (n - self.tokens) / self.rate
```

```python wrong
# expect: The refused take must leave the 2 remaining tokens in place.
class TokenBucket:
    def __init__(self, rate, capacity, clock):
        self.rate, self.capacity, self.clock = rate, capacity, clock
        self.tokens = float(capacity)
        self.last = clock()

    def _refill(self):
        now = self.clock()
        self.tokens = min(self.capacity, self.tokens + (now - self.last) * self.rate)
        self.last = now

    def try_take(self, n=1):
        if n > self.capacity:
            raise ValueError("too big")
        self._refill()
        self.tokens -= n
        return self.tokens >= 0

    def wait_time(self, n=1):
        if n > self.capacity:
            raise ValueError("too big")
        self._refill()
        return 0.0 if self.tokens >= n else (n - self.tokens) / self.rate
```
