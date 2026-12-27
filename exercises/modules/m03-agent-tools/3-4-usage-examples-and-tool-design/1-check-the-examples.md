---
title: "Code: check usage examples against the schema"
after: "**Examples must be valid.**"
timeout: 8
---
Write `bad_examples(tool)`. `tool` has an `input_schema` (a flat object schema) and `input_examples` (a list of
dicts). Return a list of `(index, reason)` for every example that does not match the schema, one reason per
example, checking in this order:

- `"missing <arg>"`: a required argument is absent (name the first one, in `required` order);
- `"unknown <arg>"`: an argument is not in `properties` and `additionalProperties` is `false`;
- `"type <arg>"`: a value has the wrong type (`string`, `integer`, `number`, `boolean`, `array`, `object`;
  `True` is not an integer);
- `"enum <arg>"`: a value is not in the argument's `enum`.

```python starter
def bad_examples(tool):
    return []
```

```python tests
TOOL = {
    "name": "search_tickets",
    "input_schema": {"type": "object", "additionalProperties": False, "required": ["query"], "properties": {
        "query": {"type": "string"},
        "status": {"type": "string", "enum": ["open", "pending", "closed"]},
        "limit": {"type": "integer"},
        "include_notes": {"type": "boolean"}}},
    "input_examples": [],
}

def run(examples, extra_schema=None):
    import copy
    t = copy.deepcopy(TOOL)
    t["input_examples"] = examples
    t["input_schema"].update(extra_schema or {})
    return get("bad_examples")(t)

def test_all_good():
    """Valid examples give an empty list"""
    expect(run([{"query": "refund"}, {"query": "sso", "status": "open", "limit": 5, "include_notes": True}]), [])

def test_missing():
    """A missing required argument is reported with its index"""
    expect(run([{"query": "refund"}, {"status": "open"}]), [(1, "missing query")])

def test_unknown():
    """An argument outside the schema is reported when additionalProperties is false"""
    expect(run([{"query": "refund", "customer": "Rivera Labs"}]), [(0, "unknown customer")])
    expect(run([{"query": "refund", "customer": "Rivera Labs"}], {"additionalProperties": True}), [])

def test_types():
    """Wrong types are reported; a boolean is not an integer"""
    expect(run([{"query": "a", "limit": "5"}, {"query": "b", "limit": True}, {"query": "c", "include_notes": "yes"}]),
           [(0, "type limit"), (1, "type limit"), (2, "type include_notes")])

def test_enum():
    """A value outside the enum is reported, including a different case"""
    expect(run([{"query": "a", "status": "Open"}, {"query": "b", "status": "waiting"}]), [(0, "enum status"), (1, "enum status")])

def test_one_reason_each():
    """Each bad example is reported once, with its first problem"""
    expect(run([{"customer": "x", "limit": "many"}]), [(0, "missing query")])
```

```python solution
TYPES = {"string": str, "integer": int, "number": (int, float), "boolean": bool, "array": list, "object": dict}

def bad_examples(tool):
    schema = tool["input_schema"]
    props = schema.get("properties", {})
    out = []
    for i, ex in enumerate(tool.get("input_examples", [])):
        reason = problem(schema, props, ex)
        if reason:
            out.append((i, reason))
    return out

def problem(schema, props, ex):
    for r in schema.get("required", []):
        if r not in ex:
            return f"missing {r}"
    for k in ex:
        if k not in props and schema.get("additionalProperties") is False:
            return f"unknown {k}"
    for k, v in ex.items():
        s = props.get(k, {})
        t = s.get("type")
        if t and (not isinstance(v, TYPES[t]) or (t in ("integer", "number") and isinstance(v, bool))):
            return f"type {k}"
        if "enum" in s and v not in s["enum"]:
            return f"enum {k}"
    return None
```

```python wrong
# expect: got [(0, 'type limit'), (2, 'type include_notes')]
TYPES = {"string": str, "integer": int, "number": (int, float), "boolean": bool, "array": list, "object": dict}

def bad_examples(tool):
    schema = tool["input_schema"]
    props = schema.get("properties", {})
    out = []
    for i, ex in enumerate(tool.get("input_examples", [])):
        reason = None
        for r in schema.get("required", []):
            if r not in ex:
                reason = reason or f"missing {r}"
        for k, v in ex.items():
            if k not in props and schema.get("additionalProperties") is False:
                reason = reason or f"unknown {k}"
            elif k in props:
                s = props[k]
                if not isinstance(v, TYPES[s["type"]]):
                    reason = reason or f"type {k}"
                elif "enum" in s and v not in s["enum"]:
                    reason = reason or f"enum {k}"
        if reason:
            out.append((i, reason))
    return out
```

```python wrong
# expect: [(0, 'enum status'), (1, 'enum status')]
TYPES = {"string": str, "integer": int, "number": (int, float), "boolean": bool, "array": list, "object": dict}

def bad_examples(tool):
    schema = tool["input_schema"]
    props = schema.get("properties", {})
    out = []
    for i, ex in enumerate(tool.get("input_examples", [])):
        reason = None
        for r in schema.get("required", []):
            if r not in ex and not reason:
                reason = f"missing {r}"
        for k, v in ex.items():
            if reason:
                break
            if k not in props:
                if schema.get("additionalProperties") is False:
                    reason = f"unknown {k}"
                continue
            s = props[k]
            if not isinstance(v, TYPES[s["type"]]) or (s["type"] == "integer" and isinstance(v, bool)):
                reason = f"type {k}"
            elif "enum" in s and v.lower() not in s["enum"]:
                reason = f"enum {k}"
        if reason:
            out.append((i, reason))
    return out
```
