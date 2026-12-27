---
title: "Code: Dispatch's words in the OpenAI Agents SDK"
after: "**Our loop, in the SDK's words.**"
timeout: 8
---
Fill `MAPPING`, a dict from a Dispatch term to the name the OpenAI Agents SDK uses, then write `translate(terms)`,
which returns the SDK names for a list of terms, in order. A term with no mapping must raise `KeyError` naming it:
a port should not guess.

| Dispatch term (the key) | What it means in Dispatch |
|---|---|
| `"run"` | run one task to the end |
| `"tool"` | a function the model may call |
| `"approval flag"` | the marker that a tool needs a person's yes |
| `"pending approvals"` | what the run hands back when it is waiting for a yes |
| `"a no"` | resuming with a refusal |
| `"turn limit"` | the cap on model calls |
| `"final answer"` | the text the run ends with |
| `"trace"` | the record of the run |

Use the SDK's own identifiers, as in the lesson: `Runner.run_sync`, `function_tool`, `needs_approval`,
`result.interruptions`, `state.reject`, `max_turns`, `final_output`, `tracing`.

```python starter
MAPPING = {}

def translate(terms):
    return []
```

```python tests
WANT = {
    "run": ("Runner.run_sync", "Runner.run"),
    "tool": ("function_tool",),
    "approval flag": ("needs_approval",),
    "pending approvals": ("result.interruptions", "interruptions"),
    "a no": ("state.reject", "reject"),
    "turn limit": ("max_turns",),
    "final answer": ("final_output", "result.final_output"),
    "trace": ("tracing",),
}

def test_mapping():
    """Every term has the SDK's identifier"""
    m = get("MAPPING")
    for term, ok in WANT.items():
        if term not in m:
            raise Fail(f"MAPPING has no entry for {term!r}.")
        if m[term] not in ok:
            raise Fail(f"MAPPING[{term!r}] is {m[term]!r}; the SDK's name is one of {list(ok)}.")

def test_translate():
    """translate keeps the order"""
    expect_call("translate", (["tool", "turn limit"],), ["function_tool", "max_turns"])
    expect_call("translate", ([],), [])

def test_unknown():
    """An unknown term raises KeyError, it is not guessed"""
    expect_raises("translate", (["handoff"],), KeyError, "A term with no mapping must raise KeyError.")
```

```python solution
MAPPING = {
    "run": "Runner.run_sync",
    "tool": "function_tool",
    "approval flag": "needs_approval",
    "pending approvals": "result.interruptions",
    "a no": "state.reject",
    "turn limit": "max_turns",
    "final answer": "final_output",
    "trace": "tracing",
}

def translate(terms):
    out = []
    for t in terms:
        if t not in MAPPING:
            raise KeyError(f"no mapping for {t!r}")
        out.append(MAPPING[t])
    return out
```

```python wrong
# expect: the SDK's name is one of
MAPPING = {
    "run": "Runner.run_sync",
    "tool": "function_tool",
    "approval flag": "needs_approval",
    "pending approvals": "result.interruptions",
    "a no": "state.reject",
    "turn limit": "max_iterations",
    "final answer": "final_output",
    "trace": "tracing",
}

def translate(terms):
    return [MAPPING[t] for t in terms]
```

```python wrong
# expect: must raise KeyError
MAPPING = {
    "run": "Runner.run_sync",
    "tool": "function_tool",
    "approval flag": "needs_approval",
    "pending approvals": "result.interruptions",
    "a no": "state.reject",
    "turn limit": "max_turns",
    "final answer": "final_output",
    "trace": "tracing",
}

def translate(terms):
    return [MAPPING.get(t, t) for t in terms]
```
