# Long-run runbook

It answers: **when this agent runs for longer than one context window, one process or one person's attention, where
does it keep its place, what happens if it is killed, when does it stop, who or what starts it, and who can watch,
cancel and review it?** Module 9 builds it, one lesson at a time. Keep one copy per agent next to its code (for
example `docs/long-run-runbook.md`), and link it from section 9 of your [harness document](harness-document.md)
(Long-running tasks). It extends the [loop contract](loop-contract.md) from Module 2 and the
[hook and recovery map](hook-and-recovery-map.md) from Module 7: those say what stops a run and how it recovers
from an error; this page says how a run that must go on survives, and how a person stays in charge of it.

Vendor facts are as of December 2026. Mark every answer **decided**, **guess (?)** or **open**, and put a name next
to every open item. If your agent never runs longer than one window and a few minutes, write that in one line and
stop: the limits of Lesson 2.5 are enough.

## Task list and log (Lesson 9.1)

| Question | Answer | Decided, guess or open |
|---|---|---|
| File and format of the task list (fields, statuses) | | |
| Who may change a status, and through which tool | | |
| Moves your code refuses (for example pending to done, two in progress, blocked without a note; each one needs a check you wrote) | | |
| Where the progress log lives, and who writes to it | | |
| What the first message of a new context holds (the list, the last log lines) | | |
| How a task is added when the plan changes (and that done tasks are never rewritten) | | |

- [ ] Every save of the list is atomic: a temporary file in the same folder, flushed, then renamed.
- [ ] A test shows an illegal move coming back as an error the model can read.

## Checkpoint and resume, with the outbox (Lesson 9.2)

| Question | Answer | Decided, guess or open |
|---|---|---|
| What a checkpoint holds, and where (one file with the task list?) | | |
| When it is saved (after the model turn, before the calls; after the step) | | |
| Side-effecting tools, and for each: its idempotency key and where it is recorded | | |
| What happens in the window between an effect and its record (key passed on, "started" entry, a person) | | |
| The steps of a resume, and the trace step that shows it | | |
| How you kill the run in a test, and at which points | | |

- [ ] A repeated side effect is stopped by a record that survives the crash, not by the checkpoint.
- [ ] A test kills the run after every tool call in turn, resumes it, and counts what was sent.
- [ ] Read-only tools are re-run on resume and are not in the outbox.

## Loop and stops (Lesson 9.3)

Fill this part only if the agent runs as a loop of fresh runs (a Ralph loop). Otherwise write "not used".

| Question | Answer | Decided, guess or open |
|---|---|---|
| The prompt, and the three files each run reads (spec, progress, check) | | |
| The independent done check, and who can edit it | | |
| Maximum iterations | | |
| Budget in dollars, checked before a run starts (rates dated) | | |
| Stall rule: the fingerprint, and how many unchanged runs stop the loop | | |
| Attempts on one task before it is marked blocked | | |
| What the loop may reset to when the work breaks, and who decides | | |

- [ ] The loop can reach no tool that sends anything outside without an approval ([permission policy](permission-policy.md)).
- [ ] Each stop has its own stop reason in the record.

## Triggers (Lesson 9.4)

| Question | Answer | Decided, guess or open |
|---|---|---|
| What starts a run (schedule, webhook, queue) | | |
| The event contract: id, kind, key, payload (and what is refused) | | |
| How long an event id is remembered, and where | | |
| The lock: its key, its lease (longer than the run's deadline), and the rule when it is busy | | |
| What a missed schedule does (skip or catch up), and the time zone | | |
| The result record, and who is told on a status other than done | | |
| The alert for a run that never happened | | |

- [ ] An event with no id is rejected.
- [ ] An event is marked as handled only after a successful run.
- [ ] Payload text is never put into the system prompt or the task title.

## Background jobs (Lesson 9.5)

| Question | Answer | Decided, guess or open |
|---|---|---|
| Job states and the moves between them | | |
| How a job id is chosen (so a retried submit returns the same job) | | |
| How status is shown (state, task counts, last log line) | | |
| Heartbeat after each step, the stale age, and what a stale job becomes (failed or resumed) | | |
| Cancel in each state (queued, running, cancelling, final), and what happens to a job that finishes while cancelling | | |
| Notifications: which events, to whom, and what they contain | | |
| Where a person reviews the result, and what "approved" does | | |

- [ ] A worker checks for a cancel at the safe points between steps.
- [ ] Every call that did not run still gets a cancelled result.

## Review of the whole runbook (Lesson 9.6)

Answer the five questions in one line each, then ask a teammate to find the weakest answer.

| Question | One-line answer | Weakest point found | Decided, guess or open |
|---|---|---|---|
| Where am I? | | | |
| What if I am killed? | | | |
| When do I stop? | | | |
| Who starts me, and what if twice? | | | |
| Who watches, who can cancel, and where is it reviewed? | | | |

## Done when

- [ ] The task list and its rules are written, and an illegal move is refused in a test.
- [ ] A kill after every tool call resumes without a repeated side effect, shown by a test.
- [ ] Every stop condition has a number, a stop reason and a name next to it.
- [ ] A trigger fired twice, or while a run is going, does the thing section 4 says.
- [ ] Someone other than the author can cancel a job and find its result.
- [ ] Every open item has a name next to it.
