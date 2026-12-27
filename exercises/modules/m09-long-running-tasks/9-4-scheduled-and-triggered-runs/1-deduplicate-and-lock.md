---
title: "Code: drop duplicate events, and never run twice at once"
after: "**Two guards in front of every run.**"
timeout: 8
---
Write three things. `clock` is a function returning seconds; the tests pass a fake one.

- `class Dedup(ttl_s=3600, clock=None)` with `seen(event_id)` and `mark(event_id)`. An id counts as seen for
  `ttl_s` seconds after it was marked, then it is forgotten (so the table cannot grow for ever). An empty or
  non-string id raises `ValueError` in both methods.
- `class RunLock(lease_s=300, clock=None)` with `acquire(key, owner)` and `release(key, owner)`. `acquire` returns
  True if nobody holds the key, or the holder's lease ran out (a crashed run must not hold it for ever); it returns
  False while a live lease exists, even for the same owner. `release` frees the key only for its current owner and
  returns whether it did.
- `handle(event, dedup, lock, run, owner="w1")` for `event = {"id", "key", "payload"}`. If the id was seen, return
  `"duplicate"`. If the lock for `event["key"]` is busy, return `"busy"`. Otherwise call `run(event["payload"])`.
  If it raises, release the lock and return `"failed"`. If it works, mark the id as seen, release the lock, and
  return `"done"`.

```python starter
class Dedup:
    def __init__(self, ttl_s=3600, clock=None):
        self.ttl_s, self.clock = ttl_s, clock

    def seen(self, event_id):
        # your code here
        return False

    def mark(self, event_id):
        # your code here
        pass


class RunLock:
    def __init__(self, lease_s=300, clock=None):
        self.lease_s, self.clock = lease_s, clock

    def acquire(self, key, owner):
        # your code here
        return True

    def release(self, key, owner):
        # your code here
        return False


def handle(event, dedup, lock, run, owner="w1"):
    # your code here
    return "done"
```

```python tests
class Clock:
    def __init__(self):
        self.now = 1000.0
    def __call__(self):
        return self.now

def make(name, **k):
    try:
        return get(name)(**k)
    except Fail:
        raise
    except Exception as e:
        raise Fail(f"{name}(...) raised {type(e).__name__}: {e}")

def test_dedup():
    """An id is seen after it is marked, until its time is up"""
    c = Clock()
    d = make("Dedup", ttl_s=60, clock=c)
    expect(d.seen("evt-1"), False, "Nothing has been marked yet.")
    d.mark("evt-1")
    expect(d.seen("evt-1"), True)
    expect(d.seen("evt-2"), False, "Another id is not a duplicate.")
    c.now += 59
    expect(d.seen("evt-1"), True)
    c.now += 2
    expect(d.seen("evt-1"), False, "After ttl_s seconds the id is forgotten.")

def test_dedup_refuses_empty_ids():
    """An event with no id cannot be deduplicated, so it is an error"""
    d = make("Dedup", ttl_s=60, clock=Clock())
    for bad in ("", None, 42):
        for m in ("seen", "mark"):
            try:
                getattr(d, m)(bad)
            except ValueError:
                continue
            raise Fail(f"{m}({bad!r}) should raise ValueError.")

def test_lock_basics():
    """A held key refuses a second owner, and only the owner can release it"""
    c = Clock()
    l = make("RunLock", lease_s=100, clock=c)
    expect(l.acquire("T-1", "a"), True)
    expect(l.acquire("T-1", "b"), False, "A live lease means busy.")
    expect(l.acquire("T-1", "a"), False, "Even the same owner cannot take a live lease twice.")
    expect(l.acquire("T-2", "b"), True, "Another key is independent.")
    expect(l.release("T-1", "b"), False, "Only the owner may release.")
    expect(l.acquire("T-1", "b"), False, "A refused release must leave the lock held.")
    expect(l.release("T-1", "a"), True)
    expect(l.acquire("T-1", "b"), True)

def test_lock_lease_expires():
    """A crashed run's lock runs out, and the old owner cannot free the new owner's lock"""
    c = Clock()
    l = make("RunLock", lease_s=100, clock=c)
    l.acquire("T-1", "a")
    c.now += 99
    expect(l.acquire("T-1", "b"), False)
    c.now += 2
    expect(l.acquire("T-1", "b"), True, "After lease_s seconds the lease is over.")
    expect(l.release("T-1", "a"), False, "a's lease is gone; its release must not free b's lock.")
    expect(l.acquire("T-1", "c"), False)

def test_handle_runs_once():
    """A new event runs; the same event again is a duplicate"""
    c, ran = Clock(), []
    d, l = make("Dedup", ttl_s=60, clock=c), make("RunLock", lease_s=100, clock=c)
    ev = {"id": "evt-1", "key": "T-1", "payload": {"ticket": "T-1"}}
    got = get("handle")(ev, d, l, lambda p: ran.append(p))
    expect((got, ran), ("done", [{"ticket": "T-1"}]))
    expect(get("handle")(ev, d, l, lambda p: ran.append(p)), "duplicate")
    expect(len(ran), 1, "A duplicate must not run.")
    expect(l.acquire("T-1", "x"), True, "The lock must be released after a run.")

def test_handle_busy_is_not_marked():
    """A busy key is not a duplicate: the same event must be able to run later"""
    c, ran = Clock(), []
    d, l = make("Dedup", ttl_s=60, clock=c), make("RunLock", lease_s=100, clock=c)
    l.acquire("T-1", "other-run")
    ev = {"id": "evt-1", "key": "T-1", "payload": 1}
    expect(get("handle")(ev, d, l, lambda p: ran.append(p)), "busy")
    expect(ran, [], "A busy key must not run.")
    expect(d.seen("evt-1"), False, "Do not mark an event that did not run, or its redelivery would be dropped.")
    l.release("T-1", "other-run")
    expect(get("handle")(ev, d, l, lambda p: ran.append(p)), "done")

def test_handle_failure_can_retry():
    """A failed run releases the lock and does not mark the event"""
    c = Clock()
    d, l = make("Dedup", ttl_s=60, clock=c), make("RunLock", lease_s=100, clock=c)
    def boom(p):
        raise RuntimeError("model down")
    ev = {"id": "evt-1", "key": "T-1", "payload": 1}
    expect(get("handle")(ev, d, l, boom), "failed")
    expect(d.seen("evt-1"), False, "A failed run must stay retryable.")
    expect(l.acquire("T-1", "x"), True, "A failed run must release its lock.")
```

```python solution
class Dedup:
    def __init__(self, ttl_s=3600, clock=None):
        self.ttl_s, self.clock, self.marked = ttl_s, clock, {}

    def _check(self, event_id):
        if not isinstance(event_id, str) or not event_id:
            raise ValueError("an event needs a non-empty string id")

    def seen(self, event_id):
        self._check(event_id)
        at = self.marked.get(event_id)
        if at is None:
            return False
        if self.clock() - at >= self.ttl_s:
            del self.marked[event_id]
            return False
        return True

    def mark(self, event_id):
        self._check(event_id)
        self.marked[event_id] = self.clock()


class RunLock:
    def __init__(self, lease_s=300, clock=None):
        self.lease_s, self.clock, self.held = lease_s, clock, {}

    def acquire(self, key, owner):
        h = self.held.get(key)
        if h and self.clock() - h[1] < self.lease_s:
            return False
        self.held[key] = (owner, self.clock())
        return True

    def release(self, key, owner):
        h = self.held.get(key)
        if h and h[0] == owner and self.clock() - h[1] < self.lease_s:
            del self.held[key]
            return True
        return False


def handle(event, dedup, lock, run, owner="w1"):
    if dedup.seen(event["id"]):
        return "duplicate"
    if not lock.acquire(event["key"], owner):
        return "busy"
    try:
        run(event["payload"])
    except Exception:
        lock.release(event["key"], owner)
        return "failed"
    dedup.mark(event["id"])
    lock.release(event["key"], owner)
    return "done"
```

```python wrong
# expect: Do not mark an event that did not run
class Dedup:
    def __init__(self, ttl_s=3600, clock=None):
        self.ttl_s, self.clock, self.marked = ttl_s, clock, {}
    def _check(self, event_id):
        if not isinstance(event_id, str) or not event_id:
            raise ValueError("id")
    def seen(self, event_id):
        self._check(event_id)
        at = self.marked.get(event_id)
        return at is not None and self.clock() - at < self.ttl_s
    def mark(self, event_id):
        self._check(event_id)
        self.marked[event_id] = self.clock()

class RunLock:
    def __init__(self, lease_s=300, clock=None):
        self.lease_s, self.clock, self.held = lease_s, clock, {}
    def acquire(self, key, owner):
        h = self.held.get(key)
        if h and self.clock() - h[1] < self.lease_s:
            return False
        self.held[key] = (owner, self.clock())
        return True
    def release(self, key, owner):
        h = self.held.get(key)
        if h and h[0] == owner and self.clock() - h[1] < self.lease_s:
            del self.held[key]
            return True
        return False

def handle(event, dedup, lock, run, owner="w1"):
    if dedup.seen(event["id"]):
        return "duplicate"
    dedup.mark(event["id"])
    if not lock.acquire(event["key"], owner):
        return "busy"
    try:
        run(event["payload"])
    except Exception:
        lock.release(event["key"], owner)
        return "failed"
    lock.release(event["key"], owner)
    return "done"
```

```python wrong
# expect: a's lease is gone; its release must not free b's lock.
class Dedup:
    def __init__(self, ttl_s=3600, clock=None):
        self.ttl_s, self.clock, self.marked = ttl_s, clock, {}
    def _check(self, event_id):
        if not isinstance(event_id, str) or not event_id:
            raise ValueError("id")
    def seen(self, event_id):
        self._check(event_id)
        at = self.marked.get(event_id)
        return at is not None and self.clock() - at < self.ttl_s
    def mark(self, event_id):
        self._check(event_id)
        self.marked[event_id] = self.clock()

class RunLock:
    def __init__(self, lease_s=300, clock=None):
        self.lease_s, self.clock, self.held = lease_s, clock, {}
    def acquire(self, key, owner):
        h = self.held.get(key)
        if h and self.clock() - h[1] < self.lease_s:
            return False
        self.held[key] = (owner, self.clock())
        return True
    def release(self, key, owner):
        self.held.pop(key, None)
        return True

def handle(event, dedup, lock, run, owner="w1"):
    if dedup.seen(event["id"]):
        return "duplicate"
    if not lock.acquire(event["key"], owner):
        return "busy"
    try:
        run(event["payload"])
    except Exception:
        lock.release(event["key"], owner)
        return "failed"
    dedup.mark(event["id"])
    lock.release(event["key"], owner)
    return "done"
```
