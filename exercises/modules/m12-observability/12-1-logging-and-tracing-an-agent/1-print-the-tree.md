---
title: "Code: print a trace as a tree"
after: "**Parent links make the tree.**"
timeout: 8
---
Write `trace_tree(spans)`. `spans` is a list of span dicts in the order they were written (children first, root
last). Each has `name`, `span_id`, `parent_span_id` (None for the root), `start_time_unix_nano` and
`end_time_unix_nano`. Return a list of lines, one per span, depth first. Each line is two spaces per level of depth,
then `name`, then ` (N ms)`, where N is the duration in whole milliseconds. Children are listed in order of start
time.

```python starter
def trace_tree(spans):
    # your code here
    return []
```

```python tests
MS = 1_000_000

def sp(sid, name, parent, start, end):
    return {"span_id": sid, "name": name, "parent_span_id": parent,
            "start_time_unix_nano": start * MS, "end_time_unix_nano": end * MS}

def run(spans):
    try:
        return get("trace_tree")(spans)
    except Fail:
        raise
    except Exception as e:
        raise Fail(f"trace_tree() raised {type(e).__name__}: {e}")

def test_one_run():
    """The root comes first, its children are indented under it"""
    spans = [sp("b", "chat m", "a", 1, 3), sp("c", "execute_tool lookup_ticket", "a", 3, 4), sp("a", "invoke_agent Dispatch", None, 0, 5)]
    expect(run(spans), ["invoke_agent Dispatch (5 ms)", "  chat m (2 ms)", "  execute_tool lookup_ticket (1 ms)"])

def test_order_by_start():
    """Children are ordered by start time, not by the order they were written"""
    spans = [sp("c", "second", "a", 5, 6), sp("b", "first", "a", 1, 2), sp("a", "root", None, 0, 7)]
    expect(run(spans), ["root (7 ms)", "  first (1 ms)", "  second (1 ms)"], "Sort the children of each span by start_time_unix_nano.")

def test_deeper():
    """Depth follows the parent links, however deep"""
    spans = [sp("c", "inner", "b", 2, 3), sp("b", "middle", "a", 1, 4), sp("a", "outer", None, 0, 5)]
    expect(run(spans), ["outer (5 ms)", "  middle (3 ms)", "    inner (1 ms)"], "Recurse: a child's children are printed right after it, one level deeper.")

def test_empty():
    """No spans, no lines"""
    expect(run([]), [])
```

```python solution
def trace_tree(spans):
    kids = {}
    for s in spans:
        kids.setdefault(s["parent_span_id"], []).append(s)
    out = []
    def walk(parent, depth):
        for s in sorted(kids.get(parent, []), key=lambda s: s["start_time_unix_nano"]):
            ms = (s["end_time_unix_nano"] - s["start_time_unix_nano"]) // 1_000_000
            out.append("  " * depth + f"{s['name']} ({ms} ms)")
            walk(s["span_id"], depth + 1)
    walk(None, 0)
    return out
```

```python wrong
# expect: Sort the children of each span by start_time_unix_nano.
def trace_tree(spans):
    kids = {}
    for s in spans:
        kids.setdefault(s["parent_span_id"], []).append(s)
    out = []
    def walk(parent, depth):
        for s in kids.get(parent, []):
            ms = (s["end_time_unix_nano"] - s["start_time_unix_nano"]) // 1_000_000
            out.append("  " * depth + f"{s['name']} ({ms} ms)")
            walk(s["span_id"], depth + 1)
    walk(None, 0)
    return out
```
