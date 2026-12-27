# Lesson 9.2 · Checkpoints and resume

**Covers:** what a checkpoint holds and when to save it, why a crash between a side effect and its record sends the same email twice, idempotency keys and an outbox keyed by the call id, the steps of a resume, why a re-asked model gives new call ids, and what to ask about a framework's checkpoints. **Does not cover:** the task list itself ([Lesson 9.1](9-1-task-lists-and-progress-files.md)), pausing for a person's answer and the inbox of controls ([Lesson 8.4](../m08-human-in-the-loop-and-sandboxing/8-4-steering-and-interrupts.md)), retries after a provider error ([Lesson 7.1](../m07-loop-control/7-1-retries-and-error-recovery.md)), or choosing a durable-execution engine ([Module 11](../m11-choosing-a-harness/README.md)).
**Builds on:** AI Engineering L24 (an agent loop with limits, an approval gate and a trace) and [Lesson 9.1](9-1-task-lists-and-progress-files.md) (the task list on disk). Here the loop learns to be killed at any line and to carry on without repeating what already happened.

## 1 · The idea

**The run is killed after step 3.** A deploy restarts the worker, the machine runs out of memory. The process is gone, and with it the conversation, the turn count and the knowledge of what was done. A restart has three questions. What did the run know? What was left to do? And what has already happened outside the process: which emails left, which tickets were changed?

**A checkpoint answers the first two.** It is a snapshot the harness can load to carry on: the conversation so far, the turn count, which task is current, and the task list from Lesson 9.1. In Dispatch it is JSON in one file, `state.json`, next to the task list, so the two are saved in one rename and cannot disagree. A trimmed view of one:

```json
{"tasks": [{"id": "t1", "status": "in_progress"}, {"id": "t2", "status": "pending"}],
 "checkpoint": {"task_id": "t1", "turns": 2,
   "messages": [{"role": "user", "content": "Ticket T-1042: ..."},
                {"role": "assistant", "calls": [{"id": "toolu_r3", "name": "send_reply"}]}]}}
```

A conversation holds objects such as a model turn, so the checkpoint stores each as plain JSON and rebuilds it on load. Save it with the atomic write of Lesson 9.1.

**Save twice per step, not once.** One step is one model turn and the tool calls it asked for. The first save comes right after the model's turn arrives, before any of its calls runs. The second comes after the last result has been added. The first save makes a crash in the middle of a step recoverable: the calls, with their ids, are on disk, so resume can finish them. Without it, resume must ask the model again, and a model asked again is a new sample: it may choose another call, with new ids.

**The third question: what already happened.** Take the step where the model asks for `send_reply` on T-1042. The email goes out, and the process is killed before the result is saved. The checkpoint says the call has no result, so a naive resume runs it, and the customer gets two emails. A checkpoint cannot fix this, because the effect is outside the process. You need a record of effects.

**The outbox.** An outbox is a small table, kept in its own file, from call id to result, for side-effecting calls only. Before a side-effecting call runs, look its id up; if it is there, do not run the tool, and use the recorded result. After it runs, record it straight away, with its own atomic write. Never record a read: reads are safe to repeat. The id is the **idempotency key**: running the same call twice has the same effect as running it once. The Code card builds this executor. Here is the idea with a crash after the effect:

```python
def run_step(calls, outbox, crash_after_effect=False):
    results = {}
    for c in calls:
        if c["id"] in outbox:                      # already ran before the crash
            results[c["id"]] = outbox[c["id"]]
            continue
        results[c["id"]] = send_reply(**c["args"])
        outbox[c["id"]] = results[c["id"]]         # recorded straight after the effect
        if crash_after_effect:
            raise SystemExit("killed")             # the process dies here
    return results
```

```text
after the crash: ['T-1042'] ['toolu_r3']
after the resume, with an outbox: ['T-1042']
after the resume, without one: ['T-1042', 'T-1042']
```

**A gap remains, so say so.** Between the email leaving and the outbox write there is a small window, and a crash inside it still repeats the send. There are two honest answers. If the system you call accepts an idempotency key, pass the call id as the key, so the receiver ignores the repeat. If it does not, write a "started" entry before the call and a "done" entry after it; on resume, "started" without "done" means *unknown*: look in the outside system, or ask a person. Dispatch records "done" only. Your runbook should say which you use, per tool.

**Ids belong to the turn.** The outbox works because resume does not ask the model again: the turn with its ids came back from the checkpoint. If your design re-asks the model after a crash, a live provider gives the new calls new ids, and the key never matches. Key the outbox by tool name and arguments instead, at a cost: two sends that are meant to be identical are blocked as one. It is another reason to save the turn before its calls run.

**The steps of a resume.**

1. Load `state.json` and the outbox. Put a trace step first: `{"kind": "resume", "task": "t1", "turns_done": 2, "pending": ["toolu_r3"]}`.
2. Find the calls of the last assistant turn that have no result. Run each through the executor. Calls in the outbox come back with `"status": "skipped"` in the trace.
3. Save the second checkpoint, then go on as the loop always does: ask the model for the next turn. Never restart a `done` task, or the current one from its beginning.

**What frameworks give you.** As of December 2026, LangGraph saves a checkpoint per step when you compile with a checkpointer and pass a `thread_id`; `InMemorySaver` loses state on restart. Its docs say that after an `interrupt()` the node restarts from its beginning, so code before the interrupt runs again. The OpenAI Agents SDK serialises a `RunState` with `to_json` and `from_json`, and the Claude Agent SDK resumes a session with `resume=<session_id>`. These facts are about restoring state. Ask of each: what happens to a tool call that was running when the process died? If it runs again, the outbox is still your job.

## 2 · Why it matters

- **Long runs get killed.** A harness that can only start over cannot run long.
- **A repeated side effect is visible to the customer.** A repeated search costs a few cents. A repeated email or refund shows up in someone else's inbox.
- **The save order is the design.** Save before the calls run, record right after an effect, save again after the step. A bug in any of them is invisible until a crash.
- **Resume must be testable.** An injected crash (`crash_after`) turns "we think it resumes" into an offline check.

## 3 · In Dispatch

You write two files. `dispatch/progress.py` gets three TODOs: `write_json` (atomic: temporary file, flush, rename), `save` (turn everything into text first, so a failed save leaves the old file) and `load`. `dispatch/loop_v5.py` runs a list of tasks, one conversation each. Its `crash_after=N` raises `Crash` after the Nth tool call that really ran, before the step's second save, and `resume(folder, ...)` carries on. Dispatch reaches v7: it resumes from a progress file.

The local check `9.2` runs the loop on the cassette `9.2-batch` (two tickets, one reply each), kills it right after the first `send_reply`, and resumes it with the rest of the cassette. It asserts that each reply went out once, that both tasks end `done`, that `state.json` was valid JSON whenever the check looked, that `outbox.json` holds the call ids, that a kill after each of the five tool calls in turn also resumes cleanly, and that the trace shows the resume and the skipped call. The cassette's `expect` blocks prove the conversation survived: the next request still carries the earlier tool results.

## 4 · Try it

The Code card in this lesson runs in your browser; this part runs on your computer and takes about 20 minutes.

1. Run the check before writing anything:

```bash
cd ~/dispatch
python3 -m check 9.2
```

2. Open `dispatch/progress.py` and do TODO 1 to TODO 3. Run the check after each one.
3. Open `dispatch/loop_v5.py` and do TODO A to TODO D. Run the check after each one.
4. Break it on purpose: drop the `outbox.json` write from the executor, so nothing records a send. Run the check, then put it back.

**What you should see:** (1) `0/10 checks pass`; the checks on `progress.py` say your code raised `NotImplementedError`. (2) After TODO 1 to TODO 3 the first three checks pass. (3) With the loop done, `10/10 checks pass`. (4) Four checks fail: "the reply to T-1042 went out 2 times", "the outbox should be a file in the run folder", "crash_after=3: the replies sent should be ..." and "toolu_r3 was already in the outbox: its tool step should have status 'skipped'". The checkpoint was saved before the send, so it knew nothing about it.

## 5 · Check yourself

1. Why save a checkpoint after the model's turn arrives and before its calls run? **So the calls and their ids are on disk; resume can finish them without asking the model again.**
2. A checkpoint is saved after every step. Why is it not enough to stop duplicate emails? **The email leaves outside the process; a crash between the send and the next save leaves no record, so a record of effects (the outbox) is needed.**
3. What is the idempotency key in Dispatch, and which calls go in the outbox? **The call id; only side-effecting calls, never reads.**
4. A crash lands between the send and the outbox write. What are two honest answers? **Pass the key to the system you call so it ignores a repeat, or write a "started" entry first and treat "started without done" as unknown: check the outside system or ask a person.**
5. Why does an outbox keyed by call id break if the harness re-asks the model after a crash? **A live model gives the new calls new ids, so the key never matches; key by tool name and arguments instead.**

## 6 · Use it at work

For an agent you own or will own, list its side-effecting tools. For each one, write how a repeat is stopped: the idempotency key the receiver accepts, the outbox, or a person. Then write down when it saves (before the calls, after the step) and how you would kill it in a test. Record it in section 9 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open, and fill part 2 of the [long-run runbook](../../kit/long-run-runbook.md). If you have no agent yet, fill it for Dispatch's `send_reply`. For a user's view of rewinding a coding agent, see the Working with AI agents course, [Lesson 4.2](https://github.com/NaguiPinetta/ai-agents-at-work-course/blob/main/course/modules/m04-sessions-context-and-cost/4-2-rewind-and-checkpoints-and-when-git-is-better.md).

<details>

<summary>Sources and further reading</summary>

- LangChain, LangGraph durable execution and interrupts: https://docs.langchain.com/oss/python/langgraph/durable-execution and https://docs.langchain.com/oss/python/langgraph/interrupts (checkpointer and `thread_id`, `InMemorySaver` loses state on restart, the node restarts from its beginning on resume; checked 2026-12-14).
- OpenAI Agents SDK, human-in-the-loop: https://openai.github.io/openai-agents-python/ (`RunState`, `to_json`, `from_json`; checked 2026-12-14).
- Anthropic, Claude Agent SDK sessions: https://code.claude.com/docs/en/agent-sdk/sessions (`resume=<session_id>`; checked 2026-12-14).
- roadmap.sh, AI Agents roadmap: node names only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

Your agent is on step three of a long run. It has just sent an email to a customer. And then the process is killed. A deploy, a memory limit, a closed laptop. What happens when you restart it?

The conversation is gone. The turn count is gone. And the harness has three questions. What did the run know? What was left to do? And what has already happened out in the world?

[ pause ]

A checkpoint answers the first two. It's the conversation, the turn count, the current task and the task list, saved as JSON in one file, with an atomic write. And you save twice per step. Once right after the model's turn arrives, before any of its tool calls runs. Once after the last result is in.

Why the first save? Because if the process dies in the middle of a step, the calls and their ids are on disk. Resume can finish them. Without it, you'd have to ask the model again, and a model asked again is a new sample. It might choose something else. Its ids are new.

[ pause ]

The third question is the dangerous one. The email left, and the process died before the result was saved. The checkpoint says: this call has no result. A naive resume runs it. The customer gets two emails. A checkpoint can't fix that, because the effect happened outside your process.

You need an outbox. A small table, in its own file, from call id to result, for side-effecting calls only. Before a call runs, look its id up. If it's there, don't run the tool, use the recorded result. After it runs, record it straight away. Never record reads: they're safe to repeat. The call id is the idempotency key: doing it twice has the same effect as doing it once.

[ pause ]

Be honest about what's left. There's a small window between the email leaving and the outbox write. If the system you call accepts an idempotency key, pass the call id along. If it doesn't, write "started" before and "done" after, and treat started-without-done as unknown. Look in the outside system, or ask a person.

And resume itself is short. Load the state. Write a resume step into the trace. Run the calls that have no result; the ones in the outbox are skipped. Then carry on as normal.

In Dispatch, you write progress dot py and loop v5. The check runs two tickets on a cassette, kills the run right after the first reply is sent, resumes it, and counts the emails. One each, or it fails.

Then you break it on purpose. Save the outbox only inside the checkpoint, before the send, and watch the duplicate appear.

Next: a loop that throws away its own context on purpose. Ralph.

</details>
