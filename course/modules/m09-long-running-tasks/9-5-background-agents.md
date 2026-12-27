# Lesson 9.5 · Background agents

**Covers:** a run that is detached from whoever started it, a job table with states and a worker that reports it is alive, polling and notifications, cancellation as a request the worker honours, finding jobs whose worker died, where people review what a job produced, and how MCP Tasks describe the same shape. **Does not cover:** steering or interrupting a run you are watching ([Lesson 8.4](../m08-human-in-the-loop-and-sandboxing/8-4-steering-and-interrupts.md)), runs started by a trigger ([Lesson 9.4](9-4-scheduled-and-triggered-runs.md)), agents that start other agents inside a run ([Module 10](../m10-agent-architectures/README.md)), or running several coding sessions as a user, which the Working with AI agents course covers ([Lesson 13.4](https://github.com/NaguiPinetta/ai-agents-at-work-course/blob/main/course/modules/m13-parallel-and-background-work/13-4-agent-view-agent-teams-and-dynamic-workflows.md)).
**Builds on:** AI Engineering L21 (a task has a status and a result) and [Lesson 8.4](../m08-human-in-the-loop-and-sandboxing/8-4-steering-and-interrupts.md) (a loop that checks for controls at safe points). Here the status lives in a table that other people and programs can read.

## 1 · The idea

**A run that does not hold the caller.** In a foreground run the caller waits: a terminal, an HTTP request, a person at a screen. A **background** run is detached. The caller submits a task and gets back a **job id** at once. A worker does the work somewhere else, and anyone with the id can ask how it is going. The run's state is on disk ([Lesson 9.2](9-2-checkpoints-and-resume.md)), so a restarted worker can resume it.

**A job table.** The caller and the worker share one small table, one row per job:

| Field | Meaning |
|---|---|
| `id` | chosen by the caller, so a retried request does not start a second job |
| `task` | what to do |
| `state` | `queued`, `running`, `cancelling`, `succeeded`, `failed` or `cancelled` |
| `result`, `error` | what came back, once the job is final |
| `updated` | when anyone last changed the row |

<!-- diagram: job states: queued to running, running to succeeded, failed or cancelling, cancelling to cancelled or succeeded, queued to cancelled -->

The last three states are final. The Code card builds this table with all its rules. Here is a short run of it with a fake clock:

```python
t = JobTable(clock)
print(t.submit("j1", "Reply to the 12 open refund tickets")["state"])
print(t.submit("j1", "Reply to the 12 open refund tickets")["state"])    # a retried submit: the same job
print(len(t.jobs))
```

It prints:

```text
queued
queued
1
```

The retry started no second job.

**Submit once, whatever the network does.** The caller sends the id with the task. If the response is lost and the caller sends it again, the table returns the job it already has. This is the idempotency idea of Lessons 9.2 and 9.4, at the front door.

**Status polling.** A status line for a person or a program is cheap to make: the job's state, the counts from the task list ([Lesson 9.1](9-1-task-lists-and-progress-files.md)) such as "task 5 of 12", and the last line of the progress log. You poll the table, never the model. Poll slower as the job ages, and stop when the state is final.

**A worker that goes quiet.** A worker can die with the job in `running`. Nobody will ever mark it finished. So the worker calls `heartbeat` after every step, which only sets `updated`, and a sweeper asks the table which running jobs have not been updated for a while:

```text
t.stale(60)       ->  ['j1']      (running, last update 90 seconds ago)
t.heartbeat('j1')
t.stale(60)       ->  []
```

A stale job may not be dead, so set the age from the longest step you allow ([Lesson 2.5](../m02-the-agentic-loop-by-hand/2-5-limits-as-code-steps-tokens-money-and-time.md)). A job that is stale for good is either marked `failed`, or, since its state is on disk, **resumed**: a fresh worker calls `resume(folder)` from Lesson 9.2 and carries on without repeating what was sent.

**Cancellation is a request.** Cancel means different things in different states, and the table says which:

- A `queued` job has not started, so it becomes `cancelled` at once.
- A `running` job becomes `cancelling`. Nothing has stopped yet. The worker checks the table at the safe points of Lesson 8.4, between model calls and before each tool call, sees `cancelling`, stops, and calls `stopped`, which makes it `cancelled`. A call that never ran still gets a "cancelled" result.
- A final job stays as it is. Cancelling a finished job changes nothing and says so.
- If the job finishes while `cancelling`, the work is done and its result exists, so it becomes `succeeded`. The cancel came too late, and throwing finished work away helps nobody. Write your choice down.

A worker that never checks the table can only be stopped by killing it, and a kill is a crash. That is why a long tool needs its own deadline, as in Lesson 8.4.

**Tell people, but not about everything.** Nobody waits for a background job, so something must tell the right person when it matters. Send a message on three events: the job reached a final state, it failed, or it is blocked and needs a person. Do not send one per step. The message carries the job id, the state and a pointer to the result, not the result itself, and never untrusted ticket text. Polling is for programs; a push is for people.

**Where people review.** The result of a background job is a proposal, not an action. Give it a place to land that a person looks at: an output folder ([Lesson 8.2](../m08-human-in-the-loop-and-sandboxing/8-2-the-file-system-as-a-workspace.md)), a branch and a diff, a queue of draft replies. Anything that leaves the building still goes through the approval path of [Lesson 8.3](../m08-human-in-the-loop-and-sandboxing/8-3-permissions-and-approvals.md) and the screens of [Lesson 8.5](../m08-human-in-the-loop-and-sandboxing/8-5-approvals-people-actually-read.md). Reviewing at the end is cheaper than approving every step, but errors are found late. Checkpoints, so a bad job can be rewound, and a `blocked` task that asks for a person early keep that cost down.

**The same shape in a protocol.** MCP Tasks ([Lesson 4.6](../m04-mcp-in-depth/4-6-extensions-mcp-apps-and-mcp-tasks.md)) describe a background job between a client and a server. As of December 2026 the extension `io.modelcontextprotocol/tasks` is in beta. A server that decides a call is slow returns a handle with a `taskId`, a status, a `ttlMs` and a `pollIntervalMs`; the client calls `tasks/get` to poll; `tasks/cancel` is cooperative; a push notification is optional. The states are `working`, `input_required`, `completed`, `failed` and `cancelled`, the last three final.

| Your job table | MCP Tasks |
|---|---|
| `queued`, `running` | `working` |
| a blocked task that needs a person | `input_required` |
| `succeeded`, `failed`, `cancelled` | `completed`, `failed`, `cancelled` |
| `cancelling` | no state of its own: a cancel is a request the server honours |
| `poll(job_id)` | `tasks/get` |

Use the protocol when the work is behind an MCP server you call, and your own table when your harness runs the job.

## 2 · Why it matters

- **Long jobs do not fit in a request.** An agent that works for twenty minutes cannot hold an HTTP call open. A job id and a table can.
- **A dead worker looks like a slow one.** Without a heartbeat and a sweeper, a crashed job sits in `running` for ever.
- **Cancel must mean something.** A cancel the worker cannot see is a button that lies.
- **Review is where the risk goes.** A background agent with no review step is an unattended agent.

## 3 · In Dispatch

This lesson has no local check of its own: its Code card is the check. Dispatch already has the pieces: `resume(folder, ...)` from Lesson 9.2 is what a fresh worker runs for a stale job, and `Crash` is how a test kills a worker. In the Try it, you write the job table for Dispatch's ticket batch on paper, and trace one cancel through it.

## 4 · Try it

The Code card in this lesson runs in your browser; this part runs on your computer and takes about 10 minutes.

1. Take Dispatch's batch of two tickets from Lesson 9.2. Write the job row for it as JSON, in each state it passes through when nothing goes wrong.
2. Trace a cancel that arrives while task `t1` is between its two checkpoints. Write down: the job state before and after, what the worker checks, what the model sees for the call that did not run, and what a person is told.
3. Write the stale age for Dispatch's worker and what the sweeper does on a stale job (fail it, or resume it).
4. Write where a person reviews the drafts and what "approved" does.

**What you should see:** (1) Three rows, one per state: `queued`, `running`, `succeeded`, with the `updated` time later in each. (2) `running` becomes `cancelling`; the worker reads the table before the next call; the model sees a result that says the call was cancelled, marked as an error; the person is told the job is `cancelled`, once. (3) A number in seconds, longer than your longest step, and one verb. (4) A folder or queue name and one sentence on what a yes does.

## 5 · Check yourself

1. What does the caller get back when it submits a background job, and why does the id come from the caller? **A job id at once; the caller picks it so a retried request returns the same job instead of starting two.**
2. What happens to a `queued` job and a `running` job when each is cancelled? **Queued becomes cancelled at once; running becomes cancelling until the worker notices at a safe point and stops.**
3. How do you find a job whose worker died? **Workers call heartbeat after each step; a sweeper lists running jobs whose last update is older than a set age.**
4. What should a stale job become? **Failed, or resumed from its state on disk by a fresh worker.**
5. Which MCP Tasks state matches a job that needs a person? **`input_required`.**

## 6 · Use it at work

For an agent you own or will own that could run in the background, write its job states, the stale age, the cancel rule for each state, the notification events and who gets them, and the place where a person reviews the result. Record it in section 9 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open, and fill part 5 of the [long-run runbook](../../kit/long-run-runbook.md). If you have no agent yet, fill it for Dispatch's ticket batch.

<details>

<summary>Sources and further reading</summary>

- Model Context Protocol, Tasks extension: https://modelcontextprotocol.io/extensions/tasks/overview.md (`taskId`, `ttlMs`, `pollIntervalMs`, `tasks/get`, `tasks/cancel`, states, beta stage; checked 2026-12-14).
- Model Context Protocol, changelog for 2026-07-28: https://modelcontextprotocol.io/specification/latest/changelog (Tasks moved to an extension; checked 2026-12-14).
- roadmap.sh, AI Agents roadmap: node names only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

A foreground run holds its caller. A terminal, an HTTP request, a person at a screen. A background run lets go. You submit the task, you get back a job id straight away, and a worker does the work somewhere else.

For that to work you need two things. State on disk, so the job outlives whoever started it. And a job table, so anyone with the id can ask how it's going.

[ pause ]

The table is small. An id, chosen by the caller. The task. A state: queued, running, cancelling, succeeded, failed or cancelled. A result or an error. And an updated time. The caller picks the id, so if the network drops the response and the caller sends the request again, the table hands back the job it already has. One request, one job.

Status is cheap: the state, the count from the task list, task five of twelve, and the last line of the progress log. You poll the table, never the model.

[ pause ]

Now, the worker can die. A job sits in running, and nobody will ever finish it. So the worker sends a heartbeat after each step, which just updates the time. A sweeper looks for running jobs that have gone quiet for too long. Then it either fails the job, or, because the state is on disk, resumes it with a fresh worker. And the resume doesn't resend what was already sent.

[ pause ]

Cancel is a request. A queued job hasn't started, so it's cancelled at once. A running job becomes cancelling. Nothing has stopped yet. The worker checks the table between steps, sees the cancel, stops, and says so. If the job happens to finish first, keep the result. A finished job stays finished.

Tell people, but sparingly. When the job is final, when it fails, when it's blocked and needs someone. Not on every step.

And decide where people review. A background job's result is a proposal: a folder, a diff, a queue of drafts. Anything that leaves the building still goes through approval.

The same shape exists in a protocol. MCP Tasks: a handle, a status, a poll interval, cooperative cancel. Same idea, one layer up.

In the Code card, you build the job table, with its rules, its cancel and its stale check.

Next: pulling the whole module together. What does a harness for a long-running agent look like?

</details>
