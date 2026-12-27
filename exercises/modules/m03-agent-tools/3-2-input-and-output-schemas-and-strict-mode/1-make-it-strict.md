---
title: "Code: convert a schema to the strict profile"
after: "**Strict, mechanically.**"
timeout: 8
---
Write `to_strict(schema)`. It returns a new schema (do not change the one you are given) in the OpenAI strict
profile, for every object at any depth (inside `properties` and inside an array's `items`):

- set `"additionalProperties": false`;
- list every property in `required`, in the order of `properties`;
- a property that was optional before becomes nullable: a `"type": "string"` becomes `"type": ["string", "null"]`;
  a type that is already a list gets `"null"` added at the end, unless it is there already.

```python starter
import copy

def to_strict(schema):
    s = copy.deepcopy(schema)
    # your conversion here
    return s
```

```python tests
SCHEMA = {
    "type": "object",
    "properties": {
        "ticket_id": {"type": "string", "description": "Ticket id, for example T-1042"},
        "status": {"type": "string", "enum": ["open", "pending", "closed"]},
        "note": {"type": "string", "description": "Optional internal note"},
        "tags": {"type": "array", "items": {
            "type": "object",
            "properties": {"label": {"type": "string"}, "weight": {"type": ["integer"]}},
            "required": ["label"]}},
    },
    "required": ["ticket_id", "status"],
}

def strict():
    import copy
    original = copy.deepcopy(SCHEMA)
    out = get("to_strict")(SCHEMA)
    if SCHEMA != original:
        raise Fail("to_strict changed the schema it was given. Work on a deep copy.")
    return out

def test_top_level():
    """The top object gets additionalProperties false and every property in required"""
    s = strict()
    expect(s.get("additionalProperties"), False, "Set \"additionalProperties\": False on every object.")
    expect(s["required"], ["ticket_id", "status", "note", "tags"], "List every property in required, in the order of properties.")

def test_nullable():
    """Optional properties become nullable; required ones keep their type"""
    s = strict()["properties"]
    expect(s["note"]["type"], ["string", "null"], "An optional string becomes [\"string\", \"null\"].")
    expect(s["ticket_id"]["type"], "string", "A property that was already required keeps its type.")
    expect(s["status"]["type"], "string")
    expect(s["tags"]["type"], ["array", "null"])

def test_nested():
    """Objects inside array items are converted too"""
    item = strict()["properties"]["tags"]["items"]
    expect(item.get("additionalProperties"), False, "Convert objects inside an array's items too.")
    expect(item["required"], ["label", "weight"])
    expect(item["properties"]["weight"]["type"], ["integer", "null"], "A list type gets \"null\" added at the end.")
    expect(item["properties"]["label"]["type"], "string")

def test_idempotent():
    """Converting twice gives the same result"""
    once = strict()
    twice = get("to_strict")(once)
    expect(twice, once, "Running to_strict on a strict schema should change nothing (do not add \"null\" twice).")
```

```python solution
import copy

def to_strict(schema):
    s = copy.deepcopy(schema)
    fix(s)
    return s

def fix(node):
    if not isinstance(node, dict):
        return
    if node.get("type") == "object" or "properties" in node:
        props = node.get("properties", {})
        before = set(node.get("required", []))
        for name, sub in props.items():
            if name not in before:
                t = sub.get("type")
                if isinstance(t, list):
                    if "null" not in t:
                        sub["type"] = t + ["null"]
                elif t is not None:
                    sub["type"] = [t, "null"]
            fix(sub)
        node["required"] = list(props)
        node["additionalProperties"] = False
    if isinstance(node.get("items"), dict):
        fix(node["items"])
```

```python wrong
# expect: Convert objects inside an array's items too.
import copy

def to_strict(schema):
    s = copy.deepcopy(schema)
    before = set(s.get("required", []))
    for name, sub in s["properties"].items():
        if name not in before:
            t = sub["type"]
            sub["type"] = (t if isinstance(t, list) else [t]) + ([] if "null" in str(t) else ["null"])
    s["required"] = list(s["properties"])
    s["additionalProperties"] = False
    return s
```

```python wrong
# expect: to_strict changed the schema it was given
def to_strict(schema):
    s = schema
    fix(s)
    return s

def fix(node):
    if node.get("type") == "object" or "properties" in node:
        props = node.get("properties", {})
        before = set(node.get("required", []))
        for name, sub in props.items():
            if name not in before:
                t = sub.get("type")
                sub["type"] = (t if isinstance(t, list) else [t]) + ([] if "null" in str(t) else ["null"])
            fix(sub)
        node["required"] = list(props)
        node["additionalProperties"] = False
    if isinstance(node.get("items"), dict):
        fix(node["items"])
```
