# Curriculum (canonical)

Approved proposal (owner, 2026-12-14, "Yes, build it"): {proposal}.
The lesson list lives in `tools/curriculum.py` (it writes `course/SUMMARY.md` and [outline.md](outline.md)).
If the proposal and this file disagree, ask the owner.

## Position
An advanced course after AI Engineering v2.1 (`{private-source}/ai-engineer-course`). It never
re-teaches what that course covers: tool calling (L11, L20), the end-to-end agent with limits, an approval gate and
traces (L24), MCP and the Claude Agent SDK (L71–L73), agent evals (L47), context engineering (Module 04), and the kit
tools agent-spec, tool-and-mcp-register and eval-and-threat-plan. Every lesson names what it builds on (outline,
"Builds on" column) and starts where that lesson stopped.

## Shape
- 5 parts, 16 modules, 95 lessons, a capstone. About 25 minutes a lesson.
- Spine: harness engineering. Module 2 maps the ten parts of a harness; the modules after it build them.
- Every roadmap.sh AI Agents node the owner listed maps to a module (coverage table in the outline; names only).
- Each lesson: the idea, why it matters, In Dispatch, Try it (with an automatic check), Check yourself,
  Use it at work. Video scripts are written; videos come later with the owner's approval.
- Each module ends with a milestone that adds one tool to the kit (`course/kit/`).

## The running example
- **Dispatch** (`dispatch/`): an operations agent for a fictional small software team. It reads tickets and docs,
  later reproduces bugs in a sandboxed repo, drafts fixes and replies, and asks a person before anything leaves.
  Each module tags a stage (outline, "Dispatch stage" column). Python, standard library only until Module 11.
- **Your agent at work**: the [harness document](../course/kit/harness-document.md), one section per module.

## Checks
- **Browser** (`app/src/lib/check/`): agent-file validators in `agent.js` (tool definitions with Ajv 2020-12 and a
  strict-mode profile, MCP `server.json` and MCPB manifests from vendored official schemas, `SKILL.md`,
  `plugin.json`, Agent Cards, permission policies, eval cases, OpenTelemetry GenAI traces), registered per module in
  `modules/mNN.js` and shown as "Check it" cards. Python exercises (`exercises/`) run in Pyodide 314.0.8 with hidden
  tests, using the Python Developer course's runner (copied, unchanged).
- **Local** (`dispatch/check/`): `python -m check <id>` replays cassettes with sockets blocked and asserts
  trajectory, limits, approvals and trace. Cassettes are hand-written in real provider formats (Anthropic Messages,
  OpenAI Responses), not captured live; `tools/make_cassettes.py` writes them.
- **Tests**: `cd app && npm test` (validators with correct and wrong inputs; every Python exercise's solution,
  starter and wrong answers), `python3 -m unittest discover -s dispatch/tests` (every local exercise against a good
  and a bad solution, network blocked).

## Defaults (owner can change any)
1. Learners: AI engineers who finished AI Engineering v2.1 or have equal experience. The owner is starting an
   AI engineer role, so lessons favour what is used at work now.
2. Language: Python for code; TypeScript frameworks (Mastra, Vercel AI SDK) as reading.
3. Module 11 port lab: Pydantic AI, with the OpenAI Agents SDK as a second route. Offline replay of cassettes was
   verified for both on 2026-12-14 (TASK-01, `tools/replay-probe/probe.py`). The Claude Agent SDK runs the Claude Code
   CLI as a subprocess, so its lab runs with the learner's key and is checked from the saved trace.
4. Hosting: public repo NaguiPinetta/ai-agents-course and GitHub Pages (lock-matrix row 35); publish guard installed;
   nothing pushed until the owner says so.
5. Engine: Python Developer course app (itself from System Design and Git) with course settings in
   `app/course.config.js`; the Git course's "Check it" card added.

## Production waves
| TASK | Modules |
|---|---|
| 01 | Scaffold, engine, both check levels, exemplar lesson 2.2 |
| 02 | M0, M1, M2 |
| 03 | M3, M4, M5 |
| 04 | M6, M7, M8 |
| 05 | M9, M10, M11 |
| 06 | M12, M13, M14, M15, capstone |
