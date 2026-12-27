---
title: "Code: clear old tool results, keep the pairs"
after: "**Three moves, cheapest first.**"
timeout: 8
---
Write `clear_old_results(messages, keep=3, exclude=())`. Messages look like
`{"role": "user", "content": ...}`, `{"role": "assistant", "calls": [{"id", "name"}]}` and
`{"role": "tool", "call_id", "name", "content"}`. Return a NEW list of the same messages in the same order, where
the content of every tool result except the last `keep` ones is replaced with
`f"[cleared: call {name} again if you need this result]"`. Results of tools named in `exclude` are never cleared
and do not count toward `keep`. Every message stays, so every call keeps its answer. Do not change the list or the
dicts you were given.

```python starter
def clear_old_results(messages, keep=3, exclude=()):
    return messages
```

```python tests
import copy

def convo():
    m = [{"role": "user", "content": "Triage T-1042"}]
    for i, name in enumerate(["lookup_ticket", "search_docs", "load_skill", "search_docs", "lookup_ticket", "search_docs"], 1):
        m.append({"role": "assistant", "calls": [{"id": f"c{i}", "name": name}]})
        m.append({"role": "tool", "call_id": f"c{i}", "name": name, "content": f"long result {i} " * 50})
    return m

def run(*a, **k):
    try:
        return get("clear_old_results")(*a, **k)
    except Fail:
        raise
    except Exception as e:
        raise Fail(f"clear_old_results() raised {type(e).__name__}: {e}")

def contents(msgs):
    return [m["content"] for m in msgs if m["role"] == "tool"]

def test_keeps_every_message():
    """every message stays, in order, so every call keeps its result"""
    out = run(convo())
    expect(len(out), 13, "Keep every message: clear the content of an old result, never remove the message, or a call loses its answer.")
    expect([m.get("call_id") for m in out if m["role"] == "tool"], ["c1", "c2", "c3", "c4", "c5", "c6"])

def test_clears_old_keeps_recent():
    """the last `keep` results stay word for word; older ones get the placeholder"""
    out = contents(run(convo(), keep=3))
    expect(out[0], "[cleared: call lookup_ticket again if you need this result]",
           "Replace an old result's content with the placeholder that names its tool.")
    if out[1] != "[cleared: call search_docs again if you need this result]":
        raise Fail("Every result older than the last `keep` ones should be cleared.")
    expect(out[3:], [f"long result {i} " * 50 for i in (4, 5, 6)], "The last `keep` results must stay word for word.")

def test_exclude():
    """excluded tools are never cleared and do not count toward keep"""
    out = contents(run(convo(), keep=2, exclude=("load_skill",)))
    expect(out[2], "long result 3 " * 50, "A result of a tool in `exclude` (here load_skill) must never be cleared.")
    expect(out[4:], [f"long result {i} " * 50 for i in (5, 6)])
    if not out[3].startswith("[cleared"):
        raise Fail("Excluded results do not count toward keep: with keep=2, result 4 should be cleared.")

def test_nothing_to_clear():
    """with keep or fewer results, nothing changes"""
    short = convo()[:5]
    expect(run(short, keep=3), short)

def test_no_mutation():
    """the input list and its dicts are not changed"""
    m = convo()
    before = copy.deepcopy(m)
    run(m, keep=1)
    expect(m, before, "Do not change the dicts you were given: copy a tool message before you change its content.")
```

```python solution
def clear_old_results(messages, keep=3, exclude=()):
    countable = [i for i, m in enumerate(messages) if m["role"] == "tool" and m["name"] not in exclude]
    old = set(countable[:-keep] if keep else countable)
    out = []
    for i, m in enumerate(messages):
        if i in old:
            m = {**m, "content": f"[cleared: call {m['name']} again if you need this result]"}
        out.append(m)
    return out
```

```python wrong
# expect: Keep every message
def clear_old_results(messages, keep=3, exclude=()):
    tools = [i for i, m in enumerate(messages) if m["role"] == "tool" and m["name"] not in exclude]
    drop = set(tools[:-keep])
    return [m for i, m in enumerate(messages) if i not in drop]
```

```python wrong
# expect: Do not change the dicts you were given
def clear_old_results(messages, keep=3, exclude=()):
    tools = [m for m in messages if m["role"] == "tool" and m["name"] not in exclude]
    for m in tools[:-keep]:
        m["content"] = f"[cleared: call {m['name']} again if you need this result]"
    return list(messages)
```
