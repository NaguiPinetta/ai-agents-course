---
title: "Code: sectioning and voting"
after: "**The aggregator is the design.**"
timeout: 8
---
Write two fan-outs. Run every model call through `map_fn(f, items)` (it behaves like `map`; at work it would be
a thread pool or `asyncio.gather`), so the calls can run at the same time.

- `sections(model, draft, checks, map_fn=map)`: **sectioning**. For each name in `checks`, call
  `model(f"CHECK {name}: {draft}")`. Each call returns `"pass"` or `"fail: <reason>"`. Return
  `{"ok": bool, "failures": {name: reason}}`; `ok` is True only when every check passed.
- `vote(model, ticket, n, threshold, map_fn=map)`: **voting**. Call `model(f"RISKY? {ticket}")` `n` times; each
  returns `"yes"` or `"no"`. Return True when at least `threshold` calls said `"yes"`.

```python starter
def sections(model, draft, checks, map_fn=map):
    return {"ok": True, "failures": {}}

def vote(model, ticket, n, threshold, map_fn=map):
    return model(f"RISKY? {ticket}") == "yes"
```

```python tests
class Spy:
    """A map_fn that records how many items it was given, then maps them in order."""
    def __init__(self):
        self.sizes = []
    def __call__(self, f, items):
        items = list(items)
        self.sizes.append(len(items))
        return [f(x) for x in items]

def checker(prompt):
    name = prompt.split(":")[0].removeprefix("CHECK ")
    return {"tone": "pass", "policy": "fail: promises a refund in 2 days", "length": "pass"}[name]

def voter(answers):
    it = iter(answers)
    def m(prompt):
        if not prompt.startswith("RISKY? "):
            raise AssertionError(f"unexpected prompt {prompt[:30]!r}")
        return next(it)
    return m

def call(name, *a, **k):
    try:
        return get(name)(*a, **k)
    except Fail:
        raise
    except Exception as e:
        raise Fail(f"{name}() raised {type(e).__name__}: {e}")

def test_sections_each_check():
    """Every check runs once, through map_fn, on its own prompt"""
    seen, spy = [], Spy()
    def m(p):
        seen.append(p); return checker(p)
    call("sections", m, "Hi T-1042", ["tone", "policy", "length"], map_fn=spy)
    expect(spy.sizes, [3], "Send all the checks to map_fn in one go, so they can run in parallel.")
    expect(sorted(seen), sorted(f"CHECK {n}: Hi T-1042" for n in ["tone", "policy", "length"]))

def test_sections_aggregate():
    """The aggregator keeps every failure with its reason"""
    out = call("sections", checker, "Hi", ["tone", "policy", "length"])
    expect(out, {"ok": False, "failures": {"policy": "promises a refund in 2 days"}}, "One failed check makes ok False; keep the reason after 'fail: '.")
    expect(call("sections", checker, "Hi", ["tone", "length"]), {"ok": True, "failures": {}})

def test_vote_threshold():
    """Voting uses the threshold, not a simple majority"""
    spy = Spy()
    expect(call("vote", voter(["yes", "no", "no", "yes", "no"]), "T-9", 5, 2, map_fn=spy), True, "2 yes votes meet a threshold of 2, even though most said no.")
    expect(spy.sizes, [5], "Send all n calls to map_fn in one go.")
    expect(call("vote", voter(["yes", "no", "no"]), "T-9", 3, 2), False)
```

```python solution
def sections(model, draft, checks, map_fn=map):
    replies = list(map_fn(lambda name: model(f"CHECK {name}: {draft}"), checks))
    failures = {name: r.split(":", 1)[1].strip() for name, r in zip(checks, replies) if r.startswith("fail")}
    return {"ok": not failures, "failures": failures}

def vote(model, ticket, n, threshold, map_fn=map):
    votes = list(map_fn(lambda _: model(f"RISKY? {ticket}"), range(n)))
    return sum(v.strip().lower() == "yes" for v in votes) >= threshold
```

```python wrong
# expect: 2 yes votes meet a threshold of 2
def sections(model, draft, checks, map_fn=map):
    replies = list(map_fn(lambda name: model(f"CHECK {name}: {draft}"), checks))
    failures = {name: r.split(":", 1)[1].strip() for name, r in zip(checks, replies) if r.startswith("fail")}
    return {"ok": not failures, "failures": failures}

def vote(model, ticket, n, threshold, map_fn=map):
    votes = list(map_fn(lambda _: model(f"RISKY? {ticket}"), range(n)))
    return votes.count("yes") > n / 2
```
