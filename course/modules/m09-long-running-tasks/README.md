# Module 9 · Long-running tasks

You make an agent that outlives one context window, one process and one person's attention: keep its place in a task
list on disk, checkpoint it and resume it without repeating a side effect, run it as a loop of fresh contexts with
stops you wrote down, start it from a schedule or an event, and run it as a background job that people can watch,
cancel and review.

| | Page | Time |
|---|---|---|
| 9.1 | [Task lists and progress files](9-1-task-lists-and-progress-files.md) | 25 min |
| 9.2 | [Checkpoints and resume](9-2-checkpoints-and-resume.md) | 35 min |
| 9.3 | [Ralph loops](9-3-ralph-loops.md) | 25 min |
| 9.4 | [Scheduled and triggered runs](9-4-scheduled-and-triggered-runs.md) | 25 min |
| 9.5 | [Background agents](9-5-background-agents.md) | 25 min |
| 9.6 | [Harnesses for long-running agents](9-6-harnesses-for-long-running-agents.md) | 30 min |

**Builds on:** AI Engineering L21 (task decomposition and re-planning). The user's view of parallel and background
work, loops and scheduled tasks, and of keeping a context document, is in the Working with AI agents course:
[Module 13 · Parallel and background work](https://github.com/NaguiPinetta/ai-agents-at-work-course/blob/main/course/modules/m13-parallel-and-background-work/README.md)
and [Lesson 4.5](https://github.com/NaguiPinetta/ai-agents-at-work-course/blob/main/course/modules/m04-sessions-context-and-cost/4-5-keep-a-context-document-current.md).
This module builds the same parts into a harness you own.
**Dispatch after this module:** v7, `progress.py` saves a task list and a checkpoint atomically, and `loop_v5.py` runs a
list of tasks, records side effects in an outbox and resumes a killed run without sending anything twice.
**Adds to the kit:** the [long-run runbook](../../kit/long-run-runbook.md).

## Milestone: use it at work

- **At work you can now:** say where a long run keeps its place, what happens when it is killed in the middle of a
  step, what stops it, what starts it and how a person watches, cancels and reviews it.
- **Tool:** [Long-run runbook](../../kit/long-run-runbook.md), kept next to the agent's code (for example
  `docs/long-run-runbook.md`).
- **Harness document section:** 9, the task list and its rules, the checkpoint and outbox, the stop conditions, the
  trigger guards and the job table with its review step.
- **Done when:**
  - [ ] the task list is a file the harness owns, every save is atomic, and an illegal status move is refused in a test;
  - [ ] every side-effecting tool has an idempotency key and a record that survives a crash;
  - [ ] a test kills the run after every tool call, resumes it, and finds nothing sent twice;
  - [ ] every stop condition (done check, iterations, budget, stall, blocked task) has a number and a stop reason;
  - [ ] a trigger that fires twice, or while a run is going, is handled by a written rule, and a person can cancel a job and find its result.
- **Local check:** `python -m check 9.2` kills a two-ticket run right after its first reply is sent, resumes it with
  the rest of the cassette, and verifies that each reply went out once, that both tasks end done, that the saved
  state was valid JSON at every step, that the outbox holds the call ids, that the same holds for a kill after each of
  the five tool calls, and that the trace shows the resume.
