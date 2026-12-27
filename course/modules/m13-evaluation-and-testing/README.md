# Module 13 · Evaluation and testing

You find out what your agent gets wrong by reading its traces, test the harness around the model with no model at all,
score what the agent did (its trajectory) with cases that can fail a build, add a calibrated judge for what rules
cannot decide, bring people in with a sampling rule and a labelling guide, and learn what public benchmarks say and
do not say about your agent.

| | Page | Time |
|---|---|---|
| 13.1 | [Error analysis on traces](13-1-error-analysis-on-traces.md) | 25 min |
| 13.2 | [Unit and integration tests for a harness](13-2-unit-and-integration-tests-for-a-harness.md) | 25 min |
| 13.3 | [Trajectory evaluation](13-3-trajectory-evaluation.md) | 35 min |
| 13.4 | [LLM-as-judge for agents](13-4-llm-as-judge-for-agents.md) | 25 min |
| 13.5 | [Human-in-the-loop evals](13-5-human-in-the-loop-evals.md) | 25 min |
| 13.6 | [Eval datasets, simulated users and multi-turn evals](13-6-eval-datasets-simulated-users-and-multi-turn-evals.md) | 30 min |
| 13.7 | [Benchmarks: what they measure and what they do not](13-7-benchmarks-what-they-measure-and-what-they-do-not.md) | 25 min |

**Builds on:** AI Engineering L25 (three layers of evaluation), L29 (testing practice), L47 (agent evaluation), L70
(regression suites in CI) and its kit tool, the eval and threat plan.
**Dispatch after this module:** v11, `dispatch/evals.py`: an eval suite that replays cases over cassettes, checks every
trajectory key and exits 1 when a case fails, so it can gate CI. Five cases ship in `evals/cases.json`, one of them a
deliberately bad trajectory.
**Adds to the kit:** the [eval suite starter](../../kit/eval-suite-starter.md).

Running agents in CI and reviewing agent-written code, as a user, is covered in the Working with AI agents course
(its CI and code review module). This module builds the evals that decide whether an agent change may ship.

## Milestone: use it at work

- **At work you can now:** name the failure categories of your agent from counted traces, run a suite of trajectory
  cases that fails a build, say how far a judge can be trusted from two numbers, and say whether a benchmark claim
  applies to your task.
- **Tool:** [Eval suite starter](../../kit/eval-suite-starter.md), kept next to the agent's code (for example
  `docs/eval-suite.md`, with the case file beside it).
- **Harness document section:** 13, the failure categories, the test layers, the case file and its gate, the judge
  and its calibration, the review queue and the benchmark notes.
- **Done when:**
  - [ ] the top failure categories of your agent are counted from at least 20 read traces, with a named owner;
  - [ ] tools, schemas and policy have tests that run without a model, and at least one cassette integration test;
  - [ ] a case file holds at least five cases, one of them known to fail on a bad trajectory, and the run command exits non-zero on a failure;
  - [ ] every judge has a narrow binary question and a calibration with true-positive and true-negative rates;
  - [ ] a reviewer, a sampling rule and a labelling guide exist, and denied approvals feed the case file.
- **Local check:** `python -m check 13.3` replays five cassettes and the cases around them, and verifies that each
  expect key is enforced (tools, tools_in_order as an ordered subsequence, not_tools, stop, max_turns,
  answer_contains, approvals), that one broken case does not hide the others, and that `main()` exits 1 on a failure.
