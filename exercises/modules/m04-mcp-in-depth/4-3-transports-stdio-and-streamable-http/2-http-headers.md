---
title: "Code: the headers of a Streamable HTTP POST"
after: "**Headers that mirror the body.**"
timeout: 8
---
Write `post_headers(msg)` for spec revision 2026-07-28. `msg` is one JSON-RPC request. Return a dict with:

- `Content-Type`: `application/json`, and `Accept`: `application/json, text/event-stream`;
- `MCP-Protocol-Version`: the version in `params["_meta"]["io.modelcontextprotocol/protocolVersion"]`;
- `Mcp-Method`: the request's method;
- `Mcp-Name`, only for `tools/call` and `prompts/get` (from `params["name"]`) and `resources/read` (from
  `params["uri"]`).

If the request has no protocol version in `_meta`, raise `ValueError`: the request is malformed, and the server
would answer 400.

```python starter
def post_headers(msg):
    return {"Content-Type": "application/json", "Mcp-Method": msg["method"]}
```

```python tests
P = "io.modelcontextprotocol/"
META = {P + "protocolVersion": "2026-07-28", P + "clientCapabilities": {}}

def h(msg):
    try:
        return get("post_headers")(msg)
    except Fail:
        raise
    except ValueError:
        raise
    except Exception as e:
        raise Fail(f"post_headers() raised {type(e).__name__}: {e}")

def test_call():
    """tools/call: all five headers"""
    got = h({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "lookup_ticket", "arguments": {"ticket_id": "T-1042"}, "_meta": META}})
    expect(got.get("Accept"), "application/json, text/event-stream", "The client must accept both a JSON reply and an SSE stream.")
    expect(got.get("Content-Type"), "application/json")
    expect(got.get("MCP-Protocol-Version"), "2026-07-28", "Copy the version from _meta.")
    expect(got.get("Mcp-Method"), "tools/call")
    expect(got.get("Mcp-Name"), "lookup_ticket", "tools/call mirrors params.name into Mcp-Name.")

def test_read():
    """resources/read takes Mcp-Name from the uri"""
    got = h({"jsonrpc": "2.0", "id": 2, "method": "resources/read", "params": {"uri": "tickets://T-1042", "_meta": META}})
    expect(got.get("Mcp-Name"), "tickets://T-1042", "resources/read mirrors params.uri into Mcp-Name.")

def test_list_has_no_name():
    """tools/list has no Mcp-Name"""
    got = h({"jsonrpc": "2.0", "id": 3, "method": "tools/list", "params": {"_meta": META}})
    if "Mcp-Name" in got:
        raise Fail("Only tools/call, resources/read and prompts/get carry Mcp-Name.")
    expect(got.get("Mcp-Method"), "tools/list")

def test_prompt():
    """prompts/get takes Mcp-Name from the name"""
    got = h({"jsonrpc": "2.0", "id": 4, "method": "prompts/get", "params": {"name": "triage", "_meta": META}})
    expect(got.get("Mcp-Name"), "triage")

def test_no_version():
    """No version in _meta raises ValueError"""
    try:
        h({"jsonrpc": "2.0", "id": 5, "method": "tools/list", "params": {}})
    except ValueError:
        return
    raise Fail("A request without a protocol version in _meta is malformed: raise ValueError.")
```

```python solution
NAMED = {"tools/call": "name", "prompts/get": "name", "resources/read": "uri"}

def post_headers(msg):
    params = msg.get("params") or {}
    version = (params.get("_meta") or {}).get("io.modelcontextprotocol/protocolVersion")
    if not version:
        raise ValueError("no protocol version in _meta")
    out = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream",
           "MCP-Protocol-Version": version, "Mcp-Method": msg["method"]}
    if msg["method"] in NAMED:
        out["Mcp-Name"] = params[NAMED[msg["method"]]]
    return out
```

```python wrong
# expect: resources/read mirrors params.uri into Mcp-Name.
def post_headers(msg):
    params = msg.get("params") or {}
    version = (params.get("_meta") or {}).get("io.modelcontextprotocol/protocolVersion")
    if not version:
        raise ValueError("no version")
    out = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream",
           "MCP-Protocol-Version": version, "Mcp-Method": msg["method"]}
    if "name" in params:
        out["Mcp-Name"] = params["name"]
    return out
```

```python wrong
# expect: The client must accept both a JSON reply and an SSE stream.
def post_headers(msg):
    params = msg.get("params") or {}
    version = (params.get("_meta") or {}).get("io.modelcontextprotocol/protocolVersion")
    if not version:
        raise ValueError("no version")
    out = {"Content-Type": "application/json", "Accept": "application/json",
           "MCP-Protocol-Version": version, "Mcp-Method": msg["method"]}
    key = {"tools/call": "name", "prompts/get": "name", "resources/read": "uri"}.get(msg["method"])
    if key:
        out["Mcp-Name"] = params[key]
    return out
```
