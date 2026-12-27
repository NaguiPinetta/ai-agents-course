# Module 15 · Agents in production

You put numbers and names on everything that decides whether an agent can run every day: what a finished task costs, how long a run takes, which limits stop it, which version is live, what the serving side does with your prompts, and where the loop runs.

| | Page | Time |
|---|---|---|
| 15.1 | [Cost management and model routing](15-1-cost-management-and-model-routing.md) | 25 min |
| 15.2 | [Latency](15-2-latency.md) | 25 min |
| 15.3 | [Rate limits](15-3-rate-limits.md) | 35 min |
| 15.4 | [Prompt and agent versioning](15-4-prompt-and-agent-versioning.md) | 25 min |
| 15.5 | [Inference engineering](15-5-inference-engineering.md) | 25 min |
| 15.6 | [Deployment options](15-6-deployment-options.md) | 25 min |

**Builds on:** AI Engineering Module 07 Production AI Infrastructure (deploying, model serving, self-host or API, gateways and routing, caching, queues) and its kit tool, the serving-and-cost plan. That module placed a model call in production. This one places a loop that makes dozens of calls, waits for people and acts in the world.
**Dispatch after this module:** v13, shipped. `dispatch/router.py` routes each turn between a small and a large model under a per-task budget, and retries rate limits and overload errors, waiting exactly as long as `retry-after` says. `python -m check 15.3` passes.
**Adds to the kit:** the [production readiness checklist](../../kit/production-readiness-checklist.md).

Prices, limits and product facts in these lessons are dated "as of December 2026" and cited. Where a number is invented to show a method, the lesson says so.

## Milestone: use it at work

- **At work you can now:** say what a finished task costs and why, set the budget and the retry rules that keep a bad day small, version the whole agent so any run can be traced to what it ran, and write down where it runs.
- **Tool:** [Production readiness checklist](../../kit/production-readiness-checklist.md), kept next to your agent's code and linked from section 15 of your harness document.
- **Harness document section:** 15, which now holds the prices, limits, versions, serving facts and deployment plan, each marked decided, guess (?) or open.
- **Done when:**
  - [ ] cost per finished task is worked out from real runs, with a per-task and a per-day cap, and every price has a date and a URL;
  - [ ] the run's time target is a percentile, and its critical path from a real trace is written down;
  - [ ] one layer retries, `retry-after` is honoured, and you know which rate limit your agent hits first;
  - [ ] the agent has a manifest hash that is in every trace, plus a rollback trigger and a person who may use it;
  - [ ] the deployment plan names where the loop runs and its time limit, where secrets live, the sandbox rule, the scaling signal and the health checks.
- **Local check:** `python -m check 15.3` replays a small and a large model from cassettes and verifies the router: it starts small, escalates on a tool error or after N turns, stops with `budget`, waits exactly `retry-after`, backs off with jitter without it, and stops with `provider_error` when retries run out.
