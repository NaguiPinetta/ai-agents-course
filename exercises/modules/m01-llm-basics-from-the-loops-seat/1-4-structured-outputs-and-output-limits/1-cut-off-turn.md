---
title: "Code: what to do with a cut-off turn"
after: "**What to do with a cut-off turn.**"
timeout: 8
---
Write `after_turn(stop, max_tokens, ceiling)`. It returns a pair `(action, value)`:

- `"tool_use"`: `("run_tools", max_tokens)`; `"end_turn"`: `("done", max_tokens)`;
- `"max_tokens"` below the ceiling: `("retry", new_limit)`, where the new limit is double the old one but never
  above `ceiling`; at the ceiling: `("stop", "max_tokens")`;
- `"model_context_window_exceeded"`: `("stop", "context_full")` (a higher output limit cannot help);
- anything else (for example `"refusal"`): `("stop", stop)`.

```python starter
def after_turn(stop, max_tokens, ceiling):
    if stop == "tool_use":
        return ("run_tools", max_tokens)
    return ("done", max_tokens)
```

```python tests
def test_normal():
    """Tool calls run; a finished answer is done"""
    expect_call("after_turn", ["tool_use", 1024, 8192], ("run_tools", 1024))
    expect_call("after_turn", ["end_turn", 1024, 8192], ("done", 1024))

def test_retry_doubles():
    """A cut-off turn below the ceiling is retried with double the limit"""
    expect_call("after_turn", ["max_tokens", 1024, 8192], ("retry", 2048))

def test_retry_capped():
    """The new limit never goes above the ceiling"""
    expect_call("after_turn", ["max_tokens", 6000, 8192], ("retry", 8192))

def test_stop_at_ceiling():
    """At the ceiling, the run stops and says why"""
    expect_call("after_turn", ["max_tokens", 8192, 8192], ("stop", "max_tokens"))

def test_window_full():
    """A full context window is not fixed by a higher output limit"""
    got = get("after_turn")("model_context_window_exceeded", 1024, 8192)
    if got != ("stop", "context_full"):
        raise Fail(f"A full window needs less context, not a higher output limit: expected ('stop', 'context_full'), got {got!r}")

def test_refusal():
    """Other stop reasons stop the run with their own name"""
    expect_call("after_turn", ["refusal", 1024, 8192], ("stop", "refusal"))
```

```python solution
def after_turn(stop, max_tokens, ceiling):
    if stop == "tool_use":
        return ("run_tools", max_tokens)
    if stop == "end_turn":
        return ("done", max_tokens)
    if stop == "max_tokens":
        if max_tokens < ceiling:
            return ("retry", min(max_tokens * 2, ceiling))
        return ("stop", "max_tokens")
    if stop == "model_context_window_exceeded":
        return ("stop", "context_full")
    return ("stop", stop)
```

```python wrong
# expect: A full window needs less context
def after_turn(stop, max_tokens, ceiling):
    if stop == "tool_use":
        return ("run_tools", max_tokens)
    if stop == "end_turn":
        return ("done", max_tokens)
    if stop in ("max_tokens", "model_context_window_exceeded"):
        if max_tokens < ceiling:
            return ("retry", min(max_tokens * 2, ceiling))
        return ("stop", "max_tokens")
    return ("stop", stop)
```

```python wrong
# expect: ('retry', 8192)
def after_turn(stop, max_tokens, ceiling):
    if stop == "tool_use":
        return ("run_tools", max_tokens)
    if stop == "end_turn":
        return ("done", max_tokens)
    if stop == "max_tokens":
        if max_tokens < ceiling:
            return ("retry", max_tokens * 2)
        return ("stop", "max_tokens")
    if stop == "model_context_window_exceeded":
        return ("stop", "context_full")
    return ("stop", stop)
```
