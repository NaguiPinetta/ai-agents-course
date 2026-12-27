---
title: "Code: an evaluator-optimizer loop that stops"
after: "**The stopping rule.**"
timeout: 8
---
Write `refine(generate, evaluate, task, max_rounds=3)`. `generate(task, feedback)` returns a draft (`feedback` is
None the first time). `evaluate(draft)` returns `{"pass": bool, "feedback": str}`. Loop: generate, evaluate; pass
the evaluator's feedback to the next `generate`. Stop with the first rule that holds and return
`(reason, draft, rounds)`, where `rounds` counts `generate` calls:
`"pass"` when the evaluator passes the draft; `"stuck"` when the feedback is the same as the round before (no
progress); `"max_rounds"` when `max_rounds` drafts have failed.

```python starter
def refine(generate, evaluate, task, max_rounds=3):
    draft = generate(task, None)
    return ("pass", draft, 1)
```

```python tests
class Gen:
    def __init__(self, limit=10):
        self.feedback, self.limit = [], limit
    def __call__(self, task, feedback):
        self.feedback.append(feedback)
        if len(self.feedback) > self.limit:
            raise AssertionError("generate was called too many times: the loop needs a stopping rule")
        return f"draft {len(self.feedback)}"

def judge(verdicts):
    it = iter(verdicts)
    return lambda draft: next(it)

def go(gen, ev, **k):
    try:
        return tuple(get("refine")(gen, ev, "reply to T-1042", **k))
    except Fail:
        raise
    except StopIteration:
        raise Fail("evaluate was called more often than expected: stop as soon as a rule holds.")
    except Exception as e:
        raise Fail(f"refine() raised {type(e).__name__}: {e}")

def test_pass_second_round():
    """Feedback reaches the next draft, and a pass stops the loop"""
    g = Gen()
    out = go(g, judge([{"pass": False, "feedback": "mention 5 business days"}, {"pass": True, "feedback": ""}]))
    expect(out, ("pass", "draft 2", 2))
    expect(g.feedback, [None, "mention 5 business days"], "Pass the evaluator's feedback to the next generate call.")

def test_max_rounds():
    """The loop stops after max_rounds failed drafts"""
    g = Gen()
    v = [{"pass": False, "feedback": f"issue {i}"} for i in range(10)]
    expect(go(g, judge(v), max_rounds=3), ("max_rounds", "draft 3", 3), "After max_rounds failed drafts, stop with 'max_rounds'.")

def test_stuck():
    """The same feedback twice means no progress"""
    g = Gen()
    v = [{"pass": False, "feedback": "too long"}, {"pass": False, "feedback": "too long"}, {"pass": True, "feedback": ""}]
    expect(go(g, judge(v), max_rounds=5), ("stuck", "draft 2", 2), "When the feedback repeats, stop with 'stuck'.")

def test_first_pass():
    """A first draft that passes is returned at once"""
    expect(go(Gen(), judge([{"pass": True, "feedback": ""}])), ("pass", "draft 1", 1))
```

```python solution
def refine(generate, evaluate, task, max_rounds=3):
    feedback, last = None, None
    for rounds in range(1, max_rounds + 1):
        draft = generate(task, feedback)
        verdict = evaluate(draft)
        if verdict["pass"]:
            return ("pass", draft, rounds)
        feedback = verdict["feedback"]
        if feedback == last:
            return ("stuck", draft, rounds)
        last = feedback
    return ("max_rounds", draft, max_rounds)
```

```python wrong
# expect: Pass the evaluator's feedback to the next generate call.
def refine(generate, evaluate, task, max_rounds=3):
    last = None
    for rounds in range(1, max_rounds + 1):
        draft = generate(task, None)
        verdict = evaluate(draft)
        if verdict["pass"]:
            return ("pass", draft, rounds)
        if verdict["feedback"] == last:
            return ("stuck", draft, rounds)
        last = verdict["feedback"]
    return ("max_rounds", draft, max_rounds)
```

```python wrong
# expect: When the feedback repeats, stop with 'stuck'.
def refine(generate, evaluate, task, max_rounds=3):
    feedback = None
    for rounds in range(1, max_rounds + 1):
        draft = generate(task, feedback)
        verdict = evaluate(draft)
        if verdict["pass"]:
            return ("pass", draft, rounds)
        feedback = verdict["feedback"]
    return ("max_rounds", draft, max_rounds)
```
