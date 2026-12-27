---
title: "Code: a stateless replay function"
after: "**A stateless replay.**"
timeout: 8
---
Write `replay_by_history(script)`. `script` is a list of model answers (any values). It returns a function
`replay(messages)`. `messages` is the whole conversation so far, a list of dicts with a `"role"`. The function
returns `script[i]`, where `i` is the number of messages whose role is `"assistant"`. It keeps no state of its own.
When `i` is past the end of the script it raises `IndexError` with a message that contains `ran out`.

```python starter
def replay_by_history(script):
    def replay(messages):
        return script[0]
    return replay
```

```python tests
SCRIPT = ["ask for the ticket", "ask for the docs", "final answer"]

def history(n):
    msgs = [{"role": "user", "content": "task"}]
    for k in range(n):
        msgs.append({"role": "assistant", "turn": k})
        msgs.append({"role": "tool", "call_id": f"c{k}", "content": "result"})
    return msgs

def test_steps():
    """Step i is the answer after i assistant messages"""
    r = get("replay_by_history")(SCRIPT)
    expect(r(history(0)), "ask for the ticket", "With no assistant message yet, return script[0].")
    expect(r(history(1)), "ask for the docs", "After one assistant message, return script[1].")
    expect(r(history(2)), "final answer", "After two, return script[2].")

def test_stateless():
    """The same history always gives the same answer"""
    r = get("replay_by_history")(SCRIPT)
    first = r(history(1))
    expect(r(history(1)), first, "Calling it twice with the same history must give the same answer: keep no counter.")
    expect(r(history(0)), "ask for the ticket", "Going back to a shorter history goes back to an earlier step.")

def test_runs_out():
    """Past the end it raises IndexError that says so"""
    r = get("replay_by_history")(["only"])
    try:
        r(history(1))
    except IndexError as e:
        expect("ran out" in str(e), True, "The IndexError message must contain 'ran out'.")
        return
    raise Fail("A history with more answers than the script has should raise IndexError.")
```

```python solution
def replay_by_history(script):
    def replay(messages):
        i = sum(1 for m in messages if m.get("role") == "assistant")
        if i >= len(script):
            raise IndexError(f"the script ran out: it has {len(script)} answers, the history asks for number {i + 1}")
        return script[i]
    return replay
```

```python wrong
# expect: keep no counter
def replay_by_history(script):
    state = {"i": 0}
    def replay(messages):
        i = state["i"]
        if i >= len(script):
            raise IndexError("the script ran out")
        state["i"] += 1
        return script[i]
    return replay
```

```python wrong
# expect: must contain 'ran out'
def replay_by_history(script):
    def replay(messages):
        i = sum(1 for m in messages if m.get("role") == "assistant")
        if i >= len(script):
            raise IndexError("no more answers")
        return script[i]
    return replay
```
