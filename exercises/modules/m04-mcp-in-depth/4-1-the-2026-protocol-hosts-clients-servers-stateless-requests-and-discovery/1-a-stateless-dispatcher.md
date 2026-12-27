---
title: "Code: a stateless dispatcher"
after: "**Every request stands alone.**"
timeout: 8
---
Write `handle(msg, handlers)`, the core of any MCP server. `msg` is one parsed JSON-RPC message. `handlers` maps a
method name to a function that takes the request's `params` and returns a result dict. Return the response dict,
or `None` for a notification (a message with no `"id"`). The rules, from spec revision 2026-07-28:

- An unknown method gets error `-32601`.
- `params["_meta"]` must hold `io.modelcontextprotocol/protocolVersion` and `io.modelcontextprotocol/clientCapabilities`;
  if either is missing, error `-32602`.
- A version not in `SUPPORTED` gets error `-32022` with `data` = `{"supported": SUPPORTED, "requested": <version>}`.
- Otherwise call the handler. Its result must carry `"resultType"`; add `"complete"` if the handler left it out.

Every response has `"jsonrpc": "2.0"` and the request's `id`. An error is `{"code": int, "message": str}`.

```python starter
SUPPORTED = ["2026-07-28"]
P = "io.modelcontextprotocol/"

def handle(msg, handlers):
    return {"jsonrpc": "2.0", "id": msg.get("id"), "result": handlers[msg["method"]](msg.get("params", {}))}
```

```python tests
P = "io.modelcontextprotocol/"
META = {P + "protocolVersion": "2026-07-28", P + "clientCapabilities": {}}
CALLS = []
def tools_list(params):
    CALLS.append("tools/list")
    return {"tools": [], "ttlMs": 0, "cacheScope": "public"}
def discover(params):
    return {"resultType": "complete", "supportedVersions": ["2026-07-28"], "capabilities": {"tools": {}}, "ttlMs": 0, "cacheScope": "public"}
H = {"tools/list": tools_list, "server/discover": discover}

def go(msg):
    try:
        return get("handle")(msg, H)
    except Fail:
        raise
    except Exception as e:
        raise Fail(f"handle() raised {type(e).__name__}: {e}. Turn every problem into an error response.")

def err(resp, code):
    if not isinstance(resp, dict) or "error" not in resp:
        raise Fail(f"Expected an error response with code {code}, got {resp!r}")
    if resp["error"].get("code") != code:
        raise Fail(f"Expected error code {code}, got {resp['error'].get('code')}.")
    if not resp["error"].get("message"):
        raise Fail("An error needs a message.")
    return resp["error"]

def test_ok():
    """A good request reaches its handler and gets resultType complete"""
    r = go({"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {"_meta": META}})
    expect(r.get("id"), 1, "The response carries the request's id.")
    expect(r.get("jsonrpc"), "2.0")
    expect(r.get("result", {}).get("resultType"), "complete", "Add resultType 'complete' when the handler left it out.")

def test_keeps_result_type():
    """A resultType the handler set is kept"""
    r = go({"jsonrpc": "2.0", "id": "d", "method": "server/discover", "params": {"_meta": META}})
    expect(r["result"]["supportedVersions"], ["2026-07-28"])

def test_unknown_method():
    """An unknown method is -32601"""
    err(go({"jsonrpc": "2.0", "id": 2, "method": "initialize", "params": {"_meta": META}}), -32601)

def test_missing_meta():
    """A request without the required _meta fields is -32602, and the handler does not run"""
    CALLS.clear()
    err(go({"jsonrpc": "2.0", "id": 3, "method": "tools/list", "params": {}}), -32602)
    err(go({"jsonrpc": "2.0", "id": 4, "method": "tools/list", "params": {"_meta": {P + "protocolVersion": "2026-07-28"}}}), -32602)
    expect(CALLS, [], "Check _meta before calling the handler.")

def test_old_version():
    """An unsupported version is -32022 with the supported list"""
    old = dict(META, **{P + "protocolVersion": "2025-11-25"})
    e = err(go({"jsonrpc": "2.0", "id": 5, "method": "tools/list", "params": {"_meta": old}}), -32022)
    expect(e.get("data"), {"supported": ["2026-07-28"], "requested": "2025-11-25"})

def test_notification():
    """A notification gets no response"""
    expect(go({"jsonrpc": "2.0", "method": "notifications/cancelled", "params": {"requestId": 1}}), None, "A message without an id is a notification: return None.")
```

```python solution
SUPPORTED = ["2026-07-28"]
P = "io.modelcontextprotocol/"

def handle(msg, handlers):
    if "id" not in msg:
        return None
    rid = msg["id"]

    def error(code, message, data=None):
        e = {"code": code, "message": message}
        if data is not None:
            e["data"] = data
        return {"jsonrpc": "2.0", "id": rid, "error": e}

    if msg.get("method") not in handlers:
        return error(-32601, "Method not found")
    params = msg.get("params") or {}
    meta = params.get("_meta") or {}
    if P + "protocolVersion" not in meta or P + "clientCapabilities" not in meta:
        return error(-32602, "Invalid params: missing _meta fields")
    asked = meta[P + "protocolVersion"]
    if asked not in SUPPORTED:
        return error(-32022, "Unsupported protocol version", {"supported": SUPPORTED, "requested": asked})
    result = dict(handlers[msg["method"]](params))
    result.setdefault("resultType", "complete")
    return {"jsonrpc": "2.0", "id": rid, "result": result}
```

```python wrong
# expect: Check _meta before calling the handler.
SUPPORTED = ["2026-07-28"]
P = "io.modelcontextprotocol/"

def handle(msg, handlers):
    if "id" not in msg:
        return None
    rid = msg["id"]
    if msg.get("method") not in handlers:
        return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": "Method not found"}}
    params = msg.get("params") or {}
    result = dict(handlers[msg["method"]](params))
    meta = params.get("_meta") or {}
    if P + "protocolVersion" not in meta or P + "clientCapabilities" not in meta:
        return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32602, "message": "Invalid params"}}
    if meta[P + "protocolVersion"] not in SUPPORTED:
        return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32022, "message": "Unsupported protocol version",
                "data": {"supported": SUPPORTED, "requested": meta[P + "protocolVersion"]}}}
    result.setdefault("resultType", "complete")
    return {"jsonrpc": "2.0", "id": rid, "result": result}
```

```python wrong
# expect: Expected error code -32022, got -32602.
SUPPORTED = ["2026-07-28"]
P = "io.modelcontextprotocol/"

def handle(msg, handlers):
    if "id" not in msg:
        return None
    rid = msg["id"]
    if msg.get("method") not in handlers:
        return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": "Method not found"}}
    params = msg.get("params") or {}
    meta = params.get("_meta") or {}
    if meta.get(P + "protocolVersion") not in SUPPORTED or P + "clientCapabilities" not in meta:
        return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32602, "message": "Invalid params"}}
    result = dict(handlers[msg["method"]](params))
    result.setdefault("resultType", "complete")
    return {"jsonrpc": "2.0", "id": rid, "result": result}
```
