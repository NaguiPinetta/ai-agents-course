---
title: "Code: an executor that never sends twice"
after: "**The outbox.**"
timeout: 8
---
Write `execute(call, tools, effects, outbox)`. `call` is `{"id", "name", "args"}`. `tools` maps a tool name to a
function that takes the arguments as keyword arguments. `effects` is the set of tool names that change the outside
world (send an email, charge a card). `outbox` is an object with `has(call_id)`, `get(call_id)` and
`put(call_id, entry)`. Return a dict `{"call_id", "content", "is_error", "skipped"}`.

1. If `outbox.has(call["id"])`, do not call the tool. Return the recorded content (the entry's `"content"`), with
   `skipped` True and `is_error` False.
2. An unknown tool, or a tool that raises, gives `is_error` True, `skipped` False and content that starts with
   `"error: "`. Nothing is recorded, so a later retry may run.
3. Otherwise call the tool and return its text with `skipped` False. If the tool is in `effects`, record
   `{"name", "args", "content"}` with `outbox.put(call["id"], ...)` straight after the tool returns, before the
   function returns. Read-only tools are never recorded.

```python starter
def execute(call, tools, effects, outbox):
    # your code here
    return {"call_id": call["id"], "content": "", "is_error": False, "skipped": False}
```

```python tests
class Outbox:
    """A fake outbox: a dict, and a log of what happened to it"""
    def __init__(self, log):
        self.data, self.log = {}, log
    def has(self, call_id):
        return call_id in self.data
    def get(self, call_id):
        return self.data[call_id]
    def put(self, call_id, entry):
        self.log.append(("put", call_id))
        self.data[call_id] = entry

def setup():
    log = []
    sent = []
    def send_reply(ticket_id, body):
        log.append(("send", ticket_id))
        sent.append(ticket_id)
        return f"reply sent for {ticket_id}"
    def lookup(ticket_id):
        log.append(("read", ticket_id))
        return f"ticket {ticket_id}"
    def broken(**kw):
        log.append(("broken", ""))
        raise RuntimeError("mail server down")
    tools = {"send_reply": send_reply, "lookup": lookup, "broken_send": broken}
    return tools, {"send_reply", "broken_send"}, Outbox(log), log, sent

def call(cid, name, **args):
    return {"id": cid, "name": name, "args": args}

def run(c, tools, effects, box):
    try:
        return get("execute")(c, tools, effects, box)
    except Fail:
        raise
    except Exception as e:
        raise Fail(f"execute() raised {type(e).__name__}: {e}")

def test_runs_and_records():
    """A send runs once and is recorded under its call id"""
    tools, effects, box, log, sent = setup()
    r = run(call("c1", "send_reply", ticket_id="T-1", body="hi"), tools, effects, box)
    expect((r["content"], r["is_error"], r["skipped"]), ("reply sent for T-1", False, False))
    expect(r["call_id"], "c1")
    expect(box.data.get("c1", {}).get("content"), "reply sent for T-1", "Record the result under the call id.")
    expect((box.data["c1"].get("name"), box.data["c1"].get("args")), ("send_reply", {"ticket_id": "T-1", "body": "hi"}))

def test_second_time_is_skipped():
    """The same call id again does not run the tool"""
    tools, effects, box, log, sent = setup()
    c = call("c1", "send_reply", ticket_id="T-1", body="hi")
    run(c, tools, effects, box)
    r = run(c, tools, effects, box)
    expect(sent, ["T-1"], "The tool ran twice. A call id that is in the outbox must be skipped.")
    expect((r["skipped"], r["content"], r["is_error"]), (True, "reply sent for T-1", False), "A skipped call returns the recorded result.")

def test_record_comes_right_after_the_effect():
    """The outbox entry is written straight after the send, before returning"""
    tools, effects, box, log, sent = setup()
    run(call("c1", "send_reply", ticket_id="T-1", body="hi"), tools, effects, box)
    expect(log, [("send", "T-1"), ("put", "c1")], "Record the call right after the tool returns: a crash between the send and the record is the one that sends twice.")

def test_reads_are_not_recorded():
    """A read-only tool runs every time and leaves no record"""
    tools, effects, box, log, sent = setup()
    c = call("r1", "lookup", ticket_id="T-1")
    run(c, tools, effects, box)
    run(c, tools, effects, box)
    expect(log, [("read", "T-1"), ("read", "T-1")], "Reads are cheap and safe to repeat; do not put them in the outbox.")
    expect(box.data, {}, "Nothing should be recorded for a read.")

def test_errors_are_results_and_retry_runs():
    """An unknown tool or a failing send is an error result, not recorded, so a retry can run"""
    tools, effects, box, log, sent = setup()
    r = run(call("x1", "nope"), tools, effects, box)
    expect((r["is_error"], r["skipped"], r["content"].startswith("error: ")), (True, False, True))
    r = run(call("b1", "broken_send"), tools, effects, box)
    expect((r["is_error"], r["content"].startswith("error: ")), (True, True), "A tool that raises becomes an error result.")
    expect(box.data, {}, "A failed send did not happen, so it must not be recorded.")
    r = run(call("b1", "broken_send"), tools, effects, box)
    expect(log.count(("broken", "")), 2, "The failed call must be allowed to run again.")

def test_different_ids_are_different_calls():
    """Two sends with different call ids both run"""
    tools, effects, box, log, sent = setup()
    run(call("c1", "send_reply", ticket_id="T-1", body="a"), tools, effects, box)
    run(call("c2", "send_reply", ticket_id="T-2", body="b"), tools, effects, box)
    expect(sent, ["T-1", "T-2"])
```

```python solution
def execute(call, tools, effects, outbox):
    cid = call["id"]
    if outbox.has(cid):
        return {"call_id": cid, "content": outbox.get(cid)["content"], "is_error": False, "skipped": True}
    fn = tools.get(call["name"])
    if fn is None:
        return {"call_id": cid, "content": f"error: no tool named {call['name']!r}", "is_error": True, "skipped": False}
    try:
        content = str(fn(**call["args"]))
    except Exception as e:
        return {"call_id": cid, "content": f"error: {e}", "is_error": True, "skipped": False}
    if call["name"] in effects:
        outbox.put(cid, {"name": call["name"], "args": call["args"], "content": content})
    return {"call_id": cid, "content": content, "is_error": False, "skipped": False}
```

```python wrong
# expect: Record the call right after the tool returns
def execute(call, tools, effects, outbox):
    cid = call["id"]
    if outbox.has(cid):
        return {"call_id": cid, "content": outbox.get(cid)["content"], "is_error": False, "skipped": True}
    fn = tools.get(call["name"])
    if fn is None:
        return {"call_id": cid, "content": f"error: no tool named {call['name']!r}", "is_error": True, "skipped": False}
    if call["name"] in effects:
        outbox.put(cid, {"name": call["name"], "args": call["args"], "content": ""})
    try:
        content = str(fn(**call["args"]))
    except Exception as e:
        return {"call_id": cid, "content": f"error: {e}", "is_error": True, "skipped": False}
    return {"call_id": cid, "content": content, "is_error": False, "skipped": False}
```

```python wrong
# expect: The tool ran twice.
def execute(call, tools, effects, outbox):
    cid = call["id"]
    fn = tools.get(call["name"])
    if fn is None:
        return {"call_id": cid, "content": f"error: no tool named {call['name']!r}", "is_error": True, "skipped": False}
    try:
        content = str(fn(**call["args"]))
    except Exception as e:
        return {"call_id": cid, "content": f"error: {e}", "is_error": True, "skipped": False}
    if call["name"] in effects:
        outbox.put(cid, {"name": call["name"], "args": call["args"], "content": content})
    return {"call_id": cid, "content": content, "is_error": False, "skipped": False}
```
