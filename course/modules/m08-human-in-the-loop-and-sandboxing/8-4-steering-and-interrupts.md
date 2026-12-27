# Lesson 8.4 · Steering and interrupts

**Covers:** the three things a person can do to a run that is already going (steer it with new guidance, cancel it, pause it and resume it later), an inbox the loop reads at safe points, what happens to tool calls a cancel catches, and approvals that wait for an answer without holding a process open. **Does not cover:** the policy that decides what needs a person ([Lesson 8.3](8-3-permissions-and-approvals.md)), checkpoints and resuming long runs after a crash ([Lesson 9.2](../m09-long-running-tasks/9-2-checkpoints-and-resume.md)), background agents ([Lesson 9.5](../m09-long-running-tasks/9-5-background-agents.md)), or resuming and forking sessions in a coding agent you use, covered in the Working with AI agents course ([Lesson 4.1](https://github.com/NaguiPinetta/ai-agents-at-work-course/blob/main/course/modules/m04-sessions-context-and-cost/4-1-manage-sessions-resume-fork-archive-and-delete.md)).
**Builds on:** AI Engineering L24 (an approval function that blocks on `input()` before a side effect) and Lesson 2.2 (the loop). Here the person stops being a blocking prompt and becomes a second source of messages the loop listens to.

## 1 · The idea

**A run is not a function call.** The approval gate of AI Engineering L24 calls `input()` and waits. That works at a terminal. At work, the person is in a chat thread, a review page or a meeting, and the run may take minutes. They want to do more than say yes or no: "not that file, the other one", "stop, that's the wrong customer", "carry on tomorrow". A harness that cannot hear them mid-run leaves two choices: wait for a bad run to finish, or kill the process and lose its state.

**Three controls.**

| Control | What the person means | When it takes effect | What the model sees | State after |
|---|---|---|---|---|
| Steer | "also consider this" | before the next model call | a new user message, marked as from a person | running |
| Cancel | "stop now" | before the next tool call or model call | nothing more; calls not yet run get a cancelled result | cancelled |
| Pause | "hold, I'll come back" | before the next model call | nothing, until resumed | paused, saved |

**An inbox, read at safe points.** The chat thread or review page writes control messages into a queue for the run. The loop does not get interrupted from outside; it checks the queue at points where stopping leaves everything consistent. A steer becomes a user message. A cancel or a pause ends the loop with that status. Because the loop checks, not the person, the same run code works for a terminal, a web page and a test with a stub.

**Check between steps, not inside them.** There are two safe points in every turn: before the model call, and before each tool call. Stopping inside a tool is the dangerous case: a write half done, an email half sent. If a tool must be stoppable (a long test run), give it its own deadline and run it in a sandbox with a snapshot ([Lesson 8.2](8-2-the-file-system-as-a-workspace.md)), so killing it is safe. A cancel that arrives while one tool of a turn runs lets that tool finish and stops the rest. Each call that did not run still gets a result, an error that says it was cancelled, so the conversation stays valid if someone resumes it later. The Code card builds this loop against a stub model.

**Steering is a user message.** Put the guidance at the end of the conversation, after the tool results of the last turn, labelled as coming from a person: `Guidance from a person: only change refunds.py`. Do not edit the system prompt mid-run. A changed prefix breaks the prompt cache ([Lesson 6.3](../m06-context-and-memory/6-3-prompt-caching-for-agents.md)) and loses the record of when the guidance arrived. Steering is not approval: guidance can change what the model asks for next, but every call still passes the policy.

**Pause and resume need state on disk.** A paused run is its state: the messages, the turn count, the budget spent, the decisions so far, and any call that is waiting. Write it as JSON, keyed by a run id, and the process can end. An approval that waits is the same thing. Instead of blocking, park the run with the call that needs an answer, and return:

```python
import json
from pathlib import Path

STATE = Path("run-42.json")

def park(state, call):
    """Instead of blocking on input(), save the run with the call that waits, and return."""
    state.update(status="waiting_approval", pending=call)
    STATE.write_text(json.dumps(state))

def answer(call_id, approved):
    """Called later, from a review page or a chat button, maybe in another process."""
    state = json.loads(STATE.read_text())
    if state.get("status") != "waiting_approval" or state["pending"]["id"] != call_id:
        raise ValueError(f"{call_id} is not waiting: answered already, or the run moved on")
    state.update(status="ready", decision={"call_id": call_id, "approved": approved})
    STATE.write_text(json.dumps(state))
```

Here the run parks on a reply, a person rejects it, and then the same button is clicked again from a stale tab:

```python
state = {"run_id": "run-42", "turns": 2, "status": "running",
         "messages": [{"role": "user", "content": "Reply to T-1042"}]}
park(state, {"id": "call_q3", "name": "send_reply", "args": {"ticket_id": "T-1042", "body": "..."}})
answer("call_q3", False)
print(json.loads(STATE.read_text())["decision"])
try:
    answer("call_q3", True)                 # a second click, or a stale tab
except ValueError as e:
    print(e)
# {'call_id': 'call_q3', 'approved': False}
# call_q3 is not waiting: answered already, or the run moved on
```

When the run resumes, it reads the decision, runs or rejects exactly that call, and goes on from the saved turn count.

**Resume must not repeat side effects.** Two things go wrong on resume. A second answer to the same question (a double click, a stale tab) must be refused, as above. And a call that ran just before a crash must not run again. Write "about to run call X" and "call X done" into the state around every side effect, and give the tool an idempotency key (the call id) so the receiving system ignores a repeat. Frameworks warn about the same thing: as of December 2026, Pydantic AI's docs say approved calls may run again on resume, and LangGraph restarts the interrupted node from its beginning, so code before `interrupt()` runs twice.

**The same idea in SDKs.** As of December 2026:

| Harness | Pause for a person | Resume |
|---|---|---|
| OpenAI Agents SDK | the run stops with `result.interruptions` | `state = result.to_state()`, `state.approve(...)` or `state.reject(...)`, then run again; `RunState` serialises to JSON |
| LangGraph | `interrupt()` in a node, with a checkpointer and a `thread_id` | `Command(resume=...)` |
| Pydantic AI | the run ends with `DeferredToolRequests` | pass `DeferredToolResults` with the message history |
| Claude Agent SDK | `ClaudeSDKClient` supports `interrupt()` | `resume=<session_id>`, or `fork_session` to branch |
| Mastra | `suspend()` in workflows; `tool-call-approval` in a stream | `resume()`, `approveToolCall` or `declineToolCall`; needs storage |

Whatever the framework, ask the same two questions: where does the paused state live, and what runs again on resume?

## 2 · Why it matters

- **People change their minds mid-run.** A run that can be steered or cancelled costs one message to fix; one that cannot costs a whole bad run.
- **Waiting must not hold a process.** Real approvals take hours. Parked state on disk survives restarts and costs nothing while it waits.
- **Safe points keep the record valid.** Stopping between steps, and answering every call, means a cancelled run can be read, audited and resumed.
- **Resume is where duplicates happen.** Idempotency keys and a refused second answer are what stop one email from going out twice.

## 3 · In Dispatch

Dispatch's loop answers approvals on the spot, through `approve()`. In this lesson you add an inbox to a copy of your v6 loop and watch a cancel land at a safe point. The Code card is the check for the pattern; Module 9 makes Dispatch resume from saved progress, and the parked approval above becomes part of that state.

## 4 · Try it

The Code card in this lesson runs in your browser, and it is this lesson's check. This part runs on your computer and takes about 15 minutes.

1. Copy your v6 loop to a new file:

```bash
cd ~/dispatch
cp dispatch/loop_v4.py dispatch/loop_v4_inbox.py
```

2. In `loop_v4_inbox.py`, add a parameter `inbox=None` to `run()` (use an empty list when it is `None`). At the top of each turn, before the model call, take every message out of `inbox`: a `cancel` sets `result.stop = "cancelled"` and returns; a `steer` appends `{"role": "user", "content": "Guidance from a person: " + text}`.
3. Run the rejected-reply cassette with an `approve` that also sends a cancel, as a person who says "no, and stop" would:

```bash
python3 -c "
from dispatch.cassette import ReplayModel
from dispatch.files_tool import toolbox_v4
from dispatch.policy import load_policy
from dispatch import loop_v4_inbox as loop
inbox = []
def approve(name, args):
    inbox.append({'type': 'cancel'})
    return False
m = ReplayModel('cassettes/8.3-rejected.json')
r = loop.run(m, m.task, toolbox_v4(), load_policy(), approve, inbox=inbox)
print(r.stop, m.calls)"
```

4. Write down where your agent at work could be told to stop today, and what would be left half done.

**What you should see:** (1) A new file; `loop_v4.py` is unchanged, so `python3 -m check 8.3` still passes. (2) About eight new lines. (3) `cancelled 2`: the model was called twice, and the third call never happened. (4) A short list; anything in it that sends or writes needs a safe point before it.

## 5 · Check yourself

1. Where are the safe points in a turn? **Before the model call and before each tool call.**
2. A cancel arrives while the first of two tool calls runs. What happens to the second? **It does not run; it gets an error result saying it was cancelled.**
3. Why add guidance as a user message instead of editing the system prompt? **Editing the prefix breaks the prompt cache and loses when the guidance arrived.**
4. What does a waiting approval save to disk? **The run's state with the pending call, so the process can end and resume when the person answers.**
5. How do you stop an approved email going out twice after a crash? **Record the call around the side effect and send the call id as an idempotency key.**

## 6 · Use it at work

Ask the people who use your agent at work how they stop a run today, and how long its approvals wait. Write the controls you will support (steer, cancel, pause), where the run's state is saved, and which tools need an idempotency key. Put it in section 4 of the [permission policy](../../kit/permission-policy.md) and section 8 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open. If you have no agent yet, fill it for Dispatch.

<details>

<summary>Sources and further reading</summary>

- OpenAI Agents SDK, Human-in-the-loop: https://openai.github.io/openai-agents-python/human_in_the_loop/ (`interruptions`, `RunState`, approve and reject; checked 2026-12-14).
- LangGraph, Interrupts: https://docs.langchain.com/oss/python/langgraph/interrupts (`interrupt()`, checkpointer, `Command(resume=...)`, the node restarts; checked 2026-12-14).
- Pydantic AI, Deferred tools: https://pydantic.dev/docs/ai/tools-toolsets/deferred-tools/ (`DeferredToolRequests`, approved calls may run again; checked 2026-12-14).
- Anthropic, Claude Agent SDK Python reference and sessions: https://code.claude.com/docs/en/agent-sdk/python and https://code.claude.com/docs/en/agent-sdk/sessions (`interrupt()`, `resume`, `fork_session`; checked 2026-12-14).
- Mastra, Suspend and resume, and Human-in-the-loop: https://mastra.ai/docs/workflows/suspend-and-resume and https://mastra.ai/docs/agents/human-in-the-loop (checked 2026-12-14).
- roadmap.sh, AI Agents roadmap: node names "Steering and interrupts" and "Human-in-the-loop" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

In AI Engineering, your approval gate called input and waited. Fine at a terminal. At work, the person is in a chat thread, or on a review page, or in a meeting. And they want to do more than say yes or no. "Not that file, the other one." "Stop, wrong customer." "Carry on tomorrow."

If your harness can't hear them mid-run, they have two options. Wait for a bad run to finish. Or kill the process, and lose everything.

[ pause ]

So give the run three controls. Steer: add guidance. Cancel: stop now. Pause: hold, and come back later.

The mechanism is simple. The chat or the review page writes control messages into an inbox for that run. The loop doesn't get interrupted from outside. It checks the inbox at safe points, where stopping leaves everything consistent.

There are two safe points in every turn. Before the model call, and before each tool call. Never in the middle of a tool. That's where you get half a file written, or half an email sent. If a tool has to be stoppable, a long test run say, give it its own deadline and a sandbox with a snapshot, so killing it is safe.

When a cancel lands between two tool calls, the first one finishes, the second one doesn't run. But it still gets a result: cancelled. Every call gets an answer, so the conversation stays valid if anyone resumes it.

[ pause ]

Steering is just a user message, at the end, after the last tool results, labelled as coming from a person. Don't edit the system prompt mid-run: you'd break the prompt cache and lose the record of when the guidance came. And guidance doesn't bypass anything. Every call still goes through the policy.

Pause and resume need state on disk. The messages, the turn count, the budget, the decisions, and any call that's waiting. An approval that takes three hours is exactly this: park the run with the pending call, end the process, and when the person clicks, load the state, record the answer, and go on.

Two things go wrong on resume. A second click on the same approval: refuse it. And a call that ran just before a crash: don't run it again. Record it around every side effect, and pass the call id as an idempotency key. Frameworks warn about this too: some rerun approved calls, or rerun the code before the pause, when they resume.

In Dispatch, you add an inbox to a copy of your loop and watch a cancel land at a safe point. Next: approvals people actually read.

</details>
