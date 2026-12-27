---
title: "Code: a stub model that checks what it is sent"
after: "**Integration tests with a cassette.**"
timeout: 8
---
An integration test of a loop needs a model that returns scripted turns and notices when the loop sent something
wrong. Write the class `Stub(steps)`. Each step is `{"turn": {...}, "expect": {...}}`; `expect` is optional and may
hold `"tool_result_contains": text`. `complete(messages)` returns the next step's `turn`. Before it does, if the step
has that expectation, the last message must be a `{"role": "tool"}` message whose `content` contains the text
(ignoring case); if not, append one sentence to `self.problems`. Raise `Exhausted` when the loop asks for more
turns than there are steps. Keep `self.calls`, the number of times `complete` ran.

```python starter
class Exhausted(Exception):
    pass

class Stub:
    def __init__(self, steps):
        self.steps = steps
        self.problems = []
        self.calls = 0

    def complete(self, messages):
        # your code here
        return {}
```

```python tests
def mini_loop(model, task):
    """A tiny loop to test the stub against: one tool, 'lookup'."""
    messages = [{"role": "user", "content": task}]
    for _ in range(5):
        turn = model.complete(messages)
        if not turn["calls"]:
            return turn["text"]
        for c in turn["calls"]:
            messages.append({"role": "tool", "call_id": c["id"], "content": "T-1 is open"})
    return "gave up"

STEPS = [
    {"turn": {"text": "", "calls": [{"id": "c1", "name": "lookup", "args": {}}]}},
    {"turn": {"text": "It is open.", "calls": []}, "expect": {"tool_result_contains": "is open"}},
]

def test_replays_in_order():
    """Returns the scripted turns in order and counts the calls"""
    s = get("Stub")(STEPS)
    expect(mini_loop(s, "status?"), "It is open.")
    expect(s.calls, 2)
    expect(s.problems, [])

def test_notices_a_wrong_request():
    """Records a problem when the loop did not send the expected tool result"""
    s = get("Stub")([STEPS[0], {"turn": {"text": "done", "calls": []}, "expect": {"tool_result_contains": "closed"}}])
    mini_loop(s, "status?")
    if len(s.problems) != 1:
        raise Fail("Add exactly one sentence to self.problems when the last tool message lacks the expected text.")

def test_first_step_has_no_tool_result():
    """An expectation on a step with no tool message before it is a problem, not a crash"""
    s = get("Stub")([{"turn": {"text": "x", "calls": []}, "expect": {"tool_result_contains": "a"}}])
    s.complete([{"role": "user", "content": "hi"}])
    expect(len(s.problems), 1)

def test_exhausted():
    """Raises Exhausted when the loop asks for more turns than the script has"""
    s = get("Stub")(STEPS[:1])
    s.complete([{"role": "user", "content": "x"}])
    try:
        s.complete([{"role": "user", "content": "x"}])
    except Exception as e:
        if type(e).__name__ != "Exhausted":
            raise Fail(f"Raise Exhausted, not {type(e).__name__}.")
        return
    raise Fail("Raise Exhausted when the loop asks for more turns than the script has.")
```

```python solution
class Exhausted(Exception):
    pass

class Stub:
    def __init__(self, steps):
        self.steps = steps
        self.problems = []
        self.calls = 0

    def complete(self, messages):
        i = self.calls
        self.calls += 1
        if i >= len(self.steps):
            raise Exhausted(f"the script has {len(self.steps)} turns; the loop asked for turn {i + 1}")
        step = self.steps[i]
        want = (step.get("expect") or {}).get("tool_result_contains")
        if want is not None:
            last = messages[-1] if messages else {}
            if last.get("role") != "tool" or want.lower() not in str(last.get("content", "")).lower():
                self.problems.append(f"before turn {i + 1}: the last message should be a tool result containing {want!r}")
        return step["turn"]
```

```python wrong
# expect: Add exactly one sentence
class Exhausted(Exception):
    pass

class Stub:
    def __init__(self, steps):
        self.steps = steps
        self.problems = []
        self.calls = 0

    def complete(self, messages):
        i = self.calls
        self.calls += 1
        if i >= len(self.steps):
            raise Exhausted("out of turns")
        return self.steps[i]["turn"]
```
