---
title: "Code: the client side of a multi round-trip request"
after: "**Multi round-trip requests.**"
timeout: 8
---
Write `call_tool(send, name, args, answer, max_rounds=3)`. `send(request)` sends one JSON-RPC request dict and
returns the response dict. `answer(key, input_request)` returns the client's answer to one input request (for
example the user's reply to an elicitation). The rules:

- Send `tools/call` with `params` `{"name": name, "arguments": args, "_meta": META}`.
- While the result's `resultType` is `"input_required"`: build `inputResponses` with one answer per key of
  `inputRequests`, copy `requestState` back exactly if the server sent one (and never invent one), and send the
  same call again with a new `id`.
- Return the result when `resultType` is `"complete"`. A JSON-RPC error raises `RuntimeError`. After `max_rounds`
  sends without a complete result, raise `RuntimeError`.

```python starter
META = {"io.modelcontextprotocol/protocolVersion": "2026-07-28",
        "io.modelcontextprotocol/clientCapabilities": {"elicitation": {}}}

def call_tool(send, name, args, answer, max_rounds=3):
    req = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
           "params": {"name": name, "arguments": args, "_meta": META}}
    return send(req)["result"]
```

```python tests
import json

class Server:
    """A stub server: asks to confirm closing a ticket, then completes. Records every request."""
    def __init__(self, rounds=1, state="opaque-7f3a", always_ask=False):
        self.seen, self.rounds, self.state, self.always_ask = [], rounds, state, always_ask
    def __call__(self, req):
        self.seen.append(json.loads(json.dumps(req)))
        p = req["params"]
        n = len(self.seen)
        if self.always_ask or n <= self.rounds:
            res = {"resultType": "input_required",
                   "inputRequests": {f"confirm_{n}": {"method": "elicitation/create",
                       "params": {"mode": "form", "message": "Close T-1044?",
                                  "requestedSchema": {"type": "object", "properties": {"ok": {"type": "boolean"}}}}}}}
            if self.state:
                res["requestState"] = f"{self.state}-{n}"
            return {"jsonrpc": "2.0", "id": req["id"], "result": res}
        return {"jsonrpc": "2.0", "id": req["id"], "result": {"resultType": "complete",
                "content": [{"type": "text", "text": "T-1044 closed"}], "isError": False}}

def yes(key, request):
    return {"action": "accept", "content": {"ok": True}}

def go(server, **kw):
    try:
        return get("call_tool")(server, "close_ticket", {"ticket_id": "T-1044"}, yes, **kw)
    except Fail:
        raise
    except RuntimeError:
        raise
    except Exception as e:
        raise Fail(f"call_tool() raised {type(e).__name__}: {e}")

def test_completes():
    """One round of input, then the final result"""
    s = Server()
    r = go(s)
    if len(s.seen) != 2:
        raise Fail(f"Expected 2 requests (the call, then the retry), got {len(s.seen)}.")
    expect(r.get("content", [{}])[0].get("text"), "T-1044 closed", "Return the complete result.")

def test_retry_shape():
    """The retry repeats the call, with inputResponses, the echoed requestState and a new id"""
    s = Server()
    go(s)
    first, retry = s.seen[0], s.seen[1]
    if retry["id"] == first["id"]:
        raise Fail("The retry is a new request: give it a new JSON-RPC id.")
    p = retry["params"]
    expect((p.get("name"), p.get("arguments")), ("close_ticket", {"ticket_id": "T-1044"}), "Send the same tool name and arguments again.")
    expect(p.get("inputResponses"), {"confirm_1": {"action": "accept", "content": {"ok": True}}}, "inputResponses has one answer per key of inputRequests.")
    expect(p.get("requestState"), "opaque-7f3a-1", "Echo requestState back exactly as the server sent it.")
    if "_meta" not in p:
        raise Fail("Every request, the retry too, carries _meta: the server keeps no state between them.")

def test_no_state():
    """No requestState from the server means none in the retry"""
    s = Server(state=None)
    go(s)
    if "requestState" in s.seen[1]["params"]:
        raise Fail("The server sent no requestState, so the retry must not include one.")

def test_two_rounds():
    """Each round uses only the latest input requests"""
    s = Server(rounds=2)
    go(s)
    expect(len(s.seen), 3)
    expect(sorted(s.seen[2]["params"]["inputResponses"]), ["confirm_2"], "Answer the input requests of the latest round only.")
    expect(s.seen[2]["params"]["requestState"], "opaque-7f3a-2")

def test_gives_up():
    """A server that keeps asking is cut off at max_rounds"""
    s = Server(always_ask=True)
    try:
        go(s, max_rounds=3)
    except RuntimeError:
        expect(len(s.seen), 3, f"With max_rounds=3, send at most 3 requests, not {len(s.seen)}.")
        return
    raise Fail("A server that never completes should end in RuntimeError after max_rounds.")
```

```python solution
META = {"io.modelcontextprotocol/protocolVersion": "2026-07-28",
        "io.modelcontextprotocol/clientCapabilities": {"elicitation": {}}}

def call_tool(send, name, args, answer, max_rounds=3):
    params = {"name": name, "arguments": args, "_meta": META}
    for n in range(1, max_rounds + 1):
        resp = send({"jsonrpc": "2.0", "id": n, "method": "tools/call", "params": params})
        if "error" in resp:
            raise RuntimeError(resp["error"].get("message", "error"))
        result = resp["result"]
        if result.get("resultType", "complete") == "complete":
            return result
        params = {"name": name, "arguments": args, "_meta": META,
                  "inputResponses": {k: answer(k, r) for k, r in result.get("inputRequests", {}).items()}}
        if "requestState" in result:
            params["requestState"] = result["requestState"]
    raise RuntimeError(f"no complete result after {max_rounds} requests")
```

```python wrong
# expect: give it a new JSON-RPC id
META = {"io.modelcontextprotocol/protocolVersion": "2026-07-28",
        "io.modelcontextprotocol/clientCapabilities": {"elicitation": {}}}

def call_tool(send, name, args, answer, max_rounds=3):
    params = {"name": name, "arguments": args, "_meta": META}
    for n in range(max_rounds):
        resp = send({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": params})
        result = resp["result"]
        if result["resultType"] == "complete":
            return result
        params = dict(params, inputResponses={k: answer(k, r) for k, r in result["inputRequests"].items()})
        if "requestState" in result:
            params["requestState"] = result["requestState"]
    raise RuntimeError("gave up")
```

```python wrong
# expect: Answer the input requests of the latest round only.
META = {"io.modelcontextprotocol/protocolVersion": "2026-07-28",
        "io.modelcontextprotocol/clientCapabilities": {"elicitation": {}}}

def call_tool(send, name, args, answer, max_rounds=3):
    params = {"name": name, "arguments": args, "_meta": META, "inputResponses": {}}
    for n in range(1, max_rounds + 1):
        resp = send({"jsonrpc": "2.0", "id": n, "method": "tools/call", "params": params})
        result = resp["result"]
        if result["resultType"] == "complete":
            return result
        for k, r in result["inputRequests"].items():
            params["inputResponses"][k] = answer(k, r)
        if "requestState" in result:
            params["requestState"] = result["requestState"]
    raise RuntimeError("gave up")
```
