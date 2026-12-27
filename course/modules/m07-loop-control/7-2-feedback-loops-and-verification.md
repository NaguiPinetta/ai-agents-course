# Lesson 7.2 · Feedback loops and verification

**Covers:** why a tool result is weak feedback, checks that read the world back after an action, a gate that checks the model's claims before the loop accepts "done", how to feed a failed check back so the model can act on it, and what each check costs. **Does not cover:** a second model that grades the output ([Lesson 2.4](../m02-the-agentic-loop-by-hand/2-4-parallelization-and-evaluator-optimizer.md), [Lesson 10.3](../m10-agent-architectures/10-3-self-critique.md)), eval suites run in CI ([Module 13](../m13-evaluation-and-testing/README.md)), or checking an agent's work as its user, which the Working with AI agents course covers ([Lesson 11.1](https://github.com/NaguiPinetta/ai-agents-at-work-course/blob/main/course/modules/m11-trust-and-verification/11-1-why-looks-right-is-not-done.md), [Lesson 11.2](https://github.com/NaguiPinetta/ai-agents-at-work-course/blob/main/course/modules/m11-trust-and-verification/11-2-tests-by-default-test-first-and-the-breaking-test.md)).
**Builds on:** AI Engineering L29 (unit, regression and whole-flow tests, judged by deterministic rules first, then a model, then people). Here the same checks run inside the run, while the model can still use them.

## 1 · The idea

**A tool result says the tool ran.** It does not say the goal was met. Here is an `update_ticket` with a quiet bug: it ignores a status it does not recognise, and reports success anyway. The check after it reads the world back:

```python
def update_ticket(world, ticket_id, status):
    t = world["tickets"][ticket_id]
    if status in ("open", "pending", "closed"):      # a quiet bug: "Pending" is ignored, no error raised
        t["status"] = status
    return f"{ticket_id} updated"

def check_update(world, args):
    """Read the world back. Returns a problem, or None."""
    got = world["tickets"][args["ticket_id"]]["status"]
    if got != args["status"]:
        return f"status is {got!r}, not {args['status']!r}; valid values are open, pending, closed"
    return None
```

```text
T-1042 updated
[check passed]
T-1042 updated
[check failed: status is 'pending', not 'Pending'; valid values are open, pending, closed]
```

Without the check, the model reads "T-1042 updated" twice and tells the user both updates worked. With it, the second result carries the truth, and the model can call again with `pending`. That is a **feedback loop**: act, observe what really happened, adjust. The tool result alone only closed the loop on "did the code run".

As of December 2026, Anthropic's "Building effective agents" (December 2024) says agents must gain "ground truth" from the environment at each step: tool results and code execution. A verification check is how the harness makes sure the ground truth is in the result, instead of hoping the tool reported it honestly.

**Where checks go.** There are two natural places, and they catch different things:

| Place | Runs | Catches | Example in Dispatch |
|---|---|---|---|
| After an action | after each call of one tool | the action did not do what its result says | read the ticket back after `update_ticket`; look in the outbox after `send_reply` |
| Before "done" | when the model answers without tools | the answer claims something the run did not do | the answer says "sent", the outbox is empty |

A third place, before an action, is a guard, not a verification: it stops a bad call from happening. That is [Lesson 7.4](7-4-hooks.md).

**The done gate.** Models finish with confident summaries, and a summary can contradict the run. Dispatch's own cassette `2.2-denied` shows it: it was written for a person who says no, so its last answer says "the reply was not sent". Replay it with a person who says yes, and the reply goes out while the answer still says it did not. A gate compares claims with facts before the loop accepts the answer:

```python
def done_gate(answer, outbox, ticket_id):
    """Runs when the model says it is done. Returns the problems to send back (empty: accept)."""
    problems = []
    sent = any(o["ticket_id"] == ticket_id for o in outbox)
    if sent and "not sent" in answer.lower():
        problems.append("your answer says the reply was not sent, but it was sent")
    if not sent and "reply sent" in answer.lower():
        problems.append("your answer says a reply was sent, but the outbox is empty")
    if "within 5 business days" not in answer and "refund" in answer.lower():
        problems.append("a refund answer must state 'within 5 business days' (refund-policy)")
    return problems
```

If the list is empty, the loop returns `done`. If not, the loop sends the problems back as a user message ("Before you finish: ...") and calls the model again. String matching is crude, and that is fine here: it is cheap, it runs every time, and you can see exactly when it fires. For coding agents the same gate is "run the tests": the run is not done while they fail.

**Feeding a failure back.** A failed check is only useful if the model can act on it. Four rules:

- **Say what was checked and what was found.** "status is 'pending', not 'Pending'" beats "verification failed".
- **Say what would pass.** The valid values, the policy line, the failing test's name.
- **Keep it short.** A 3,000-line test log pushed into the conversation is paid for on every later turn. Send the failing lines and a pointer to the rest ([Lesson 3.3](../m03-agent-tools/3-3-tool-results-and-errors-that-help-the-model-recover.md)).
- **Bound the rounds.** A gate that fails forever is a loop with no exit. Allow one or two rounds, then stop with a reason such as `unverified`, and let a person look.

**Automatic check or a tool the model calls?** You can run checks in the harness after every action, or give the model a `run_checks` tool and tell it to call it. The harness version always runs, costs time on every call and cannot be skipped. The tool version is cheaper and more flexible, and the model will sometimes forget. Use the harness version for anything you would be embarrassed to ship wrong; offer the tool for checks that are expensive and only sometimes useful.

**Deterministic first.** L29's order holds inside a run too: rules a program can check come first, because they are cheap and never disagree with themselves. A second model as judge ([Lesson 2.4](../m02-the-agentic-loop-by-hand/2-4-parallelization-and-evaluator-optimizer.md)) comes after, for what rules cannot see, such as tone. People come last.

## 2 · Why it matters

- **"Looks done" is a common agent failure.** A confident summary hides an update that never happened. Reading the world back is the only way to know.
- **The model fixes what it can see.** Feedback inside the run turns a wrong answer into one extra turn instead of a ticket someone reopens next week.
- **Checks you can test.** A check is ordinary code with a world and arguments as input, so you unit-test it like any other function.
- **Every check has a price.** Time, tokens and sometimes a whole test suite per action. Choose where each one runs on purpose.

## 3 · In Dispatch

Dispatch has no verification yet; the loop trusts every result. This lesson adds no new file to the check: the Code card builds the after-action check, and the on-computer step below shows why a done gate is needed. In [Lesson 7.4](7-4-hooks.md) checks like these become `after_tool` and `stop` hooks, which is where they live in `loop_v3.py`. When a later module gives Dispatch a sandboxed repo, the same pattern runs the repo's tests after every edit.

## 4 · Try it

The Code card in this lesson runs in your browser, and it is this lesson's check. This part runs on your computer and takes about 10 minutes.

1. Replay the denied cassette twice with your 2.2 loop, once with a no and once with a yes, and compare the outbox with the answer:

```bash
cd ~/dispatch
python3 - <<'EOF'
from dispatch.cassette import ReplayModel
from dispatch.tools import toolbox
from dispatch.world import World
from dispatch.loop import run

for yes in (False, True):
    world = World()
    model = ReplayModel("cassettes/2.2-denied.json")
    res = run(model, model.task, toolbox(world), lambda name, args: yes)
    says_unsent = "not sent" in res.answer.lower()
    print(f"approved={yes}: outbox={len(world.outbox)} answer says not sent={says_unsent}")
EOF
```

2. Write `done_gate` from this lesson into a scratch file, and call it with each run's answer and outbox.
3. For your own agent, list two claims its final answers make that code could check against the world.

**What you should see:** (1) `approved=False: outbox=0 answer says not sent=True`, then `approved=True: outbox=1 answer says not sent=True`. The second line is a wrong answer your loop accepted as `done`. (2) The gate returns no problems for the first run and "your answer says the reply was not sent, but it was sent" for the second. (3) Two claims, such as "the ticket is closed" or "the tests pass", each with the read that would prove it.

## 5 · Check yourself

1. A tool returns "updated". What does that prove? **That the tool ran and said so, not that the world changed as intended.**
2. What does a check after an action catch that a check before it cannot? **An action that ran but did not do what its result claims.**
3. What does a done gate compare? **The claims in the final answer with what the run actually did.**
4. Why bound the number of gate rounds? **A check that keeps failing would loop forever; after one or two rounds, stop with a reason.**
5. Harness-run check or a tool the model calls: which one cannot be skipped? **The harness-run check.**

## 6 · Use it at work

Pick the one action of your agent at work whose silent failure would hurt most. Write the check that reads the world back after it, and the claim a done gate should test. Record both in section 7 of your [harness document](../../kit/harness-document.md), in the verification table of the [hook and recovery map](../../kit/hook-and-recovery-map.md), marked decided, guess (?) or open. If you have no agent yet, do it for Dispatch's `send_reply`.

<details>

<summary>Sources and further reading</summary>

- Anthropic, Building effective agents (2024-12-19): https://www.anthropic.com/engineering/building-effective-agents (agents gain "ground truth" from the environment at each step; checked 2026-12-14).
- Working with AI agents course, Module 11 Trust and verification (checking an agent's work as its user): https://github.com/NaguiPinetta/ai-agents-at-work-course.
- roadmap.sh, AI Agents roadmap: node names "Feedback loops" and "Feedback loop and verification" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

When a tool says "updated", what do you actually know? You know the code ran, and that it said "updated". You don't know the ticket changed.

Here's a tool with a quiet bug. It only accepts lowercase statuses. Give it "Pending" with a capital P, and it does nothing, and still says "updated". The model reads that, believes it, and tells the user it worked.

So after the action, read the world back. Look up the ticket. Is the status what the call asked for? If not, add that to the result: status is still pending, not capital Pending, and here are the valid values. Now the model has the truth, and it fixes the call on the next turn.

That's a feedback loop. Act, observe what really happened, adjust. The tool result alone only told you the code ran.

[ pause ]

There are two places for checks. After an action, to catch an action that didn't do what it says. And before you accept "done", to catch an answer that claims something the run didn't do.

Dispatch has a perfect example. One of its recorded runs was written for a person who says no to sending a reply. So the final answer says: the reply was not sent. Replay it with a person who says yes, and the reply goes out, and the answer still says it wasn't. Your loop accepted that as done.

A done gate catches it. When the model answers, compare its claims with the facts: the outbox, the ticket, the trace. If they disagree, send the problems back, and let the model try again.

[ pause ]

How you send it back matters. Say what you checked, and what you found. Say what would pass. Keep it short: a huge test log gets paid for on every later turn. And bound the rounds. A gate that fails forever is a loop with no exit. One or two rounds, then stop, and let a person look.

You can also give the model a tool to run checks itself. That's cheaper, and the model will sometimes forget. Anything you'd be embarrassed to ship wrong, check in the harness, every time.

And check with rules first. They're cheap and they never disagree with themselves. A judge model comes after, for what rules can't see.

Next: middleware, the place in your harness where checks like these, and much more, wrap every model call and every tool call.

</details>
