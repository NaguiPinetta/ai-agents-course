---
title: "Code: an approval that shows the effect"
after: "**Show the effect, not the JSON.**"
timeout: 8
---
Write `render(call, world)`, the text a person reads before saying yes. `call` is `{"name": ..., "args": {...}}`.
`world` is `{"tickets": {id: {"customer", "email", "status", "subject"}}, "files": {path: text}}`. Return one
string of lines joined with `"\n"`:

- `send_reply` (`ticket_id`, `body`): first line `Send an email to <email> (<customer>) about <ticket_id> "<subject>".`,
  with the email looked up in `world`, never taken from the model; then `This cannot be undone once sent.`; then
  `Warning: <ticket_id> is closed.` only when its status is `closed`; then every line of the body, each starting
  with `> `.
- `write_file` (`path`, `content`): for a file in `world["files"]`, the line `Change <path> (+<added> -<removed>):`
  then the lines of `difflib.unified_diff(old.splitlines(), new.splitlines(), lineterm="", n=1)` without its two
  header lines (`---` and `+++`). For a new file, `Create <path> (<n> lines):` then every line with `+` in front.
- anything else: `No summary for <name>; raw arguments:` then `json.dumps(args, indent=2, sort_keys=True)`.

```python starter
import difflib, json

def render(call, world):
    return json.dumps(call)
```

```python tests
WORLD = {
    "tickets": {"T-1042": {"customer": "Rivera Labs", "email": "ops.rivera@example.com", "status": "open", "subject": "Refund for a double charge"},
                "T-1044": {"customer": "Lindqvist AB", "email": "admin.lindqvist@example.com", "status": "closed", "subject": "Export to CSV"}},
    "files": {"src/refunds.py": "\n".join([
        "def refund(amount):", "    # Finance issues the refund", "    check(amount)", "    log(amount)", "    note('a')",
        "    note('b')", "    note('c')", "    return amount * 2", "", "def check(amount):", "    assert amount > 0"])},
}

def r(name, **args):
    out = get("render")({"name": name, "args": args}, WORLD)
    if not isinstance(out, str):
        raise Fail("render() should return one string.")
    return out.split("\n")

BODY = "Hello,\nThe duplicate charge will be refunded within 5 business days.\nThe Support team"

def test_reply_header():
    """A reply names the real recipient and says it cannot be undone"""
    lines = r("send_reply", ticket_id="T-1042", body=BODY)
    expect(lines[0], 'Send an email to ops.rivera@example.com (Rivera Labs) about T-1042 "Refund for a double charge".')
    expect(lines[1], "This cannot be undone once sent.")

def test_reply_body():
    """The whole body is shown, quoted, and no JSON"""
    lines = r("send_reply", ticket_id="T-1042", body=BODY)
    if any("{" in l or '"body"' in l for l in lines):
        raise Fail("Show the effect, not the JSON: no braces or argument names in a reply summary.")
    expect(lines[2:], ["> Hello,", "> The duplicate charge will be refunded within 5 business days.", "> The Support team"])

def test_reply_closed():
    """A reply on a closed ticket carries a warning"""
    lines = r("send_reply", ticket_id="T-1044", body="Hi")
    expect(lines[2], "Warning: T-1044 is closed.")
    expect(lines[3:], ["> Hi"])

def test_diff():
    """A change shows only the changed lines and one line of context"""
    new = WORLD["files"]["src/refunds.py"].replace("return amount * 2", "return amount")
    lines = r("write_file", path="src/refunds.py", content=new)
    expect(lines[0], "Change src/refunds.py (+1 -1):")
    expect(lines[1:], ["@@ -7,3 +7,3 @@", "     note('c')", "-    return amount * 2", "+    return amount", " "],
           "Use difflib.unified_diff(..., lineterm='', n=1) and drop its --- and +++ lines.")

def test_new_file():
    """A new file is shown line by line"""
    lines = r("write_file", path="out/report.md", content="# Repro\nFails on a double charge.")
    expect(lines, ["Create out/report.md (2 lines):", "+# Repro", "+Fails on a double charge."])

def test_other():
    """A tool with no renderer falls back to its raw arguments, and says so"""
    lines = r("close_ticket", ticket_id="T-1042", reason="fixed")
    expect(lines[0], "No summary for close_ticket; raw arguments:")
    expect("\n".join(lines[1:]), '{\n  "reason": "fixed",\n  "ticket_id": "T-1042"\n}')
```

```python solution
import difflib, json

def render(call, world):
    name, args = call["name"], call["args"]
    if name == "send_reply":
        t = world["tickets"][args["ticket_id"]]
        out = [f'Send an email to {t["email"]} ({t["customer"]}) about {args["ticket_id"]} "{t["subject"]}".',
               "This cannot be undone once sent."]
        if t["status"] == "closed":
            out.append(f"Warning: {args['ticket_id']} is closed.")
        out += ["> " + line for line in args["body"].split("\n")]
        return "\n".join(out)
    if name == "write_file":
        path, new = args["path"], args["content"].splitlines()
        if path not in world["files"]:
            return "\n".join([f"Create {path} ({len(new)} lines):"] + ["+" + line for line in new])
        diff = list(difflib.unified_diff(world["files"][path].splitlines(), new, lineterm="", n=1))[2:]
        added = sum(1 for l in diff if l.startswith("+"))
        removed = sum(1 for l in diff if l.startswith("-"))
        return "\n".join([f"Change {path} (+{added} -{removed}):"] + diff)
    return f"No summary for {name}; raw arguments:\n" + json.dumps(args, indent=2, sort_keys=True)
```

```python wrong
# expect: Show the effect, not the JSON
import difflib, json

def render(call, world):
    name, args = call["name"], call["args"]
    if name == "send_reply":
        t = world["tickets"][args["ticket_id"]]
        out = [f'Send an email to {t["email"]} ({t["customer"]}) about {args["ticket_id"]} "{t["subject"]}".',
               "This cannot be undone once sent."]
        if t["status"] == "closed":
            out.append(f"Warning: {args['ticket_id']} is closed.")
        out += ["> " + line for line in json.dumps(args, indent=2).split("\n")]
        return "\n".join(out)
    if name == "write_file":
        path, new = args["path"], args["content"].splitlines()
        if path not in world["files"]:
            return "\n".join([f"Create {path} ({len(new)} lines):"] + ["+" + line for line in new])
        diff = list(difflib.unified_diff(world["files"][path].splitlines(), new, lineterm="", n=1))[2:]
        added = sum(1 for l in diff if l.startswith("+"))
        removed = sum(1 for l in diff if l.startswith("-"))
        return "\n".join([f"Change {path} (+{added} -{removed}):"] + diff)
    return f"No summary for {name}; raw arguments:\n" + json.dumps(args, indent=2, sort_keys=True)
```

```python wrong
# expect: Use difflib.unified_diff(..., lineterm='', n=1)
import difflib, json

def render(call, world):
    name, args = call["name"], call["args"]
    if name == "send_reply":
        t = world["tickets"][args["ticket_id"]]
        out = [f'Send an email to {t["email"]} ({t["customer"]}) about {args["ticket_id"]} "{t["subject"]}".',
               "This cannot be undone once sent."]
        if t["status"] == "closed":
            out.append(f"Warning: {args['ticket_id']} is closed.")
        out += ["> " + line for line in args["body"].split("\n")]
        return "\n".join(out)
    if name == "write_file":
        path, new = args["path"], args["content"].splitlines()
        if path not in world["files"]:
            return "\n".join([f"Create {path} ({len(new)} lines):"] + ["+" + line for line in new])
        diff = list(difflib.unified_diff(world["files"][path].splitlines(), new, lineterm=""))[2:]
        added = sum(1 for l in diff if l.startswith("+"))
        removed = sum(1 for l in diff if l.startswith("-"))
        return "\n".join([f"Change {path} (+{added} -{removed}):"] + diff)
    return f"No summary for {name}; raw arguments:\n" + json.dumps(args, indent=2, sort_keys=True)
```
