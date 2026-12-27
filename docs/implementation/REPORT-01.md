# REPORT-01 · Scaffold, engine, both check levels, exemplar lesson 2.2

## Done
- **Lock matrix:** row 35 (GitHub repo and Pages). It was first written as 29, which clashed with a row that a
  parallel session added at the same time, so it was renumbered. Row 28 (read-only web for fact-checking) is
  unchanged.
- **Outline:** `tools/curriculum.py` gives 16 modules and 95 lessons, with "Builds on" links into AI Engineering and
  the roadmap.sh node coverage table in `docs/outline.md`. It also writes `course/SUMMARY.md`, which lists written
  pages only.
- **Docs:** `docs/curriculum.md`, `docs/style-guide.md`, `AGENTS.md`, `README.md`, `course/README.md`, the kit README
  and the harness document skeleton (one section per module).
- **Engine:** a snapshot of the Python Developer course app (uncommitted there; file hashes are in
  `evidence/TASK-01-engine-snapshot.sha256`). Its runner files (`runner.js`, `worker.js`, `harness.py`, `node.js`,
  `format.js`) are unchanged.
  - The Git course's `CheckInput.svelte` ("Check it" card) was added and wired into `Deck.svelte`. The check
    registry (`check/index.js`, `modules/m00–m15.js`) and `exercises.js` follow the Git course layout.
  - `repo.js` and the Git validators were removed; `text.js` now exports `yaml`, `markdownSections` and the agent
    validators.
  - Settings are in `app/course.config.js`. Pages workflow: `.github/workflows/pages.yml`, which also runs the
    Dispatch tests.
- **Browser validators** (`app/src/lib/check/agent.js`, Ajv 8.20.0 pinned exact):
  - tool definitions in the Anthropic, MCP and OpenAI shapes, with a strict-mode profile;
  - `server.json` against the vendored official registry schema 2025-12-11 (draft-07);
  - the MCPB manifest against the vendored v0.3 schema;
  - `SKILL.md`, `plugin.json`, the A2A Agent Card, the permission policy, eval cases, and OpenTelemetry GenAI trace
    JSONL.
- **Local check** (`dispatch/`, standard library only):
  - the parts the course gives the learner: the neutral `Turn` with Anthropic and OpenAI adapters (both directions),
    `ReplayModel` with per-step `expect` checks, scripted provider errors and runaway repeat, the fake World, and a
    ToolBox with three tools;
  - `python -m check <id>` blocks sockets and prints ✓/✗ with why and hint;
  - five cassettes, written by `tools/make_cassettes.py`.
- **Offline replay probe** (`tools/replay-probe/probe.py`), run in a throwaway venv with pydantic-ai-slim 2.81.0
  and openai-agents 0.27.0, with sockets blocked:
  - **PASS for Pydantic AI:** FunctionModel replays the cassette. The trajectory matches and the tool results reach
    the model.
  - **PASS for the OpenAI Agents SDK:** a custom `Model` replays the cassette. `needs_approval` pauses the run,
    `reject()` resumes it, and the final answer is replayed.
  - The Module 11 port lab can therefore be checked offline on both routes. Pydantic AI prints a banner saying it
    checks for updates daily from the next run, so the Module 11 check must set `PYDANTIC_AI_NO_VERSION_CHECK=1`.
- **Exemplar lesson 2.2:** the lesson (about 1,600 words with code, script about 560), the keys file (13 keys),
  the Module 2 README with its milestone, one Pyodide exercise (7 hidden tests, 2 wrong answers) and the local
  exercise 2.2 (8 checks).
- **Facts:** `docs/facts/2026-12-14-stop-reasons.md` added (Anthropic stop_reason values, OpenAI
  incomplete_details reasons), checked by a fetch subagent.
- **Publish guard:** installed at the owner's rule, which a coordinating session relayed and which the course brief
  confirms. `bash .github/publish-guard.sh tree` passes.

## Evidence
- `python3 tools/curriculum.py` → `16 modules, 95 lessons`.
- `cd app && npm test` → 28 pass, 0 fail. This covers card word-keeping, key alignment, the Pyodide harness,
  the exercise (solution passes; starter and both wrong answers fail with their messages) and every validator
  (correct and wrong inputs).
- `npm run build` → "Wrote site to build", with no warnings in the output.
- `python3 -m unittest discover -s dispatch/tests` → 6 tests OK: the good solution passes 8/8, the bad one fails
  with hints, the starter fails, the network is blocked, replay and adapters round-trip.
- `python -m check 2.2`: starter 0/8, bad 3/8 (exit 1), good 8/8 (exit 0).
- Browser preview (built site served locally): lesson 2.2 opens as 18 cards. The Code card loads Pyodide.
  - The starter gives "0 of 7 tests pass" with learner-facing messages. The first browser run showed a test bug
    ("This is a bug in the exercise" when the model is never called twice); it was fixed, and the run was repeated.
  - The pasted reference solution gives "All 7 tests pass", "Solved". No console errors.

## Not done / not verified
- The "Check it" card is wired in but has no registered exercise yet, so it was not seen in the browser. The first
  ones come with Module 3 (TASK-03).
- The dev server could not start from the Desktop folder (macOS privacy, EPERM on cwd), so the preview served the
  built site from the scratchpad. `npm run dev` was not exercised.
- The cassettes are hand-written in documented formats; none was captured from a live model (no API key, by design).
  `record.py`, mentioned in `cassette.py`, does not exist yet; it is planned for Module 0.5.
- The home page says "1 modules · 1 lessons" while only one lesson exists (a plural wording in the engine). Not
  changed.
- **Repo email:** commits use the global git email. The brief asks for the owner's GitHub no-reply address as the
  repo's `user.email`. That decision is the owner's, and it is needed before the first push.
- Self-validation only; not independent.
