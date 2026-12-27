---
title: "Code: the loop in the browser"
after: "**Two limits from line one.**"
timeout: 8
---
Write `run(model, task, tools, needs_approval, approve, max_turns)`. `model.complete(messages)` returns a dict
`{"text": str, "calls": [{"id", "name", "args"}], "stop": "tool_use" | "end_turn" | "max_tokens"}`. `tools` maps a
name to a function that takes the args as keywords. Return `(stop, answer, turns)`, where `stop` is `"done"`,
`"max_turns"` or `"max_tokens"`. Append the model's turn as `{"role": "assistant", "turn": turn}` and one
`{"role": "tool", "call_id", "content", "is_error"}` per call. Unknown tools and exceptions become error results;
a denied approval becomes a normal result containing "denied".

```python starter
def run(model, task, tools, needs_approval, approve, max_turns=8):
    messages = [{"role": "user", "content": task}]
    # your loop here
    return ("max_turns", "", 0)
```

```python tests
class Script:
    """A stub model: returns scripted turns, records what it was sent."""
    def __init__(self, turns, repeat=False):
        self.turns, self.repeat, self.seen = turns, repeat, []
    def complete(self, messages):
        self.seen.append([dict(m) for m in messages])
        i = len(self.seen) - 1
        if i >= len(self.turns):
            if not self.repeat:
                raise AssertionError("the model was called again after the run should have ended")
            i = len(self.turns) - 1
        return self.turns[i]

def call(cid, name, **args):
    return {"id": cid, "name": name, "args": args}

def answer(text):
    return {"text": text, "calls": [], "stop": "end_turn"}

def tools_turn(*calls):
    return {"text": "", "calls": list(calls), "stop": "tool_use"}

LOG = []
def lookup(ticket_id):
    LOG.append(("lookup", ticket_id)); return f"{ticket_id} is open"
def send(ticket_id, body):
    LOG.append(("send", ticket_id)); return "sent"
TOOLS = {"lookup": lookup, "send": send}

def go(*a, **k):
    try:
        return get("run")(*a, **k)
    except Fail:
        raise
    except Exception as e:
        raise Fail(f"run() raised {type(e).__name__}: {e}")

def results(model, turn_index):
    if turn_index >= len(model.seen):
        raise Fail("After running the tools, call the model again with their results in the conversation.")
    r = [m for m in model.seen[turn_index] if m.get("role") == "tool"]
    if not r:
        raise Fail("Append one {'role': 'tool', ...} message per call before calling the model again.")
    return r

def test_answer():
    """A turn with no tool calls ends the run with 'done' and the text"""
    m = Script([answer("All good.")])
    got = go(m, "hi", TOOLS, set(), lambda n, a: True)
    expect(tuple(got), ("done", "All good.", 1))

def test_two_calls():
    """Every call in a turn runs, in order, and each result carries its call id"""
    LOG.clear()
    m = Script([tools_turn(call("c1", "lookup", ticket_id="T-1"), call("c2", "lookup", ticket_id="T-2")), answer("ok")])
    go(m, "hi", TOOLS, set(), lambda n, a: True)
    expect(LOG, [("lookup", "T-1"), ("lookup", "T-2")], "Loop over every call in turn['calls'], not only the first.")
    r = results(m, 1)
    expect([x["call_id"] for x in r], ["c1", "c2"], "Each tool message needs the call_id of the call it answers.")
    if "T-1 is open" not in r[0]["content"]:
        raise Fail("The tool's return value should be the content of its result.")

def test_unknown_tool():
    """An unknown tool becomes an error result, and the run goes on"""
    m = Script([tools_turn(call("c1", "delete_all")), answer("sorry")])
    got = go(m, "hi", TOOLS, set(), lambda n, a: True)
    r = results(m, 1)
    if not r[0]["is_error"]:
        raise Fail("Send an unknown tool back as a result with is_error True instead of raising.")
    expect(got[0], "done")

def test_tool_raises():
    """A tool that raises becomes an error result"""
    m = Script([tools_turn(call("c1", "lookup")), answer("retrying")])
    go(m, "hi", TOOLS, set(), lambda n, a: True)
    r = results(m, 1)
    if not r[0]["is_error"]:
        raise Fail("Catch exceptions from the tool (here: a missing argument) and send them back with is_error True.")

def test_denied():
    """A denied call does not run, and the model gets a normal result saying so"""
    LOG.clear()
    asked = []
    m = Script([tools_turn(call("c1", "send", ticket_id="T-1", body="hi")), answer("Here is a draft instead.")])
    got = go(m, "hi", TOOLS, {"send"}, lambda n, a: asked.append(n) or False)
    expect(asked, ["send"], "Ask approve(name, args) before a tool in needs_approval runs.")
    expect(LOG, [], "A denied tool must not run.")
    r = results(m, 1)
    if r[0]["is_error"] or "denied" not in r[0]["content"].lower():
        raise Fail("A denial is a normal result (is_error False) whose content says it was denied.")
    expect(got[0], "done")

def test_max_turns():
    """A model that never stops is cut at max_turns"""
    m = Script([tools_turn(call("c1", "lookup", ticket_id="T-1"))], repeat=True)
    got = go(m, "hi", TOOLS, set(), lambda n, a: True, max_turns=3)
    expect(len(m.seen), 3, f"With max_turns=3 the model must be called exactly 3 times, not {len(m.seen)}.")
    expect(tuple(got[::2]), ("max_turns", 3))

def test_cut_off():
    """A reply cut off by the output limit stops the run without running its calls"""
    LOG.clear()
    m = Script([{"text": "", "calls": [call("c1", "send", ticket_id="T-1", body="Dear cust")], "stop": "max_tokens"}])
    got = go(m, "hi", TOOLS, set(), lambda n, a: True)
    expect(LOG, [], "Check the stop reason before running any call: a cut-off turn may hold a half-written call.")
    expect(got[0], "max_tokens")
```

```python solution
def run(model, task, tools, needs_approval, approve, max_turns=8):
    messages = [{"role": "user", "content": task}]
    for n in range(1, max_turns + 1):
        turn = model.complete(messages)
        messages.append({"role": "assistant", "turn": turn})
        if turn["stop"] == "max_tokens":
            return ("max_tokens", "", n)
        if not turn["calls"]:
            return ("done", turn["text"], n)
        for c in turn["calls"]:
            name, args = c["name"], c["args"]
            if name not in tools:
                content, err = f"error: no tool named {name}", True
            elif name in needs_approval and not approve(name, args):
                content, err = "denied: a person did not approve this action", False
            else:
                try:
                    content, err = str(tools[name](**args)), False
                except Exception as e:
                    content, err = f"error: {e}", True
            messages.append({"role": "tool", "call_id": c["id"], "content": content, "is_error": err})
    return ("max_turns", "", max_turns)
```

```python wrong
# expect: A denied tool must not run.
def run(model, task, tools, needs_approval, approve, max_turns=8):
    messages = [{"role": "user", "content": task}]
    for n in range(1, max_turns + 1):
        turn = model.complete(messages)
        messages.append({"role": "assistant", "turn": turn})
        if turn["stop"] == "max_tokens":
            return ("max_tokens", "", n)
        if not turn["calls"]:
            return ("done", turn["text"], n)
        for c in turn["calls"]:
            try:
                content, err = str(tools[c["name"]](**c["args"])), False
            except Exception as e:
                content, err = f"error: {e}", True
            if c["name"] in needs_approval and not approve(c["name"], c["args"]):
                content, err = "denied", False
            messages.append({"role": "tool", "call_id": c["id"], "content": content, "is_error": err})
    return ("max_turns", "", max_turns)
```

```python wrong
# expect: must be called exactly 3 times, not 4
def run(model, task, tools, needs_approval, approve, max_turns=8):
    messages = [{"role": "user", "content": task}]
    n = 0
    while n <= max_turns:
        n += 1
        turn = model.complete(messages)
        messages.append({"role": "assistant", "turn": turn})
        if turn["stop"] == "max_tokens":
            return ("max_tokens", "", n)
        if not turn["calls"]:
            return ("done", turn["text"], n)
        for c in turn["calls"]:
            name, args = c["name"], c["args"]
            if name not in tools:
                content, err = "error: unknown tool", True
            elif name in needs_approval and not approve(name, args):
                content, err = "denied", False
            else:
                try:
                    content, err = str(tools[name](**args)), False
                except Exception as e:
                    content, err = f"error: {e}", True
            messages.append({"role": "tool", "call_id": c["id"], "content": content, "is_error": err})
    return ("max_turns", "", n)
```
