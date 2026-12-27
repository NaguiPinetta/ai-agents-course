---
title: "Code: pick a model by cost per finished task"
after: "**Compare per run, not per token.**"
timeout: 8
---
Each candidate is a dict with `name`, `pass_rate` (0 to 1, from your own runs), `cost_per_run` (dollars),
`p95_s` (seconds) and `open_weights` (bool). The numbers in the tests are hypothetical.

Write `cost_per_task(c)`: the cost per finished task, `cost_per_run / pass_rate` (return `None` when the pass
rate is 0). Then write `pick(candidates, min_pass, max_seconds, need_open=False)`: the name of the candidate that
meets every requirement and has the lowest cost per finished task, or `None` if none qualifies. On a tie, prefer
the higher pass rate.

```python starter
def cost_per_task(c):
    return c["cost_per_run"]


def pick(candidates, min_pass, max_seconds, need_open=False):
    return candidates[0]["name"] if candidates else None
```

```python tests
A = {"name": "model-a", "pass_rate": 0.94, "cost_per_run": 0.090, "p95_s": 38, "open_weights": False}
B = {"name": "model-b", "pass_rate": 0.82, "cost_per_run": 0.052, "p95_s": 51, "open_weights": False}
C = {"name": "model-c", "pass_rate": 0.78, "cost_per_run": 0.035, "p95_s": 64, "open_weights": True}
ALL = [A, B, C]

def test_cost_per_task():
    """A failed run still costs money: divide by the pass rate"""
    got = get("cost_per_task")(B)
    if not isinstance(got, float) or abs(got - 0.052 / 0.82) > 1e-9:
        raise Fail(f"cost_per_task(model-b) should be 0.052 / 0.82 = {0.052 / 0.82:.4f}, got {got!r}")
    expect(get("cost_per_task")({**B, "pass_rate": 0}), None)

def test_strict_requirement():
    """Only model-a passes 90%"""
    expect_call("pick", [ALL, 0.90, 60], "model-a")

def test_cheapest_that_qualifies():
    """With a lower bar, the cheapest per finished task wins"""
    expect_call("pick", [ALL, 0.80, 60], "model-b")

def test_time_limit():
    """A model that is too slow does not qualify, however cheap"""
    expect_call("pick", [ALL, 0.75, 60], "model-b")
    expect_call("pick", [ALL, 0.75, 90], "model-c")

def test_open_weights():
    """If the data rules need open weights, only those count"""
    expect_call("pick", [ALL, 0.75, 90, True], "model-c")
    expect_call("pick", [ALL, 0.80, 90, True], None)

def test_tie():
    """Equal cost per task: prefer the higher pass rate"""
    x = {"name": "x", "pass_rate": 0.5, "cost_per_run": 0.05, "p95_s": 10, "open_weights": False}
    y = {"name": "y", "pass_rate": 1.0, "cost_per_run": 0.10, "p95_s": 10, "open_weights": False}
    expect_call("pick", [[x, y], 0.5, 60], "y")

def test_per_run_is_not_enough():
    """Cheapest per run is not cheapest per finished task"""
    d = {"name": "flaky", "pass_rate": 0.40, "cost_per_run": 0.030, "p95_s": 20, "open_weights": False}
    got = get("pick")([B, d], 0.0, 60)
    if got != "model-b":
        raise Fail(f"Rank by cost per finished task (cost_per_run / pass_rate), not cost per run: expected 'model-b', got {got!r}")
```

```python solution
def cost_per_task(c):
    if c["pass_rate"] == 0:
        return None
    return c["cost_per_run"] / c["pass_rate"]


def pick(candidates, min_pass, max_seconds, need_open=False):
    ok = [c for c in candidates
          if c["pass_rate"] >= min_pass and c["pass_rate"] > 0 and c["p95_s"] <= max_seconds
          and (c["open_weights"] or not need_open)]
    if not ok:
        return None
    return min(ok, key=lambda c: (cost_per_task(c), -c["pass_rate"]))["name"]
```

```python wrong
# expect: not cost per run
def cost_per_task(c):
    if c["pass_rate"] == 0:
        return None
    return c["cost_per_run"] / c["pass_rate"]


def pick(candidates, min_pass, max_seconds, need_open=False):
    ok = [c for c in candidates
          if c["pass_rate"] >= min_pass and c["p95_s"] <= max_seconds and (c["open_weights"] or not need_open)]
    return min(ok, key=lambda c: c["cost_per_run"])["name"] if ok else None
```

```python wrong
# expect: None
def cost_per_task(c):
    if c["pass_rate"] == 0:
        return None
    return c["cost_per_run"] / c["pass_rate"]


def pick(candidates, min_pass, max_seconds, need_open=False):
    ok = [c for c in candidates if c["pass_rate"] >= min_pass and c["p95_s"] <= max_seconds]
    if not ok:
        return None
    return min(ok, key=lambda c: (cost_per_task(c), -c["pass_rate"]))["name"]
```
