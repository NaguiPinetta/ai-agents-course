---
title: "Code: a doom-loop detector over the call history"
after: "**Detecting it from the call history.**"
timeout: 8
---
Write `doom_reason(history, call, repeats=3, window=6, exempt=())`. `history` is the list of calls that already
ran, oldest first; `call` is the one about to run. Each call is a dict `{"id", "name", "args"}`. Look at the last
`window - 1` calls of the history plus `call`. If calls with the same name and the same arguments as `call` appear
`repeats` times or more there, return a short reason that names the tool; otherwise return `None`. Ignore the `id`
(a repeating model gets fresh ids) and treat argument order as irrelevant. Tools named in `exempt` (status polls)
never count as a doom loop.

```python starter
import json

def doom_reason(history, call, repeats=3, window=6, exempt=()):
    # your code here
    return None
```

```python tests
import itertools
_ids = itertools.count(1)

def c(name, **args):
    return {"id": f"call_{next(_ids)}", "name": name, "args": args}

def go(*a, **k):
    try:
        return get("doom_reason")(*a, **k)
    except Fail:
        raise
    except Exception as e:
        raise Fail(f"doom_reason() raised {type(e).__name__}: {e}")

S = lambda: c("search_docs", query="export tickets csv")

def test_three_in_a_row():
    """The same call three times in a row is a doom loop, even with fresh ids"""
    r = go([S(), S()], S())
    if not r:
        raise Fail("Two earlier identical searches plus this one make 3: return a reason. Compare name and args, not id.")
    if "search_docs" not in r:
        raise Fail(f"The reason should name the tool, got {r!r}.")

def test_two_is_fine():
    """Two identical calls are not yet a loop"""
    expect(go([c("lookup_ticket", ticket_id="T-1044"), S()], S()), None, "Only 2 identical calls so far: return None.")

def test_alternation():
    """Alternating calls are caught inside the window"""
    h = [S(), c("lookup_ticket", ticket_id="T-1044"), S(), c("lookup_ticket", ticket_id="T-1044")]
    if not go(h, S()):
        raise Fail("search, lookup, search, lookup, search holds 3 identical searches in 5 calls: inside a window of 6.")

def test_window_limit():
    """Old repeats outside the window do not count"""
    h = [S(), S()] + [c("lookup_ticket", ticket_id=f"T-{i}") for i in range(5)]
    expect(go(h, S()), None, "Only the last window - 1 calls of the history count, plus this call.")

def test_args_order_and_values():
    """Argument order does not matter; different values do"""
    a = {"id": "x1", "name": "update_ticket", "args": {"ticket_id": "T-1", "status": "pending"}}
    b = {"id": "x2", "name": "update_ticket", "args": {"status": "pending", "ticket_id": "T-1"}}
    if not go([a, b], dict(a, id="x3")):
        raise Fail("The same arguments in another order are the same call: compare json.dumps(args, sort_keys=True).")
    expect(go([S(), S()], c("search_docs", query="csv export settings")), None, "Different arguments are progress, not a loop.")

def test_exempt():
    """Exempt tools never count"""
    poll = lambda: c("job_status", job_id="J-7")
    expect(go([poll(), poll(), poll()], poll(), exempt=("job_status",)), None, "A tool named in exempt is expected to repeat: return None.")
```

```python solution
import json

def doom_reason(history, call, repeats=3, window=6, exempt=()):
    if call["name"] in exempt:
        return None
    sig = lambda x: x["name"] + json.dumps(x["args"], sort_keys=True)
    recent = [sig(x) for x in history[-(window - 1):]] + [sig(call)]
    n = recent.count(sig(call))
    if n >= repeats:
        return f"{call['name']} with the same arguments {n} times in the last {len(recent)} calls"
    return None
```

```python wrong
# expect: Compare name and args, not id.
import json

def doom_reason(history, call, repeats=3, window=6, exempt=()):
    if call["name"] in exempt:
        return None
    recent = [x["id"] for x in history[-(window - 1):]] + [call["id"]]
    n = recent.count(call["id"])
    if n >= repeats:
        return f"{call['name']} repeated {n} times"
    return None
```

```python wrong
# expect: inside a window of 6
import json

def doom_reason(history, call, repeats=3, window=6, exempt=()):
    if call["name"] in exempt:
        return None
    sig = lambda x: x["name"] + json.dumps(x["args"], sort_keys=True)
    last = [sig(x) for x in history[-(repeats - 1):]]
    if len(last) == repeats - 1 and all(s == sig(call) for s in last):
        return f"{call['name']} repeated {repeats} times in a row"
    return None
```
