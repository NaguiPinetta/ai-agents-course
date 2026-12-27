# Lesson 15.6 · Deployment options

**Covers:** where an agent's loop runs in production (inside a request, in a background worker behind a queue, in a serverless function, or on a managed agent platform), why run length decides the choice, where secrets and sandboxes live, what to scale on, health checks that tell the truth, and a written deployment plan. **Does not cover:** the kinds of sandbox ([Lesson 8.1](../m08-human-in-the-loop-and-sandboxing/8-1-sandboxing-process-container-vm-and-network.md)), the job table and polling ([Lesson 9.5](../m09-long-running-tasks/9-5-background-agents.md)), scheduled and triggered starts ([Lesson 9.4](../m09-long-running-tasks/9-4-scheduled-and-triggered-runs.md)), choosing a framework ([Module 11](../m11-choosing-a-harness/README.md)), or identity and delegated auth ([Lesson 14.5](../m14-security-and-ethics/14-5-agent-identity-and-delegated-auth.md)).
**Builds on:** AI Engineering L31 (deploying AI systems: API, managed platform or self-hosted), L35 (queues and async pipelines) and L36 (the production architecture: edge, orchestration, models, data, async work). Those placed a model call. An agent's run lasts for minutes, waits for people, and does things in the world, so it needs a home with different rules.

## 1 · The idea

**Run length decides.** A chat completion takes a few seconds. A run of the Dispatch loop takes tens of seconds (Lesson 15.2), a longer task takes minutes, and a run that waits for a person's approval can take hours. A web request, a function and a browser tab all have time limits, and none survives a restart. So the first deployment question is not "which cloud?" but "how long can a run last, and what happens to it while it waits?"

Here are the four places a loop can run:

| Where it runs | Good for | The limit that bites | Who holds the state |
|---|---|---|---|
| **Inside a request handler** | Short runs, a few turns, a person watching | The request timeout; a deploy or a crash kills the run | Nobody: the run is gone |
| **Background worker behind a queue** | Most agents: any run length, retries, scaling by queue depth | You operate the workers and the queue | Your job table and checkpoints |
| **Serverless function** | Bursty, short or medium runs, no servers to patch | The function timeout, cold starts, no local disk to rely on | Your storage |
| **Managed agent platform** | Long runs without writing the loop, tools or sandbox | You use its loop, its limits and its prices | The platform |

As of December 2026, the maximum timeout for an AWS Lambda function is 1,800 seconds (30 minutes) with a default of only 3 seconds, and the Lambda documentation tells you to raise a queue's visibility timeout before you raise the function timeout, when the function reads from an SQS queue. Look up your platform's number and write it down; a run that waits for an approval cannot sit inside it.

**The shape that works for most agents.** Separate the **run** from the **request** that started it:

```
client  --POST /tasks (idempotency key)-->  API  --job row + queue message-->  queue
                                                                                  |
person  <--status, events, approval link--  API  <--events, checkpoints--  worker (runs the loop)
```

The API validates the request, writes a job row (Lesson 9.5) and returns an id at once. A worker takes a message from the queue, runs the loop, writes a checkpoint after each turn (Lesson 9.2), and reports a heartbeat. When the loop needs approval, it saves its state and **stops holding anything**; the approval arrives later as an event, and a worker, possibly another one, resumes from the checkpoint. A queue gives you at-least-once delivery, so the same job can arrive twice. The job id is the idempotency key, and every tool with a side effect must respect it (Lesson 7.1 explained why).

**Managed agent platforms.** Some providers run the loop for you. As of December 2026, Anthropic's Claude Managed Agents, in beta, is described as a "pre-built, configurable agent harness that runs in managed infrastructure". You create an **agent** (model, prompt, tools, skills), an **environment** (an Anthropic-managed cloud sandbox, or one on your own infrastructure) and a **session**, then send events and stream the answers over server-sent events. Billing, as of December 2026: tokens at the normal model prices, plus $0.08 per session-hour, counted only while the session is `running`, not `idle`; the batch discount does not apply. The trade is the one Lesson 11.1 taught: less to build and operate, in exchange for the platform's loop, events and limits. Read what it hides, and date what you write.

**Secrets.** An agent holds more credentials than most services: the model key, one for every tool, sometimes a user's token. The rules are in [Lesson 14.5](../m14-security-and-ethics/14-5-agent-identity-and-delegated-auth.md). In a deployment plan, name where they live, who rotates them, and that the sandbox for generated code holds none.

**Sandboxes in production.** Lesson 8.1 chose a sandbox for your laptop. In production add three things. Each run gets its own, created at the start and destroyed at the end, so one customer's files never meet another's. The network is off or limited to a list of hosts, which is the main defence against exfiltration (Lesson 14.2). And the sandbox has hard limits on time, memory and disk, so a runaway command ends the sandbox, not the host. On a managed platform the environment is that sandbox; read its limits and write them down.

**Scale on the right signal.** CPU is the wrong number: a worker waiting for a model uses almost none. Scale on **queue depth and the age of the oldest message**, and on runs in flight. Then cap the scaling at what your provider limits allow ([Lesson 15.3](15-3-rate-limits.md)): if the bucket allows 125 cached runs a minute, one hundred more workers only produce 429s. A worker told to stop should finish the turn, write a checkpoint and put the job back.

**Health checks that tell the truth.** Three kinds, each answering a different question:

- **Liveness:** is the process running? Cheap, and it restarts a hung worker.
- **Readiness:** can it take work now? Check the queue and the database. Do not call the model on every probe: probes run many times a minute, and each call costs money and counts against your limits.
- **A synthetic task:** every few minutes, send a cheap known task through the real path with a canary tag (a cassette-sized task with a stub tool). It proves the whole chain works, and it reports the agent's version ([Lesson 15.4](15-4-prompt-and-agent-versioning.md)), time and cost.

Alert on what a customer would feel: the age of the oldest queued job, the share of runs ending in each stop reason, the spend rate against the day's budget ([Lesson 15.1](15-1-cost-management-and-model-routing.md)), and the synthetic task failing twice in a row.

**Environments.** Development and staging can replay cassettes, as Dispatch does: a test costs nothing and gives the same answer every time. Production gets the manifest version, the secrets and the limits as configuration, so a rollback is a configuration change.

## 2 · Why it matters

- **A run is not a request.** Treat it like one and a deploy, a timeout or an approval kills it half-done.
- **The expensive failures are quiet.** A worker that dies mid-run, a secret in a trace, a scaler that hammers the provider: no error shows.
- **A plan makes the choice reviewable.** "Worker and queue, 30-minute checkpoints, secrets in the manager, scale to 20" can be argued with. "We deployed it" cannot.
- **Managed or not is a real decision.** It moves work, cost and data rules. Write down the reason and the date, and what would make you move.

## 3 · In Dispatch

Dispatch runs from a terminal, on cassettes, which is the right place to start. This lesson turns it into a plan: Dispatch as a worker behind a queue, with `router.py` choosing models (Lesson 15.3), `limits.py` and the budget stopping runs, the manifest naming the version (Lesson 15.4), and the policy file deciding what needs a person. You write the plan; the Check it card checks that every part is there.

## 4 · Try it

The Check it card in this lesson runs in your browser; this part is writing on your computer.

1. Take the longest run of your agent from a recent trace, or the 87 seconds of the `2.5-slow` cassette from Lesson 15.2, and the longest wait for an approval you would accept. Write both down next to the time limit of the place you would run it.
2. Choose one of the four places and write one sentence on why. Name what would make you choose another.
3. Write the deployment plan as a Markdown file with a title and these six headings: **Where it runs**, **Secrets**, **Sandbox**, **Scaling**, **Health checks** and **Rollback**. Under each, three lines at most, each marked decided, guess (?) or open.
4. Paste your plan into the Check it card below.

**What you should see:** (1) Two durations and a limit; if the approval wait is longer than the limit, the loop cannot live inside that place. (2) A choice with a reason. (3) A plan with six headings. (4) Each missing heading is named by the card; a plan that passes has all six and a title.

## 5 · Check yourself

1. Why can a run that waits for an approval not live inside a request handler? **The handler has a timeout and does not survive a restart; the run must save its state and be resumed by an event when the approval arrives.**
2. What does at-least-once delivery from a queue demand of your tools? **That a repeated job does not repeat a side effect: the job id acts as an idempotency key.**
3. Why not scale workers on CPU? **A worker waiting for the model uses little CPU. Scale on queue depth and the age of the oldest job, capped by the provider's limits.**
4. Why should a readiness probe not call the model? **Probes run often; each call costs money and counts against your rate limits. Check the queue and database, and use a synthetic task for the end-to-end test.**
5. Where do a sandbox's secrets live? **Nowhere: a tool outside the sandbox makes the authorised call and returns the result.**

## 6 · Use it at work

Write the deployment plan for one agent you own: where it runs and the limit there, where each secret lives, the sandbox and its network rule, what it scales on and the cap, the health checks and the synthetic task, and the rollback. Put it in section 15 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open; the [production readiness checklist](../../kit/production-readiness-checklist.md) is the review of it. If you have no agent yet, fill it for Dispatch.

<details>

<summary>Sources and further reading</summary>

- AWS, Configure Lambda function timeout: https://docs.aws.amazon.com/lambda/latest/dg/configuration-timeout.html (default 3 seconds, maximum 1,800 seconds; raise the SQS visibility timeout before the function timeout; checked 2026-12-19).
- Anthropic, Claude Managed Agents overview and reference: https://platform.claude.com/docs/en/managed-agents/overview and https://platform.claude.com/docs/en/managed-agents/reference (beta; agent, environment, session and events; session statuses; rate limits; data handling; checked 2026-12-19). Pricing, Managed Agents section: https://platform.claude.com/docs/en/about-claude/pricing ($0.08 per session-hour while running; no batch discount; checked 2026-12-19).
- Course facts: docs/facts/2026-12-14-m15-extra.md.
- roadmap.sh, AI Agents roadmap: node name "Deployment options" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

Where does an agent's loop run in production?

Start with how long it lasts. A chat call takes seconds. A Dispatch run takes tens of seconds. A longer task takes minutes. And a run that waits for someone to approve a reply can wait for hours. A web request has a timeout. A function has a timeout. Neither survives a restart. So the question is not which cloud. It's: how long does a run last, and what happens to it while it waits?

Four places. Inside the request handler: fine for short runs, and a deploy kills it. A background worker behind a queue: the usual answer. A serverless function: good for bursts, with a time limit. As of December twenty twenty-six, one big provider's maximum is thirty minutes. And a managed agent platform, where someone else runs the loop and the sandbox. You use their loop, their limits, their prices. Read what it hides.

[ pause ]

The shape that works: separate the run from the request. The API writes a job row and returns an id. A worker runs the loop, checkpoints after every turn, and when it needs an approval, it saves its state and lets go. The approval arrives later as an event, and any worker can resume. Queues deliver at least once, so the job id is your idempotency key.

Secrets. Keep them in a manager, not the image and not the prompt. One credential per tool, with the least permission. Nothing secret in the traces. And the sandbox that runs generated code holds none: a tool outside the sandbox makes the call.

[ pause ]

Scale on queue depth and the age of the oldest job. Not CPU, because a worker waiting for the model is idle. And cap it at what your provider's limits allow.

Health checks. Liveness: is it running. Readiness: can it take work. Don't call the model in a probe. Instead, send a cheap synthetic task through the real path every few minutes. Alert on the oldest queued job, the stop reasons, and the spend rate.

Then write it down. Where it runs, secrets, sandbox, scaling, health checks, rollback. In the Check it card, you'll paste your plan. Keep it short, mark every line decided, guess or open, and put a name next to every open one. A plan with honest open items is more useful than a perfect-looking one.

That's the end of the production module. Next: the capstone.

</details>
