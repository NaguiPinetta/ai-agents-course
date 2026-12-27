---
title: "Code: fan out to workers with a token budget"
after: "**What a worker costs.**"
timeout: 8
---
Write `fan_out(plan, workers, total_tokens)`. `plan` is a list of `(worker_name, subtask)` pairs. `workers` maps a
name to a function `worker(subtask, cap) -> (text, used)`: it gets a token cap and reports the tokens it used (a
stub model never cares about the cap, so `used` can be more than `cap`).

Run the plan in order. Before each sub-task, work out its share: `remaining // (sub-tasks left in the plan,
counting this one, + 1)`; the extra one is kept for the orchestrator's own last call. A name that is not in `workers`
gives the text `"error: no worker named <name>"` and uses nothing. A share under 50 tokens is not worth a call: the
text is `"skipped: no budget"` and the worker does not run. Otherwise run it with `cap=share`, take its `used` off
`remaining` (never below 0) and remember the name in `over` when `used > share`.

Return `{"merged": ..., "spent": ..., "over": [...]}`. `merged` is one line `[name] text` per sub-task, in plan
order, joined with `"\n"`; `spent` is the sum of `used`.

```python starter
def fan_out(plan, workers, total_tokens):
    lines = [f"[{name}] {workers[name](task, total_tokens)[0]}" for name, task in plan]
    return {"merged": "\n".join(lines), "spent": 0, "over": []}
```

```python tests
def call(name, *a, **k):
    try:
        return get(name)(*a, **k)
    except Fail:
        raise
    except Exception as e:
        raise Fail(f"{name}() raised {type(e).__name__}: {e}")

def stub(text, used, caps):
    def w(task, cap):
        caps.append(cap)
        return text, used
    return w

def test_shares():
    """Each worker gets an equal share of what is left, and one share stays for the orchestrator"""
    caps = []
    out = call("fan_out", [("researcher", "find"), ("drafter", "write")],
               {"researcher": stub("facts", 100, caps), "drafter": stub("draft", 200, caps)}, 1000)
    expect(caps, [333, 450], "share = remaining // (sub-tasks left, counting this one, + 1); 1000 // 3 = 333, then 900 // 2 = 450.")
    expect(out["spent"], 300)

def test_merge():
    """Results merge in plan order, one tagged line each"""
    caps = []
    out = call("fan_out", [("b", "x"), ("a", "y")], {"a": stub("A text", 10, caps), "b": stub("B text", 10, caps)}, 1000)
    expect(out["merged"], "[b] B text\n[a] A text", "One '[name] text' line per sub-task, in plan order.")

def test_unknown_worker():
    """An unknown worker is an error line and costs nothing"""
    caps = []
    out = call("fan_out", [("ghost", "x"), ("a", "y")], {"a": stub("ok", 10, caps)}, 1000)
    expect(out["merged"], "[ghost] error: no worker named ghost\n[a] ok", "An unknown name gives 'error: no worker named <name>'.")
    expect(caps, [500], "The unknown sub-task is already past: 'a' has 1 sub-task left, so 1000 // 2.")

def test_skip_when_poor():
    """A share under 50 tokens skips the worker"""
    caps = []
    out = call("fan_out", [("a", "x"), ("a", "y")], {"a": stub("ok", 10, caps)}, 90)
    expect(out["merged"], "[a] skipped: no budget\n[a] skipped: no budget", "90 // 3 = 30 is under 50: do not run the worker.")
    expect((caps, out["spent"]), ([], 0))

def test_over_budget():
    """A worker that overspends is named, and the next one pays for it"""
    caps = []
    out = call("fan_out", [("a", "x"), ("b", "y")], {"a": stub("long", 1200, caps), "b": stub("short", 10, caps)}, 1000)
    expect(out["over"], ["a"], "Name a worker in 'over' when it used more than its share.")
    expect(out["merged"], "[a] long\n[b] skipped: no budget", "Nothing is left after 'a', so 'b' is skipped.")
    expect(out["spent"], 1200)
```

```python solution
def fan_out(plan, workers, total_tokens):
    remaining, spent, over, lines = total_tokens, 0, [], []
    for i, (name, task) in enumerate(plan):
        if name not in workers:
            lines.append(f"[{name}] error: no worker named {name}")
            continue
        share = remaining // (len(plan) - i + 1)
        if share < 50:
            lines.append(f"[{name}] skipped: no budget")
            continue
        text, used = workers[name](task, share)
        spent += used
        remaining = max(0, remaining - used)
        if used > share:
            over.append(name)
        lines.append(f"[{name}] {text}")
    return {"merged": "\n".join(lines), "spent": spent, "over": over}
```

```python wrong
# expect: share = remaining // (sub-tasks left, counting this one, + 1)
def fan_out(plan, workers, total_tokens):
    remaining, spent, over, lines = total_tokens, 0, [], []
    for i, (name, task) in enumerate(plan):
        if name not in workers:
            lines.append(f"[{name}] error: no worker named {name}")
            continue
        share = total_tokens // (len(plan) + 1)
        if share < 50:
            lines.append(f"[{name}] skipped: no budget")
            continue
        text, used = workers[name](task, share)
        spent += used
        remaining = max(0, remaining - used)
        if used > share:
            over.append(name)
        lines.append(f"[{name}] {text}")
    return {"merged": "\n".join(lines), "spent": spent, "over": over}
```

```python wrong
# expect: Name a worker in 'over' when it used more than its share.
def fan_out(plan, workers, total_tokens):
    remaining, spent, over, lines = total_tokens, 0, [], []
    for i, (name, task) in enumerate(plan):
        if name not in workers:
            lines.append(f"[{name}] error: no worker named {name}")
            continue
        share = remaining // (len(plan) - i + 1)
        if share < 50:
            lines.append(f"[{name}] skipped: no budget")
            continue
        text, used = workers[name](task, share)
        spent += used
        remaining -= used
        lines.append(f"[{name}] {text}")
    return {"merged": "\n".join(lines), "spent": spent, "over": over}
```
