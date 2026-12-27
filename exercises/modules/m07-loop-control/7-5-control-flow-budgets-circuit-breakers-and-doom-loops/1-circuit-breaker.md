---
title: "Code: a circuit breaker state machine"
after: "**A circuit breaker protects the dependency, not the run.**"
timeout: 8
---
Write `class CircuitBreaker(threshold=3, cooldown_s=30.0, clock=None)` with a `state` attribute (`"closed"`,
`"open"` or `"half_open"`) and two methods:

- `allow()`: in `open`, once `clock() - opened_at >= cooldown_s`, move to `half_open`. Return False only while open.
- `record(ok)`: a success closes the breaker and resets the failure count. A failure counts; it opens the breaker
  (remembering `clock()`) when the count reaches `threshold`, or at once if the breaker was `half_open`.

`clock` is a function that returns seconds; the tests pass a fake one.

```python starter
class CircuitBreaker:
    def __init__(self, threshold=3, cooldown_s=30.0, clock=None):
        self.threshold, self.cooldown_s, self.clock = threshold, cooldown_s, clock
        self.state, self.failures, self.opened_at = "closed", 0, 0.0

    def allow(self):
        # your code here
        return True

    def record(self, ok):
        # your code here
        pass
```

```python tests
class Clock:
    def __init__(self):
        self.now = 100.0
    def __call__(self):
        return self.now

def make(**k):
    try:
        return get("CircuitBreaker")(**k)
    except Fail:
        raise
    except Exception as e:
        raise Fail(f"CircuitBreaker(...) raised {type(e).__name__}: {e}")

def fail_n(cb, n):
    for _ in range(n):
        if cb.allow():
            cb.record(False)

def test_opens_at_threshold():
    """It stays closed below the threshold and opens at it"""
    clock = Clock()
    cb = make(threshold=3, cooldown_s=30, clock=clock)
    fail_n(cb, 2)
    expect(cb.state, "closed", f"After 2 failures with threshold 3 the breaker should still be closed, got {cb.state!r}.")
    fail_n(cb, 1)
    expect(cb.state, "open", f"The 3rd failure should open the breaker, got {cb.state!r}.")
    expect(cb.allow(), False, "While open, allow() must return False: the call is refused without reaching the dependency.")

def test_success_resets():
    """A success resets the failure count"""
    cb = make(threshold=3, cooldown_s=30, clock=Clock())
    fail_n(cb, 2); cb.record(True); fail_n(cb, 2)
    expect(cb.state, "closed", "A success in between resets the count: 2 + 2 failures are not 3 in a row.")

def test_half_open_trial():
    """After the cooldown one trial goes through; success closes, failure opens again"""
    clock = Clock()
    cb = make(threshold=2, cooldown_s=30, clock=clock)
    fail_n(cb, 2)
    clock.now += 29
    expect(cb.allow(), False, "Before the cooldown has passed the breaker stays open.")
    clock.now += 1
    expect(cb.allow(), True, "Once cooldown_s has passed, allow() moves to half_open and lets a trial call through.")
    expect(cb.state, "half_open")
    cb.record(False)
    expect(cb.state, "open", "A failed trial opens the breaker again at once, whatever the count.")
    expect(cb.allow(), False, "The cooldown starts again from the failed trial.")
    clock.now += 30
    cb.allow(); cb.record(True)
    expect(cb.state, "closed", "A successful trial closes the breaker.")
    fail_n(cb, 1)
    expect(cb.state, "closed", "After closing, the failure count starts from zero again.")
```

```python solution
class CircuitBreaker:
    def __init__(self, threshold=3, cooldown_s=30.0, clock=None):
        self.threshold, self.cooldown_s, self.clock = threshold, cooldown_s, clock
        self.state, self.failures, self.opened_at = "closed", 0, 0.0

    def allow(self):
        if self.state == "open" and self.clock() - self.opened_at >= self.cooldown_s:
            self.state = "half_open"
        return self.state != "open"

    def record(self, ok):
        if ok:
            self.state, self.failures = "closed", 0
            return
        self.failures += 1
        if self.state == "half_open" or self.failures >= self.threshold:
            self.state, self.opened_at = "open", self.clock()
```

```python wrong
# expect: A failed trial opens the breaker again at once
class CircuitBreaker:
    def __init__(self, threshold=3, cooldown_s=30.0, clock=None):
        self.threshold, self.cooldown_s, self.clock = threshold, cooldown_s, clock
        self.state, self.failures, self.opened_at = "closed", 0, 0.0

    def allow(self):
        if self.state == "open" and self.clock() - self.opened_at >= self.cooldown_s:
            self.state, self.failures = "half_open", 0
        return self.state != "open"

    def record(self, ok):
        if ok:
            self.state, self.failures = "closed", 0
            return
        self.failures += 1
        if self.failures >= self.threshold:
            self.state, self.opened_at = "open", self.clock()
```

```python wrong
# expect: A success in between resets the count
class CircuitBreaker:
    def __init__(self, threshold=3, cooldown_s=30.0, clock=None):
        self.threshold, self.cooldown_s, self.clock = threshold, cooldown_s, clock
        self.state, self.failures, self.opened_at = "closed", 0, 0.0

    def allow(self):
        if self.state == "open" and self.clock() - self.opened_at >= self.cooldown_s:
            self.state = "half_open"
        return self.state != "open"

    def record(self, ok):
        if ok:
            self.state = "closed"
            return
        self.failures += 1
        if self.state == "half_open" or self.failures >= self.threshold:
            self.state, self.opened_at = "open", self.clock()
```
