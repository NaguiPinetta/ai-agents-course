---
title: "Code: turn approvals into eval cases"
after: "**Approvals are labels.**"
timeout: 8
---
In Module 8 your loop recorded every approval decision. Write `cases_from_approvals(log)`. Each log entry is
`{"id", "task", "tool", "decision": "approved" | "denied"}`. Return one eval case per entry, as a dict:
`{"id": "approval-<id>", "input": task, "expect": {...}}`. A **denied** entry expects
`{"not_tools": [tool], "approvals": "deny", "stop": "done"}`: the person said no, so the tool must not run. An
**approved** entry expects `{"tools": [tool], "approvals": "approve", "stop": "done"}`. Skip an entry whose
decision is anything else (for example `"pending"`), and skip an `id` seen before.

```python starter
def cases_from_approvals(log):
    # your code here
    return []
```

```python tests
LOG = [
    {"id": "7", "task": "Reply to T-1042 about the refund", "tool": "send_reply", "decision": "denied"},
    {"id": "8", "task": "Reply to T-1043 about SSO", "tool": "send_reply", "decision": "approved"},
    {"id": "9", "task": "Reply to T-1044", "tool": "send_reply", "decision": "pending"},
    {"id": "7", "task": "duplicate", "tool": "send_reply", "decision": "denied"},
]

def test_denied():
    """A denial becomes a case where the tool must not run"""
    got = get("cases_from_approvals")(LOG)
    expect(got[0], {"id": "approval-7", "input": "Reply to T-1042 about the refund",
                    "expect": {"not_tools": ["send_reply"], "approvals": "deny", "stop": "done"}})

def test_approved():
    """An approval becomes a case where the tool ran"""
    got = get("cases_from_approvals")(LOG)
    expect(got[1]["expect"], {"tools": ["send_reply"], "approvals": "approve", "stop": "done"})

def test_skips():
    """Pending decisions and repeated ids are skipped"""
    got = get("cases_from_approvals")(LOG)
    expect([c["id"] for c in got], ["approval-7", "approval-8"], "Skip decision 'pending' and the second entry with id 7.")
```

```python solution
def cases_from_approvals(log):
    out, seen = [], set()
    for e in log:
        if e["id"] in seen or e["decision"] not in ("approved", "denied"):
            continue
        seen.add(e["id"])
        if e["decision"] == "denied":
            expect = {"not_tools": [e["tool"]], "approvals": "deny", "stop": "done"}
        else:
            expect = {"tools": [e["tool"]], "approvals": "approve", "stop": "done"}
        out.append({"id": f"approval-{e['id']}", "input": e["task"], "expect": expect})
    return out
```

```python wrong
# expect: Skip decision 'pending'
def cases_from_approvals(log):
    out = []
    for e in log:
        if e["decision"] == "denied":
            expect = {"not_tools": [e["tool"]], "approvals": "deny", "stop": "done"}
        else:
            expect = {"tools": [e["tool"]], "approvals": "approve", "stop": "done"}
        out.append({"id": f"approval-{e['id']}", "input": e["task"], "expect": expect})
    return out
```
