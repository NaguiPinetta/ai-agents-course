# TASK-07 · Wave 5: Modules 12–15 and the capstone

**Mode:** Claude implements directly, following the owner's model rule.
- Opus (this session) designs each module in the writer prompts, decides on facts, and does the final review.
- Four **Sonnet** writer subagents produce the content, checks and fixtures, following `BRIEF-module-writer.md`.
- One independent **Opus** reviewer reads the wave before it is committed.

## Why
The last production wave. Dispatch gets OpenTelemetry-shaped traces (v10), an eval suite that can gate CI (v11),
hardening against injection and data leaks (v12), and production controls (v13). The capstone closes the course.

## Scope
- **Module 12 · Observability** (12.1–12.5), kit tool `trace-schema`.
  - Local check 12.1: `dispatch/dispatch/tracing.py` writes GenAI-convention spans as JSONL, with content off by
    default. Check it: `traceJsonl`.
- **Module 13 · Evaluation and testing** (13.1–13.7), kit tool `eval-suite-starter`.
  - Local check 13.3: `dispatch/dispatch/evals.py` runs eval cases over cassettes, checks trajectories and exits
    non-zero on a failure. Check it: `evalCases`.
- **Module 14 · Security and ethics** (14.1–14.6), kit tool `agent-threat-model`.
  - Local check 14.2: `dispatch/dispatch/guard.py` tracks untrusted input and blocks the trifecta's exfiltration
    leg, and redacts PII in traces.
- **Module 15 · Agents in production** (15.1–15.6), kit tool `production-readiness-checklist`.
  - Local check 15.3: `dispatch/dispatch/router.py` does model routing under a budget and retries on rate limits
    with backoff that honours `retry-after`.
- **Capstone** `course/capstone/README.md`: Dispatch v13 passes every local check. The learner's own agent gets a
  harness document reviewed against the kit tools, and a 30-minute launch review.

## Overlap
"Working with AI agents" covers CI and code review with agents (its M14) and agent security from the user's side.
REPORT-07 lists the overlapping pairs.

## Done when
- The brief's commands pass, and `npm run build` succeeds.
- The Opus review findings are fixed or listed.
- REPORT-07 is written.
