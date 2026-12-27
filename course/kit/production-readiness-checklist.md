# Production readiness checklist

It answers: **what does one task of this agent cost, how long does it take, what limits and versions govern it, and
where does it run?** Module 15 builds it, one lesson at a time. Keep it next to the agent's code (for example
`docs/production-readiness.md`) and link it from section 15 of your [harness document](harness-document.md) (Agents in
production). It extends the AI Engineering kit's serving-and-cost plan: that plan priced requests, set latency
targets for a model call, and placed a gateway and a queue in front of it. This checklist prices a **task** made of
many calls, adds the limits and versions that a long-lived agent needs, and ends in the review a lead can run.

Mark every answer **decided**, **guess (?)** or **open**, and put a name next to every open item. Every price, limit and
vendor fact needs a date and the URL of the provider's page; one without a date is a guess.

## 1 · Cost (Lesson 15.1)

| Rate (per million tokens) | Model | Value | Date read | Page URL |
|---|---|---|---|---|
| Input | | | | |
| Cache write and cache read | | | | |
| Output | | | | |

| Question | Answer | Decided, guess or open |
|---|---|---|
| Cost per task and cost per finished task, from how many real runs | | |
| What "finished" means (eval pass, check, accepted by a person) | | |
| Routing rule: which steps use which model, and the eval that shows the small model is enough | | |
| What triggers escalation (tool error, failed check, turn count) | | |
| Per-task cap, with the percentile it came from | | |
| Per-day cap, the alert level, and what happens at 100 percent | | |
| Cache hit rate, and where it is shown | | |
| Work that can use a batch endpoint | | |

## 2 · Latency (Lesson 15.2)

| Question | Answer | Decided, guess or open |
|---|---|---|
| Time target for a run, at which percentile (p50, p95), not an average | | |
| Critical path of a typical run, from a real trace, and the largest gap | | |
| Independent tool calls run in parallel? Which tools must stay in order | | |
| First visible output: streamed? Progress shown while tools run? | | |
| Which turns could use a smaller model, or fewer turns | | |
| Deadline for a run, and what happens when it passes | | |

## 3 · Rate limits (Lesson 15.3)

| Limit (model, tier) | Value | Date read | Runs per minute it allows |
|---|---|---|---|
| Requests per minute | | | |
| Input tokens per minute (uncached counted) | | | |
| Output tokens per minute | | | |

| Question | Answer | Decided, guess or open |
|---|---|---|
| Which limit binds first, and who else shares the same pool (evals, batch, other agents) | | |
| The one layer that retries; SDK retries set to what | | |
| Wait rule: `retry-after` first, then backoff with jitter, cap and max attempts | | |
| Errors never retried (spend cap, bad request) and the stop reason each gives | | |
| Client-side bucket: which limits, at what share of the limit | | |
| Queue: runs in flight, priority, fair share, what a person sees while waiting | | |

## 4 · Versions (Lesson 15.4)

| Part | Where it is stored | Included in the manifest hash | Decided, guess or open |
|---|---|---|---|
| Prompt | | | |
| Tools (descriptions, schemas, order) | | | |
| Skills | | | |
| Model id and settings (effort, max tokens) | | | |
| Policy (permissions, limits) | | | |

| Question | Answer | Decided, guess or open |
|---|---|---|
| Where the manifest and its parts are stored, and for how long | | |
| Version recorded on the root span of every trace (attribute name) | | |
| Rollout gates: offline evals, shadow, canary share, number of tasks before a decision | | |
| Rollback trigger, and the person allowed to flip it | | |
| Model retirement date for the id in use, and who re-tests before it | | |

## 5 · Serving (Lesson 15.5)

| Question | Answer | Decided, guess or open |
|---|---|---|
| Who serves the model: provider API, managed platform or self-hosted | | |
| Typical and longest context, in tokens | | |
| Prefix stable and first? Cache lifetime against the longest approval wait | | |
| If self-hosting was considered: an open-weight model that passes the agent evals (name, run date) | | |
| If self-hosting: throughput measured under load on this prompt mix, and the memory arithmetic for the longest session | | |
| A quantized or smaller model in use: the eval run that shows quality holds | | |

## 6 · Deployment (Lesson 15.6)

| Question | Answer | Decided, guess or open |
|---|---|---|
| Where the loop runs, and the time limit there (with date and URL) | | |
| Longest run and longest approval wait; where the run's state lives while it waits | | |
| Idempotency: job id used as the key for every tool with a side effect | | |
| Secrets: where they live, who can read them, rotation owner; none in prompts, traces or sandboxes | | |
| Sandbox: one per run, network rule, time, memory and disk limits | | |
| Scaling signal and the maximum (capped by the rate limits above) | | |
| Health checks: liveness, readiness, a synthetic task; what each alert is and who is paged | | |
| Rollback path in configuration | | |

## 7 · Launch evidence

The review in the [capstone](../capstone/README.md) asks for these. Link each one:

- [ ] Traces of real runs: [trace schema](trace-schema.md) filled, and a trace with the agent version on it.
- [ ] Eval results for the version being launched: [eval suite starter](eval-suite-starter.md).
- [ ] The [agent threat model](agent-threat-model.md), with every open risk owned.
- [ ] The [permission policy](permission-policy.md) and the approval rule for each tool that sends or writes.
- [ ] This checklist, with no empty row.

## Done when

- [ ] every price and limit has a date and a page URL;
- [ ] cost per finished task is worked out from real runs, with a per-task and a per-day cap;
- [ ] a time target exists as a percentile for a run, and the critical path of one run is written down;
- [ ] one layer retries, `retry-after` is honoured, and the binding rate limit is known;
- [ ] the agent's version is a hash of all its parts, is in every trace, and a rollback trigger and a person exist;
- [ ] the deployment plan covers where it runs, secrets, sandbox, scaling, health checks and rollback;
- [ ] every open item has a name next to it.
