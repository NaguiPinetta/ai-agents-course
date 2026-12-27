# Key points · 9.2 Checkpoints and resume

## What this lesson covers
at: what a checkpoint holds and when to save it
A checkpoint holds the conversation and task list; the outbox records side effects by call id; resume finishes the half-done step without repeating anything.

## Killed after step 3
at: a deploy restarts the worker, the machine runs out of memory
A restart must answer three questions: what the run knew, what was left, and what already happened outside the process.

## Save twice per step
at: One step is one model turn and the tool calls it asked for
Save after the model's turn arrives, before its calls run, and again after the results. Then the calls and their ids are on disk and resume need not ask the model again.

## What a checkpoint cannot fix
at: Take the step where the model asks for
The email left before the result was saved. A naive resume runs the unanswered call again and the customer gets two. The effect is outside the process, so a record of effects is needed.

## The outbox
at: An outbox is a small table, kept in its own file
Look the call id up before running a side-effecting call; skip it if found. Record it right after it ran. Never record reads. The call id is the idempotency key.

## A gap remains
at: Between the email leaving and the outbox write there is a small window
Pass the key to the receiver if it accepts one, or write "started" before and "done" after, and treat started-without-done as unknown.

## Ids belong to the turn
at: The outbox works because resume does not ask the model again
If the model is re-asked, its new calls have new ids and the key never matches. Then key by tool and arguments, at the cost of blocking identical sends.

## The steps of a resume
at: Find the calls of the last assistant turn that have no result
Load state and outbox, trace a resume step, run the pending calls through the executor (found ones are skipped), save, then ask the model for the next turn.

## What frameworks give you
at: As of December 2026, LangGraph saves a checkpoint per step
Frameworks restore state: LangGraph checkpointers, the OpenAI `RunState`, Claude Agent SDK sessions. Ask what happens to a call that was running at the crash.

## Why it matters
at: A repeated email or refund shows up in someone else's inbox
Long runs get killed, a repeated side effect is visible, the save order is the design, and an injected crash makes resume testable.

## What you write
at: runs a list of tasks, one conversation each
`progress.py` gets atomic `write_json`, `save` and `load`. `loop_v5.py` runs tasks, saves twice per step, keeps an outbox and resumes.

## What the check does
at: The local check 9.2 runs the loop on the cassette
It kills a two-ticket run after the first reply, resumes it, and asserts one send each, both tasks done, valid JSON, ids in the outbox and a kill after every tool call.
