# REPORT-06 · Wave 4: Modules 9, 10 and 11

## Done
- **Module 9 · Long-running tasks** (9.1–9.6), with the kit tool `long-run-runbook`.
  - Dispatch v7: `dispatch/dispatch/progress.py` and `loop_v5.py` resume a killed run from a progress file, a
    checkpoint and an outbox. Cassette `9.2-batch`.
- **Module 10 · Agent architectures** (10.1–10.6), with the kit tool `architecture-decision-record`.
  - Dispatch v8: `dispatch/dispatch/orchestrator.py` (starter): an orchestrator with isolated workers, tool
    subsets, a token budget and one span per agent. Seven cassettes `10.5-*` (32 cassettes in all).
- **Module 11 · Choosing a harness** (11.1–11.7), with the kit tool `harness-decision-record`.
  - Dispatch v9: `dispatch/dispatch/port_pydantic.py`, a port to Pydantic AI replayed offline from cassettes.
- Facts: `docs/facts/2026-12-14-m09-extra.md`, `-m10-extra.md`, `-m11-extra.md`.

## Checks per lesson
| Lesson | Check |
|---|---|
| 9.1 | Code: task-list state machine (one in progress, blocked needs a note) |
| 9.2 | Code card; local `python -m check 9.2` (10 checks: resume, no repeated send via the outbox) |
| 9.3 | Code: loop with stop conditions (budget, stall) |
| 9.4 | Code: trigger handler with dedup and a lock |
| 9.5 | Code: background job queue with heartbeats |
| 9.6 | Check it `markdownSections`: the long-run runbook |
| 10.1 | Code: parse a ReAct trace and flag bad steps |
| 10.2 | Code: topological executor with re-plan |
| 10.3 | Code: critique loop that stops on an external check |
| 10.4 | Code: retrieval loop with a sufficiency rule and citation check |
| 10.5 | Code card; local `python -m check 10.5` (6 checks: merge, isolation, tool subsets, approval, budget, spans) |
| 10.6 | Check it `agentCard` (A2A) |
| 11.1–11.6 | Code and Check it cards per lesson (registries in `app/src/lib/check/modules/m11.js`) |
| 11.7 | Local `python -m check 11.7` (8 checks; SKIPPED with exit 0 when `pydantic_ai` is missing) |

## Shared-file changes
- `app/src/lib/check/agent.js`: `agentCard` now reads the camelCase wire form the A2A spec requires
  (`supportedInterfaces`, `protocolBinding`, …). It still accepts the proto's snake_case names, with a warning.
  Lesson 10.6, its card and keys now teach camelCase. New tests in `app/test/check.test.js`.
- `dispatch/check/__main__.py`: exercises may declare `requires=(module, message)`; the check prints SKIPPED and
  exits 0 when the module is missing.
- `dispatch/tests/test_check.py`: skips an exercise whose `requires` module is not importable.
- `docs/facts/2026-12-14-mcp-a2a-skills.md`: the camelCase wire form is stated in the spec, not inferred.
- `BRIEF-module-writer.md`: "Done when" now includes the `uv run` command for framework checks.

## Review
One independent Opus reviewer read the wave. It ran every "What you should see" it could and spot-checked facts
against primary sources (A2A spec §5.5 and `A2A-Version`; OpenAI Agents SDK `RunState`; Pydantic AI deferred tools;
Huntley's Ralph post; Claude Code `ANTHROPIC_BASE_URL`). It found 6 must-fix and 14 smaller issues, all fixed:
- The 9.6 kit headings did not match the Check it card, so a copied template failed. Renamed.
- 11.2 said the Claude Agent SDK can only be tested live; now says there is no in-process fake model, and that a
  local endpoint through `ANTHROPIC_BASE_URL` was not tried.
- 11.7 was never exercised by the plain test run (framework missing). The `uv run` command below runs it.
- Output mismatches in 9.5, 10.3 and 11.3; 9.4 relied on a redelivery that never comes for an acknowledged event;
  10.1 overstated API-side schema checks; the 11.7 starter passed one check by doing nothing (now 0/8).
- `PYDANTIC_AI_NO_BANNER` and `PYDANTIC_AI_NO_VERSION_CHECK` were confirmed in the 2.81.0 source.

## Evidence
- `python3 tools/make_cassettes.py`: 32 cassettes.
- `python3 -m unittest discover -s dispatch/tests`: OK (1 skipped: 11.7 without pydantic_ai).
- `uv run --offline --with pydantic-ai-slim==2.81.0 --python 3.13 python -m unittest discover -s dispatch/tests`:
  OK, nothing skipped (11.7 good passes, bad and starter fail).
- `cd app && npm test`: 258 pass, 0 fail. `npm run build`: done.
- `python3 tools/curriculum.py`: 16 modules, 95 lessons. `publish-guard.sh tree`: ok.
- Lengths: sections 1–6 between about 1,000 and 1,600 words (10.5 is longer because it carries the lab); video
  scripts 400–600 words.

## Model rule (Opus plans, Sonnet does the leg work)
- Three Sonnet writers wrote the modules; one Sonnet fixer applied the review fixes. Opus wrote the briefs, made
  the fact and validator decisions (the A2A camelCase change was done directly), reviewed, and wrote this report.
- It worked: the Sonnet output passed its own checks, and the mistakes the Opus review found were of the kind
  checks do not catch (a template that does not match its validator, stale output lines, an overstated claim).
  The Sonnet fixer skipped one of fourteen fixes and said so; Opus applied it.

## Overlap with "Working with AI agents" (open owner decision)
- 9.5 Background agents and 10.5 Orchestrator and workers ↔ its Module 13 (background and parallel agents).
- 9.1–9.3 long tasks ↔ its 4.2 and 4.5 (sessions, context and cost) and 13.4–13.6, from the user's side.
- 9.4 Scheduled and triggered runs ↔ its 14.1 (CI and code review).
- 10.2 routing by difficulty ↔ its Module 7 (models and effort).
- 11.2 Claude Agent SDK ↔ its Claude Code lessons (using the tool there, building on its SDK here).
The other course teaches using coding agents; this one teaches building one. No lesson repeats another's
exercise.

## Not verified
- Vendor versions and dates checked only by the writers against docs that day: langgraph 1.3.3, crewai 1.15.52,
  @mastra/core 1.89.0, ai 7.1.5, ADK 2.16.1, MAF 1.27.0, MCP Tasks extension fields, LangGraph's default
  recursion limit. They are dated "as of December 2026" in the lessons.
- The Anthropic multi-agent figures (4×, 15×, 80%) and the ReWOO and Huang et al. figures were read by the writer,
  not re-read by the reviewer.
- A2A joining the Agentic AI Foundation: hedged as "the project's site says".
- The 11.7 port on Python versions other than 3.13.
- Forward links to Modules 12–15 resolve only once wave 5 writes them.
