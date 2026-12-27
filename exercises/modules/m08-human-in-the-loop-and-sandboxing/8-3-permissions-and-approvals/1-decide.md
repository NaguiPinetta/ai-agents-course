---
title: "Code: a policy decision with globs"
after: "**Precedence: deny, then ask, then allow.**"
timeout: 8
---
Write `decide(policy, tool, args)`. `policy` is `{"default": "ask" | "deny", "rules": [...]}`; each rule has a
`"tool"` glob, an `"action"` (`allow`, `ask` or `deny`) and optionally `"args"`, a dict from an argument name to a
glob. A rule matches when `fnmatchcase(tool, rule["tool"])` and, for every entry in its `args`, the call has that
argument and `fnmatchcase(str(value), pattern)`. Return `(action, index)`: the first matching `deny` rule, else
the first matching `ask`, else the first matching `allow`, else `(policy["default"], None)`. The order of the rules
in the list never changes which action wins.

```python starter
from fnmatch import fnmatchcase

def decide(policy, tool, args):
    return (policy["default"], None)
```

```python tests
POLICY = {"default": "ask", "rules": [
    {"tool": "lookup_ticket", "action": "allow"},                                   # 0
    {"tool": "run_command", "args": {"command": "pytest*"}, "action": "allow"},     # 1
    {"tool": "run_command", "args": {"command": "git push*"}, "action": "deny"},    # 2
    {"tool": "write_file", "args": {"path": "out/*"}, "action": "allow"},           # 3
    {"tool": "write_file", "action": "ask"},                                        # 4
    {"tool": "send_*", "action": "ask"},                                            # 5
    {"tool": "send_reply", "args": {"ticket_id": "T-1044"}, "action": "deny"},      # 6
    {"tool": "*", "args": {"path": "*.env"}, "action": "deny"},                     # 7
]}

def d(tool, **args):
    return tuple(get("decide")(POLICY, tool, args))

def test_allow():
    """A plain allow rule"""
    expect(d("lookup_ticket", ticket_id="T-1042"), ("allow", 0))

def test_args():
    """Argument patterns narrow a rule"""
    expect(d("run_command", command="ls"), ("ask", None), "No rule matches 'ls': the default decides, with index None.")
    expect(d("run_command", command="pytest -q tests"), ("allow", 1))
    expect(d("run_command", command="git push origin main"), ("deny", 2))

def test_ask_beats_allow():
    """When allow and ask both match, ask wins"""
    expect(d("write_file", path="out/report.md"), ("ask", 4), "write_file on out/ matches the allow (3) and the ask (4): ask wins.")

def test_deny_beats_ask():
    """deny wins even when it comes later in the list"""
    expect(d("send_reply", ticket_id="T-1044", body="hi"), ("deny", 6), "send_reply on T-1044 matches ask (5) and deny (6): deny wins, whatever the order.")
    expect(d("send_reply", ticket_id="T-1042", body="hi"), ("ask", 5))

def test_any_tool():
    """A '*' tool glob with an argument pattern catches every tool"""
    expect(d("read_file", path="config/prod.env"), ("deny", 7))
    expect(d("write_file", path="out/.env"), ("deny", 7))

def test_missing_arg():
    """A rule with args never matches a call that lacks the argument"""
    expect(d("read_file"), ("ask", None), "read_file with no path: rule 7 needs a path, so it does not match.")
```

```python solution
from fnmatch import fnmatchcase

def matches(rule, tool, args):
    if not fnmatchcase(tool, rule["tool"]):
        return False
    return all(k in args and fnmatchcase(str(args[k]), p) for k, p in rule.get("args", {}).items())

def decide(policy, tool, args):
    hits = [(i, r) for i, r in enumerate(policy["rules"]) if matches(r, tool, args)]
    for action in ("deny", "ask", "allow"):
        for i, r in hits:
            if r["action"] == action:
                return (action, i)
    return (policy["default"], None)
```

```python wrong
# expect: deny wins, whatever the order
from fnmatch import fnmatchcase

def matches(rule, tool, args):
    if not fnmatchcase(tool, rule["tool"]):
        return False
    return all(k in args and fnmatchcase(str(args[k]), p) for k, p in rule.get("args", {}).items())

def decide(policy, tool, args):
    for i, r in enumerate(policy["rules"]):
        if matches(r, tool, args):
            return (r["action"], i)
    return (policy["default"], None)
```

```python wrong
# expect: No rule matches 'ls'
from fnmatch import fnmatchcase

def matches(rule, tool, args):
    return fnmatchcase(tool, rule["tool"])

def decide(policy, tool, args):
    hits = [(i, r) for i, r in enumerate(policy["rules"]) if matches(r, tool, args)]
    for action in ("deny", "ask", "allow"):
        for i, r in hits:
            if r["action"] == action:
                return (action, i)
    return (policy["default"], None)
```
