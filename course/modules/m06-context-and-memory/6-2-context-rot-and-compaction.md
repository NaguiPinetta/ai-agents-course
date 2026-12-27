# Lesson 6.2 · Context rot and compaction

**Covers:** what context rot is and what the evidence says, three compaction moves inside a loop (clear old tool results, summarise old turns, pin the task and decisions), the one rule a compactor must never break (a tool call stays with its result), when to trigger compaction from usage, what providers now offer server-side, and how to test a compactor from the requests it sends. **Does not cover:** measuring the window per turn ([Lesson 6.1](6-1-context-in-a-loop-what-fills-the-window-turn-by-turn.md)), the cache cost of rewriting history ([Lesson 6.3](6-3-prompt-caching-for-agents.md)), moving big results out of the window entirely ([Lesson 6.4](6-4-tool-output-offloading-and-the-file-system-as-context.md)), or deciding when to compact as a user of a coding agent, which the Working with AI agents course covers ([Lesson 4.4](https://github.com/NaguiPinetta/ai-agents-at-work-course/blob/main/course/modules/m04-sessions-context-and-cost/4-4-compact-clear-or-start-fresh.md)).
**Builds on:** AI Engineering L66 (trim, compact, isolate; the must-preserve list; how compaction fails) and L67 (rot as a failure mode). Those lessons decided what to keep. Here you write the compactor inside the loop and prove it with an offline check.

## 1 · The idea

**Context rot is measured, not folklore.** As of December 2026, the best public evidence is a technical report from Chroma, "Context Rot: How Increasing Input Tokens Impacts LLM Performance" (Hong, Troynikov and Huber, 2025-07-14). It tested 18 models and found that performance drops as the input grows, even on simple tasks. Two findings matter for agents. Distractors, text that is close to the answer but wrong, make it worse. And the drop happens long before the window is full. An agent's history is full of distractors: the search that found the wrong doc, the ticket the model looked at and set aside, the error it already fixed. Anthropic's context window docs name the same effect. So a run that "still fits" can already be worse than a fresh one.

**Three moves, cheapest first.** A compactor inside a loop has three moves, and they stack.

1. **Clear old tool results.** Keep the tool call and replace the old result's content with a short placeholder: "result cleared; call search_docs again if you need it". The model still sees what it did. It just cannot reread the bulk. No model call is needed, and the output is the same every time. Anthropic's context engineering guide calls this one of the "safest lightest touch forms of compaction".
2. **Summarise old turns.** Replace a run of old turns with one message written by a model (or by rules). This saves the most, costs one extra call, and can lose things.
3. **Pin what must survive.** The task, the decisions made and anything a later step will quote back never go into the summary. They stay word for word. In Dispatch the task is the first message and it is always kept.

**Never separate a call from its result.** This is the one rule that breaks a run when you get it wrong. A conversation is not a list of independent messages: each tool result answers a call in the assistant turn before it. Cut by message count and you cut through a turn:

```python
convo = ["task", "call c1", "result c1", "call c2+c3", "result c2", "result c3", "call c4", "result c4"]
print(convo[:1] + ["summary"] + convo[-4:])
```

```text
['task', 'summary', 'result c2', 'result c3', 'call c4', 'result c4']
```

Two results now answer a call that is gone. That request is malformed, and the provider can reject it ([Lesson 2.2](../m02-the-agentic-loop-by-hand/2-2-writing-the-loop.md)). Group first, then cut between groups:

```python
def groups(msgs):
    out = []
    for m in msgs:
        if m.startswith("result") and out:
            out[-1].append(m)      # a result joins the turn that asked for it
        else:
            out.append([m])
    return out
```

```text
[['call c1', 'result c1'], ['call c2+c3', 'result c2', 'result c3'], ['call c4', 'result c4']]
['task', 'summary', 'call c2+c3', 'result c2', 'result c3', 'call c4', 'result c4']
```

The same rule applies to clearing: clear the content of a result, never the message, so every call still has an answer.

**When to compact.** Compacting every turn is wasteful: each compaction rewrites the history, and a rewritten history cannot be read from the prompt cache ([Lesson 6.3](6-3-prompt-caching-for-agents.md)). Compacting only at the window's edge is too late: rot has set in, and the call that overflows is lost. The usual answer is a threshold well below the window, checked between turns, from the usage the provider reported ([Lesson 6.1](6-1-context-in-a-loop-what-fills-the-window-turn-by-turn.md)). When the last request plus its reply is over the threshold, compact before the next call, and compact a lot at once, so it happens rarely.

**What the summary must hold.** AI Engineering L66 gave you the must-preserve list: identifiers, decisions with reasons, constraints, open questions, corrections. In a loop add two items: what was already tried and failed, so the model does not retry it, and which tools gave which facts, so it can call them again if a detail is missing. Keep failed attempts in the summary even when they look like noise.

**Server-side options.** Providers now do some of this for you. As of December 2026, Anthropic offers context editing in beta: the `clear_tool_uses_20250919` strategy clears the oldest tool results past a `trigger` (default 100,000 input tokens), keeps the last `keep` pairs (default 3), and can exempt tools with `exclude_tools`. It runs on the server, so your client keeps the full history. Anthropic also offers compaction in beta, which writes a summary block on the server; later requests drop everything before that block. OpenAI's Responses API offers compaction through `context_management` with a `compact_threshold`, or a standalone `/responses/compact` endpoint; its compaction item is encrypted and "opaque and not intended to be human-interpretable". Both are useful. Both mean you cannot read, test or replay the summary the way you can your own. Many teams use a provider option in production and keep a harness-side compactor for tests and for providers that lack one.

**Test compaction from the requests.** A compactor bug does not crash. It shows up as a model that forgets a decision at turn 30. So test what the harness sent: after compaction, the first message is still the task, no request has an orphan result, the message count dropped, and a later step still has the results it needs. Dispatch's cassettes can assert exactly that.

## 2 · Why it matters

- **Long runs degrade before they fail.** Rot lowers quality well inside the window, so a compactor is a quality feature, not only a way to avoid errors.
- **The pairing rule is binary.** One orphan result and the request is malformed. It is the most common compaction bug, and the easiest to test for.
- **Every summary is a decision about what the model may forget.** Pinning the task and decisions, and testing that they survive, turns that decision from luck into a rule.
- **Server-side compaction is convenient and opaque.** Know what you give up (inspection, replay, tests) before you switch it on.

## 3 · In Dispatch

You write `dispatch/compaction.py`: `groups()` and `compact(messages, budget_tokens, count_tokens, summarise, keep_turns)`. It keeps the task, adds one summary message from an injected `summarise` function, and keeps the last `keep_turns` turns word for word. `estimate_tokens` and `usage_counter` are given. Then you write `dispatch/loop_v2.py`, your 2.2 loop plus one step: before a model call, if the last turn's usage is over `compact_at`, compact. Dispatch reaches v4's first half.

The check tests `compact()` on its own, then replays `6.2-long-run`: three tickets over seven calls, about 6,000 tokens a turn. Turn 5 crosses 30,000 tokens, so your loop must compact before call 6. The cassette's `expect` blocks say what your harness must have sent: at most 7 messages, a summary as the last user message, and the results of the two turns it kept.

## 4 · Try it

The Code card in this lesson runs in your browser; this part runs on your computer.

1. Run the check before writing anything:

```bash
cd ~/dispatch
python3 -m check 6.2
```

2. Open `dispatch/compaction.py` and work through TODO 1 to TODO 4. Run the check after each TODO.
3. Open `dispatch/loop_v2.py`, paste in your 2.2 loop and work through TODO A to TODO C.
4. Break it on purpose: in `compact()`, replace the grouping with `messages[-2 * keep_turns:]` and run the check again. Then put it back.

**What you should see:** (1) `3/9 checks pass`: the starter already leaves a short conversation alone. (2) With TODO 2 to TODO 4 done, `6/9 checks pass`: every check on `compact()` alone. (3) The last three checks pass once `loop_v2.py` compacts; the last line reads `9/9 checks pass`. (4) Five checks fail. One says "the result for e1 has no matching call before it", and the replay says "request 6: ... the result for toolu_l4 has no matching call": the cut went through a turn.

## 5 · Check yourself

1. What did the Chroma report find about long inputs? **Performance drops as input grows, even on simple tasks and well before the window is full, and distractors make it worse.**
2. Which compaction move needs no model call and gives the same output every time? **Clearing old tool results: keep the call, replace the result's content with a placeholder.**
3. Why cut between groups and not by message count? **Because a cut by count can drop a call and keep its result, which leaves a malformed request.**
4. Why not compact on every turn? **Each compaction rewrites the history, which breaks the prompt cache; compact rarely, at a threshold, and a lot at once.**
5. What does server-side compaction cost you? **The ability to read, test and replay the summary yourself.**

## 6 · Use it at work

For one agent you own or will own, write its compaction rule: the threshold (from Lesson 6.1's numbers), the turns kept word for word, what is pinned, and whether it clears, summarises or uses a provider option. Add one test that fails if a call loses its result. Record it in section 6 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open, and fill part 2 of the [context and memory policy](../../kit/context-and-memory-policy.md). If you have no agent yet, fill it for Dispatch. When to compact as a user of a coding agent is the Working with AI agents course, [Lesson 4.4](https://github.com/NaguiPinetta/ai-agents-at-work-course/blob/main/course/modules/m04-sessions-context-and-cost/4-4-compact-clear-or-start-fresh.md).

<details>

<summary>Sources and further reading</summary>

- Chroma, Context Rot: How Increasing Input Tokens Impacts LLM Performance (Hong, Troynikov, Huber, 2025-07-14): https://www.trychroma.com/research/context-rot (checked 2026-12-14).
- Anthropic, Context windows: https://platform.claude.com/docs/en/build-with-claude/context-windows (context rot; checked 2026-12-14).
- Anthropic, Effective context engineering for AI agents (2025-09-29): https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents (what compaction keeps; tool result clearing; checked 2026-12-18).
- Anthropic, Context editing: https://platform.claude.com/docs/en/build-with-claude/context-editing (`clear_tool_uses_20250919`, `trigger`, `keep`, `exclude_tools`, server-side; checked 2026-12-18).
- Anthropic, Compaction: https://platform.claude.com/docs/en/build-with-claude/compaction (server-side summary block, beta; checked 2026-12-18).
- OpenAI, Compaction: https://developers.openai.com/api/docs/guides/compaction (`compact_threshold`, `/responses/compact`, opaque item; checked 2026-12-18).
- roadmap.sh, AI Agents roadmap: node names "Context rot" and "Compaction" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

Your agent is on turn thirty. It still fits in the window. Is it still as good as it was on turn three?

Probably not. A report from Chroma tested eighteen models and found that performance drops as the input grows, even on simple tasks, and long before the window is full. Text that looks close to the answer but isn't makes it worse. And an agent's history is full of exactly that: the wrong doc it found, the ticket it set aside, the error it already fixed.

That's context rot. The fix inside a harness is compaction.

[ pause ]

There are three moves, cheapest first.

One: clear old tool results. Keep the call, replace the bulky result with a one-line placeholder. The model still sees what it did. No extra model call, and the same output every time.

Two: summarise old turns. Replace a run of old turns with one message. It saves the most, but it costs a call, and it can lose things.

Three: pin what must survive. The task, the decisions, anything a later step will quote. Those never go into the summary.

[ pause ]

Now the rule you must never break. A tool result answers a call in the turn before it. Cut the conversation by message count, keep the last four messages, say, and you can keep two results whose call you just threw away. That request is malformed. The provider can reject it.

So group first. An assistant turn and all the results that answer it form one group. Then cut between groups. Same rule for clearing: clear the content, never the message.

[ pause ]

When should you compact? Not every turn. Every compaction rewrites the history, and a rewritten history can't be read from the prompt cache. And not at the very edge of the window either: by then rot has set in. Set a threshold well below the window, check it between turns from the usage the provider reports, and when you cross it, compact a lot at once.

Providers now offer this on their side. One clears old tool results on the server. Both major ones can write a summary for you. Handy. But you can't read, test or replay that summary the way you can your own.

[ pause ]

In Dispatch you write the compactor: keep the task, one summary, the last two turns word for word. Then a new loop that compacts when the last turn's usage crosses thirty thousand tokens. The check replays a seven-call run and looks at what your harness actually sent: the task still first, no orphan results, fewer messages, and the results the model still needs.

Then break it on purpose. Cut by message count, run the check, and watch it name the result that lost its call.

Next: prompt caching, and why a stable prefix is worth designing for.

</details>
