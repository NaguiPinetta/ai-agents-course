# TASK-03 · Wave 2: Modules 3, 4 and 5

**Mode:** Claude implements directly. Three module-writer subagents work in parallel, one per module, briefed by
`docs/implementation/BRIEF-module-writer.md`. This session reviews, integrates, tests and commits.

## Why
Production wave 2 of the approved plan. Dispatch moves from v1 (the loop with limits) to tools designed for a
model (Module 3), the same tools served over MCP (Module 4), and instructions and skills loaded on demand
(Module 5).

## Scope
- **Module 3 · Agent tools** (3.1–3.7), with the kit tool "Tool contract".
  - Check it cards with `toolDefinition` in all three shapes.
  - A local check where the learner writes `dispatch/dispatch/tools_v2.py`: better descriptions, an
    `update_ticket` tool with an enum, and tool errors that tell the model how to recover.
- **Module 4 · MCP in depth** (4.1–4.7), with the kit tool "MCP server card".
  - Check it cards with `serverJson`, `mcpbManifest` and `toolDefinition` (MCP shape).
  - A local check where the learner writes a minimal stdio MCP server for Dispatch's tickets, using only the
    standard library. Protocol details come only from `docs/facts/2026-12-14-mcp-a2a-skills.md`, or are verified
    and added to the facts.
- **Module 5 · System prompts, skills and plugins** (5.1–5.5), with the kit tool "Skill and plugin set".
  - Check it cards with `skillMd` and `pluginJson`.
  - A local check where the learner writes `dispatch/dispatch/skills.py`: skill names and descriptions go in the
    system prompt, and the body is loaded on demand through a tool.

## Overlap rule
Do not repeat what the "Working with AI agents" course (`{workspace}/ai-agents-at-work-course`, read only)
teaches. That course covers using skills, MCP, plugins and hooks in coding agents (its M8, M10). This course
covers building and serving them in your own harness. Link to its lessons where useful. REPORT-03 lists the
overlapping lessons for the owner's open decision.

## Done when
- Every command in the brief's "Done when" passes after integration, and `npm run build` succeeds.
- REPORT-03 lists the checks for each lesson, the facts added, the overlap and anything not verified.
