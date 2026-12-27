# Module 2 · The agentic loop by hand

You write the loop every agent runs, with no framework: reason, act, observe, with limits, an approval gate and a
trace from the first line. Then you see when not to use a loop at all, and map the ten parts of a harness that the
rest of the course builds.

| | Page | Time |
|---|---|---|
| 2.1 | [Reason, act, observe: what the model does and what the harness does](2-1-reason-act-observe-what-the-model-does-and-what-the-harness-does.md) | 25 min |
| 2.2 | [Writing the loop](2-2-writing-the-loop.md) | 25 min |
| 2.3 | [Workflows vs agents: prompt chaining and routing](2-3-workflows-vs-agents-prompt-chaining-and-routing.md) | 25 min |
| 2.4 | [Parallelization and evaluator-optimizer](2-4-parallelization-and-evaluator-optimizer.md) | 25 min |
| 2.5 | [Limits as code: steps, tokens, money and time](2-5-limits-as-code-steps-tokens-money-and-time.md) | 25 min |
| 2.6 | [The harness map](2-6-the-harness-map.md) | 25 min |

**Builds on:** AI Engineering L19, L21, L24 (limits, approval gate, traces); L73 hand-written loop.
**Dispatch after this module:** v0, a hand-written loop that passes the offline check on five recorded runs, and
`loop_v1.py`, the same loop with a budget for turns, tokens, money and time.
**Adds to the kit:** the [loop contract](../../kit/loop-contract.md).

## Milestone: use it at work

- **At work you can now:** read any agent loop, yours or a framework's, and say how it handles parallel calls,
  tool errors, denials, cut-off replies and runaway runs.
- **Tool:** [Loop contract](../../kit/loop-contract.md), kept next to the agent's code.
- **Harness document section:** 2, the loop's stop reasons, limits, approval rule and error policy, and the harness map.
- **Done when:**
  - [ ] every stop reason the loop reports is listed, with what the caller does for each;
  - [ ] the turn, token, money and time limits are numbers with reasons, not defaults nobody chose;
  - [ ] every tool that sends, writes or spends passes an approval check in code, before it runs;
  - [ ] a denial and a tool error each reach the model as a result, shown in a test.
- **Local check:** `python -m check 2.2` replays five cassettes and verifies trajectory, approvals, limits and trace;
  `python -m check 2.5` replays an expensive run and a slow run (on a fake clock) and verifies that the loop stops
  on its token, money and time limits before the next tools run.
