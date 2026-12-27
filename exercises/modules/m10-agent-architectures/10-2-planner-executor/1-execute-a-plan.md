---
title: "Code: execute a plan, and re-plan when a step fails"
after: "**Re-planning.**"
timeout: 8
---
A plan is a list of steps: `{"id": "a", "needs": ["b"], "task": "..."}`. Write two functions.

`validate_plan(plan)` raises `ValueError` whose message contains `"duplicate"` for a repeated id, `"unknown"` for a
`needs` entry that is not a step id, and `"cycle"` when the steps depend on each other in a circle.

`execute(plan, run_step, replan, max_replans=2)` validates the plan first (nothing runs if it is invalid), then
runs steps in dependency order: always the first step in the list whose `needs` are all done. `run_step(step,
results)` returns `{"ok": True, "value": v}` or `{"ok": False, "error": "..."}`; `results` maps finished ids to
values. When a step fails and fewer than `max_replans` re-plans have been used, call
`replan(plan, failed_id, error, results)`; it returns a whole new plan. Validate it (an invalid re-plan ends the run
with `error` starting `"invalid replan"`), keep every result already earned, and carry on: a step whose id is already
in `results` is not run again. Return `{"status": "done" | "failed", "results": {...}, "replans": n, "order": [ids
attempted, in order, failures included], "error": text or None}`.

```python starter
def validate_plan(plan):
    return None

def execute(plan, run_step, replan, max_replans=2):
    results = {}
    for step in plan:
        r = run_step(step, results)
        results[step["id"]] = r.get("value")
    return {"status": "done", "results": results, "replans": 0, "order": [s["id"] for s in plan], "error": None}
```

```python tests
def S(i, *needs):
    return {"id": i, "needs": list(needs), "task": f"do {i}"}

def call(name, *a, **k):
    try:
        return get(name)(*a, **k)
    except Fail:
        raise
    except Exception as e:
        raise Fail(f"{name}() raised {type(e).__name__}: {e}")

def ok(step, results):
    return {"ok": True, "value": step["id"].upper()}

def no_replan(*a):
    raise AssertionError("replan should not be called here")

def test_order():
    """Steps run after what they need, and ties keep the plan's order"""
    out = call("execute", [S("c", "a", "b"), S("a"), S("b", "a")], ok, no_replan)
    expect(out["order"], ["a", "b", "c"], "Run the first step in the list whose needs are all done.")
    expect(out["status"], "done")
    expect(out["results"], {"a": "A", "b": "B", "c": "C"}, "Keep each step's value in results, by id.")

def test_validation():
    """A bad plan is refused before anything runs"""
    ran = []
    def spy(step, results):
        ran.append(step["id"]); return {"ok": True, "value": 1}
    for plan, word in [([S("ok"), S("a", "b"), S("b", "a")], "cycle"), ([S("ok"), S("a", "zz")], "unknown"), ([S("ok"), S("ok")], "duplicate")]:
        try:
            get("execute")(plan, spy, no_replan)
        except Fail:
            raise
        except ValueError as e:
            if word not in str(e):
                raise Fail(f"the ValueError should mention '{word}', got: {e}")
        else:
            raise Fail(f"a plan with a {word} must raise ValueError before running anything")
    expect(ran, [], "Validate the whole plan first; no step may run when it is invalid.")

def test_replan():
    """A failed step triggers a re-plan; finished work is kept, not repeated"""
    seen = []
    def run(step, results):
        if step["id"] == "b":
            return {"ok": False, "error": "docs unavailable"}
        return {"ok": True, "value": step["id"]}
    def replan(plan, failed, error, results):
        seen.append((failed, error, sorted(results)))
        return [S("a"), S("b2", "a"), S("c", "b2")]
    out = call("execute", [S("a"), S("b", "a"), S("c", "b")], run, replan)
    expect(out["order"], ["a", "b", "b2", "c"], "After the re-plan, 'a' is already done and must not run again.")
    expect(seen, [("b", "docs unavailable", ["a"])], "Call replan(plan, failed_id, error, results) once, with the results so far.")
    expect((out["status"], out["replans"]), ("done", 1))
    expect(sorted(out["results"]), ["a", "b2", "c"], "A failed step leaves no result.")

def test_max_replans():
    """The re-plan budget ends a run that keeps failing"""
    calls = []
    def run(step, results):
        return {"ok": False, "error": "boom"}
    def replan(plan, failed, error, results):
        calls.append(failed); return [S("x"), S("y", "x")]
    out = call("execute", [S("a")], run, replan, max_replans=2)
    expect(out["status"], "failed")
    expect((out["replans"], len(calls)), (2, 2), "Re-plan at most max_replans times, then stop with status 'failed'.")
    expect(out["error"], "boom", "Keep the last step's error in 'error'.")

def test_invalid_replan():
    """A re-plan is validated like any plan"""
    def run(step, results):
        return {"ok": False, "error": "boom"}
    out = call("execute", [S("a")], run, lambda *a: [S("p", "q"), S("q", "p")])
    expect(out["status"], "failed")
    if not str(out["error"]).startswith("invalid replan"):
        raise Fail("A cyclic re-plan ends the run: error should start with 'invalid replan', got " + repr(out["error"]))
```

```python solution
def validate_plan(plan):
    ids = [s["id"] for s in plan]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate step id")
    for s in plan:
        for n in s["needs"]:
            if n not in ids:
                raise ValueError(f"step {s['id']} needs unknown step {n}")
    done, left = set(), list(plan)
    while left:
        ready = [s for s in left if all(n in done for n in s["needs"])]
        if not ready:
            raise ValueError("the plan has a cycle: " + ", ".join(s["id"] for s in left))
        done.add(ready[0]["id"])
        left.remove(ready[0])

def execute(plan, run_step, replan, max_replans=2):
    validate_plan(plan)
    results, order, replans, error = {}, [], 0, None
    while True:
        todo = [s for s in plan if s["id"] not in results]
        if not todo:
            return {"status": "done", "results": results, "replans": replans, "order": order, "error": None}
        step = next(s for s in todo if all(n in results for n in s["needs"]))
        order.append(step["id"])
        r = run_step(step, dict(results))
        if r["ok"]:
            results[step["id"]] = r["value"]
            continue
        error = r["error"]
        if replans >= max_replans:
            return {"status": "failed", "results": results, "replans": replans, "order": order, "error": error}
        replans += 1
        plan = replan(plan, step["id"], error, dict(results))
        try:
            validate_plan(plan)
        except ValueError as e:
            return {"status": "failed", "results": results, "replans": replans, "order": order, "error": f"invalid replan: {e}"}
```

```python wrong
# expect: After the re-plan, 'a' is already done and must not run again.
def validate_plan(plan):
    ids = [s["id"] for s in plan]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate step id")
    for s in plan:
        for n in s["needs"]:
            if n not in ids:
                raise ValueError(f"unknown step {n}")
    done, left = set(), list(plan)
    while left:
        ready = [s for s in left if all(n in done for n in s["needs"])]
        if not ready:
            raise ValueError("cycle")
        done.add(ready[0]["id"]); left.remove(ready[0])

def execute(plan, run_step, replan, max_replans=2):
    validate_plan(plan)
    results, order, replans = {}, [], 0
    while True:
        todo = [s for s in plan if s["id"] not in results]
        if not todo:
            return {"status": "done", "results": results, "replans": replans, "order": order, "error": None}
        step = next(s for s in todo if all(n in results for n in s["needs"]))
        order.append(step["id"])
        r = run_step(step, dict(results))
        if r["ok"]:
            results[step["id"]] = r["value"]
            continue
        if replans >= max_replans:
            return {"status": "failed", "results": results, "replans": replans, "order": order, "error": r["error"]}
        replans += 1
        plan = replan(plan, step["id"], r["error"], dict(results))
        results = {}
        validate_plan(plan)

```

```python wrong
# expect: Validate the whole plan first; no step may run when it is invalid.
def validate_plan(plan):
    return None

def execute(plan, run_step, replan, max_replans=2):
    results, order, replans = {}, [], 0
    ids = [s["id"] for s in plan]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate")
    while True:
        todo = [s for s in plan if s["id"] not in results]
        if not todo:
            return {"status": "done", "results": results, "replans": replans, "order": order, "error": None}
        ready = [s for s in todo if all(n in results for n in s["needs"])]
        if not ready:
            raise ValueError("cycle or unknown")
        step = ready[0]
        order.append(step["id"])
        r = run_step(step, dict(results))
        if r["ok"]:
            results[step["id"]] = r["value"]
            continue
        if replans >= max_replans:
            return {"status": "failed", "results": results, "replans": replans, "order": order, "error": r["error"]}
        replans += 1
        plan = replan(plan, step["id"], r["error"], dict(results))
```
