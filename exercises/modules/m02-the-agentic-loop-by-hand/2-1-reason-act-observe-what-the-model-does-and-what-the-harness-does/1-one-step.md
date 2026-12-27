---
title: "Code: one step, with the harness in charge"
after: "**The model's words are not facts.**"
timeout: 8
---
Write `step(model, messages, tools, allowed)`: one reason, act, observe step. Call `model.complete(messages)`
exactly once. It returns `{"text": str, "calls": [{"id", "name", "args"}]}`. Append the turn to `messages` as
`{"role": "assistant", "turn": turn}`. Then, for each call, decide in code: a name not in `allowed` does not run,
even if `tools` has it (an error result whose content contains "not allowed"); a name not in `tools` is an error
result; otherwise run `tools[name](**args)`. Each result is `{"role": "tool", "call_id", "content", "is_error"}`,
appended to `messages`. Return the list of results (empty when the model asked for nothing).

```python starter
def step(model, messages, tools, allowed):
    turn = model.complete(messages)
    # act and observe here
    return []
```

```python tests
class Stub:
    """A stub model that returns one scripted turn and records how often it was called."""
    def __init__(self, turn):
        self.turn, self.calls = turn, 0
    def complete(self, messages):
        self.calls += 1
        if self.calls > 1:
            raise AssertionError("one step calls the model once")
        return self.turn

RAN = []
def lookup(ticket_id):
    RAN.append("lookup"); return f"{ticket_id}: open"
def send(ticket_id, body):
    RAN.append("send"); return "sent"
TOOLS = {"lookup": lookup, "send": send}

def go(turn, allowed=("lookup",)):
    RAN.clear()
    m = Stub(turn)
    msgs = [{"role": "user", "content": "help with T-1"}]
    try:
        out = get("step")(m, msgs, TOOLS, set(allowed))
    except Fail:
        raise
    except Exception as e:
        raise Fail(f"step() raised {type(e).__name__}: {e}")
    return m, msgs, out

def test_runs_allowed():
    """An allowed call runs and its result carries the call id"""
    m, msgs, out = go({"text": "", "calls": [{"id": "c1", "name": "lookup", "args": {"ticket_id": "T-1"}}]})
    expect(RAN, ["lookup"], "Run the tool with tools[name](**args).")
    if len(out) != 1 or out[0]["call_id"] != "c1" or "T-1: open" not in out[0]["content"] or out[0]["is_error"]:
        raise Fail("Return one result per call: call_id of the call, the tool's return value as content, is_error False.")
    if msgs[1].get("role") != "assistant" or msgs[-1].get("role") != "tool":
        raise Fail("Append the assistant turn, then the tool results, to messages.")

def test_not_allowed():
    """A tool the model may not use does not run, even if it exists"""
    m, msgs, out = go({"text": "Sending now.", "calls": [{"id": "c1", "name": "send", "args": {"ticket_id": "T-1", "body": "hi"}}]})
    expect(RAN, [], "A tool outside allowed must not run: the harness decides, not the model.")
    if not out or not out[0]["is_error"] or "not allowed" not in out[0]["content"]:
        raise Fail("Answer a call outside allowed with an error result that says it is not allowed.")

def test_unknown():
    """A tool that does not exist becomes an error result"""
    m, msgs, out = go({"text": "", "calls": [{"id": "c9", "name": "refund", "args": {}}]}, allowed=("lookup", "refund"))
    if not out or not out[0]["is_error"] or out[0]["call_id"] != "c9":
        raise Fail("A name that is not in tools is an error result with its call_id, not a crash.")

def test_claims_are_not_actions():
    """A turn that only claims an action runs nothing"""
    m, msgs, out = go({"text": "I have sent the reply to the customer.", "calls": []})
    expect(RAN, [], "Nothing runs when the model asks for no tool, whatever its text says.")
    expect(out, [], "Return an empty list when the model asked for nothing.")
    expect(m.calls, 1)
```

```python solution
def step(model, messages, tools, allowed):
    turn = model.complete(messages)
    messages.append({"role": "assistant", "turn": turn})
    results = []
    for c in turn["calls"]:
        name = c["name"]
        if name not in allowed:
            content, err = f"error: the tool {name} is not allowed in this run", True
        elif name not in tools:
            content, err = f"error: no tool named {name}", True
        else:
            try:
                content, err = str(tools[name](**c["args"])), False
            except Exception as e:
                content, err = f"error: {e}", True
        r = {"role": "tool", "call_id": c["id"], "content": content, "is_error": err}
        messages.append(r)
        results.append(r)
    return results
```

```python wrong
# expect: A tool outside allowed must not run
def step(model, messages, tools, allowed):
    turn = model.complete(messages)
    messages.append({"role": "assistant", "turn": turn})
    results = []
    for c in turn["calls"]:
        if c["name"] in tools:
            content, err = str(tools[c["name"]](**c["args"])), False
        else:
            content, err = "error: no such tool", True
        r = {"role": "tool", "call_id": c["id"], "content": content, "is_error": err}
        messages.append(r)
        results.append(r)
    return results
```
