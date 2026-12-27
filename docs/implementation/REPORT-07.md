# REPORT-07 · Wave 5: Modules 12–15 and the capstone

## Done
- **Module 12 · Observability** (12.1–12.5), kit tool `trace-schema`. Dispatch v10: `dispatch/dispatch/tracing.py`
  writes GenAI-convention spans as JSONL; content capture is off by default; status is UNSET on success and ERROR on
  failure; an optional `agent_version` goes on the root span.
- **Module 13 · Evaluation and testing** (13.1–13.7), kit tool `eval-suite-starter`. Dispatch v11:
  `dispatch/dispatch/evals.py` replays cases (`dispatch/evals/cases.json`, the browser YAML format as JSON), checks
  every `expect` key and exits 1 on a failure, so CI fails.
- **Module 14 · Security and ethics** (14.1–14.6), kit tool `agent-threat-model`. Dispatch v12:
  `dispatch/dispatch/guard.py` (taint tracking, outward tools blocked once tainted, PII redaction in logs), new
  world data `world_untrusted.py`, and the given helper `attack_runner.py` that judges attacks by world effects.
- **Module 15 · Agents in production** (15.1–15.6), kit tool `production-readiness-checklist`. Dispatch v13:
  `dispatch/dispatch/router.py` (small-then-large routing, per-task budget, retry with `retry-after` or backoff with
  jitter, no retry on the monthly spend cap).
- **Capstone** `course/capstone/README.md`: all 18 local check ids, the harness document for the learner's own agent
  (Check it on its 16 sections, structure only), and a 30-minute launch review.
- Facts: `docs/facts/2026-12-14-m12-extra.md` to `-m15-extra.md`, fetched 2026-12-18/19.

## Checks per lesson
| Lesson | Check |
|---|---|
| 12.1 | Code (print the trace tree); local `python -m check 12.1` (8 checks) |
| 12.2 | Code: run metrics, nearest-rank percentiles |
| 12.3 | Check it `traceJsonl` (noContent, expected ops) |
| 12.4 | Check it `markdownSections` (tool decision record) |
| 12.5 | Code: first bad step and its cause |
| 13.1 | Code: rank failure categories |
| 13.2 | Code: a stub model that checks what it is sent |
| 13.3 | Code: subsequence; local `python -m check 13.3` (8 checks) |
| 13.4 | Code: judge calibration (agreement, TPR, TNR) |
| 13.5 | Code: eval cases from approvals |
| 13.6 | Code: scripted simulated user; Check it `evalCases` |
| 13.7 | Check it `markdownSections` (benchmark transfer note) |
| 14.1 | Code: where untrusted text enters a run |
| 14.2 | Local `python -m check 14.2` (8 checks) |
| 14.3 | Code: output guardrail |
| 14.4 | Code: redactor with tricky cases |
| 14.5 | Check it `markdownSections` (identity plan) |
| 14.6 | Check it `evalCases` (denial); attacks run with `attack_runner` |
| 15.1 | Code: cost per task |
| 15.2 | Code: critical path |
| 15.3 | Code: token bucket; local `python -m check 15.3` (9 checks) |
| 15.4 | Code: manifest hash and what changed |
| 15.5 | Code: weights and KV-cache memory |
| 15.6 | Check it `markdownSections` (deployment plan) |
| Capstone | Check it `markdownSections` (16 harness-document sections) |

Local checks: good solutions pass all, bad solutions fail exactly the check they were written to fail, starters
fail all.

## Review
One independent Opus reviewer ran every local check from a scratch copy, re-ran Try it steps, recomputed all the
arithmetic in 15.1, 15.2, 15.3 and 15.5, and checked facts on primary sources (OpenTelemetry GenAI conventions and
Recording Errors, Anthropic pricing and rate-limit pages, AWS Lambda limits). It found 6 must-fix and 16 smaller
issues. All were fixed by two Sonnet fixers, except where noted below. The main ones:
- The 14.6 red-team gate passed with no guard (the 13.3 runner runs in the base world). 14.6 now runs attacks
  through `attack_runner` and says why.
- 12.1 wrote span status OK on success; the conventions say leave it unset. Tracer, check and lessons now use UNSET.
- 15.1 and 15.3 labelled a "conversation cached each turn" cost as "prefix cached". Relabelled; numbers hold.
- 15.4 put `gen_ai.agent.version` on the wrong span type; reworded as Dispatch's own addition.
- 15.3 taught the spend-cap 429 but did not check it; now a ninth check.
- Lessons in Modules 14 and 15 ran up to 1,892 words (sections 1–6, code excluded); trimmed to 1,573–1,607.

## Evidence
- `python3 tools/make_cassettes.py`: 49 cassettes.
- `python3 -m unittest discover -s dispatch/tests`: OK (1 skipped: 11.7 without pydantic_ai).
- `uv run --offline --with pydantic-ai-slim==2.81.0 --python 3.13 python -m unittest discover -s dispatch/tests`: OK.
- `cd app && npm test`: 332 pass, 0 fail. `npm run build`: done.
- `python3 tools/curriculum.py`: 16 modules, 95 lessons. `publish-guard.sh tree`: ok.
- Browser, built site: the capstone page renders 12 cards, including "Check it: the harness document".

## Model rule (Opus plans, Sonnet does the leg work)
- Four Sonnet writers wrote the modules in parallel; two Sonnet fixers applied the review. Opus designed each
  module's local check and file layout in the writer prompts, decided every review fix, fixed one leftover sentence
  in 14.2, ran the final checks and wrote this report.
- Parallel writers saw each other's half-finished files: their test runs reported each other's failures. This was
  harmless but noisy; the combined tree was clean once all four finished.
- The Sonnet writers ran long (Modules 14 and 15 over the word cap) and missed a gap between modules (14.6 relying
  on the 13.3 runner). The Opus review caught both; tests alone did not.

## Overlap with "Working with AI agents" (open owner decision)
That course has Modules 0–10 written; its M12 (security for agent users) and M14 (CI and code review) are planned.
- 12.5 Debugging from a trace ↔ its 3.5 (debugging with an agent), from the user's side.
- 13.2 and 13.3 ↔ its planned M14 (CI and code review), its 3.3 (plan, edit, test) and 9.4 (a hook that runs tests).
- 13.5 ↔ its M06 (permissions), from the approval side.
- 14.1, 14.2 and 14.6 ↔ its planned M12; 14.1 ↔ its 10.8 (extensions); 14.5 ↔ its 6.5 (secrets).
- 15.1 and 15.2 ↔ its M04 (sessions, context and cost) and M07 (models and effort). The writer did not compare
  these two in detail.
This course teaches building and operating an agent; the other teaches using coding agents.

## Not verified
- Checked against the facts files only: LangSmith, Langfuse, DeepEval and Phoenix licences and OTLP details;
  benchmark figures (SWE-bench Verified, τ-bench, GAIA, WebArena, BrowseComp); OWASP LLM01 details; MCP
  authorization rules; RFC 8693 details; OpenAI rate-limit headers; vLLM and SGLang features; Managed Agents status.
- The GDPR text could not be fetched; 14.4 states no legal requirement and says to ask a data protection contact.
- 15.3 does not check the deadline cap on `retry-after` (taught in text only).
- `evals/attacks.json` and `run_attacks.py` for 14.6 are written by the learner from the lesson; they ran in a
  scratch copy and are not shipped.
- 15.5 is 7 words over the 1,600 cap.
