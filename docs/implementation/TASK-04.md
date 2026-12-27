# TASK-04 · Wave 3: Modules 6, 7 and 8

**Mode:** Claude implements directly. Three module-writer subagents (one per module, using
`BRIEF-module-writer.md`), then review, integration, tests and a commit in this session.

## Why
Production wave 3. Dispatch gains compaction and file memory (v4), hooks and recovery (v5), and a sandbox and
approvals (v6).

## Scope
- **Module 6 · Context and memory** (6.1–6.7). Kit tool `context-and-memory-policy`. Local check: a compaction
  and file-memory module.
- **Module 7 · Loop control** (7.1–7.5). Kit tool `hook-and-recovery-map`. Local check: a hooks and middleware
  module, retries with backoff on scripted provider errors, and doom-loop detection.
- **Module 8 · Human in the loop and sandboxing** (8.1–8.5). Kit tool `permission-policy`. Check it:
  `permissionPolicy`. Local check: a policy engine with deny > ask > allow, a workspace path jail, and an
  approval record in the trace.

Kit names are the ones `tools/curriculum.py` uses (see docs/outline.md).

## Overlap rule
The "Working with AI agents" course (`{workspace}/ai-agents-at-work-course`, read only) covers context and cost
in M4, permissions and sandboxing in M6, and hooks in M9, all as a user of coding agents. This course builds them
in your own harness. Link to its lessons; do not repeat them. REPORT-04 lists the overlapping pairs.

## Done when
The brief's "Done when" commands pass after integration, `npm run build` succeeds, and REPORT-04 is written.
