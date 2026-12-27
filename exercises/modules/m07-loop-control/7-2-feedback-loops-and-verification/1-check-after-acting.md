---
title: "Code: check after acting, and feed the result back"
after: "**A tool result says the tool ran.**"
timeout: 8
---
Write `run_call(name, args, tools, checks, world)`. `tools` maps a name to a function `fn(world, **args)` that
returns text. `checks` maps some tool names to a function `check(world, args)` that returns a problem (text) or
`None`. Return a dict `{"content": str, "is_error": bool}`:

- an unknown tool: content starts with `error:`, `is_error` True;
- a tool that raises: `error: <message>`, `is_error` True, and no check runs;
- a tool with no check: its text, `is_error` False;
- a tool with a check: its text, then a new line and `[check passed]`, or `[check failed: <problem>]` with
  `is_error` True.

```python starter
def run_call(name, args, tools, checks, world):
    # your code here
    return {"content": "", "is_error": False}
```

```python tests
def update_ticket(world, ticket_id, status):
    t = world["tickets"][ticket_id]
    if status in ("open", "pending", "closed"):   # quiet bug: other values are ignored
        t["status"] = status
    return f"{ticket_id} updated"

def lookup_ticket(world, ticket_id):
    return f"{ticket_id} [{world['tickets'][ticket_id]['status']}]"

def check_update(world, args):
    got = world["tickets"][args["ticket_id"]]["status"]
    return None if got == args["status"] else f"status is {got!r}, not {args['status']!r}"

TOOLS = {"update_ticket": update_ticket, "lookup_ticket": lookup_ticket}
CHECKS = {"update_ticket": check_update}

def world():
    return {"tickets": {"T-1042": {"status": "open"}}}

def go(name, args, w, checks=CHECKS):
    try:
        r = get("run_call")(name, args, TOOLS, checks, w)
    except Fail:
        raise
    except Exception as e:
        raise Fail(f"run_call() raised {type(e).__name__}: {e}. Turn errors into results instead.")
    if not isinstance(r, dict) or "content" not in r or "is_error" not in r:
        raise Fail(f"Return a dict with 'content' and 'is_error', got {r!r}.")
    return r

def test_passes():
    """A check that passes is reported to the model"""
    r = go("update_ticket", {"ticket_id": "T-1042", "status": "pending"}, world())
    expect(r["content"], "T-1042 updated\n[check passed]", "Append '\\n[check passed]' after the tool's text.")
    expect(r["is_error"], False)

def test_fails():
    """A quiet failure becomes an error result that says what was found"""
    r = go("update_ticket", {"ticket_id": "T-1042", "status": "Pending"}, world())
    if "[check failed: status is 'open', not 'Pending']" not in r["content"]:
        raise Fail(f"Append '[check failed: <problem>]' with the check's text; got {r['content']!r}.")
    if not r["content"].startswith("T-1042 updated"):
        raise Fail("Keep the tool's own text first, then the check.")
    expect(r["is_error"], True, "A failed check marks the result as an error, so the model fixes the call.")

def test_no_check():
    """A tool with no check returns its text unchanged"""
    r = go("lookup_ticket", {"ticket_id": "T-1042"}, world())
    expect(r, {"content": "T-1042 [open]", "is_error": False}, "Only tools listed in checks get a check line.")

def test_unknown_and_raising():
    """Unknown tools and tools that raise become error results, and no check runs"""
    r = go("delete_ticket", {"ticket_id": "T-1042"}, world())
    if not (r["is_error"] and r["content"].startswith("error:")):
        raise Fail("An unknown tool should give content starting with 'error:' and is_error True.")
    ran = []
    r = go("update_ticket", {"ticket_id": "T-9999", "status": "open"}, world(), {"update_ticket": lambda w, a: ran.append(1)})
    if not (r["is_error"] and r["content"].startswith("error:")):
        raise Fail("A tool that raises should give 'error: <message>' and is_error True.")
    expect(ran, [], "Do not run the check when the tool itself failed: there is nothing to verify.")
```

```python solution
def run_call(name, args, tools, checks, world):
    if name not in tools:
        return {"content": f"error: no tool named {name}", "is_error": True}
    try:
        content = str(tools[name](world, **args))
    except Exception as e:
        return {"content": f"error: {e}", "is_error": True}
    if name not in checks:
        return {"content": content, "is_error": False}
    problem = checks[name](world, args)
    if problem:
        return {"content": f"{content}\n[check failed: {problem}]", "is_error": True}
    return {"content": f"{content}\n[check passed]", "is_error": False}
```

```python wrong
# expect: A failed check marks the result as an error
def run_call(name, args, tools, checks, world):
    if name not in tools:
        return {"content": f"error: no tool named {name}", "is_error": True}
    try:
        content = str(tools[name](world, **args))
    except Exception as e:
        return {"content": f"error: {e}", "is_error": True}
    if name not in checks:
        return {"content": content, "is_error": False}
    problem = checks[name](world, args)
    note = f"[check failed: {problem}]" if problem else "[check passed]"
    return {"content": f"{content}\n{note}", "is_error": False}
```

```python wrong
# expect: Do not run the check when the tool itself failed
def run_call(name, args, tools, checks, world):
    if name not in tools:
        return {"content": f"error: no tool named {name}", "is_error": True}
    try:
        content, err = str(tools[name](world, **args)), False
    except Exception as e:
        content, err = f"error: {e}", True
    if name in checks:
        problem = checks[name](world, args)
        if problem:
            return {"content": f"{content}\n[check failed: {problem}]", "is_error": True}
        return {"content": f"{content}\n[check passed]", "is_error": err}
    return {"content": content, "is_error": err}
```
