---
title: "Code: a router with a safe default"
after: "**Routing.**"
timeout: 8
---
Write `route(model, ticket, handlers)`. Call `model("CLASSIFY: " + ticket)` once; it returns a label. Clean it
(strip spaces, lower case). If `handlers` has that label, call that handler with the ticket. If not, the ticket
goes to `handlers["human"]`: an unknown label must never crash or guess. Return `(label_used, handler_result)`,
where `label_used` is the key of the handler that ran.

```python starter
def route(model, ticket, handlers):
    label = model("CLASSIFY: " + ticket)
    return (label, handlers[label](ticket))
```

```python tests
class Stub:
    def __init__(self, label):
        self.label, self.prompts = label, []
    def __call__(self, prompt):
        self.prompts.append(prompt)
        if len(self.prompts) > 1:
            raise AssertionError("route() should classify once")
        return self.label

RAN = []
def handler(name):
    def h(ticket):
        RAN.append(name)
        return f"{name} handled {ticket}"
    return h
H = {k: handler(k) for k in ("refund", "technical", "general", "human")}

def go(label, ticket="T-1: charged twice"):
    RAN.clear()
    m = Stub(label)
    try:
        out = tuple(get("route")(m, ticket, H))
    except Fail:
        raise
    except Exception as e:
        raise Fail(f"route() raised {type(e).__name__}: {e}. An unknown label goes to handlers['human'].")
    if m.prompts != ["CLASSIFY: " + ticket]:
        raise Fail("Classify once, with 'CLASSIFY: ' + ticket.")
    return out

def test_known():
    """A known label runs its handler, and only that one"""
    expect(go("refund"), ("refund", "refund handled T-1: charged twice"))
    expect(RAN, ["refund"])

def test_clean():
    """Labels are cleaned before matching"""
    expect(go("  Technical\n")[0], "technical", "Strip spaces and lower-case the label before you look it up.")

def test_unknown():
    """An unknown label goes to a person"""
    expect(go("billing")[0], "human", "A label with no handler goes to handlers['human'].")
    expect(RAN, ["human"])

def test_chatty():
    """A chatty reply is not a label either"""
    expect(go("I think this is probably a refund.")[0], "human", "Only an exact label counts; anything else goes to a person.")
```

```python solution
def route(model, ticket, handlers):
    label = model("CLASSIFY: " + ticket).strip().lower()
    if label not in handlers:
        label = "human"
    return (label, handlers[label](ticket))
```

```python wrong
# expect: Only an exact label counts
def route(model, ticket, handlers):
    reply = model("CLASSIFY: " + ticket).strip().lower()
    for label in handlers:
        if label in reply:
            return (label, handlers[label](ticket))
    return ("human", handlers["human"](ticket))
```
