# Lesson 6.5 · Short-term and long-term memory; episodic and semantic

**Covers:** where short-term memory ends in a harness and long-term memory begins, episodic records built from the trace a run already writes, semantic facts consolidated from several episodes with their sources, the two design choices every memory makes (who writes, and when it is read), and how today's SDKs and APIs split the same ideas. **Does not cover:** the storage and retrieval behind long-term memory ([Lesson 6.6](6-6-maintaining-memory-rag-vector-databases-user-profiles-and-files.md)), forgetting and poisoning ([Lesson 6.7](6-7-forgetting-and-aging-strategies.md)), procedural memory written as skills ([Lesson 5.2](../m05-system-prompts-skills-and-plugins/5-2-skills-skill-md-and-progressive-disclosure.md)), or progress files that carry one long task across sessions ([Lesson 9.1](../m09-long-running-tasks/9-1-task-lists-and-progress-files.md)).
**Builds on:** AI Engineering L22 (context, scratchpad and stored knowledge) and L45 (episodic, semantic and entity stores; reflection after a session). Those lessons named the kinds of memory. Here you decide where each lives in a harness, who may write it, and when the model sees it.

## 1 · The idea

**Short-term memory is the run.** Everything Modules 2 to 6 built so far dies when the run ends: the conversation list, the trace, the run's working folder from [Lesson 6.4](6-4-tool-output-offloading-and-the-file-system-as-context.md). That is **short-term memory**: what one run knows while it runs. It is managed by the window rules of this module: measure it, compact it, offload from it. **Long-term memory** is anything a later run can read: a file, a table, an index. The line between them is a harness decision, not a model feature. The model remembers nothing between calls ([Lesson 1.1](../m01-llm-basics-from-the-loops-seat/1-1-transformers-tokenization-and-context-windows-inside-a-loop.md)); your code decides what crosses from one run to the next.

**Episodes come from the trace.** An **episodic** memory records something that happened: this task, these steps, this outcome. You already write the raw material. Dispatch's loop records one trace step per model call and per tool call ([Lesson 2.2](../m02-the-agentic-loop-by-hand/2-2-writing-the-loop.md)), so an episode is a small function over the trace:

```python
def episode(run_id, task, result):
    return {"id": run_id, "task": task, "stop": result.stop, "turns": result.turns,
            "tools": [s["tool"] for s in result.trace if s["kind"] == "tool"],
            "outcome": result.answer[:120]}
```

```json
{"id": "run-0412",
 "task": "Ticket T-1042: the customer says they were charged twice. Find out what we promise and draft the reply.",
 "stop": "done", "turns": 2, "tools": ["lookup_ticket", "search_docs"],
 "outcome": "Draft reply for T-1042: We are sorry for the double charge on your November invoice. The duplicate charge will be refund"}
```

Episodes are cheap to write and honest: they come from what the harness saw, not from what the model claims. They answer "have we seen a task like this, and what happened?" They are poor at answering "what is true about this customer?", because the answer is spread over many episodes and some of them disagree.

**Semantic facts are distilled.** A **semantic** memory records something believed to be true, independent of when it was learned: "Rivera Labs pays by invoice", "Finance owns refunds". Semantic facts are made from episodes by **consolidation**: a step, often run after the session, that extracts candidate facts and keeps the ones with enough support. The fact keeps its **provenance**, the episodes it came from:

```json
{"key": "customer:okafor:sso", "value": "IdP must send audience https://app.example/sso",
 "sources": ["run-0388", "run-0430"], "written_by": "consolidation", "updated_at": "2026-12-11"}
```

Provenance is what makes a fact debuggable. When the agent says something wrong about a customer, you follow the sources back to the run that produced it. A fact without sources can only be trusted or deleted.

**Who writes.** Every long-term memory has a write path, and there are three common choices. The model writes during the run through a tool such as `remember` (Lesson 6.6 builds one): fast, and it captures what the model found important, but every write is the model's judgment, made mid-task. The harness writes after the run, from the trace and the final answer: slower, consistent, and it can wait for the outcome (was the reply approved? was the ticket reopened?) before it believes anything. A person writes, for profiles and policies. Many teams mix them: the model may propose, the harness or a person commits. The write path is also the attack path, which is why [Lesson 6.7](6-7-forgetting-and-aging-strategies.md) comes back to it.

**When it is read.** The read path has two shapes. **Always loaded**: a small block, such as a user profile or the team's standing facts, goes into every request, usually right after the system prompt. It is simple and the model never misses it, but it costs tokens on every call and must stay small and stable, or it breaks the prompt cache ([Lesson 6.3](6-3-prompt-caching-for-agents.md)). **On demand**: the model calls a `recall` tool when it thinks memory may help. It costs nothing until used, but the model has to think of asking. A common split is a short always-loaded profile plus an on-demand store for everything else.

**The same split in the SDKs.** Frameworks name these layers differently, but the line between short and long term is the same:

| As of December 2026 | Short-term (one run or conversation) | Long-term (across runs) |
|---|---|---|
| OpenAI Agents SDK | sessions such as `SQLiteSession` keep a conversation's items | the sessions guide covers conversation history; facts across conversations are a store or tool you add |
| Google ADK | a `Session` is a thread of events, with `session.state`; keys prefixed `temp:` are discarded after one invocation | a Memory service is a searchable cross-session store; `user:` state is shared across all sessions of a user, `app:` state across the whole app |
| Anthropic Messages API | the messages you send | the memory tool (`memory_20250818`): the model asks for file operations under `/memories`, and your code runs them against your own storage |

The memory tool is a useful reference design: as of December 2026 its docs say the API adds an instruction to check the memory directory before starting a task, and to assume the context may be reset at any moment. That is "on demand" with a strong nudge to read first.

**Procedural memory, briefly.** A third kind records how to do something. In this course that is a skill ([Lesson 5.2](../m05-system-prompts-skills-and-plugins/5-2-skills-skill-md-and-progressive-disclosure.md)): a procedure written down, reviewed, versioned and loaded on demand. Letting a model rewrite its own procedures is possible; treat it as a change to code, with review.

## 2 · Why it matters

- **Memory is a harness feature.** Nothing carries over between runs unless your code writes it and reads it back. Both paths are design choices you can test.
- **Episodes are free; facts are earned.** The trace gives you episodes at no extra cost. Turning them into facts needs support and provenance, or the agent repeats one bad run forever.
- **Who writes decides what you can trust.** A fact the model wrote mid-run, a fact the harness wrote after an approved outcome and a fact a person wrote deserve different weight.
- **Always loaded is not free.** Every token of profile is paid on every call. Keep it small, stable and placed after the static prefix.

## 3 · In Dispatch

No Dispatch file changes in this lesson. Dispatch's short-term memory is the conversation, the trace and (from Module 8) its working folder. You will give it long-term memory in [Lesson 6.6](6-6-maintaining-memory-rag-vector-databases-user-profiles-and-files.md): a JSON file with `remember`, `recall` and `forget`, and two tools that let the model write and search it. The design choices of this lesson decide how it is used: in Dispatch the model may write a fact through `remember`, `remember` counts as a write so your loop asks before it runs, and memory is read on demand through `recall`.

## 4 · Try it

The Code card in this lesson runs in your browser, and it is this lesson's check. This part runs on your computer and takes about 15 minutes.

1. Replay the happy path through your 2.2 loop and print an episode built from its trace:

```bash
cd ~/dispatch
python3 -c "
import json
from dispatch.cassette import ReplayModel; from dispatch.tools import toolbox; from dispatch import loop
m = ReplayModel('cassettes/2.2-happy.json'); res = loop.run(m, m.task, toolbox(), lambda n, a: True)
print(json.dumps({'task': m.task, 'stop': res.stop, 'turns': res.turns, 'tools': [s['tool'] for s in res.trace if s['kind'] == 'tool']}))"
```

2. Write down one semantic fact a second refund run could add to this episode, with its key, its value and its sources.
3. For your agent at work, fill this table: what is short-term, what is long-term, who writes each long-term item, and whether it is always loaded or on demand.

**What you should see:** (1) One line of JSON with `"stop": "done"`, `"turns": 2` and the tools `lookup_ticket` and `search_docs`. (2) Something like `team:refund-sla` = "duplicate charges refunded in full within 5 business days; Finance issues them", with two run ids as sources. (3) For most agents, a short list: the conversation and run files are short-term; a profile and a handful of facts are long-term, and often nobody has decided who writes them yet. That blank is the point of the exercise.

## 5 · Check yourself

1. Where does short-term memory end in a harness? **When the run ends: anything a later run can read is long-term, and only your code moves things across.**
2. Where do episodic records come from in a harness that already traces? **From the trace: the task, the tools called, the stop reason and the outcome of each run.**
3. What turns episodes into a semantic fact? **Consolidation: extracting a candidate fact and keeping it only with enough support, with the episodes it came from as provenance.**
4. Name one cost of always-loaded memory. **Its tokens are paid on every call, and if it changes it breaks the prompt cache.**
5. Why might the harness, not the model, write long-term facts? **It can wait for the outcome before believing anything, and it writes the same way every time.**

## 6 · Use it at work

For one agent you own or will own, list what it should remember across runs. For each item mark episodic or semantic, who writes it (model, harness after the run, or a person) and whether it is always loaded or on demand. Record it in section 6 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open, and fill part 5 of the [context and memory policy](../../kit/context-and-memory-policy.md). If you have no agent yet, fill it for Dispatch.

<details>

<summary>Sources and further reading</summary>

- OpenAI Agents SDK, Sessions: https://openai.github.io/openai-agents-python/sessions/ (session classes for conversation history; checked 2026-12-14).
- Google ADK, Sessions, State and Memory: https://adk.dev/sessions/ and https://adk.dev/sessions/state/ (Session, `session.state`, Memory services; scope of the `app:`, `user:` and `temp:` prefixes; checked 2026-12-18).
- Anthropic, Memory tool: https://platform.claude.com/docs/en/agents-and-tools/tool-use/memory-tool (`memory_20250818`, client-side `/memories`, the added instruction to read memory first; checked 2026-12-18).
- roadmap.sh, AI Agents roadmap: node names "Short-term memory", "Long-term memory" and "Episodic vs semantic memory" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

Here's something every agent builder has to accept early. The model remembers nothing. Not between calls, and certainly not between runs. Whatever your agent "remembers", your code wrote down and your code read back.

So let's be precise about what that means.

Short-term memory is the run. The conversation list, the trace, the working folder. When the run ends, it's gone. Everything we've done in this module so far, measuring, compacting, offloading, is about managing short-term memory.

Long-term memory is anything a later run can read. A file. A table. An index. The line between the two is a decision in your harness.

[ pause ]

Now, two kinds of long-term memory matter most.

Episodic memory records what happened. This task, these steps, this outcome. And here's the nice part: you already have the raw material. Your loop writes a trace. An episode is a small function over that trace: the task, the tools, the stop reason, the answer. Cheap, and honest, because it's what the harness saw, not what the model claims.

Semantic memory records what is believed to be true. "This customer pays by invoice." "Finance owns refunds." You don't write those from one run. You consolidate them from several episodes, and you keep the sources: which runs this fact came from. That's provenance. When the agent says something wrong, provenance lets you follow it back to the run that caused it. A fact without sources can only be trusted or deleted.

[ pause ]

Every memory needs two decisions.

Who writes. The model, during the run, through a remember tool: fast, but it's the model's judgment, mid-task. The harness, after the run: slower, consistent, and it can wait for the outcome before believing anything. Or a person, for profiles and policies. Many teams mix them: the model proposes, the harness or a person commits.

And when it's read. Always loaded: a small profile in every request. The model never misses it, but you pay for it every call, and it must stay stable or it breaks the cache. Or on demand: a recall tool the model calls when it thinks memory might help. Free until used, but the model has to think of asking.

[ pause ]

Frameworks split this the same way, with different names. Sessions for the short term. A memory service, or a memory tool backed by your own storage, for the long term.

And there's a third kind: procedural memory, how to do things. In this course, that's a skill. Written down, reviewed, versioned.

Your turn: list what your agent should remember across runs. For each item: episodic or semantic, who writes it, and always loaded or on demand.

Next: building the store itself.

</details>
