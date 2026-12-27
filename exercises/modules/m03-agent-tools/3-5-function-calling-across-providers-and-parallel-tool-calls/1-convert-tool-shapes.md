---
title: "Code: one tool, three shapes"
after: "**Converting shapes in code.**"
timeout: 8
---
Write `convert(tool, to)`. `tool` is a definition in any of three shapes; `to` is `"anthropic"`, `"openai"` or
`"mcp"`:

- Anthropic: `{"name", "description", "input_schema"}`
- OpenAI Responses: `{"type": "function", "name", "description", "parameters", "strict"}`
- MCP: `{"name", "description", "inputSchema"}`, optionally `annotations`

Rules: detect the input shape (`"type": "function"` means OpenAI; `inputSchema` means MCP; otherwise Anthropic).
Copy the schema (do not share it with the input). For OpenAI, keep `strict` if the input had it, else set
`False`. MCP names may contain dots and Anthropic names may not: replace each `.` with `_` when converting to
Anthropic. An Anthropic name must then match `^[a-zA-Z0-9_-]{1,128}$`: raise `ValueError` if it does not.
Annotations exist only in MCP: they are dropped when converting away from it.

```python starter
def convert(tool, to):
    return dict(tool)
```

```python tests
SCHEMA = {"type": "object", "properties": {"ticket_id": {"type": "string", "description": "e.g. T-1042"}},
          "required": ["ticket_id"], "additionalProperties": False}
D = "Read one support ticket by its id. Use it before answering about a ticket."
A = {"name": "lookup_ticket", "description": D, "input_schema": SCHEMA}

def conv(t, to):
    return get("convert")(t, to)

def test_to_openai():
    """Anthropic to OpenAI"""
    expect(conv(A, "openai"), {"type": "function", "name": "lookup_ticket", "description": D, "parameters": SCHEMA, "strict": False})

def test_to_mcp():
    """Anthropic to MCP"""
    expect(conv(A, "mcp"), {"name": "lookup_ticket", "description": D, "inputSchema": SCHEMA})

def test_round_trip():
    """Anthropic to OpenAI to MCP and back gives the same tool"""
    expect(conv(conv(conv(A, "openai"), "mcp"), "anthropic"), A, "Detect the shape of the input: type function means OpenAI, inputSchema means MCP.")

def test_keeps_strict():
    """OpenAI's strict flag survives a trip through itself"""
    o = {"type": "function", "name": "lookup_ticket", "description": D, "parameters": SCHEMA, "strict": True}
    expect(conv(o, "openai")["strict"], True)

def test_copy():
    """The schema is copied, not shared"""
    out = conv(A, "mcp")
    out["inputSchema"]["properties"]["x"] = {}
    if "x" in SCHEMA["properties"]:
        raise Fail("convert shares the schema with its input; change one and the other changes too. Use copy.deepcopy.")

def test_mcp_names_and_annotations():
    """Dots become underscores for Anthropic; annotations are dropped"""
    m = {"name": "tickets.lookup", "description": D, "inputSchema": SCHEMA, "annotations": {"readOnlyHint": True}}
    expect(conv(m, "anthropic"), {"name": "tickets_lookup", "description": D, "input_schema": SCHEMA})
    expect("annotations" in conv(m, "openai"), False, "Annotations exist only in MCP: drop them for the other shapes.")

def test_bad_name():
    """A name Anthropic cannot accept raises ValueError"""
    expect_raises("convert", [{"name": "look up", "description": D, "inputSchema": SCHEMA}, "anthropic"], ValueError,
                  "Anthropic names allow only letters, digits, _ and -.")
    expect_raises("convert", [dict(A, name="x" * 129), "anthropic"], ValueError, "Anthropic names are at most 128 characters.")
    expect(conv(dict(A, name="x" * 128), "anthropic")["name"], "x" * 128)
```

```python solution
import copy
import re

def convert(tool, to):
    if tool.get("type") == "function":
        schema = tool["parameters"]
    elif "inputSchema" in tool:
        schema = tool["inputSchema"]
    else:
        schema = tool["input_schema"]
    schema = copy.deepcopy(schema)
    name = tool["name"]
    if to == "openai":
        return {"type": "function", "name": name, "description": tool["description"],
                "parameters": schema, "strict": tool.get("strict", False)}
    if to == "mcp":
        out = {"name": name, "description": tool["description"], "inputSchema": schema}
        if tool.get("annotations"):
            out["annotations"] = copy.deepcopy(tool["annotations"])
        return out
    name = name.replace(".", "_")
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,128}", name):
        raise ValueError(f"not a valid Anthropic tool name: {name!r}")
    return {"name": name, "description": tool["description"], "input_schema": schema}
```

```python wrong
# expect: Detect the shape of the input
import copy

def convert(tool, to):
    schema = copy.deepcopy(tool.get("input_schema") or tool.get("inputSchema"))
    name = tool["name"].replace(".", "_")
    if len(name) > 128 or " " in name:
        raise ValueError("bad name")
    if to == "openai":
        return {"type": "function", "name": name, "description": tool["description"], "parameters": schema, "strict": tool.get("strict", False)}
    if to == "mcp":
        return {"name": name, "description": tool["description"], "inputSchema": schema}
    return {"name": name, "description": tool["description"], "input_schema": schema}
```

```python wrong
# expect: Use copy.deepcopy
def convert(tool, to):
    if tool.get("type") == "function":
        schema = tool["parameters"]
    elif "inputSchema" in tool:
        schema = tool["inputSchema"]
    else:
        schema = tool["input_schema"]
    name = tool["name"].replace(".", "_")
    if len(name) > 128 or " " in name:
        raise ValueError("bad name")
    if to == "openai":
        return {"type": "function", "name": name, "description": tool["description"], "parameters": schema, "strict": tool.get("strict", False)}
    if to == "mcp":
        return {"name": name, "description": tool["description"], "inputSchema": schema}
    return {"name": name, "description": tool["description"], "input_schema": schema}
```
