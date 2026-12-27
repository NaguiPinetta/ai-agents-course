# Agent notes

- Read `docs/curriculum.md` and `docs/style-guide.md` before writing any page. The exemplar is Lesson 2.2
  (`course/modules/m02-the-agentic-loop-by-hand/2-2-writing-the-loop.md`) with its keys file, its exercise in
  `exercises/` and its local check `dispatch/check/exercises/m02.py`. Copy their shape.
- Every change: `docs/implementation/TASK-NN.md` before, `REPORT-NN.md` after. Take the next free number.
- English for all content and code. Learners are AI engineers who finished AI Engineering v2.1 (or equal).
- **Vendor and protocol facts come only from `docs/facts/`**, each dated "as of December 2026" in the text and
  cited in the Sources block. A fact that is not there is checked against the provider's docs first
  (lock-matrix row 28: public pages, read only) and added to `docs/facts/` with its URL. Never from memory.
- roadmap.sh: node names only. Never copy its text, never fetch it.
- Never invent facts about the learner's agent at work: ask questions instead.
- Every hands-on exercise has an automatic check (browser validator, Pyodide exercise, or `python -m check`)
  with a correct and a wrong fixture in the repo tests.
- Diagrams: course-diagrams skill. Never raw Mermaid on learner pages.
- Videos are made later, only with the owner's approval, never uploaded by an agent.
- Commit only. The owner pushes and merges.
