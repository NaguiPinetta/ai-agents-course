# Module 7 · Loop control

Your loop meets failure in three places: the provider, the tools and the model itself. This module adds what
recovers from each: retries with backoff, checks that feed the truth back, middleware and hooks around the model
call and the tool call, and controls that stop a run that has lost its way.

| | Page | Time |
|---|---|---|
| 7.1 | [Retries and error recovery](7-1-retries-and-error-recovery.md) | 25 min |
| 7.2 | [Feedback loops and verification](7-2-feedback-loops-and-verification.md) | 25 min |
| 7.3 | [Middleware around the model call and the tool call](7-3-middleware-around-the-model-call-and-the-tool-call.md) | 25 min |
| 7.4 | [Hooks](7-4-hooks.md) | 30 min |
| 7.5 | [Control flow: budgets, circuit breakers and doom loops](7-5-control-flow-budgets-circuit-breakers-and-doom-loops.md) | 25 min |

**Builds on:** AI Engineering L24 (limits) and L29 (Testing AI Systems).
**Dispatch after this module:** v5, `loop_v3.py` with retries on provider errors, a hook system (`hooks.py`) that
blocks a reply breaking the refund rule, and a doom-loop stop.
**Adds to the kit:** the [hook and recovery map](../../kit/hook-and-recovery-map.md).

Using hooks in Claude Code and Codex, as a user of coding agents, is taught in the Working with AI agents course
([Module 9](https://github.com/NaguiPinetta/ai-agents-at-work-course/tree/main/course/modules/m09-hooks)). This
module builds a hook system into your own harness.

## Milestone: use it at work

- **At work you can now:** say, for any agent loop, what happens when the provider fails, when an action silently
  does nothing, when a rule is about to be broken, and when the run repeats itself.
- **Tool:** [Hook and recovery map](../../kit/hook-and-recovery-map.md), kept next to the agent's loop
  (for example `docs/hook-and-recovery-map.md`).
- **Harness document section:** 7, the retry policy, the checks after actions and before "done", the middleware
  order, the hook table and the control-flow stops.
- **Done when:**
  - [ ] every layer that retries a model call is listed, with its count and the statuses it retries, and no tool is re-run by a retry;
  - [ ] the riskiest action has a check that reads the world back, and its failure reaches the model;
  - [ ] every rule the agent must never break is a `before_tool` hook with a block reason written for the model, and a test;
  - [ ] it is written down whether each hook fails open or closed;
  - [ ] the run stops with a named reason on a repeated call, and a test shows it.
- **Local check:** `python -m check 7.5` replays an overloaded provider, an outage and a bad request (retries,
  waits and when to give up), checks the hook registry and a hook that blocks `send_reply` under the refund rule,
  and replays a model that repeats the same search (`doom_loop`).
