---
title: "Code: a critique loop that stops on the check"
after: "**Who gets the last word.**"
timeout: 8
---
Write `critique_loop(draft_fn, critic, check, task, max_rounds=3)`.

- `draft_fn(task, feedback)` returns a draft (`feedback` is `None` in round 1).
- `check(draft)` is an external check, such as a test or a validator. It returns `{"ok": bool, "failures": [text, ...]}`.
- `critic(draft)` is a model's opinion. It returns `{"approve": bool, "notes": text}`.

Each round: draft, then run the check. If the check passes, stop with `"pass"` **without calling the critic**: a
critic's opinion never overrules a passing check, and a critique costs a model call. If the check fails, call the
critic and build the feedback for the next draft: one line `check: <failure>` for every failure, then, only when
the critic does not approve, one line `critic: <notes>`, joined with `"\n"`. A critic that approves a draft the
check rejected changes nothing: the loop goes on. After `max_rounds` failed drafts, stop with `"max_rounds"`.
Return `{"stop": "pass" | "max_rounds", "draft": last draft, "rounds": n, "feedback": [the feedback strings given
to draft_fn after round 1]}`.

```python starter
def critique_loop(draft_fn, critic, check, task, max_rounds=3):
    draft = draft_fn(task, None)
    return {"stop": "pass", "draft": draft, "rounds": 1, "feedback": []}
```

```python tests
class Drafts:
    def __init__(self):
        self.fb = []
    def __call__(self, task, feedback):
        self.fb.append(feedback)
        return f"draft {len(self.fb)}"

def call(*a, **k):
    try:
        return get("critique_loop")(*a, **k)
    except Fail:
        raise
    except Exception as e:
        raise Fail(f"critique_loop() raised {type(e).__name__}: {e}")

def checker(passing_round):
    """The check passes from draft number `passing_round` on."""
    def c(draft):
        n = int(draft.split()[1])
        return {"ok": True, "failures": []} if n >= passing_round else {"ok": False, "failures": ["no 5 business days", "no ticket id"]}
    return c

class Critic:
    def __init__(self, approve, notes="too curt"):
        self.approve, self.notes, self.calls = approve, notes, 0
    def __call__(self, draft):
        self.calls += 1
        return {"approve": self.approve, "notes": self.notes}

def test_pass_needs_no_critic():
    """A draft that passes the check ends the loop, and the critic is never asked"""
    critic = Critic(False)
    out = call(Drafts(), critic, checker(1), "reply")
    expect((out["stop"], out["draft"], out["rounds"]), ("pass", "draft 1", 1))
    expect(critic.calls, 0, "Do not call the critic when the check passes: its opinion cannot overrule the check, and it costs a call.")

def test_feedback_comes_from_the_check():
    """Check failures feed the next draft, one line each, then the critic's notes"""
    d = Drafts()
    out = call(d, Critic(False, "too curt"), checker(2), "reply")
    expect(out["stop"], "pass")
    expect(d.fb[1], "check: no 5 business days\ncheck: no ticket id\ncritic: too curt",
           "Feedback: a 'check: ...' line per failure, then 'critic: ...' when the critic does not approve.")
    expect(out["feedback"], [d.fb[1]])

def test_critic_approval_does_not_stop_it():
    """A critic that approves a draft the check rejected changes nothing"""
    d = Drafts()
    out = call(d, Critic(True, "looks great"), checker(3), "reply")
    expect((out["stop"], out["rounds"]), ("pass", 3), "Keep going while the check fails, even when the critic is happy.")
    expect(d.fb[1], "check: no 5 business days\ncheck: no ticket id", "An approving critic adds no 'critic:' line.")

def test_max_rounds():
    """A check that never passes ends the loop with the last draft"""
    out = call(Drafts(), Critic(True), checker(99), "reply", max_rounds=3)
    expect((out["stop"], out["draft"], out["rounds"]), ("max_rounds", "draft 3", 3))
```

```python solution
def critique_loop(draft_fn, critic, check, task, max_rounds=3):
    feedback, history = None, []
    for rounds in range(1, max_rounds + 1):
        draft = draft_fn(task, feedback)
        verdict = check(draft)
        if verdict["ok"]:
            return {"stop": "pass", "draft": draft, "rounds": rounds, "feedback": history}
        opinion = critic(draft)
        lines = [f"check: {f}" for f in verdict["failures"]]
        if not opinion["approve"]:
            lines.append(f"critic: {opinion['notes']}")
        feedback = "\n".join(lines)
        history.append(feedback)
    return {"stop": "max_rounds", "draft": draft, "rounds": max_rounds, "feedback": history[:-1] if history else []}
```

```python wrong
# expect: Do not call the critic when the check passes
def critique_loop(draft_fn, critic, check, task, max_rounds=3):
    feedback, history = None, []
    for rounds in range(1, max_rounds + 1):
        draft = draft_fn(task, feedback)
        opinion = critic(draft)
        verdict = check(draft)
        if verdict["ok"]:
            return {"stop": "pass", "draft": draft, "rounds": rounds, "feedback": history}
        lines = [f"check: {f}" for f in verdict["failures"]]
        if not opinion["approve"]:
            lines.append(f"critic: {opinion['notes']}")
        feedback = "\n".join(lines)
        history.append(feedback)
    return {"stop": "max_rounds", "draft": draft, "rounds": max_rounds, "feedback": history[:-1]}
```

```python wrong
# expect: Keep going while the check fails, even when the critic is happy.
def critique_loop(draft_fn, critic, check, task, max_rounds=3):
    feedback, history = None, []
    for rounds in range(1, max_rounds + 1):
        draft = draft_fn(task, feedback)
        verdict = check(draft)
        if verdict["ok"]:
            return {"stop": "pass", "draft": draft, "rounds": rounds, "feedback": history}
        opinion = critic(draft)
        if opinion["approve"]:
            return {"stop": "pass", "draft": draft, "rounds": rounds, "feedback": history}
        lines = [f"check: {f}" for f in verdict["failures"]] + [f"critic: {opinion['notes']}"]
        feedback = "\n".join(lines)
        history.append(feedback)
    return {"stop": "max_rounds", "draft": draft, "rounds": max_rounds, "feedback": history[:-1]}
```
