---
title: "Code: consolidate episodes into facts with sources"
after: "**Semantic facts are distilled.**"
timeout: 8
---
Each episode is `{"id": str, "facts": [(key, value), ...]}`: the candidate facts one run produced, oldest episode
first. Write `consolidate(episodes, min_support=2)`. Return a dict `key -> {"value", "sources"}` that keeps a key
only when one of its values was seen in at least `min_support` different episodes. When a key has several values,
keep the value seen in the most episodes; on a tie, the value seen most recently wins. `sources` lists the ids of the
episodes that support the kept value, in episode order, each id once.

```python starter
def consolidate(episodes, min_support=2):
    out = {}
    for ep in episodes:
        for key, value in ep["facts"]:
            out[key] = {"value": value, "sources": [ep["id"]]}
    return out
```

```python tests
EPS = [
    {"id": "run-01", "facts": [("team:refund-sla", "5 business days"), ("customer:rivera:billing", "invoice")]},
    {"id": "run-02", "facts": [("team:refund-sla", "5 business days"), ("customer:okafor:plan", "team"), ("customer:rivera:billing", "invoice")]},
    {"id": "run-03", "facts": [("customer:rivera:billing", "card"), ("team:refund-sla", "5 business days"), ("team:refund-sla", "5 business days")]},
    {"id": "run-04", "facts": [("customer:rivera:billing", "card")]},
]

def run(*a, **k):
    try:
        return get("consolidate")(*a, **k)
    except Fail:
        raise
    except Exception as e:
        raise Fail(f"consolidate() raised {type(e).__name__}: {e}")

def test_support():
    """a fact seen in only one episode is not promoted"""
    out = run(EPS)
    if "customer:okafor:plan" in out:
        raise Fail("customer:okafor:plan was seen in one episode only; keep a key only with min_support episodes.")
    expect(out["team:refund-sla"]["value"], "5 business days")

def test_sources():
    """sources name each supporting episode once, in order"""
    out = run(EPS)
    expect(out["team:refund-sla"]["sources"], ["run-01", "run-02", "run-03"],
           "sources lists each supporting episode id once, in episode order (run-03 says it twice: count it once).")

def test_conflict():
    """the value with most support wins; a tie goes to the most recent"""
    out = run(EPS)
    got = out.get("customer:rivera:billing", {})
    expect(got.get("value"), "card",
           "invoice (run-01, run-02) and card (run-03, run-04) are each in 2 episodes; on a tie keep the value seen most recently: card.")

def test_threshold():
    """min_support is respected"""
    out = run(EPS, min_support=3)
    expect(sorted(out), ["team:refund-sla"], "With min_support=3 only the refund SLA has enough episodes.")
    expect(sorted(run(EPS, min_support=1)), ["customer:okafor:plan", "customer:rivera:billing", "team:refund-sla"])
```

```python solution
def consolidate(episodes, min_support=2):
    seen = {}                                   # key -> value -> [episode ids], plus last position
    last = {}
    for pos, ep in enumerate(episodes):
        for key, value in ep["facts"]:
            ids = seen.setdefault(key, {}).setdefault(value, [])
            if ep["id"] not in ids:
                ids.append(ep["id"])
            last[(key, value)] = pos
    out = {}
    for key, values in seen.items():
        value, ids = max(values.items(), key=lambda kv: (len(kv[1]), last[(key, kv[0])]))
        if len(ids) >= min_support:
            out[key] = {"value": value, "sources": ids}
    return out
```

```python wrong
# expect: each supporting episode id once
def consolidate(episodes, min_support=2):
    seen = {}
    for ep in episodes:
        for key, value in ep["facts"]:
            seen.setdefault(key, {}).setdefault(value, []).append(ep["id"])
    out = {}
    for key, values in seen.items():
        value, ids = max(values.items(), key=lambda kv: len(kv[1]))
        if len(ids) >= min_support:
            out[key] = {"value": value, "sources": ids}
    return out
```

```python wrong
# expect: on a tie keep the value seen most recently
def consolidate(episodes, min_support=2):
    seen = {}
    for ep in episodes:
        for key, value in ep["facts"]:
            ids = seen.setdefault(key, {}).setdefault(value, [])
            if ep["id"] not in ids:
                ids.append(ep["id"])
    out = {}
    for key, values in seen.items():
        value, ids = max(values.items(), key=lambda kv: len(kv[1]))
        if len(ids) >= min_support:
            out[key] = {"value": value, "sources": ids}
    return out
```
