# Lesson 6.4 · Tool output offloading, and the file system as context

**Covers:** offloading a large tool result to a file and returning a pointer, what a good pointer holds, read tools that page through what was offloaded, the file system as working memory for a run (notes, plans, intermediate results), restorable compression, and the rules that keep a run's files safe and separate. **Does not cover:** truncating a result inside the tool with a hint ([Lesson 3.3](../m03-agent-tools/3-3-tool-results-and-errors-that-help-the-model-recover.md)), the workspace as a sandbox with a path jail ([Lesson 8.2](../m08-human-in-the-loop-and-sandboxing/8-2-the-file-system-as-a-workspace.md)), progress files that carry a task across sessions ([Lesson 9.1](../m09-long-running-tasks/9-1-task-lists-and-progress-files.md)), or memory that outlives the run ([Lesson 6.5](6-5-short-term-and-long-term-memory-episodic-and-semantic.md)).
**Builds on:** AI Engineering L66 (isolate bulky material; pass a reference, not the content) and [Lesson 3.3](../m03-agent-tools/3-3-tool-results-and-errors-that-help-the-model-recover.md) (a size budget per result, cut with a pointer). Here the harness, not each tool, decides what is too big, and the rest of the result stays reachable.

## 1 · The idea

**Most of a big result is never read.** A log search returns 2,000 lines; the model needs the six that mention the error. A database query returns 400 rows; the model needs a count and three examples. Put the whole result in the conversation and you pay for it on every later call ([Lesson 1.2](../m01-llm-basics-from-the-loops-seat/1-2-token-pricing-why-a-20-turn-run-costs-more-than-20-calls.md)), and it sits there as a distractor ([Lesson 6.2](6-2-context-rot-and-compaction.md)). Cut it short inside the tool, as Lesson 3.3 did, and the rest is gone.

**Offloading** is the third way. The harness writes the full result to a file, and the model gets a short pointer: where the file is, how big it is, a glimpse of what is in it, and the tools to read more.

```python
def offload(name, text, workdir, limit=2_000):
    """Small results go back as they are; big ones go to a file, and the model gets a pointer."""
    if len(text) <= limit:
        return text
    path = Path(workdir) / f"{name}-{len(list(Path(workdir).iterdir())) + 1}.txt"
    path.write_text(text)
    lines = text.splitlines()
    head = "\n".join(lines[:3])
    return (f"[{len(text):,} characters, {len(lines):,} lines saved to {path.name}]\n"
            f"First lines:\n{head}\n"
            f"Read more with read_file(path='{path.name}', start=1, count=50) or grep_file(path, pattern).")
```

On a 2,000-line server log:

```text
[92,314 characters, 2,000 lines saved to server_log-1.txt]
First lines:
2026-12-18T09:00:00 sso: audience mismatch for tenant okafor
2026-12-18T09:00:01 http 200 GET /api/tickets
2026-12-18T09:00:02 http 200 GET /api/tickets
Read more with read_file(path='server_log-1.txt', start=1, count=50) or grep_file(path, pattern).
```

92,314 characters became 322. Nothing was lost: the file is there, and the model can search it.

**Where offloading lives.** Put it in the loop, between the tool and the conversation, not in every tool. The loop already sees every result, so one rule covers all tools, including MCP servers you did not write. Tools that already return small results pass through untouched. The threshold is a number in your harness config, measured against your window and your growth per turn ([Lesson 6.1](6-1-context-in-a-loop-what-fills-the-window-turn-by-turn.md)).

**A pointer is only as good as its summary.** The model decides whether to read more from the pointer alone, so the pointer must answer "is what I need in there?" Good pointers hold the size, the shape (lines, rows, columns, keys of a JSON object), a sample, and for structured data a short profile: row count, distinct values of a status column, the date range. The first three lines of a log are a weak summary; "6 lines match `sso`" is a strong one. Cheap rule-based summaries (counts, heads, column names) are usually enough. A model-written summary costs a call per result, so keep it for results that are big and read often.

**Read tools make the file usable.** An offloaded result needs at least two tools: read a range of lines, and search with a pattern. Both return small results by design. A `read_file` that returns the whole file undoes the offload. Give it a default page size and say in the description that it pages.

**The file system as working memory.** Once the run has a folder, it can hold more than offloaded results. Anthropic's context engineering guide (2025-09-29) calls the pattern structured note-taking: the agent writes notes, plans or a to-do list to files outside the window and reads them back when it needs them. It also recommends keeping "lightweight identifiers (file paths, stored queries, web links, etc.)" in context and loading the data just in time. The Manus team (2025-07-18) go further and call the file system the agent's externalized memory: their agent rewrites a `todo.md` as it works, which puts the plan back at the end of the context where the model attends to it. For a harness this means three things: a per-run working folder, file tools scoped to it, and a convention for which files mean what.

**Restorable compression.** Offloading changes what compaction may throw away. A tool result that was offloaded can be cleared from the conversation with no loss, because the pointer stays and the file is still there. The Manus post names the rule: drop a web page's content but keep its URL. Compaction that only removes what can be fetched again is safe compaction. Compaction that removes the only copy is a bet.

**Files are context too, with the same risks.** An offloaded log or web page is untrusted content: it can hold instructions, and it reaches the model the moment the model reads it. Offloading delays that; it does not prevent it. Keep each run's files in its own folder, never let a read tool leave that folder, and delete the folder when the run ends unless you keep it on purpose. The path jail itself is [Lesson 8.2](../m08-human-in-the-loop-and-sandboxing/8-2-the-file-system-as-a-workspace.md); injection through tool results is [Lesson 14.1](../m14-security-and-ethics/14-1-prompt-injection-and-jailbreaks-in-agents.md).

## 2 · Why it matters

- **Big results are paid for on every later call.** One 90,000-character log in turn 3 is resent on turns 4 to 30. A 300-character pointer is not.
- **Nothing is lost, unlike truncation.** The model can still find the line it needs, so you can set a low threshold without blinding the agent.
- **It makes compaction safe.** When every large result lives in a file, clearing it from the conversation costs nothing.
- **One rule in the loop covers every tool.** Including MCP servers whose output size you do not control.

## 3 · In Dispatch

Dispatch's own tools return small results, so this lesson changes no Dispatch file and has no local check. You will meet offloading in the Dispatch code again when the sandboxed repo arrives in Module 8: test output and logs are the first results to offload, and the workspace from [Lesson 8.2](../m08-human-in-the-loop-and-sandboxing/8-2-the-file-system-as-a-workspace.md) is where the files go. For now, measure where it would matter: the largest results in the recorded runs.

## 4 · Try it

The Code card in this lesson runs in your browser, and it is this lesson's check. This part runs on your computer and takes about 10 minutes.

1. In your Dispatch copy, print the size of every tool result your 2.2 loop sends back in the happy-path cassette:

```bash
cd ~/dispatch
python3 -c "
from dispatch.cassette import ReplayModel; from dispatch.tools import toolbox; from dispatch import loop
m = ReplayModel('cassettes/2.2-happy.json'); box = toolbox()
loop.run(m, m.task, box, lambda n, a: True)
print([(c['name'], len(box.call(c['name'], c['args']))) for c in box.log[:2]])"
```

2. Pick a threshold for Dispatch in characters, and write one sentence on why.
3. List the tools your agent at work has (or will have) that can return more than that threshold. For each one, write what a good pointer would say: size, shape, and one profile line.

**What you should see:** (1) Two results, `lookup_ticket` and `search_docs`, 163 and 185 characters: nothing to offload yet. (2) A threshold between 2,000 and 8,000 characters, justified by how many turns a run takes. (3) For most agents: logs, search results, query results and web pages, each with a pointer such as "1,240 rows, columns id, status, created_at; status: 1,102 closed, 138 open".

## 5 · Check yourself

1. What does the model get back when a result is offloaded? **A short pointer: where the full result is, its size and shape, a sample or profile, and the tools to read more.**
2. Why put offloading in the loop and not in each tool? **The loop sees every result, so one rule covers all tools, including ones you did not write.**
3. What makes a read tool undo the offload? **Returning the whole file; it must page or search and return small results.**
4. Why is it safe to clear an offloaded result during compaction? **The pointer stays and the file is still there, so the content can be fetched again.**
5. Does offloading protect the model from instructions hidden in a result? **No. It only delays them until the model reads the file; the content is still untrusted.**

## 6 · Use it at work

For one agent you own or will own, name the tool with the largest results and decide its offload threshold, its pointer (size, shape, one profile line) and the read tools it needs. Record it in section 6 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open, and fill part 4 of the [context and memory policy](../../kit/context-and-memory-policy.md). If you have no agent yet, fill it for Dispatch's future test logs.

<details>

<summary>Sources and further reading</summary>

- Anthropic, Effective context engineering for AI agents (2025-09-29): https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents (structured note-taking; lightweight identifiers loaded just in time; checked 2026-12-18).
- Yichao "Peak" Ji, Context Engineering for AI Agents: Lessons from Building Manus (2025-07-18): https://manus.im/blog/Context-Engineering-for-AI-Agents-Lessons-from-Building-Manus (file system as externalized memory, restorable compression, `todo.md` recitation; checked 2026-12-18).
- roadmap.sh, AI Agents roadmap: node name "Tool output offloading" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

Your agent searches a log and gets back two thousand lines. It needs six of them. What happens to the other one thousand nine hundred and ninety-four?

If you put them all in the conversation, you pay for them on every call for the rest of the run. And they sit there, distracting the model. If you cut the result short inside the tool, the six lines you needed might be the ones you cut.

There's a third way. Offloading.

[ pause ]

The harness writes the full result to a file. The model gets a pointer: where the file is, how big it is, a glimpse of what's inside, and the tools to read more. On a two-thousand-line log, ninety-two thousand characters become about three hundred. And nothing is lost. The file is right there.

Put this in the loop, between the tool and the conversation. The loop sees every result, so one rule covers every tool, including MCP servers you didn't write.

[ pause ]

The pointer is where the skill is. The model decides whether to read more from the pointer alone. So it has to answer "is what I need in there?" Size and shape, yes. But "six lines match s-s-o" beats "here are the first three lines". For tables: row count, columns, a count per status. Cheap counts are usually enough.

Then give the model two small tools: read a range of lines, and search with a pattern. A read tool that returns the whole file just undoes the offload.

[ pause ]

Once a run has a folder, it can hold more than results. Notes. A plan. A to-do list the agent rewrites as it goes, which also puts its plan back at the end of the context, where the model pays attention. The file system becomes the run's working memory.

And it makes compaction safe. If a result lives in a file, you can clear it from the conversation and lose nothing: the pointer stays. Drop the page, keep the address. Compaction that only removes what can be fetched again is safe. Removing the only copy is a bet.

One warning. An offloaded log or web page is still untrusted. If it holds instructions, the model meets them the moment it reads the file. So keep each run's files in their own folder, keep read tools inside it, and clean up when the run ends.

Your turn: find the tool in your agent with the biggest results, and write the pointer you'd want the model to see.

Next: memory that outlives the run.

</details>
