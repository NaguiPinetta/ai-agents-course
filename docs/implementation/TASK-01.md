# TASK-01 · Scaffold, engine, both check levels, exemplar lesson 2.2

**Mode:** Claude implements directly.

## Why
The owner approved the proposal on 2026-12-14 ("Yes, build it"):
{proposal}. Defaults applied: Dispatch as the running agent alongside
the learner's own; Python, with TypeScript frameworks as reading; Pydantic AI as the Module 11 port target
(replay to be verified here); 95 lessons; public repo NaguiPinetta/ai-agents-course with Pages (lock-matrix
row 35; rows 29–34 were taken by parallel course sessions, so the row was renumbered); videos later.

## Scope
- `tools/curriculum.py`: the outline in one place. It writes `course/SUMMARY.md` and `docs/outline.md`:
  16 modules, 95 lessons, a capstone, 16 kit tools and the harness document.
- `docs/curriculum.md` (decisions), `docs/style-guide.md` (lesson template, "Builds on" links into AI
  Engineering, fact rules: vendor facts only from `docs/facts/`, each dated "as of"), `AGENTS.md`, `README.md`,
  `course/README.md`, kit skeleton (`course/kit/README.md`, `course/kit/harness-document.md`).
- **Engine:** a snapshot of `{workspace}/python-developer-course/app/`, which is the System Design / Git
  course engine plus that course's in-browser Python runner (Pyodide 314.0.8 self-hosted from npm, CodeMirror,
  hidden tests). That course's work is not committed yet, so the snapshot is recorded in the REPORT and the
  runner files are not changed here (shared-runner contract). Course settings go in `app/course.config.js`.
- **Browser checks** (`app/src/lib/check/agent.js`, registered in the validators): tool definitions (JSON
  Schema 2020-12 with Ajv, plus lint rules and an OpenAI strict-mode profile), the MCP registry `server.json`
  (the official draft-07 schema, vendored), the MCPB `manifest.json` (the required fields from the verified
  facts), `SKILL.md` (agentskills.io rules), `plugin.json`, the A2A Agent Card, permission policy files, eval
  case YAML, and trace JSONL (OpenTelemetry GenAI span names and attributes). Each returns `{ ok, messages }`.
- **Local check:** `dispatch/`, the agent repo the learner copies. Standard library only:
  - `dispatch/dispatch/`: the provider-neutral model interface, the cassette replay model (Anthropic Messages
    and OpenAI Responses formats), and stubs for the learner's loop.
  - `dispatch/check/`: `python -m check <exercise>` blocks sockets, then runs the learner's code against
    cassettes and asserts trajectory, limits, approvals and trace. It prints ✓/✗ with a hint and exits 0 or 1.
  - `dispatch/tests/`: unittest, with a good and a bad reference solution for every exercise.
- **Offline replay check** for the Module 11 port: install Pydantic AI and the OpenAI Agents SDK into a
  throwaway venv (PyPI, pinned to the versions in the facts), and prove that a cassette drives one tool call
  and a final answer with no network. Record the result. If replay fails for one of them, raise it with the
  owner before Module 11 is written.
- **Exemplar lesson 2.2** (writing the loop): the lesson, its keys file, one Pyodide exercise (the loop
  against a stub model, hidden tests) and one local exercise (`python -m check 2.2`).

## Dependencies
npm: the Python course app's packages, plus `ajv` 8.20.0 pinned exact (MIT). PyPI, throwaway venv only, not
part of the course: `pydantic-ai-slim`, `openai-agents`.

## Not in scope
Other lessons (TASK-02 onwards), diagrams, videos, creating the GitHub repo, pushing.

## Done when
- `python3 tools/curriculum.py` prints 16 modules and 95 lessons.
- `cd app && npm test && npm run build` pass.
- `python3 -m unittest discover -s dispatch/tests` passes, and `python -m check 2.2` passes on the good
  solution and fails with hints on the bad one.
- Lesson 2.2 opens in the app, and its exercise runs and checks in the browser preview.
