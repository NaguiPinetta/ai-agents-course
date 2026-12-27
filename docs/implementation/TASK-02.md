# TASK-02 · Wave 1: Modules 0, 1 and 2

**Mode:** Claude implements directly (three module-writer subagents in parallel, one per module, briefed by
`docs/implementation/BRIEF-module-writer.md`; this session reviews, integrates, tests and commits).

## Why
Production wave 1 of the approved plan (`docs/curriculum.md`). TASK-01 delivered the engine, both check levels
and exemplar lesson 2.2.

## Scope
- Module 0 · Orientation (0.1–0.5), with the kit tool "Agent inventory". Lesson 0.5 sets up the learner's
  Dispatch copy and runs `python -m check --list`. Add `dispatch/record.py`, which records real cassettes with
  the learner's own key. It is optional and the course never runs it; it uses only the standard library
  (urllib) and refuses to run without a key in the environment. Its local check validates a cassette file's shape
  offline.
- Module 1 · LLM basics from the loop's seat (1.1–1.5), with the kit tool "Loop cost sheet". Mostly Code cards
  (token growth, cost arithmetic, cut-off handling, structured output parsing).
- Module 2 · lessons 2.1, 2.3, 2.4, 2.5, 2.6 (2.2 exists), with the kit tool "Loop contract". Local checks where
  Dispatch changes (2.5 limits as code: tokens, money, time).
- Small engine fix: the home page's plural wording ("1 modules · 1 lessons").

## Not in scope
Diagrams (placeholders only), videos, Modules 3 and later.

## Done when
- All the commands in the brief's "Done when" pass after integration, and `npm run build` succeeds.
- REPORT-02 lists the per-lesson checks, the facts added, and what was not verified.
