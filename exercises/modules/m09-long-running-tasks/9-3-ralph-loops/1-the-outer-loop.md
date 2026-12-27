---
title: "Code: the outer loop of a Ralph run"
after: "**Stop conditions you write down.**"
timeout: 8
---
Write `ralph(run_once, is_done, max_iterations=10, stall_limit=3, budget=None)`. It runs a fresh agent run again
and again until a done check holds. `run_once(i)` runs one fresh agent run (`i` counts from 1) and returns
`{"cost": dollars, "fingerprint": text}`, where the fingerprint stands for what is on disk afterwards (a git hash,
say). `is_done()` runs the independent check (tests, a validator) and returns True or False.

Return `{"stop", "iterations", "spent", "history"}`, where `history` has one `{"i", "cost", "fingerprint"}` per run.

1. Before the first run, if `is_done()` is already True, return `stop` `"done"` with 0 iterations.
2. Before each run, if `budget` is not None and `spent >= budget`, stop with `"budget"`. A run is never started
   once the money is gone.
3. After each run, add its cost, then call `is_done()`. True: stop `"done"`. The check decides, not the agent.
4. If the fingerprint is the same as after the previous run, count a stall; a different one resets the count (the
   first run never counts). When the count reaches `stall_limit`, stop with `"stalled"`.
5. After `max_iterations` runs without another stop, stop with `"max_iterations"`.

```python starter
def ralph(run_once, is_done, max_iterations=10, stall_limit=3, budget=None):
    # your code here
    return {"stop": "max_iterations", "iterations": 0, "spent": 0.0, "history": []}
```

```python tests
class Agent:
    """A stub agent: each run costs `cost` and leaves the fingerprints in order (the last one repeats)"""
    def __init__(self, prints, cost=1.0):
        self.prints, self.cost, self.runs = prints, cost, []
    def __call__(self, i):
        self.runs.append(i)
        p = self.prints[min(i - 1, len(self.prints) - 1)]
        return {"cost": self.cost, "fingerprint": p}

class Done:
    """A stub done check that turns True after `after` calls (None: never)"""
    def __init__(self, after=None):
        self.after, self.calls = after, 0
    def __call__(self):
        self.calls += 1
        return self.after is not None and self.calls >= self.after

def go(agent, done, **kw):
    try:
        return get("ralph")(agent, done, **kw)
    except Fail:
        raise
    except Exception as e:
        raise Fail(f"ralph() raised {type(e).__name__}: {e}")

def test_done_check_decides():
    """It runs until the check passes, and the check runs after every run"""
    a, d = Agent(["a", "b", "c", "d"]), Done(after=3)
    r = go(a, d)
    expect((r["stop"], r["iterations"], a.runs), ("done", 2, [1, 2]), "The first check (before any run) is call 1; the check after run 2 is call 3.")
    expect(r["spent"], 2.0)
    expect([h["i"] for h in r["history"]], [1, 2])

def test_already_done():
    """If the check already passes, no run starts"""
    a = Agent(["a"])
    r = go(a, lambda: True)
    expect((r["stop"], r["iterations"], a.runs), ("done", 0, []), "Check before the first run.")

def test_max_iterations():
    """A run that never finishes stops at max_iterations"""
    a = Agent(["a", "b", "c", "d", "e", "f"])
    r = go(a, Done(), max_iterations=4)
    expect((r["stop"], r["iterations"], len(r["history"])), ("max_iterations", 4, 4))

def test_budget():
    """No run starts once the budget is spent"""
    a = Agent(["a", "b", "c", "d", "e", "f"], cost=2.5)
    r = go(a, Done(), budget=6.0, max_iterations=10)
    expect((r["stop"], r["iterations"], r["spent"]), ("budget", 3, 7.5), "After three runs 7.5 is spent: over 6.0, so stop before run 4.")
    r = go(Agent(["a", "b"], cost=3.0), Done(), budget=6.0, max_iterations=10)
    expect(r["iterations"], 2, "Spent equal to the budget (6.0) already stops: spent >= budget.")

def test_stall():
    """Several runs that change nothing on disk stop the loop"""
    a = Agent(["a", "b", "b", "b", "b", "b"])
    r = go(a, Done(), stall_limit=3, max_iterations=10)
    expect((r["stop"], r["iterations"]), ("stalled", 5), "Run 1 gives a, run 2 gives b (a change); runs 3, 4 and 5 repeat b. The third repeat reaches stall_limit 3.")

def test_stall_resets_and_first_run_is_free():
    """A change resets the count, and the first run cannot be a stall"""
    a = Agent(["a", "a", "b", "b", "c", "c", "d"])
    r = go(a, Done(), stall_limit=2, max_iterations=7)
    expect(r["stop"], "max_iterations", "Never two stalls in a row here: a changing fingerprint resets the count.")
    r = go(Agent(["a"]), Done(), stall_limit=1, max_iterations=3)
    expect((r["stop"], r["iterations"]), ("stalled", 2), "Run 1 sets the fingerprint; run 2 repeats it, which is one stall.")

def test_done_wins_over_stall():
    """If the check passes on the run that stalls, the answer is done"""
    a = Agent(["a", "a"])
    r = go(a, Done(after=3), stall_limit=1, max_iterations=5)
    expect(r["stop"], "done")
```

```python solution
def ralph(run_once, is_done, max_iterations=10, stall_limit=3, budget=None):
    history, spent, stalls, prev = [], 0.0, 0, None
    if is_done():
        return {"stop": "done", "iterations": 0, "spent": 0.0, "history": []}
    for i in range(1, max_iterations + 1):
        if budget is not None and spent >= budget:
            return {"stop": "budget", "iterations": i - 1, "spent": spent, "history": history}
        r = run_once(i)
        spent += r["cost"]
        history.append({"i": i, "cost": r["cost"], "fingerprint": r["fingerprint"]})
        if is_done():
            return {"stop": "done", "iterations": i, "spent": spent, "history": history}
        stalls = stalls + 1 if r["fingerprint"] == prev else 0
        prev = r["fingerprint"]
        if stalls >= stall_limit:
            return {"stop": "stalled", "iterations": i, "spent": spent, "history": history}
    return {"stop": "max_iterations", "iterations": max_iterations, "spent": spent, "history": history}
```

```python wrong
# expect: Check before the first run.
def ralph(run_once, is_done, max_iterations=10, stall_limit=3, budget=None):
    history, spent, stalls, prev = [], 0.0, 0, None
    for i in range(1, max_iterations + 1):
        if budget is not None and spent >= budget:
            return {"stop": "budget", "iterations": i - 1, "spent": spent, "history": history}
        r = run_once(i)
        spent += r["cost"]
        history.append({"i": i, "cost": r["cost"], "fingerprint": r["fingerprint"]})
        if is_done():
            return {"stop": "done", "iterations": i, "spent": spent, "history": history}
        stalls = stalls + 1 if r["fingerprint"] == prev else 0
        prev = r["fingerprint"]
        if stalls >= stall_limit:
            return {"stop": "stalled", "iterations": i, "spent": spent, "history": history}
    return {"stop": "max_iterations", "iterations": max_iterations, "spent": spent, "history": history}
```

```python wrong
# expect: a changing fingerprint resets the count
def ralph(run_once, is_done, max_iterations=10, stall_limit=3, budget=None):
    history, spent, stalls, prev = [], 0.0, 0, None
    if is_done():
        return {"stop": "done", "iterations": 0, "spent": 0.0, "history": []}
    for i in range(1, max_iterations + 1):
        if budget is not None and spent >= budget:
            return {"stop": "budget", "iterations": i - 1, "spent": spent, "history": history}
        r = run_once(i)
        spent += r["cost"]
        history.append({"i": i, "cost": r["cost"], "fingerprint": r["fingerprint"]})
        if is_done():
            return {"stop": "done", "iterations": i, "spent": spent, "history": history}
        if r["fingerprint"] == prev:
            stalls += 1
        prev = r["fingerprint"]
        if stalls >= stall_limit:
            return {"stop": "stalled", "iterations": i, "spent": spent, "history": history}
    return {"stop": "max_iterations", "iterations": max_iterations, "spent": spent, "history": history}
```
