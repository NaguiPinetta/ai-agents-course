# TASK-06 · Wave 4: Modules 9, 10 and 11

**Mode:** Claude implements directly, following the owner's model rule.
- Opus (this session) designs each lesson in the writer prompts, decides on facts, and does the final review.
- Three **Sonnet** writer subagents produce the content, checks and fixtures, following `BRIEF-module-writer.md`.
- One independent **Opus** reviewer reads the wave before it is committed.

## Why
Production wave 4. Dispatch gains resume from a progress file (v7), a planner and workers (v8), and a port to a
framework harness (v9).

## Scope
- **Module 9 · Long-running tasks** (9.1–9.6), with the kit tool `long-run-runbook`.
  - Local check: `progress.py` plus `loop_v5.py`, which resumes a killed run from a progress file and a
    checkpoint.
- **Module 10 · Agent architectures** (10.1–10.6), with the kit tool `architecture-decision-record`.
  - Check it: `agentCard` (A2A).
  - Local check: planner and workers over cassettes.
- **Module 11 · Choosing a harness** (11.1–11.7), with the kit tool `harness-decision-record`.
  - Local check `11.7`: port Dispatch to Pydantic AI or the OpenAI Agents SDK, replayed offline from cassettes
    (pattern in `tools/replay-probe/probe.py`).
  - The check skips cleanly when the framework is not installed, and sets `PYDANTIC_AI_NO_VERSION_CHECK=1`.
  - The tests also skip when the framework is not installed.

## Overlap
"Working with AI agents" covers background and parallel agents (its M13) and long tasks from the user's side.
REPORT-06 lists the overlapping pairs.

## Done when
- The brief's commands pass, and `npm run build` succeeds.
- The Opus review findings are fixed or listed.
- REPORT-06 is written.
