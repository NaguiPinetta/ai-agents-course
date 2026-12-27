---
title: "Code: the critical path of a run"
after: "from a list of spans: the path, the busy time on it"
timeout: 8
---
Write `critical_path(spans)`. Each span is `{"name": str, "start": seconds, "end": seconds}`; a run's spans can overlap
(parallel tool calls). The **critical path** is the chain of spans that decided the wall-clock time. Build it from
the end: take the span that ends last; then, among the spans that ended at or before the current span's start, take
the one that ended last (if several ended together, the longer one: the one with the earlier start); repeat until
no span ended before the current one started. Return `{"path": [names, in time order], "busy": seconds, "wall": seconds,
"gap": seconds}` where `busy` is the sum of the durations of the spans on the path, `wall` is the latest end minus the
earliest start, and `gap = wall - busy` is time when nothing on the path was running (a wait, a queue). Round the three
numbers to 3 places. An empty list gives an empty path and zeros.

```python starter
def critical_path(spans):
    return {"path": [], "busy": 0.0, "wall": 0.0, "gap": 0.0}
```

```python tests
def go(spans):
    try:
        return get("critical_path")(spans)
    except Fail:
        raise
    except Exception as e:
        raise Fail(f"critical_path() raised {type(e).__name__}: {e}")

def S(name, start, end):
    return {"name": name, "start": start, "end": end}

def test_parallel_tools_only_the_slowest_counts():
    """Two tools run together: the one that ends last is on the path, the other is not"""
    spans = [S("model 1", 0, 4), S("lookup_ticket", 4, 5), S("search_docs", 4, 9), S("model 2", 9, 12)]
    r = go(spans)
    expect(r["path"], ["model 1", "search_docs", "model 2"], f"The path should be model 1, search_docs, model 2 (lookup_ticket finished early and did not delay anything), got {r['path']}.")
    expect((r["busy"], r["wall"], r["gap"]), (12.0, 12.0, 0.0))

def test_sequential_tools_both_count():
    """The same tools one after the other: both are on the path"""
    spans = [S("model 1", 0, 4), S("lookup_ticket", 4, 5), S("search_docs", 5, 10), S("model 2", 10, 13)]
    r = go(spans)
    expect(r["path"], ["model 1", "lookup_ticket", "search_docs", "model 2"], f"Each span ended before the next started, so all four are on the path; got {r['path']}.")
    expect(r["wall"], 13.0)

def test_a_wait_is_a_gap():
    """Time with nothing running on the path is the gap"""
    spans = [S("model 1", 0, 2), S("send_reply", 3.5, 4)]
    r = go(spans)
    expect((r["busy"], r["wall"], r["gap"]), (2.5, 4.0, 1.5), f"busy = 2 + 0.5, wall = 4 - 0, gap = 1.5 (a person approving, or a queue); got busy {r['busy']}, wall {r['wall']}, gap {r['gap']}.")

def test_tie_takes_the_longer_span():
    """Two spans end together: the longer one is the one that was waited for"""
    spans = [S("model 1", 0, 3), S("fast tool", 4, 6), S("slow tool", 3, 6), S("model 2", 6, 8)]
    expect(go(spans)["path"], ["model 1", "slow tool", "model 2"], "When two spans end at the same time, the one with the earlier start is the critical one.")

def test_empty():
    """No spans, no path"""
    expect(go([]), {"path": [], "busy": 0.0, "wall": 0.0, "gap": 0.0})
```

```python solution
def critical_path(spans):
    if not spans:
        return {"path": [], "busy": 0.0, "wall": 0.0, "gap": 0.0}
    cur = max(spans, key=lambda s: (s["end"], -s["start"]))
    path = [cur]
    while True:
        before = [s for s in spans if s["end"] <= cur["start"]]
        if not before:
            break
        cur = max(before, key=lambda s: (s["end"], -s["start"]))
        path.append(cur)
    path.reverse()
    busy = sum(s["end"] - s["start"] for s in path)
    wall = max(s["end"] for s in spans) - min(s["start"] for s in spans)
    return {"path": [s["name"] for s in path], "busy": round(busy, 3), "wall": round(wall, 3), "gap": round(wall - busy, 3)}
```

```python wrong
# expect: finished early and did not delay anything
def critical_path(spans):
    ordered = sorted(spans, key=lambda s: s["start"])
    busy = sum(s["end"] - s["start"] for s in ordered)
    wall = max(s["end"] for s in spans) - min(s["start"] for s in spans) if spans else 0.0
    return {"path": [s["name"] for s in ordered], "busy": round(busy, 3), "wall": round(wall, 3), "gap": round(wall - busy, 3)}
```

```python wrong
# expect: the one with the earlier start is the critical one
def critical_path(spans):
    if not spans:
        return {"path": [], "busy": 0.0, "wall": 0.0, "gap": 0.0}
    cur = max(spans, key=lambda s: (s["end"], s["start"]))
    path = [cur]
    while True:
        before = [s for s in spans if s["end"] <= cur["start"]]
        if not before:
            break
        cur = max(before, key=lambda s: (s["end"], s["start"]))
        path.append(cur)
    path.reverse()
    busy = sum(s["end"] - s["start"] for s in path)
    wall = max(s["end"] for s in spans) - min(s["start"] for s in spans)
    return {"path": [s["name"] for s in path], "busy": round(busy, 3), "wall": round(wall, 3), "gap": round(wall - busy, 3)}
```
