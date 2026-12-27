# REPORT-04 · Wave 3: Modules 6, 7 and 8

## Done
Three module-writer subagents (Opus) wrote the modules. The 5-hour limit stopped the Module 6 writer once; it
resumed from its own files. This session integrated and verified the work.

| Lesson | Code cards | Check it | Local |
|---|---|---|---|
| 6.1 | measure the window from usage | | |
| 6.2 | clear old tool results, keep call and result pairs | | `6.2` (9 checks: `compaction.py` and `loop_v2.py`, compacts at 30k tokens, the task stays first) |
| 6.3 | cache hit ratio for both providers | | |
| 6.4 | offload a result, read it back in pages | | |
| 6.5 | consolidate episodes into facts with sources | | |
| 6.6 | bag-of-words retrieval with namespaces | | `6.6` (5 checks: `memory.py`, supersede, real deletion) |
| 6.7 | decay, TTL by source, supersede, forget | | |
| 7.1 | backoff schedule (jitter injected) | | (retry checks in `7.5`) |
| 7.2 | check after acting | | |
| 7.3 | middleware chain | | |
| 7.4 | | | (hook checks in `7.5`) |
| 7.5 | circuit breaker; doom-loop detector | | `7.5` (13 checks: `hooks.py` and `loop_v3.py`, retries on 529/429, no retry on 400, the refund-rule hook, `doom_loop`) |
| 8.1 | | `markdownSections` (sandbox profile) | |
| 8.2 | read and write zones in a path jail | | (jail checks in `8.3`) |
| 8.3 | policy decision with globs | `permissionPolicy` | `8.3` (10 checks: `policy.py`, `workspace.py` and `loop_v4.py`, deny > ask > allow, path escape, decisions in the trace) |
| 8.4 | loop with inbox: steer, cancel, pause, resume | | |
| 8.5 | approval renderer (the effect, diffs) | | |

- **Kit tools:** `context-and-memory-policy`, `hook-and-recovery-map` and `permission-policy`.
- **Facts:** `docs/facts/2026-12-14-m06-extra.md`, `-m07-extra.md` and `-m08-extra.md`, fetched 2026-12-18.
  - Context editing and compaction.
  - Cache breakers and the memory tool.
  - OpenAI compaction and cache routing.
  - Provider error codes and retry headers, SDK retry defaults.
  - Agent SDK hook semantics, LangChain and Microsoft middleware, Fowler's circuit breaker.
  - gVisor, Firecracker, Docker isolation flags.
- **Fix during integration:** `decide()` in `agent.js` now matches argument patterns (globs on the argument
  values), as the learner's `policy.json` does. A rule's `args` is validated, and `expect` keys can carry
  arguments (`'send_reply {"ticket_id":"T-1044"}'`). A test was added. The 8.3 Check it card still uses
  tool-name rules only; argument rules could be added to it later.

## Evidence
- `npm test`: 200 pass, 0 fail. `python3 -m unittest discover -s dispatch/tests`: OK.
  - Good solutions pass: 6.2, 6.6, 7.5 (13/13) and 8.3 (10/10).
  - Bad solutions fail: 7.5 at 11/13, 8.3 at 3/10. Starters score 0.
- `npm run build` succeeds. `curriculum.py`: 16 modules, 95 lessons. Publish guard (tree): ok.
- Sections 1–6 run 1,347 to 1,623 words. Lessons with code blocks run slightly over 1,600, since code counts
  toward the total. Video scripts run 440 to 480 words.
- Browser: the home page lists 9 modules and 52 lessons (see REPORT-05 for the navigation checks).

## Overlap with "Working with AI agents" (open owner decision)
| This course | Working with AI agents |
|---|---|
| 6.1, 6.2 Context in a loop; context rot and compaction | 4.3 The context window and context rot; 4.4 Compact, clear or start fresh |
| 6.3 Prompt caching for agents | 4.6 Cost: pricing, usage limits, caching and budgets |
| 6.4 Tool output offloading | 4.5 Keep a context document current |
| 6.7 Forgetting and aging | 4.1 Manage sessions |
| 7.2 Feedback loops and verification | 11.1 Why looks-right is not done; 11.2 Tests by default |
| 7.4 Hooks | 9.1 Hook events and matchers; 9.3 Hook inputs and outputs; 9.5 Codex hooks side by side |
| 8.1 Sandboxing | 6.2 Codex sandbox modes; 6.4 Sandboxing, and why skipping approvals is a choice |
| 8.2 The file system as a workspace | 4.2 |
| 8.3 Permissions and approvals | 6.1 Permission modes; 6.3 |
| 8.4 Steering and interrupts | 4.1 |
| 8.5 Approvals people actually read | 6.4 |

In every pair, this course builds the mechanism into your own harness, and the other course uses it in Claude Code
and Codex. The lessons link the other course and do not repeat it; most of the linked pages are not written yet.

## Process note
This wave's writers ran on Opus. The owner's new rule (Sonnet does the writing, Opus plans and reviews) starts with
wave 4. The template change in TASK-05 was the first Sonnet job: it applied three patches cleanly in one pass, and
the Opus browser review found nothing to fix.

## Not done / not verified
- Links to later-module pages (9, 10, 12, 13, 14) resolve only once those waves land.
- Left out as unverified: Anthropic's placeholder text for a cleared tool result, OpenAI's cache-routing hash
  length, vector database vendor claims, the meaning of `stop_hook_active`, and non-Python OpenAI SDK retry
  defaults.
- Self-validation only; not independent.
