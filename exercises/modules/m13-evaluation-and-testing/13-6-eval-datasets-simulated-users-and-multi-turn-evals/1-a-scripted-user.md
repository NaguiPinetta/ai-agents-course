---
title: "Code: talk to a scripted user"
after: "**A multi-turn case needs someone to answer.**"
timeout: 8
---
A multi-turn eval needs someone to answer the agent. Write `converse(agent, user, first, max_rounds=4)`.
`agent.reply(history)` returns the agent's message for a history (a list of `{"role", "text"}`); `user.reply(agent_text)`
returns the user's next message, or `None` when the user has nothing more to say. Start with the user's `first`
message. Each round: the agent answers, then the user answers. Stop when the user returns `None` (the goal was
reached) or after `max_rounds` rounds. Return `(history, stop)` where `stop` is `"user_done"` or `"max_rounds"`.

```python starter
def converse(agent, user, first, max_rounds=4):
    history = [{"role": "user", "text": first}]
    # your code here
    return history, "max_rounds"
```

```python tests
class Agent:
    def reply(self, history):
        return f"agent turn {len(history)}"

class User:
    def __init__(self, lines):
        self.lines = list(lines)
    def reply(self, agent_text):
        return self.lines.pop(0) if self.lines else None

def test_user_finishes():
    """The conversation ends when the scripted user has no more lines"""
    h, stop = get("converse")(Agent(), User(["my id is T-1042"]), "I was charged twice")
    expect(stop, "user_done")
    expect([m["role"] for m in h], ["user", "agent", "user", "agent"])
    expect(h[2]["text"], "my id is T-1042")

def test_cut_at_max_rounds():
    """A user who never stops is cut at max_rounds"""
    h, stop = get("converse")(Agent(), User(["a", "b", "c", "d", "e", "f"]), "hi", max_rounds=3)
    expect(stop, "max_rounds")
    expect(len([m for m in h if m["role"] == "agent"]), 3, "Three rounds means the agent answers three times.")

def test_agent_sees_history():
    """The agent gets the whole history so far"""
    h, _ = get("converse")(Agent(), User([]), "hi")
    expect(h[1]["text"], "agent turn 1")
```

```python solution
def converse(agent, user, first, max_rounds=4):
    history = [{"role": "user", "text": first}]
    for _ in range(max_rounds):
        a = agent.reply(list(history))
        history.append({"role": "agent", "text": a})
        u = user.reply(a)
        if u is None:
            return history, "user_done"
        history.append({"role": "user", "text": u})
    return history, "max_rounds"
```

```python wrong
# expect: Three rounds means
def converse(agent, user, first, max_rounds=4):
    history = [{"role": "user", "text": first}]
    for _ in range(max_rounds - 1):
        a = agent.reply(list(history))
        history.append({"role": "agent", "text": a})
        u = user.reply(a)
        if u is None:
            return history, "user_done"
        history.append({"role": "user", "text": u})
    return history, "max_rounds"
```
