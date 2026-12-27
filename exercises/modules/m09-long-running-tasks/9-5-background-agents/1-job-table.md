---
title: "Code: a job table with states and a cancel"
after: "**A job table.**"
timeout: 8
---
Write `class JobTable(clock)`. `clock` returns seconds (the tests pass a fake one). A job is a dict
`{"id", "task", "state", "result", "error", "updated"}` and its states are `queued`, `running`, `cancelling`,
`succeeded`, `failed` and `cancelled`. The last three are final. Every method that changes a job sets `updated`
to `clock()`.

- `submit(job_id, task)` creates a `queued` job (result and error `None`) and returns a copy. The same id again
  returns the existing job and changes nothing, so a retried request does not start two jobs.
- `start(job_id)`: `queued` to `running`.
- `finish(job_id, result)` and `fail(job_id, error)`: from `running` or `cancelling`, to `succeeded` or `failed`.
  A cancel that arrives too late does not throw the finished work away.
- `cancel(job_id)` returns the new state: a `queued` job becomes `cancelled` at once; a `running` job becomes
  `cancelling` (a worker must stop on its own, between steps); `cancelling` stays `cancelling`; a final job is
  left as it is.
- `stopped(job_id)`: the worker saw the cancel and stopped: `cancelling` to `cancelled`.
- `heartbeat(job_id)`: a running or cancelling worker says it is alive (sets `updated`).
- `poll(job_id)` returns a copy of the job. `stale(max_age_s)` returns the ids of `running` or `cancelling` jobs
  whose `updated` is older than `max_age_s` seconds, oldest first.
- Any move not listed, such as `finish` on a `queued` job, raises `ValueError`. An unknown id raises `KeyError`.

```python starter
class JobTable:
    def __init__(self, clock):
        self.clock, self.jobs = clock, {}

    def submit(self, job_id, task):
        # your code here
        return {}

    def start(self, job_id):
        pass

    def finish(self, job_id, result):
        pass

    def fail(self, job_id, error):
        pass

    def cancel(self, job_id):
        return ""

    def stopped(self, job_id):
        pass

    def heartbeat(self, job_id):
        pass

    def poll(self, job_id):
        return {}

    def stale(self, max_age_s):
        return []
```

```python tests
class Clock:
    def __init__(self):
        self.now = 500.0
    def __call__(self):
        return self.now

def table():
    c = Clock()
    try:
        return get("JobTable")(c), c
    except Fail:
        raise
    except Exception as e:
        raise Fail(f"JobTable(clock) raised {type(e).__name__}: {e}")

def refuses(fn, *a, exc=ValueError, why=""):
    try:
        fn(*a)
    except exc:
        return
    raise Fail(f"{getattr(fn, '__name__', 'call')}{a} should raise {exc.__name__}. {why}")

def test_happy_path():
    """queued, running, succeeded, with the result kept"""
    t, c = table()
    j = t.submit("j1", "Reply to T-1042")
    expect((j["state"], j["result"], j["error"], j["task"], j["updated"]), ("queued", None, None, "Reply to T-1042", 500.0))
    c.now = 510.0
    t.start("j1")
    expect((t.poll("j1")["state"], t.poll("j1")["updated"]), ("running", 510.0), "Changing a job sets updated.")
    t.finish("j1", "draft saved")
    expect((t.poll("j1")["state"], t.poll("j1")["result"]), ("succeeded", "draft saved"))

def test_submit_is_idempotent():
    """The same id twice is one job"""
    t, c = table()
    t.submit("j1", "first")
    t.start("j1")
    j = t.submit("j1", "second")
    expect((j["state"], j["task"]), ("running", "first"), "A retried submit must return the existing job unchanged.")

def test_fail():
    """A failure keeps its error"""
    t, c = table()
    t.submit("j1", "x"); t.start("j1")
    t.fail("j1", "provider overloaded")
    expect((t.poll("j1")["state"], t.poll("j1")["error"]), ("failed", "provider overloaded"))

def test_cancel_queued_and_running():
    """A queued job is cancelled at once; a running one is asked to stop"""
    t, c = table()
    t.submit("q", "x")
    expect(t.cancel("q"), "cancelled", "A job that never started can be cancelled at once.")
    refuses(t.start, "q", why="A cancelled job cannot start.")
    t.submit("r", "x"); t.start("r")
    expect(t.cancel("r"), "cancelling", "A running job is only asked to stop: the worker must stop between steps.")
    expect(t.cancel("r"), "cancelling")
    expect(t.poll("r")["state"], "cancelling")
    t.stopped("r")
    expect(t.poll("r")["state"], "cancelled")

def test_late_cancel_keeps_the_work():
    """If the job finishes while cancelling, the result is kept"""
    t, c = table()
    t.submit("r", "x"); t.start("r"); t.cancel("r")
    t.finish("r", "done anyway")
    expect((t.poll("r")["state"], t.poll("r")["result"]), ("succeeded", "done anyway"), "A cancel that arrives too late does not throw the finished work away.")

def test_final_states_are_final():
    """A final job cannot be cancelled or moved"""
    t, c = table()
    t.submit("a", "x"); t.start("a"); t.finish("a", "ok")
    expect(t.cancel("a"), "succeeded", "Cancelling a finished job changes nothing.")
    refuses(t.start, "a")
    refuses(t.fail, "a", "late error")
    refuses(t.stopped, "a")
    refuses(t.finish, "nope", "x", exc=KeyError, why="Unknown id.")
    t.submit("b", "x")
    refuses(t.finish, "b", "x", why="A queued job has not run, so it cannot finish.")
    refuses(t.stopped, "b", why="stopped() only follows a cancel of a running job.")

def test_poll_is_a_copy():
    """Changing what poll() returns does not change the table"""
    t, c = table()
    t.submit("a", "x")
    p = t.poll("a")
    p["state"] = "succeeded"
    expect(t.poll("a")["state"], "queued", "poll() must return a copy.")
    refuses(t.poll, "zzz", exc=KeyError)

def test_stale_jobs():
    """Running jobs whose worker went quiet are found, oldest first"""
    t, c = table()
    for i in ("a", "b", "c", "d"):
        t.submit(i, "x")
    c.now = 600.0; t.start("a")
    c.now = 610.0; t.start("b"); t.start("c"); t.finish("c", "ok")
    c.now = 700.0; t.heartbeat("b")
    c.now = 720.0
    expect(t.stale(100), ["a"], "a was last updated 120 s ago; b was refreshed by its heartbeat; c is final; d is queued.")
    c.now = 820.0
    expect(t.stale(100), ["a", "b"], "Oldest first.")
    refuses(t.heartbeat, "d", why="Only a running or cancelling job has a worker to hear from.")
```

```python solution
FINAL = ("succeeded", "failed", "cancelled")

class JobTable:
    def __init__(self, clock):
        self.clock, self.jobs = clock, {}

    def _job(self, job_id):
        if job_id not in self.jobs:
            raise KeyError(job_id)
        return self.jobs[job_id]

    def _move(self, job_id, allowed, state):
        job = self._job(job_id)
        if job["state"] not in allowed:
            raise ValueError(f"{job_id}: {job['state']} -> {state} is not allowed")
        job["state"], job["updated"] = state, self.clock()
        return job

    def submit(self, job_id, task):
        if job_id not in self.jobs:
            self.jobs[job_id] = {"id": job_id, "task": task, "state": "queued", "result": None, "error": None, "updated": self.clock()}
        return dict(self.jobs[job_id])

    def start(self, job_id):
        self._move(job_id, ("queued",), "running")

    def finish(self, job_id, result):
        self._move(job_id, ("running", "cancelling"), "succeeded")["result"] = result

    def fail(self, job_id, error):
        self._move(job_id, ("running", "cancelling"), "failed")["error"] = error

    def cancel(self, job_id):
        job = self._job(job_id)
        if job["state"] == "queued":
            self._move(job_id, ("queued",), "cancelled")
        elif job["state"] == "running":
            self._move(job_id, ("running",), "cancelling")
        return job["state"]

    def stopped(self, job_id):
        self._move(job_id, ("cancelling",), "cancelled")

    def heartbeat(self, job_id):
        job = self._job(job_id)
        if job["state"] not in ("running", "cancelling"):
            raise ValueError(f"{job_id} has no worker to hear from")
        job["updated"] = self.clock()

    def poll(self, job_id):
        return dict(self._job(job_id))

    def stale(self, max_age_s):
        now = self.clock()
        old = [j for j in self.jobs.values() if j["state"] in ("running", "cancelling") and now - j["updated"] > max_age_s]
        return [j["id"] for j in sorted(old, key=lambda j: j["updated"])]
```

```python wrong
# expect: A running job is only asked to stop
class JobTable:
    def __init__(self, clock):
        self.clock, self.jobs = clock, {}
    def _job(self, job_id):
        if job_id not in self.jobs:
            raise KeyError(job_id)
        return self.jobs[job_id]
    def _move(self, job_id, allowed, state):
        job = self._job(job_id)
        if job["state"] not in allowed:
            raise ValueError("not allowed")
        job["state"], job["updated"] = state, self.clock()
        return job
    def submit(self, job_id, task):
        if job_id not in self.jobs:
            self.jobs[job_id] = {"id": job_id, "task": task, "state": "queued", "result": None, "error": None, "updated": self.clock()}
        return dict(self.jobs[job_id])
    def start(self, job_id):
        self._move(job_id, ("queued",), "running")
    def finish(self, job_id, result):
        self._move(job_id, ("running", "cancelling"), "succeeded")["result"] = result
    def fail(self, job_id, error):
        self._move(job_id, ("running", "cancelling"), "failed")["error"] = error
    def cancel(self, job_id):
        job = self._job(job_id)
        if job["state"] in ("queued", "running"):
            self._move(job_id, ("queued", "running"), "cancelled")
        return job["state"]
    def stopped(self, job_id):
        self._move(job_id, ("cancelling",), "cancelled")
    def heartbeat(self, job_id):
        job = self._job(job_id)
        if job["state"] not in ("running", "cancelling"):
            raise ValueError("no worker")
        job["updated"] = self.clock()
    def poll(self, job_id):
        return dict(self._job(job_id))
    def stale(self, max_age_s):
        now = self.clock()
        old = [j for j in self.jobs.values() if j["state"] in ("running", "cancelling") and now - j["updated"] > max_age_s]
        return [j["id"] for j in sorted(old, key=lambda j: j["updated"])]
```

```python wrong
# expect: poll() must return a copy.
class JobTable:
    def __init__(self, clock):
        self.clock, self.jobs = clock, {}
    def _job(self, job_id):
        if job_id not in self.jobs:
            raise KeyError(job_id)
        return self.jobs[job_id]
    def _move(self, job_id, allowed, state):
        job = self._job(job_id)
        if job["state"] not in allowed:
            raise ValueError("not allowed")
        job["state"], job["updated"] = state, self.clock()
        return job
    def submit(self, job_id, task):
        if job_id not in self.jobs:
            self.jobs[job_id] = {"id": job_id, "task": task, "state": "queued", "result": None, "error": None, "updated": self.clock()}
        return dict(self.jobs[job_id])
    def start(self, job_id):
        self._move(job_id, ("queued",), "running")
    def finish(self, job_id, result):
        self._move(job_id, ("running", "cancelling"), "succeeded")["result"] = result
    def fail(self, job_id, error):
        self._move(job_id, ("running", "cancelling"), "failed")["error"] = error
    def cancel(self, job_id):
        job = self._job(job_id)
        if job["state"] == "queued":
            self._move(job_id, ("queued",), "cancelled")
        elif job["state"] == "running":
            self._move(job_id, ("running",), "cancelling")
        return job["state"]
    def stopped(self, job_id):
        self._move(job_id, ("cancelling",), "cancelled")
    def heartbeat(self, job_id):
        job = self._job(job_id)
        if job["state"] not in ("running", "cancelling"):
            raise ValueError("no worker")
        job["updated"] = self.clock()
    def poll(self, job_id):
        return self._job(job_id)
    def stale(self, max_age_s):
        now = self.clock()
        old = [j for j in self.jobs.values() if j["state"] in ("running", "cancelling") and now - j["updated"] > max_age_s]
        return [j["id"] for j in sorted(old, key=lambda j: j["updated"])]
```
