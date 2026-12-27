---
title: "Code: modern or legacy?"
after: "**Meeting older servers.**"
timeout: 8
---
A client that speaks both eras sends `server/discover` first and reads the answer. Write `classify(response, prefs)`.
`response` is the parsed JSON-RPC response to that probe, or `None` if the server did not answer in time. `prefs`
is the client's versions, best first. Return a pair:

- a result: `("modern", v)`, where `v` is the first of `prefs` that is in `result["supportedVersions"]`;
- error `-32022`: also modern; pick `v` from `error["data"]["supported"]` the same way;
- in both cases, if no version is shared, return `("no-shared-version", None)`;
- any other error, or no answer: `("legacy", None)`, so the client falls back to `initialize`.

```python starter
def classify(response, prefs):
    if response is None:
        return ("legacy", None)
    return ("modern", prefs[0])
```

```python tests
PREFS = ["2026-07-28", "2025-11-25"]

def c(resp, prefs=PREFS):
    try:
        return tuple(get("classify")(resp, prefs))
    except Fail:
        raise
    except Exception as e:
        raise Fail(f"classify() raised {type(e).__name__}: {e}")

def test_modern():
    """A DiscoverResult means modern, with the best shared version"""
    r = {"jsonrpc": "2.0", "id": 1, "result": {"resultType": "complete", "supportedVersions": ["2026-07-28"], "capabilities": {}}}
    expect(c(r), ("modern", "2026-07-28"))
    expect(c(r, ["2027-01-01", "2026-07-28"]), ("modern", "2026-07-28"), "Walk prefs in order and take the first one the server supports.")

def test_version_error():
    """-32022 still means a modern server; retry with a shared version"""
    r = {"jsonrpc": "2.0", "id": 1, "error": {"code": -32022, "message": "Unsupported protocol version",
         "data": {"supported": ["2025-11-25", "2026-12-01"], "requested": "2026-07-28"}}}
    expect(c(r), ("modern", "2025-11-25"), "A -32022 error comes from a modern server: never fall back to initialize on it.")

def test_no_shared():
    """No version in common"""
    r = {"jsonrpc": "2.0", "id": 1, "result": {"resultType": "complete", "supportedVersions": ["2027-03-01"], "capabilities": {}}}
    expect(c(r), ("no-shared-version", None))

def test_legacy_any_error():
    """Any other error code means legacy, not only -32601"""
    for code in (-32601, -32602, -32600, -32000):
        r = {"jsonrpc": "2.0", "id": 1, "error": {"code": code, "message": "Server not initialized"}}
        expect(c(r), ("legacy", None), f"Error {code}: legacy servers answer unknown requests with many codes; do not key the fallback to one code.")

def test_silence():
    """No answer means legacy"""
    expect(c(None), ("legacy", None))
```

```python solution
def classify(response, prefs):
    if response is None:
        return ("legacy", None)
    if "result" in response:
        offered = response["result"].get("supportedVersions", [])
    elif response.get("error", {}).get("code") == -32022:
        offered = response["error"].get("data", {}).get("supported", [])
    else:
        return ("legacy", None)
    for v in prefs:
        if v in offered:
            return ("modern", v)
    return ("no-shared-version", None)
```

```python wrong
# expect: Error -32602: legacy servers answer unknown requests with many codes
def classify(response, prefs):
    if response is None:
        return ("legacy", None)
    if response.get("error", {}).get("code") == -32601:
        return ("legacy", None)
    if "result" in response:
        offered = response["result"].get("supportedVersions", [])
    else:
        offered = response.get("error", {}).get("data", {}).get("supported", [])
    for v in prefs:
        if v in offered:
            return ("modern", v)
    return ("no-shared-version", None)
```

```python wrong
# expect: never fall back to initialize on it
def classify(response, prefs):
    if response is None or "error" in response:
        return ("legacy", None)
    for v in prefs:
        if v in response["result"].get("supportedVersions", []):
            return ("modern", v)
    return ("no-shared-version", None)
```
