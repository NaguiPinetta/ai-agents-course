---
title: "Code: a backoff schedule with injected jitter"
after: "**Backoff with jitter.**"
timeout: 8
---
Write `backoff(attempt, base=1.0, cap=30.0, jitter=None, retry_after=None)`: the seconds to wait before retry
number `attempt + 1` (`attempt` starts at 0). If `retry_after` is given (a number or a numeric string, as a header
would carry it), return it as a float: the provider knows best. Otherwise compute `min(cap, base * 2 ** attempt)`
and return `jitter(that)`. When `jitter` is `None`, use full jitter: a random number between 0 and that value.

```python starter
import random

def backoff(attempt, base=1.0, cap=30.0, jitter=None, retry_after=None):
    # your code here
    return base
```

```python tests
def call(*a, **k):
    try:
        return get("backoff")(*a, **k)
    except Fail:
        raise
    except Exception as e:
        raise Fail(f"backoff() raised {type(e).__name__}: {e}")

same = lambda c: c

def test_doubles():
    """Without jitter, the waits double from base"""
    got = [call(a, jitter=same) for a in range(4)]
    expect(got, [1.0, 2.0, 4.0, 8.0], f"With base 1 the first four waits should be [1, 2, 4, 8], got {got}.")

def test_cap():
    """No wait is longer than cap"""
    got = [call(a, base=1.0, cap=5.0, jitter=same) for a in range(6)]
    expect(got, [1.0, 2.0, 4.0, 5.0, 5.0, 5.0], f"Cap each wait: expected [1, 2, 4, 5, 5, 5], got {got}. Use min(cap, ...).")

def test_jitter_gets_the_capped_value():
    """The jitter function receives the capped wait"""
    seen = []
    call(10, base=1.0, cap=30.0, jitter=lambda c: seen.append(c) or c / 2)
    expect(seen, [30.0], f"jitter should be called once with the capped value 30, got {seen}.")
    expect(call(10, jitter=lambda c: c / 2), 15.0, "Return what jitter returns.")

def test_retry_after_wins():
    """retry-after overrides the schedule, even as a string"""
    expect(call(0, retry_after="12", jitter=same), 12.0, "When retry_after is given, return float(retry_after).")
    expect(call(5, retry_after=0, jitter=same), 0.0, "retry_after=0 is a value, not 'missing': check for None.")

def test_default_full_jitter():
    """The default jitter stays between 0 and the capped wait, and varies"""
    got = [call(3) for _ in range(40)]
    if any(not (0 <= g <= 8.0) for g in got):
        raise Fail(f"Full jitter picks a wait between 0 and min(cap, base * 2 ** attempt) = 8; got {max(got)}.")
    if len(set(got)) < 5:
        raise Fail("The default jitter should be random (random.uniform(0, value)), not a fixed number.")
```

```python solution
import random

def backoff(attempt, base=1.0, cap=30.0, jitter=None, retry_after=None):
    if retry_after is not None:
        return float(retry_after)
    if jitter is None:
        jitter = lambda c: random.uniform(0, c)
    return jitter(min(cap, base * 2 ** attempt))
```

```python wrong
# expect: Cap each wait
import random

def backoff(attempt, base=1.0, cap=30.0, jitter=None, retry_after=None):
    if retry_after is not None:
        return float(retry_after)
    if jitter is None:
        jitter = lambda c: random.uniform(0, c)
    return jitter(base * 2 ** attempt)
```

```python wrong
# expect: check for None
import random

def backoff(attempt, base=1.0, cap=30.0, jitter=None, retry_after=None):
    if retry_after:
        return float(retry_after)
    if jitter is None:
        jitter = lambda c: random.uniform(0, c)
    return jitter(min(cap, base * 2 ** attempt))
```
