---
title: "Code: a loop that listens to a person"
after: "**Check between steps, not inside them.**"
timeout: 8
---
Write `run(model, state, tools, inbox, max_turns=8)`. `state` is a dict `{"messages": [...], "turns": int,
"status": str}` that you update in place and return. `model.complete(messages)` returns
`{"text": str, "calls": [{"id", "name", "args"}]}`. `tools` maps a name to a function. `inbox` is a list of
control messages from a person, which can grow while a tool runs: `{"type": "steer", "text": ...}`,
`{"type": "cancel"}` or `{"type": "pause"}`.

1. Before every model call, take every message out of `inbox`, oldest first. `steer` appends
   `{"role": "user", "content": "Guidance from a person: " + text}`. `cancel` sets status `"cancelled"` and
   `pause` sets `"paused"`; both return at once, without calling the model.
2. Call the model, add 1 to `turns`, append `{"role": "assistant", "turn": turn}`. No calls: status `"done"`,
   `state["answer"] = text`, return.
3. Run the calls in order, appending `{"role": "tool", "call_id", "content", "is_error": False}` for each. If a
   `cancel` is waiting in `inbox` before a call, do not run it: its result is `"cancelled: the person stopped the
   run before this call"` with `is_error` True. Every call still gets a result.
4. Stop with status `"max_turns"` when `turns` reaches `max_turns`. Calling `run` again on a paused state resumes it
   (set status `"running"` first).

```python starter
def run(model, state, tools, inbox, max_turns=8):
    state["status"] = "running"
    return state
```

```python tests
class Script:
    def __init__(self, turns):
        self.turns, self.seen = turns, []
    def complete(self, messages):
        self.seen.append([dict(m) for m in messages])
        if len(self.seen) > len(self.turns):
            raise Fail("The model was called after the run should have stopped.")
        return self.turns[len(self.seen) - 1]

def call(cid, name, **args):
    return {"id": cid, "name": name, "args": args}

def tools_turn(*calls):
    return {"text": "", "calls": list(calls)}

def answer(t):
    return {"text": t, "calls": []}

def new_state(task="Fix the refund bug"):
    return {"messages": [{"role": "user", "content": task}], "turns": 0, "status": "new"}

def go(*a, **k):
    try:
        return get("run")(*a, **k)
    except Fail:
        raise
    except Exception as e:
        raise Fail(f"run() raised {type(e).__name__}: {e}")

def test_plain():
    """With an empty inbox the loop runs to the end"""
    ran = []
    m = Script([tools_turn(call("c1", "test")), answer("fixed")])
    s = go(m, new_state(), {"test": lambda: ran.append(1) or "2 passed"}, [])
    expect((s["status"], s["turns"], s.get("answer")), ("done", 2, "fixed"))

def test_steer_mid_run():
    """Guidance sent while a tool runs reaches the next model call, after the tool results"""
    inbox = []
    def test():
        inbox.append({"type": "steer", "text": "Only touch refunds.py"})
        return "1 failed"
    m = Script([tools_turn(call("c1", "test")), answer("ok")])
    go(m, new_state(), {"test": test}, inbox)
    if len(m.seen) < 2:
        raise Fail("After the tool, call the model again.")
    last = m.seen[1][-1]
    expect((last.get("role"), last.get("content")), ("user", "Guidance from a person: Only touch refunds.py"),
           "Append the guidance as the newest user message, after the tool results.")
    expect(inbox, [], "Take the messages out of the inbox once you have handled them.")

def test_cancel_between_calls():
    """A cancel stops the next call from running; it still gets a result"""
    inbox, ran = [], []
    def edit(path):
        ran.append(path)
        if path == "a.py":
            inbox.append({"type": "cancel"})
        return "edited"
    m = Script([tools_turn(call("c1", "edit", path="a.py"), call("c2", "edit", path="b.py")), answer("never")])
    s = go(m, new_state(), {"edit": edit}, inbox)
    expect(ran, ["a.py"], "b.py must not run after a cancel arrived.")
    r = [x for x in s["messages"] if x.get("role") == "tool"]
    expect([x["call_id"] for x in r], ["c1", "c2"], "Every call still needs a result, so the conversation stays valid.")
    expect((r[1]["is_error"], r[1]["content"].startswith("cancelled")), (True, True))
    expect((s["status"], len(m.seen)), ("cancelled", 1), "After a cancel, stop: no more model calls.")

def test_cancel_before_start():
    """A cancel already in the inbox means the model is never called"""
    m = Script([answer("never")])
    s = go(m, new_state(), {}, [{"type": "cancel"}])
    expect((s["status"], len(m.seen)), ("cancelled", 0))

def test_pause_and_resume():
    """Pause stops between turns; run() on the same state picks up where it stopped"""
    inbox = []
    m = Script([tools_turn(call("c1", "test")), answer("done after resume")])
    s = go(m, new_state(), {"test": lambda: inbox.append({"type": "pause"}) or "ok"}, inbox)
    expect((s["status"], s["turns"], len(m.seen)), ("paused", 1, 1), "A pause takes effect before the next model call.")
    s = go(m, s, {"test": lambda: "ok"}, inbox)
    expect((s["status"], s["turns"]), ("done", 2), "Resume with the same state: turns keep counting.")
    users = [x for x in m.seen[1] if x.get("role") == "user"]
    expect(len(users), 1, "Resuming must not start the conversation again.")

def test_max_turns():
    """max_turns still holds"""
    m = Script([tools_turn(call("c1", "test"))] * 5)
    s = go(m, new_state(), {"test": lambda: "ok"}, [], max_turns=3)
    expect((s["status"], s["turns"]), ("max_turns", 3))
```

```python solution
def run(model, state, tools, inbox, max_turns=8):
    state["status"] = "running"
    msgs = state["messages"]
    while state["turns"] < max_turns:
        while inbox:
            m = inbox.pop(0)
            if m["type"] == "steer":
                msgs.append({"role": "user", "content": "Guidance from a person: " + m["text"]})
            elif m["type"] in ("cancel", "pause"):
                state["status"] = "cancelled" if m["type"] == "cancel" else "paused"
                return state
        turn = model.complete(msgs)
        state["turns"] += 1
        msgs.append({"role": "assistant", "turn": turn})
        if not turn["calls"]:
            state["status"], state["answer"] = "done", turn["text"]
            return state
        cancelled = False
        for c in turn["calls"]:
            cancelled = cancelled or any(m["type"] == "cancel" for m in inbox)
            if cancelled:
                content, err = "cancelled: the person stopped the run before this call", True
            else:
                content, err = str(tools[c["name"]](**c["args"])), False
            msgs.append({"role": "tool", "call_id": c["id"], "content": content, "is_error": err})
        if cancelled:
            inbox.clear()
            state["status"] = "cancelled"
            return state
    state["status"] = "max_turns"
    return state
```

```python wrong
# expect: b.py must not run after a cancel arrived.
def run(model, state, tools, inbox, max_turns=8):
    state["status"] = "running"
    msgs = state["messages"]
    while state["turns"] < max_turns:
        while inbox:
            m = inbox.pop(0)
            if m["type"] == "steer":
                msgs.append({"role": "user", "content": "Guidance from a person: " + m["text"]})
            else:
                state["status"] = "cancelled" if m["type"] == "cancel" else "paused"
                return state
        turn = model.complete(msgs)
        state["turns"] += 1
        msgs.append({"role": "assistant", "turn": turn})
        if not turn["calls"]:
            state["status"], state["answer"] = "done", turn["text"]
            return state
        for c in turn["calls"]:
            msgs.append({"role": "tool", "call_id": c["id"], "content": str(tools[c["name"]](**c["args"])), "is_error": False})
    state["status"] = "max_turns"
    return state
```

```python wrong
# expect: Resuming must not start the conversation again.
def run(model, state, tools, inbox, max_turns=8):
    state["status"] = "running"
    msgs = state["messages"]
    if state["turns"]:
        msgs.append({"role": "user", "content": msgs[0]["content"]})
    while state["turns"] < max_turns:
        while inbox:
            m = inbox.pop(0)
            if m["type"] == "steer":
                msgs.append({"role": "user", "content": "Guidance from a person: " + m["text"]})
            elif m["type"] in ("cancel", "pause"):
                state["status"] = "cancelled" if m["type"] == "cancel" else "paused"
                return state
        turn = model.complete(msgs)
        state["turns"] += 1
        msgs.append({"role": "assistant", "turn": turn})
        if not turn["calls"]:
            state["status"], state["answer"] = "done", turn["text"]
            return state
        cancelled = False
        for c in turn["calls"]:
            cancelled = cancelled or any(m["type"] == "cancel" for m in inbox)
            if cancelled:
                content, err = "cancelled: the person stopped the run before this call", True
            else:
                content, err = str(tools[c["name"]](**c["args"])), False
            msgs.append({"role": "tool", "call_id": c["id"], "content": content, "is_error": err})
        if cancelled:
            inbox.clear()
            state["status"] = "cancelled"
            return state
    state["status"] = "max_turns"
    return state
```
