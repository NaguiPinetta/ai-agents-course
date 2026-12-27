---
title: "Code: cost per finished task"
after: "Dividing by calls or by all tasks hides the waste"
timeout: 8
---
Write `cost_per_task(calls, outcomes, rates)`.

- `calls` is a list of model calls, each `{"task": id, "model": name, "input": n, "cached": n, "output": n}`.
  `input` is the whole input; `cached` is the part of it that was read from the cache.
- `outcomes` maps each task id to `True` (finished) or `False` (not finished).
- `rates` maps a model name to dollars per million tokens: `{"input": x, "cached": y, "output": z}`.

A call costs `((input - cached) * input_rate + cached * cached_rate + output * output_rate) / 1,000,000`.
Return `{"per_task": {id: dollars}, "total": dollars, "finished": n, "per_finished": dollars or None}`. A task's cost
is the sum of all its calls, whichever model made them. Round every dollar amount to 6 places. `per_finished` is the
**total** (failed tasks included) divided by the number of finished tasks, and `None` when none finished.

```python starter
def cost_per_task(calls, outcomes, rates):
    return {"per_task": {}, "total": 0.0, "finished": 0, "per_finished": None}
```

```python tests
RATES = {"small": {"input": 0.10, "cached": 0.01, "output": 0.50},
         "large": {"input": 2.00, "cached": 0.10, "output": 10.00}}
CALLS = [
    {"task": "t1", "model": "small", "input": 10000, "cached": 8000, "output": 500},
    {"task": "t2", "model": "small", "input": 12000, "cached": 0, "output": 600},
    {"task": "t2", "model": "large", "input": 14000, "cached": 12000, "output": 400},
    {"task": "t3", "model": "large", "input": 50000, "cached": 0, "output": 2000},
]
OUT = {"t1": True, "t2": True, "t3": False}

def go():
    try:
        return get("cost_per_task")(CALLS, OUT, RATES)
    except Fail:
        raise
    except Exception as e:
        raise Fail(f"cost_per_task() raised {type(e).__name__}: {e}")

def test_a_call_is_priced_in_three_parts():
    """Fresh, cached and output tokens each have their own rate"""
    got = go()["per_task"].get("t1")
    expect(got, 0.00053, f"t1 is one small call: (2,000 fresh x 0.10 + 8,000 cached x 0.01 + 500 out x 0.50) / 1e6 = 0.00053, got {got}. Cached tokens are not also charged as fresh input.")

def test_a_task_adds_all_its_calls():
    """A task that started small and escalated costs both calls"""
    got = go()["per_task"].get("t2")
    expect(got, 0.0107, f"t2 is a small call (0.0015) plus a large call (0.0092) = 0.0107, got {got}. Sum every call of the task, whichever model made it.")

def test_total():
    """The total is every task, finished or not"""
    expect(go()["total"], 0.13123, "total = 0.00053 + 0.0107 + 0.12 = 0.13123, failed task t3 included.")

def test_cost_per_finished_task():
    """Failed work is paid for by the tasks that finished"""
    r = go()
    expect(r["finished"], 2, "Two tasks finished (t1, t2).")
    expect(r["per_finished"], 0.065615, f"per_finished = total / finished tasks = 0.13123 / 2 = 0.065615, got {r['per_finished']}. Divide by finished tasks, not by calls or by all tasks.")

def test_nothing_finished():
    """No finished task means no price per finished task"""
    r = get("cost_per_task")(CALLS[:1], {"t1": False}, RATES)
    expect(r["per_finished"], None, "When no task finished, per_finished is None (do not divide by zero).")
```

```python solution
def cost_per_task(calls, outcomes, rates):
    per_task = {}
    for c in calls:
        r = rates[c["model"]]
        cost = ((c["input"] - c["cached"]) * r["input"] + c["cached"] * r["cached"] + c["output"] * r["output"]) / 1_000_000
        per_task[c["task"]] = per_task.get(c["task"], 0.0) + cost
    total = sum(per_task.values())
    finished = sum(1 for t in per_task if outcomes.get(t))
    return {"per_task": {t: round(v, 6) for t, v in per_task.items()}, "total": round(total, 6),
            "finished": finished, "per_finished": round(total / finished, 6) if finished else None}
```

```python wrong
# expect: Divide by finished tasks, not by calls or by all tasks.
def cost_per_task(calls, outcomes, rates):
    per_task = {}
    for c in calls:
        r = rates[c["model"]]
        cost = ((c["input"] - c["cached"]) * r["input"] + c["cached"] * r["cached"] + c["output"] * r["output"]) / 1_000_000
        per_task[c["task"]] = per_task.get(c["task"], 0.0) + cost
    total = sum(per_task.values())
    finished = sum(1 for t in per_task if outcomes.get(t))
    return {"per_task": {t: round(v, 6) for t, v in per_task.items()}, "total": round(total, 6),
            "finished": finished, "per_finished": round(total / len(calls), 6)}
```

```python wrong
# expect: Cached tokens are not also charged as fresh input.
def cost_per_task(calls, outcomes, rates):
    per_task = {}
    for c in calls:
        r = rates[c["model"]]
        cost = (c["input"] * r["input"] + c["cached"] * r["cached"] + c["output"] * r["output"]) / 1_000_000
        per_task[c["task"]] = per_task.get(c["task"], 0.0) + cost
    total = sum(per_task.values())
    finished = sum(1 for t in per_task if outcomes.get(t))
    return {"per_task": {t: round(v, 6) for t, v in per_task.items()}, "total": round(total, 6),
            "finished": finished, "per_finished": round(total / finished, 6) if finished else None}
```
