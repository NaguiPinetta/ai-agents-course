# REPORT-02 · Wave 1: Modules 0, 1 and 2

## Done
Three module-writer subagents (briefed by `BRIEF-module-writer.md`) wrote the modules. This session reviewed and
integrated the work, ran the tests and the build, and checked the pages in the browser. A rate limit, and then a
pause for the weekly limit, interrupted all three writers once; each was resumed from its own work on disk.

| Lesson | Checks |
|---|---|
| 0.1–0.3 | Check yourself only |
| 0.4 | Check it (`markdownSections`, agent inventory) |
| 0.5 | local `0.5` (5 checks: learner-written cassette shape and replay, `record.py` refuses without a key) |
| 1.1 | Code: turns that fit in the window |
| 1.2 | Code ×2: run input tokens, cost with or without cache · local `1.2` (cost meter, 6 checks) |
| 1.3 | Code: assemble a streamed tool call from partial JSON |
| 1.4 | Code ×2: cut-off policy, structured output validation · Check it (`toolDefinition`, strict) |
| 1.5 | Code: model choice by cost per finished task |
| 2.1 | Code: one step with an allow-list in code |
| 2.2 | (TASK-01) Code: the loop · local `2.2` |
| 2.3 | Code ×2: chain with gates, router |
| 2.4 | Code ×2: fan-out and aggregate, evaluator-optimizer |
| 2.5 | local `2.5` (9 checks: `limits.py` Budget, `loop_v1.py`; stops `max_tokens_budget`, `max_cost`, `deadline`) |
| 2.6 | Check it (`markdownSections`, the ten harness parts) |

- **Kit tools:** `agent-inventory`, `loop-cost-sheet` and `loop-contract`.
- **Facts:** `docs/facts/2026-12-14-m00-extra.md`, `-m01-extra.md` and `-m02-extra.md`, with the endpoints and
  headers `record.py` uses, context windows, caching usage fields, thinking and streaming events, structured
  outputs, and "Building effective agents".
- **`dispatch/record.py`:** optional; the learner uses it with their own key. It uses only the standard library and
  exits 2 without a key. It was never run against a real API; it was tested with a stubbed network only.
- **Fixes during integration:**
  - The test harness now overlays every solution file type, not only `.py`, because 0.5 needs a JSON cassette.
  - The `toolDefinition` strict profile now requires every field only for the OpenAI shape, because Anthropic
    strict tools allow optional fields (per the m01 facts). A test was added.
  - Home page plural wording.
  - The cassette generator is split per module (`tools/cassettes/mNN.py`).
  - The reference loop is in `dispatch/tests/solutions/_reference/`.
- **Commit email** (asked by the coordinating {ops-notes} session on the owner's behalf):
  - The repo's `user.email` is the owner's GitHub no-reply address.
  - Every earlier local commit was rewritten to it. None had been pushed, and there is no remote.
  - Names and messages are unchanged. Two dates were reset by the first rewrite and restored with `commit-tree`.
  - `git log --format='%ae %ce' | sort -u` shows only the no-reply address.
  - The old commits are kept only in the local reflog; no backup branch was made.
  - The fictional Dispatch emails are now `*@example.com`.
  - The updated shared publish guard is committed.

## Evidence
- `cd app && npm test` → 76 pass, 0 fail. This covers every exercise (solution passes; starter and wrongs fail),
  every keys file, every Check it sample and wrong, and the new strict-shape test.
- `python3 -m unittest discover -s dispatch/tests` → OK. The good solutions pass 0.5 (5/5), 1.2 (6/6), 2.2 (8/8)
  and 2.5 (9/9); the bad solutions and the starters fail.
- `npm run build` → "Wrote site to build". `curriculum.py` → 16 modules, 95 lessons. The publish guard passes for
  the tree and for the range.
- Browser (built site): the home page lists 3 modules and 16 lessons. In lesson 2.6, the Check it card marks the
  present headings ✓ and lists each missing one ✗.
- Words in sections 1–6: 1,309–1,542 per lesson, except 2.5 at 1,638 (its code blocks count). Video scripts:
  428–563 words.

## Overlap with "Working with AI agents" (`ai-agents-at-work-course`; open owner decision)
That course teaches *using* coding agents (Claude Code and Codex); this one teaches *building* them. In this wave
the only overlap is lesson 1.1 (context window as the loop fills it), which touches its 4.3 (context window and
context rot). Bigger overlaps come later: its M6 (permissions and sandboxing), M8 (skills), M9 (hooks) and M10 (MCP
and plugins) against our Modules 7–9. Each later REPORT lists them per lesson.

## Not done / not verified
- Links to lessons in later modules (3.2, 6.x, 7.1, 8.x, 10.x, 13.x, 15.x) point to pages that do not exist yet.
- Model ids and real prices are deliberately absent: example rates are labelled as such, and `record.py --model`
  has no default.
- Self-validation only; not independent.
