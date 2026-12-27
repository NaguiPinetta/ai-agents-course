---
title: "Code: a linter for tool definitions"
after: "**A linter for tool definitions.**"
timeout: 8
---
Write `lint(tool)` for a tool in the Anthropic shape (`name`, `description`, `input_schema`). Return a sorted list
of problem codes, or `[]` when the tool is fine:

- `"name"`: the name is not snake_case (lowercase letters, digits and `_`, starting with a letter);
- `"short"`: the description has fewer than 25 words;
- `"when"`: the description never says when to use the tool (no word `use`, `when` or `before`, any case);
- `"arg:<p>"`: argument `p` has no `description` (an argument with an `enum` counts as described);
- `"vague:<p>"`: argument `p` has a vague name: one of `data`, `input`, `value`, `info`, `obj`, `user`, `id`, `q`.

```python starter
VAGUE = {"data", "input", "value", "info", "obj", "user", "id", "q"}

def lint(tool):
    problems = []
    # your checks here
    return sorted(problems)
```

```python tests
GOOD = {
    "name": "find_tickets",
    "description": ("Find support tickets for one customer by the customer's company name. Use it when the user "
                    "names a customer but not a ticket id. Returns up to ten ticket ids with status and subject."),
    "input_schema": {"type": "object", "properties": {
        "customer": {"type": "string", "description": "Company name, for example Rivera Labs"},
        "status": {"type": "string", "enum": ["open", "pending", "closed"]}},
        "required": ["customer"]},
}

def variant(**changes):
    import copy
    t = copy.deepcopy(GOOD)
    for k, v in changes.items():
        t[k] = v
    return t

def test_good():
    """A well written tool has no problems"""
    expect_call("lint", [GOOD], [])

def test_name():
    """A name that is not snake_case is reported"""
    expect_call("lint", [variant(name="FindTickets")], ["name"])
    expect_call("lint", [variant(name="find tickets")], ["name"])
    expect_call("lint", [variant(name="2find")], ["name"])

def test_short():
    """A description under 25 words is reported"""
    expect_call("lint", [variant(description="Use it to find tickets for a customer.")], ["short"])

def test_when():
    """A description that never says when to use the tool is reported"""
    d = ("Finds support tickets for one customer by the customer's company name and returns up to ten ticket "
         "ids, each with its current status and its subject line, newest first.")
    expect_call("lint", [variant(description=d)], ["when"])
    expect_call("lint", [variant(description=d.upper().replace("FINDS", "USE IT TO FIND"))], [])

def test_args():
    """Undescribed and vague arguments are reported by name"""
    schema = {"type": "object", "properties": {
        "customer": {"type": "string"},
        "data": {"type": "string", "description": "Anything else"},
        "status": {"type": "string", "enum": ["open", "closed"]}}}
    expect_call("lint", [variant(input_schema=schema)], ["arg:customer", "vague:data"])

def test_no_properties():
    """A tool without arguments is fine"""
    expect_call("lint", [variant(input_schema={"type": "object"})], [])
```

```python solution
import re

VAGUE = {"data", "input", "value", "info", "obj", "user", "id", "q"}

def lint(tool):
    problems = []
    if not re.fullmatch(r"[a-z][a-z0-9_]*", tool.get("name", "")):
        problems.append("name")
    d = tool.get("description", "")
    if len(d.split()) < 25:
        problems.append("short")
    if not re.search(r"\b(use|when|before)\b", d, re.IGNORECASE):
        problems.append("when")
    for p, s in tool.get("input_schema", {}).get("properties", {}).items():
        if not s.get("description") and "enum" not in s:
            problems.append(f"arg:{p}")
        if p in VAGUE:
            problems.append(f"vague:{p}")
    return sorted(problems)
```

```python wrong
# expect: returned ['when'], expected []
import re

VAGUE = {"data", "input", "value", "info", "obj", "user", "id", "q"}

def lint(tool):
    problems = []
    if not re.fullmatch(r"[a-z][a-z0-9_]*", tool.get("name", "")):
        problems.append("name")
    d = tool.get("description", "")
    if len(d.split()) < 25:
        problems.append("short")
    if not re.search(r"\b(use|when|before)\b", d):
        problems.append("when")
    for p, s in tool.get("input_schema", {}).get("properties", {}).items():
        if not s.get("description") and "enum" not in s:
            problems.append(f"arg:{p}")
        if p in VAGUE:
            problems.append(f"vague:{p}")
    return sorted(problems)
```

```python wrong
# expect: returned ['arg:status'], expected []
import re

VAGUE = {"data", "input", "value", "info", "obj", "user", "id", "q"}

def lint(tool):
    problems = []
    if not re.fullmatch(r"[a-z][a-z0-9_]*", tool.get("name", "")):
        problems.append("name")
    d = tool.get("description", "")
    if len(d.split()) < 25:
        problems.append("short")
    if not re.search(r"\b(use|when|before)\b", d, re.IGNORECASE):
        problems.append("when")
    for p, s in tool.get("input_schema", {}).get("properties", {}).items():
        if not s.get("description"):
            problems.append(f"arg:{p}")
        if p in VAGUE:
            problems.append(f"vague:{p}")
    return sorted(problems)
```
