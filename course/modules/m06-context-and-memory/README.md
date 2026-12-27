# Module 6 · Context and memory

You manage what your agent knows, inside a run and across runs: measure the window turn by turn, compact it without
breaking tool pairs, keep the prompt cache hitting, move big results into files, and give the agent a long-term
memory that is retrieved, maintained and forgotten on purpose.

| | Page | Time |
|---|---|---|
| 6.1 | [Context in a loop: what fills the window turn by turn](6-1-context-in-a-loop-what-fills-the-window-turn-by-turn.md) | 25 min |
| 6.2 | [Context rot and compaction](6-2-context-rot-and-compaction.md) | 30 min |
| 6.3 | [Prompt caching for agents](6-3-prompt-caching-for-agents.md) | 25 min |
| 6.4 | [Tool output offloading, and the file system as context](6-4-tool-output-offloading-and-the-file-system-as-context.md) | 25 min |
| 6.5 | [Short-term and long-term memory; episodic and semantic](6-5-short-term-and-long-term-memory-episodic-and-semantic.md) | 25 min |
| 6.6 | [Maintaining memory: RAG, vector databases, user profiles and files](6-6-maintaining-memory-rag-vector-databases-user-profiles-and-files.md) | 30 min |
| 6.7 | [Forgetting and aging strategies](6-7-forgetting-and-aging-strategies.md) | 25 min |

**Builds on:** AI Engineering Module 04 Context Engineering (L64 to L69 and the context manifest) and L22 and L45
(memory layers and stores). The user's view of sessions, compaction and caching in Claude Code and Codex is in the
Working with AI agents course, [Module 4 · Sessions, context and cost](https://github.com/NaguiPinetta/ai-agents-at-work-course/tree/main/course/modules/m04-sessions-context-and-cost).
**Dispatch after this module:** v4, `loop_v2.py` compacts the conversation when usage crosses a threshold
(`compaction.py`), and `memory.py` keeps facts in a JSON file that a later run can recall.
**Adds to the kit:** the [context and memory policy](../../kit/context-and-memory-policy.md).

## Milestone: use it at work

- **At work you can now:** say what fills your agent's window each turn and how many turns it has left, compact it
  safely, read its cache hit ratio, offload big results, and design a memory that is written, read and forgotten by rule.
- **Tool:** [Context and memory policy](../../kit/context-and-memory-policy.md), kept next to the agent's code (for
  example `docs/context-and-memory-policy.md`).
- **Harness document section:** 6, the window budget and growth, the compaction rule, the cache plan, the offload
  threshold, and the memory design with its forgetting policy.
- **Done when:**
  - [ ] growth per turn and turns left are measured from usage on real runs, not estimated;
  - [ ] the compaction threshold, the turns kept and what is pinned are written, with a test that no tool call loses its result;
  - [ ] the cache hit ratio of five runs is known, and the cause of the lowest call is named;
  - [ ] every long-term memory item has a store, a key, a namespace, a writer and a forgetting rule;
  - [ ] model-written memory cannot become a team-wide fact without a person or an outcome confirming it.
- **Local check:** `python -m check 6.2` replays a seven-call run that must compact and verifies the task stays
  first, no call is separated from its result and only the old turns are summarised; `python -m check 6.6` verifies
  file memory (supersede, recall, real deletion) and replays two runs where a fact saved in the first is recalled in the second.
