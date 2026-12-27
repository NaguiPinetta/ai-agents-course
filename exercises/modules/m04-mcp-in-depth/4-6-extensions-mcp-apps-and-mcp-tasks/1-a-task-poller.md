---
title: "Code: polling an MCP task"
after: "**Tasks: a handle instead of a wait.**"
timeout: 8
---
Write `run_tool(send, sleep, name, args, answer)`, a client for the Tasks extension. `send(method, params)` sends
one request and returns its `result` dict. `sleep(seconds)` waits. `answer(key, input_request)` answers one input
request. The rules:

- Opt in: the `tools/call` params carry `_meta` = `META`, whose client capabilities list the extension
  `io.modelcontextprotocol/tasks` (already written for you).
- A result with `resultType` `"complete"` is the answer: return it.
- A result with `resultType` `"task"` is a handle. Until the status is terminal: sleep `pollIntervalMs / 1000`
  seconds, then `send("tasks/get", {"taskId": ...})`.
- On status `"input_required"`, send `tasks/update` with the `taskId` and one answer per key of `inputRequests`,
  then keep polling.
- `"completed"`: return the task's `result`. `"failed"` or `"cancelled"`: raise `RuntimeError`.

```python starter
META = {"io.modelcontextprotocol/protocolVersion": "2026-07-28",
        "io.modelcontextprotocol/clientCapabilities": {"elicitation": {},
            "extensions": {"io.modelcontextprotocol/tasks": {}}}}

def run_tool(send, sleep, name, args, answer):
    return send("tools/call", {"name": name, "arguments": args, "_meta": META})
```

```python tests
class Server:
    """A stub server: export_tickets becomes a task that works, asks for input, then ends as `final`."""
    def __init__(self, final="completed", ask=True, as_task=True):
        self.log, self.final, self.ask, self.as_task, self.polls = [], final, ask, as_task, 0
        self.answered = False
    def __call__(self, method, params):
        self.log.append((method, params))
        base = {"taskId": "task-9", "ttlMs": 600000, "pollIntervalMs": 2000}
        if method == "tools/call":
            if not self.as_task:
                return {"resultType": "complete", "content": [{"type": "text", "text": "3 tickets"}], "isError": False}
            return {"resultType": "task", "status": "working", **base}
        if method == "tasks/update":
            if params.get("taskId") != "task-9":
                raise AssertionError("tasks/update needs the taskId")
            self.answered = params.get("inputResponses")
            return {"resultType": "complete"}
        if method == "tasks/get":
            if params.get("taskId") != "task-9":
                raise AssertionError("tasks/get needs the taskId")
            self.polls += 1
            if self.polls == 1:
                return {"resultType": "complete", "status": "working", **base}
            if self.polls == 2 and self.ask:
                return {"resultType": "complete", "status": "input_required", **base,
                        "inputRequests": {"fmt": {"method": "elicitation/create", "params": {"mode": "form", "message": "CSV or JSON?",
                                          "requestedSchema": {"type": "object", "properties": {"fmt": {"type": "string"}}}}}}}
            if self.ask and not self.answered:
                return {"resultType": "complete", "status": "input_required", **base,
                        "inputRequests": {"fmt": {"method": "elicitation/create", "params": {"mode": "form", "message": "CSV or JSON?"}}}}
            if self.polls > 12:
                raise AssertionError("polled forever")
            end = {"resultType": "complete", "status": self.final, **base}
            if self.final == "completed":
                end["result"] = {"content": [{"type": "text", "text": "export ready"}], "isError": False}
            if self.final == "failed":
                end["error"] = {"code": -32603, "message": "export crashed"}
            return end
        raise AssertionError("unexpected method " + method)

SLEPT = []
def sleep(s):
    SLEPT.append(s)

def csv(key, req):
    return {"action": "accept", "content": {"fmt": "csv"}}

def go(server):
    SLEPT.clear()
    try:
        return get("run_tool")(server, sleep, "export_tickets", {"status": "open"}, csv)
    except (Fail, RuntimeError):
        raise
    except AssertionError as e:
        raise Fail(f"The stub server says: {e}.")
    except Exception as e:
        raise Fail(f"run_tool() raised {type(e).__name__}: {e}")

def test_opt_in():
    """The call declares the tasks extension"""
    s = Server()
    go(s)
    meta = s.log[0][1].get("_meta", {})
    ext = meta.get("io.modelcontextprotocol/clientCapabilities", {}).get("extensions", {})
    if "io.modelcontextprotocol/tasks" not in ext:
        raise Fail("Send META with the tools/call: a server must not return a task to a client that did not declare the extension.")

def test_plain():
    """A complete result comes straight back"""
    r = go(Server(as_task=False))
    expect(r.get("content", [{}])[0].get("text"), "3 tickets")

def test_completes():
    """A task is polled to completed, and its result returned"""
    s = Server()
    r = go(s)
    if not isinstance(r, dict) or r.get("content", [{}])[0].get("text") != "export ready":
        raise Fail(f"Return the completed task's result field, got {r!r}.")

def test_poll_interval():
    """Every poll waits pollIntervalMs"""
    s = Server()
    go(s)
    gets = sum(1 for m, _ in s.log if m == "tasks/get")
    if len(SLEPT) < gets or any(x != 2.0 for x in SLEPT):
        raise Fail(f"Sleep pollIntervalMs / 1000 seconds (2.0) before each tasks/get; slept {SLEPT} for {gets} polls.")

def test_input():
    """input_required is answered with tasks/update"""
    s = Server()
    go(s)
    expect(s.answered, {"fmt": {"action": "accept", "content": {"fmt": "csv"}}}, "Answer each key of inputRequests through tasks/update with inputResponses.")
    if any(m == "tools/call" for m, _ in s.log[1:]):
        raise Fail("Do not call the tool again: task input goes through tasks/update, not a retry.")

def test_failed():
    """A failed task raises RuntimeError"""
    try:
        go(Server(final="failed", ask=False))
    except RuntimeError:
        return
    raise Fail("A task that ends 'failed' should raise RuntimeError.")

def test_cancelled():
    """A cancelled task raises RuntimeError"""
    try:
        go(Server(final="cancelled", ask=False))
    except RuntimeError:
        return
    raise Fail("A task that ends 'cancelled' should raise RuntimeError: it is terminal.")
```

```python solution
META = {"io.modelcontextprotocol/protocolVersion": "2026-07-28",
        "io.modelcontextprotocol/clientCapabilities": {"elicitation": {},
            "extensions": {"io.modelcontextprotocol/tasks": {}}}}

def run_tool(send, sleep, name, args, answer):
    res = send("tools/call", {"name": name, "arguments": args, "_meta": META})
    if res.get("resultType", "complete") == "complete":
        return res
    task_id = res["taskId"]
    while True:
        if res["status"] == "completed":
            return res["result"]
        if res["status"] in ("failed", "cancelled"):
            raise RuntimeError(f"task {task_id} ended {res['status']}: {res.get('error')}")
        if res["status"] == "input_required" and res.get("inputRequests"):
            send("tasks/update", {"taskId": task_id,
                                  "inputResponses": {k: answer(k, r) for k, r in res["inputRequests"].items()}})
        sleep(res.get("pollIntervalMs", 1000) / 1000)
        res = send("tasks/get", {"taskId": task_id})
```

```python wrong
# expect: Do not call the tool again
META = {"io.modelcontextprotocol/protocolVersion": "2026-07-28",
        "io.modelcontextprotocol/clientCapabilities": {"elicitation": {},
            "extensions": {"io.modelcontextprotocol/tasks": {}}}}

def run_tool(send, sleep, name, args, answer):
    params = {"name": name, "arguments": args, "_meta": META}
    res = send("tools/call", params)
    if res["resultType"] == "complete":
        return res
    while True:
        if res["status"] == "completed":
            return res["result"]
        if res["status"] in ("failed", "cancelled"):
            raise RuntimeError(res["status"])
        if res["status"] == "input_required":
            params = dict(params, inputResponses={k: answer(k, r) for k, r in res["inputRequests"].items()})
            send("tools/call", params)
            send("tasks/update", {"taskId": res["taskId"], "inputResponses": params["inputResponses"]})
        sleep(res["pollIntervalMs"] / 1000)
        res = send("tasks/get", {"taskId": res["taskId"]})
```

```python wrong
# expect: it is terminal
META = {"io.modelcontextprotocol/protocolVersion": "2026-07-28",
        "io.modelcontextprotocol/clientCapabilities": {"elicitation": {},
            "extensions": {"io.modelcontextprotocol/tasks": {}}}}

def run_tool(send, sleep, name, args, answer):
    res = send("tools/call", {"name": name, "arguments": args, "_meta": META})
    if res["resultType"] == "complete":
        return res
    for _ in range(5):
        if res["status"] == "completed":
            return res["result"]
        if res["status"] == "failed":
            raise RuntimeError("failed")
        if res["status"] == "input_required":
            send("tasks/update", {"taskId": res["taskId"], "inputResponses": {k: answer(k, r) for k, r in res["inputRequests"].items()}})
        sleep(res["pollIntervalMs"] / 1000)
        res = send("tasks/get", {"taskId": res["taskId"]})
    return None
```
