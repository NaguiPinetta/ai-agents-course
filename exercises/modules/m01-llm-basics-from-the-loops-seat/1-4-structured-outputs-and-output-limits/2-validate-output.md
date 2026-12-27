---
title: "Code: validate a structured output"
after: "**Strict is not a guarantee.**"
timeout: 8
---
Write `problems(value, schema, path="$")`: a list of short error strings, empty when `value` matches `schema`.
Support this small subset of JSON Schema:

- `type`: `"object"`, `"array"`, `"string"`, `"integer"`, `"number"`, `"boolean"`, `"null"`, or a list of these;
- for objects: `properties`, `required`, and `additionalProperties: false`;
- for arrays: `items`; for any value: `enum`.

Each error starts with the path where it happened, such as `$.priority` or `$.tags[1]`. Remember that in Python
`True` is an `int`: a boolean is not an integer or a number here.

```python starter
def problems(value, schema, path="$"):
    return []
```

```python tests
TRIAGE = {
    "type": "object", "additionalProperties": False,
    "required": ["ticket_id", "priority", "tags", "reason"],
    "properties": {
        "ticket_id": {"type": "string"},
        "priority": {"type": "string", "enum": ["low", "normal", "high", "urgent"]},
        "tags": {"type": "array", "items": {"type": "string"}},
        "reason": {"type": ["string", "null"]},
    },
}
GOOD = {"ticket_id": "T-1042", "priority": "high", "tags": ["billing", "refund"], "reason": None}

def errs(value, schema=TRIAGE):
    out = get("problems")(value, schema)
    if not isinstance(out, list):
        raise Fail(f"problems() should return a list, got {type(out).__name__}")
    return out

def has(out, path):
    if not any(str(e).startswith(path) for e in out):
        raise Fail(f"Expected an error starting with {path!r}, got {out}")

def test_good():
    """A valid triage output has no problems"""
    expect(errs(GOOD), [])

def test_missing():
    """A missing required field is reported at the object"""
    v = dict(GOOD); del v["priority"]
    out = errs(v)
    if not out or not any("priority" in e for e in out):
        raise Fail(f"Report the missing required field 'priority', got {out}")

def test_extra():
    """With additionalProperties false, an extra field is an error"""
    out = errs({**GOOD, "confidence": 0.9})
    if not any("confidence" in e for e in out):
        raise Fail(f"Report the extra field 'confidence', got {out}")

def test_enum():
    """A value outside the enum is an error at its path"""
    has(errs({**GOOD, "priority": "Urgent"}), "$.priority")

def test_items():
    """Array items are checked, with their index in the path"""
    has(errs({**GOOD, "tags": ["billing", 7]}), "$.tags[1]")

def test_type_list():
    """A list of types allows any of them"""
    expect(errs({**GOOD, "reason": "Customer charged twice"}), [])
    has(errs({**GOOD, "reason": 3}), "$.reason")

def test_bool_is_not_integer():
    """True is not an integer in JSON Schema"""
    has(errs(True, {"type": "integer"}), "$")
    expect(errs(3, {"type": "integer"}), [])
    expect(errs(2.5, {"type": "number"}), [])
```

```python solution
TYPES = {
    "object": lambda v: isinstance(v, dict),
    "array": lambda v: isinstance(v, list),
    "string": lambda v: isinstance(v, str),
    "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
    "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "boolean": lambda v: isinstance(v, bool),
    "null": lambda v: v is None,
}

def problems(value, schema, path="$"):
    out = []
    t = schema.get("type")
    if t is not None:
        allowed = t if isinstance(t, list) else [t]
        if not any(TYPES[x](value) for x in allowed):
            return [f"{path}: expected {' or '.join(allowed)}, got {type(value).__name__}"]
    if "enum" in schema and value not in schema["enum"]:
        out.append(f"{path}: {value!r} is not one of {schema['enum']}")
    if isinstance(value, dict):
        props = schema.get("properties", {})
        for name in schema.get("required", []):
            if name not in value:
                out.append(f"{path}: missing required field {name!r}")
        for name, v in value.items():
            if name in props:
                out += problems(v, props[name], f"{path}.{name}")
            elif schema.get("additionalProperties") is False:
                out.append(f"{path}: unexpected field {name!r}")
    if isinstance(value, list) and "items" in schema:
        for i, v in enumerate(value):
            out += problems(v, schema["items"], f"{path}[{i}]")
    return out
```

```python wrong
# expect: Report the extra field 'confidence'
def problems(value, schema, path="$"):
    names = {"object": dict, "array": list, "string": str, "integer": int, "number": (int, float), "boolean": bool, "null": type(None)}
    t = schema.get("type")
    if t is not None:
        allowed = t if isinstance(t, list) else [t]
        if not any(isinstance(value, names[x]) and not (x in ("integer", "number") and isinstance(value, bool)) for x in allowed):
            return [f"{path}: wrong type"]
    out = []
    if "enum" in schema and value not in schema["enum"]:
        out.append(f"{path}: not in enum")
    if isinstance(value, dict):
        for name in schema.get("required", []):
            if name not in value:
                out.append(f"{path}: missing {name}")
        for name, v in value.items():
            if name in schema.get("properties", {}):
                out += problems(v, schema["properties"][name], f"{path}.{name}")
    if isinstance(value, list) and "items" in schema:
        for i, v in enumerate(value):
            out += problems(v, schema["items"], f"{path}[{i}]")
    return out
```

```python wrong
# expect: Expected an error starting with '$'
def problems(value, schema, path="$"):
    names = {"object": dict, "array": list, "string": str, "integer": int, "number": (int, float), "boolean": bool, "null": type(None)}
    t = schema.get("type")
    if t is not None:
        allowed = t if isinstance(t, list) else [t]
        if not any(isinstance(value, names[x]) for x in allowed):
            return [f"{path}: wrong type"]
    out = []
    if "enum" in schema and value not in schema["enum"]:
        out.append(f"{path}: not in enum")
    if isinstance(value, dict):
        for name in schema.get("required", []):
            if name not in value:
                out.append(f"{path}: missing {name}")
        for name, v in value.items():
            if name in schema.get("properties", {}):
                out += problems(v, schema["properties"][name], f"{path}.{name}")
            elif schema.get("additionalProperties") is False:
                out.append(f"{path}: unexpected {name}")
    if isinstance(value, list) and "items" in schema:
        for i, v in enumerate(value):
            out += problems(v, schema["items"], f"{path}[{i}]")
    return out
```
