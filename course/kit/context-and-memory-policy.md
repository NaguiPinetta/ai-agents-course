# Context and memory policy

It answers: **what does the agent's window hold on each turn, how is it kept small and cached, and what does the
agent remember across runs, written by whom and forgotten when?** Module 6 builds it, one lesson at a time. Keep it
next to the agent's code (for example `docs/context-and-memory-policy.md`) and link it from section 6 of your
[harness document](harness-document.md) (Context and memory). It extends the AI Engineering kit's context manifest:
the manifest designed one window's sources, budgets and failure modes; this policy covers a window that a loop
rebuilds on every call, and memory that outlives the run.

Mark every answer **decided**, **guess (?)** or **open**, and put a name next to every open item.

## 1 · The window, turn by turn (Lesson 6.1)

| Question | Answer | Decided, guess or open |
|---|---|---|
| Prefix size (system prompt + tool definitions), in tokens, from usage | | |
| Average growth per turn ("new since the last call"), measured on 5 runs | | |
| The tool whose results add the most | | |
| Window, output reserve and turns left at typical growth | | |
| How the meter reads cached input fields for our provider | | |

## 2 · Compaction (Lesson 6.2)

| Question | Answer | Decided, guess or open |
|---|---|---|
| Trigger: tokens (from last usage) at which we compact | | |
| Turns kept word for word | | |
| Pinned and never summarised (task, decisions, ...) | | |
| Moves used: clear old results, summarise, provider-side option (which) | | |
| Summary prompt or rules, including failed attempts and which tool gave which fact | | |

- [ ] A test fails if any request holds a tool result without its call, or a call without its result.
- [ ] A test asserts the task is still the first message after compaction.

## 3 · Prompt caching (Lesson 6.3)

| Question | Answer | Decided, guess or open |
|---|---|---|
| Order of the request: tools, system, task, turns (anything dynamic early?) | | |
| Run hit ratio on 5 runs (from sums) | | |
| Lowest call after the first, and its cause | | |
| Cache lifetime chosen, against the longest approval or tool wait | | |

- [ ] Tool lists are built in a fixed order and never change mid-run.
- [ ] JSON is serialized with a stable key order.

## 4 · Offloading (Lesson 6.4)

| Tool | Offload threshold | Pointer: size, shape, profile line | Read tools | Decided, guess or open |
|---|---|---|---|---|
| | | | | |

- [ ] Offloaded files live in a per-run folder; read tools cannot leave it; the folder is deleted or kept on purpose.

## 5 · What the agent remembers (Lesson 6.5)

| Item | Episodic or semantic | Written by (model, harness after run, person) | Always loaded or on demand | Decided, guess or open |
|---|---|---|---|---|
| | | | | |

## 6 · Stores and retrieval (Lesson 6.6)

| Item | Store (file, profile, index) | Key format | Namespace | Scorer and minimum score | System of record | Decided, guess or open |
|---|---|---|---|---|---|---|
| | | | | | | |

## 7 · Forgetting and poisoning (Lesson 6.7)

| Kind of memory | TTL | Half-life | What counts as use | Decided, guess or open |
|---|---|---|---|---|
| | | | | |

- [ ] Every memory records its source and when it was written.
- [ ] Model-written facts expire unless a person or an outcome confirms them.
- [ ] Writes to team-wide or high-impact facts need approval.
- [ ] A deletion request reaches every copy (value, archive, index, profile, summaries), and the log keeps no content.

## Done when

- Every number in parts 1 to 3 is measured on real runs or marked as a guess.
- Parts 2 and 7 each have at least one automated test (pairing after compaction; expiry with a fake clock).
- Every row in parts 5 and 6 has a writer, a namespace and a forgetting rule.
- A lead can read the whole policy in 15 minutes and say what the agent may forget and what it must not.
