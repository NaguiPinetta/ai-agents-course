---
title: "Code: turn exceptions into messages a model can act on"
after: "**Errors written for the model.**"
timeout: 8
---
Write `explain(tool, args, exc)`. `tool` is a dict with `name`, `input_schema` and `example` (a valid call's
arguments). `args` is what the model sent; `exc` is the exception the call raised (or `None` if it never ran).
Return one message that starts with `"Error in <name>: "` and then, checking in this order:

1. missing required arguments: `missing argument(s) a, b. A valid call looks like: <example as JSON>`;
2. arguments not in the schema: `unknown argument(s) x. Valid arguments: a, b, c` (schema order);
3. `exc` is a `LookupError` (such as `KeyError`): `not found: <exc text>. Check the id against the user's message; do not guess ids.`;
4. `exc` is a `TimeoutError`: `the service did not answer in time. Try once more; if it fails again, tell the user.`;
5. anything else: `<ExceptionType>: <exc text>`, cut so the whole message is at most 300 characters.

Use `json.dumps` for the example. Never include a traceback.

```python starter
import json

def explain(tool, args, exc):
    return f"Error in {tool['name']}: failed"
```

```python tests
import json

TOOL = {"name": "update_ticket",
        "input_schema": {"type": "object", "properties": {
            "ticket_id": {"type": "string"}, "status": {"type": "string"}, "note": {"type": "string"}},
            "required": ["ticket_id", "status"]},
        "example": {"ticket_id": "T-1042", "status": "pending"}}

def say(args, exc=None):
    return get("explain")(TOOL, args, exc)

def test_missing():
    """Missing arguments are named, with a valid example call"""
    expect(say({"note": "x"}), 'Error in update_ticket: missing argument(s) ticket_id, status. A valid call looks like: '
           + json.dumps(TOOL["example"]))

def test_unknown():
    """Unknown arguments are named, with the valid ones"""
    expect(say({"ticket_id": "T-1", "status": "open", "priority": "high"}),
           "Error in update_ticket: unknown argument(s) priority. Valid arguments: ticket_id, status, note")

def test_order():
    """Missing arguments are reported before unknown ones"""
    if "missing argument(s) status" not in say({"ticket_id": "T-1", "priority": "high"}):
        raise Fail("Check for missing arguments first: they are the most common mistake and the easiest to fix.")

def test_not_found():
    """A lookup error tells the model not to guess"""
    got = say({"ticket_id": "T-9", "status": "open"}, KeyError("T-9"))
    expect(got, "Error in update_ticket: not found: 'T-9'. Check the id against the user's message; do not guess ids.")

def test_timeout():
    """A timeout says to retry once, then tell the user"""
    got = say({"ticket_id": "T-1", "status": "open"}, TimeoutError("read timed out"))
    expect(got, "Error in update_ticket: the service did not answer in time. Try once more; if it fails again, tell the user.")

def test_other():
    """Any other exception is named and kept short"""
    got = say({"ticket_id": "T-1", "status": "open"}, ValueError("x" * 1000))
    if not got.startswith("Error in update_ticket: ValueError: xxx"):
        raise Fail(f"Name the exception type, then its text. Got {got[:60]!r}")
    if len(got) > 300:
        raise Fail(f"Keep the message at most 300 characters; it was {len(got)}. A model gains nothing from a wall of text.")
    if "Traceback" in got:
        raise Fail("Never send a traceback to the model.")
```

```python solution
import json

def explain(tool, args, exc):
    head = f"Error in {tool['name']}: "
    schema = tool["input_schema"]
    props = list(schema.get("properties", {}))
    missing = [r for r in schema.get("required", []) if r not in args]
    if missing:
        return head + f"missing argument(s) {', '.join(missing)}. A valid call looks like: {json.dumps(tool['example'])}"
    unknown = [a for a in args if a not in props]
    if unknown:
        return head + f"unknown argument(s) {', '.join(unknown)}. Valid arguments: {', '.join(props)}"
    if isinstance(exc, LookupError):
        return head + f"not found: {exc}. Check the id against the user's message; do not guess ids."
    if isinstance(exc, TimeoutError):
        return head + "the service did not answer in time. Try once more; if it fails again, tell the user."
    return (head + f"{type(exc).__name__}: {exc}")[:300]
```

```python wrong
# expect: Check for missing arguments first
import json

def explain(tool, args, exc):
    head = f"Error in {tool['name']}: "
    schema = tool["input_schema"]
    props = list(schema.get("properties", {}))
    unknown = [a for a in args if a not in props]
    if unknown:
        return head + f"unknown argument(s) {', '.join(unknown)}. Valid arguments: {', '.join(props)}"
    missing = [r for r in schema.get("required", []) if r not in args]
    if missing:
        return head + f"missing argument(s) {', '.join(missing)}. A valid call looks like: {json.dumps(tool['example'])}"
    if isinstance(exc, LookupError):
        return head + f"not found: {exc}. Check the id against the user's message; do not guess ids."
    if isinstance(exc, TimeoutError):
        return head + "the service did not answer in time. Try once more; if it fails again, tell the user."
    return (head + f"{type(exc).__name__}: {exc}")[:300]
```

```python wrong
# expect: Keep the message at most 300 characters
import json

def explain(tool, args, exc):
    head = f"Error in {tool['name']}: "
    schema = tool["input_schema"]
    props = list(schema.get("properties", {}))
    missing = [r for r in schema.get("required", []) if r not in args]
    if missing:
        return head + f"missing argument(s) {', '.join(missing)}. A valid call looks like: {json.dumps(tool['example'])}"
    unknown = [a for a in args if a not in props]
    if unknown:
        return head + f"unknown argument(s) {', '.join(unknown)}. Valid arguments: {', '.join(props)}"
    if isinstance(exc, LookupError):
        return head + f"not found: {exc}. Check the id against the user's message; do not guess ids."
    if isinstance(exc, TimeoutError):
        return head + "the service did not answer in time. Try once more; if it fails again, tell the user."
    return head + f"{type(exc).__name__}: {exc}"
```
