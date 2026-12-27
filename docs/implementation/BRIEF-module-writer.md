# Brief for a module writer (waves TASK-02 to TASK-06)

You write one module of the AI Agents course, completely, in `{workspace}/ai-agents-course`. Other writers work
on other modules at the same time in the same folder, so **touch only the files listed under "Yours"**.

## Read first (in this order)
1. `AGENTS.md`, `docs/curriculum.md`, `docs/style-guide.md` (templates and rules: follow them exactly).
2. The exemplar, end to end:
   - `course/modules/m02-the-agentic-loop-by-hand/2-2-writing-the-loop.md` and the module README beside it;
   - `app/keys/modules/m02-the-agentic-loop-by-hand/2-2-writing-the-loop.md`;
   - `exercises/modules/m02-the-agentic-loop-by-hand/2-2-writing-the-loop/1-the-loop.md`;
   - `dispatch/check/exercises/m02.py`, `dispatch/tests/solutions/2.2/`, `tools/cassettes/m02.py`.
3. `docs/outline.md`: your module's lessons (exact titles and file names), its Dispatch stage, its kit tool, its
   "Builds on" lessons in AI Engineering and the roadmap.sh nodes it must cover.
4. The AI Engineering lessons your module builds on, in
   `{private-source}/ai-engineer-course/ai-engineer-course/03_LESSONS/` (read only). Go deeper
   than they do. Do not repeat them.
5. `docs/facts/*.md`: the only allowed source for vendor, SDK, protocol, benchmark and pricing facts.
6. `dispatch/dispatch/*.py`: the code the course gives the learner (model, cassette, world, tools). Read it; do not
   change it.

## Deliverables for your module N
- `course/modules/mNN-<slug>/README.md` (module template, with the milestone) and every lesson file of the
  module, using the exact titles and file names in `docs/outline.md` (except lessons already written; do not
  touch those).
- A keys file for every lesson: `app/keys/<same path>.md` (rules in the style guide; `npm test` checks them).
- `course/kit/<stem>.md`: the module's kit tool (kit tool template). It says which harness document section it
  fills, and which AI Engineering kit tool it extends, if any.
- **Checks** (every Try it ends in an automatic check, at the lowest level that is honest):
  - **Code cards** (Pyodide): 1 or 2 per lesson where code is the point, in `exercises/<lesson path>/`.
    Self-contained (a stub model in the tests), with a solution and at least one `wrong` with `# expect:`.
  - **Check it cards** (browser validators): register them in `app/src/lib/check/modules/mNN.js` (your file
    only) with `sample` and `wrong`. Validators are listed in the style guide. If you need a validator that does
    not exist, do not edit `agent.js`: write the need in your REPORT notes and use the closest one.
  - **Local checks** (`python -m check <id>`): for lessons whose Try it changes Dispatch. Create
    `dispatch/check/exercises/mNN.py`, cassettes in `tools/cassettes/mNN.py` (named `<id>-<scenario>`, run
    `python3 tools/make_cassettes.py`), and `dispatch/tests/solutions/<id>/good/` and `bad/`.
    - The learner writes **new files** in `dispatch/dispatch/` (for example `compaction.py`, `policy.py`), each
      with a starter that runs and fails the check. Ship the starter in `dispatch/dispatch/`. It may extend
      `loop.py` only through parameters the 2.2 loop already has. If the stage needs the loop itself to change,
      the learner writes a new `loop_vN.py` that imports or copies their loop. Your solutions copy
      `dispatch/tests/solutions/_reference/loop_v0.py` when they need a loop.
    - New tools or world data go in new files (for example `dispatch/dispatch/repo_sandbox.py`). Never edit
      `model.py`, `cassette.py`, `world.py`, `tools.py`, `loop.py` or `check/__init__.py`.
    - Standard library only (Module 11 is the exception, and its local check must skip cleanly with a clear
      message when the framework is not installed).
- Diagrams: none in this wave. Where a picture would help, write `<!-- diagram: what it shows -->` on its own line.

## Writing rules (summary; the style guide wins)
- Every lesson follows the template: Covers / Does not cover / Builds on; 1 The idea; 2 Why it matters;
  3 In Dispatch; 4 Try it; 5 Check yourself; 6 Use it at work; Sources; Video script.
- 1,000 to 1,600 words for sections 1 to 6; video script 400 to 600 words.
- Plain English, original text, vendor-neutral prose. Vendor facts are dated ("As of December 2026") and cited.
- A fact not in `docs/facts/` must be verified on the provider's own page (WebFetch or WebSearch, public pages
  only, never roadmap.sh, nothing personal in queries). Then add it, with its URL, to
  `docs/facts/2026-12-14-mNN-extra.md` (your file). If you cannot verify a fact, leave it out.
- Python in lessons is run for real before you write it down (python3 is 3.15 locally; Pyodide is 3.14).
- Never describe the learner's agent at work as known. Ask.

## Done when (run all of these; all must pass)
- `cd app && npm test` (cards, keys, every exercise, every validator sample and wrong).
- `python3 -m unittest discover -s dispatch/tests` (only if you added local checks: good passes, bad and starter fail).
- For a check that needs a framework (it skips under plain python3): `uv run --offline --with pydantic-ai-slim==2.81.0 --python 3.13 python -m unittest discover -s dispatch/tests` must also pass with nothing skipped.
- `python3 tools/curriculum.py` (do not edit it; it regenerates the SUMMARY).
- `bash .github/publish-guard.sh tree`.
- Do not commit. Do not run `npm run build` (it shares `app/build` with other writers).

## Report back (your final message, under 400 words)
Files written. Per lesson: its checks (Code, Check it, local ids). Facts you added. Anything you could not
verify or left out. Any validator or shared-file change you need. Test results with counts.
