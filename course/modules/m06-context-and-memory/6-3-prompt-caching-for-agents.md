# Lesson 6.3 · Prompt caching for agents

**Covers:** why an agent loop is a natural fit for prompt caching, the stable prefix and the order it must follow, what breaks the cache in a running agent (and the harness code that usually causes it), cache lifetimes against approvals that wait, and the cache hit ratio measured from each provider's usage fields. **Does not cover:** the cost arithmetic of cached and uncached runs ([Lesson 1.2](../m01-llm-basics-from-the-loops-seat/1-2-token-pricing-why-a-20-turn-run-costs-more-than-20-calls.md)), compaction itself ([Lesson 6.2](6-2-context-rot-and-compaction.md)), caching across many runs as a production cost lever ([Lesson 15.1](../m15-agents-in-production/15-1-cost-management-and-model-routing.md)), or what caching means for a person using a coding agent ([Working with AI agents, Lesson 4.6](https://github.com/NaguiPinetta/ai-agents-at-work-course/blob/main/course/modules/m04-sessions-context-and-cost/4-6-cost-pricing-usage-limits-caching-and-budgets.md)).
**Builds on:** AI Engineering L66 (a rewritten section is processed again at full price) and [Lesson 1.2](../m01-llm-basics-from-the-loops-seat/1-2-token-pricing-why-a-20-turn-run-costs-more-than-20-calls.md) (cache write and read rates, and how each provider reports cached tokens). Here you design the harness so the cache keeps hitting, and measure that it does.

## 1 · The idea

**A loop is a cache waiting to happen.** Call *k* of an agent run starts with everything call *k − 1* sent, and adds one turn. If nothing earlier changes, all of it can be read from the provider's cache. **Prompt caching** stores the processed prefix of a request so a later request that starts with the same tokens can reuse it. The key word is *starts with*. A cache hit needs the request to repeat the earlier one exactly, token for token, from the first token up to the point of reuse. One changed character early in the request turns everything after it into new tokens.

So the harness question is not "is caching on?" It is "does every call repeat the previous call exactly, and only add at the end?" Here is a function that answers it for two requests split into segments:

```python
def first_change(prev, nxt):
    """Index of the first segment where nxt stops repeating prev; None if nxt only appends."""
    for i, seg in enumerate(prev):
        if i >= len(nxt) or nxt[i] != seg:
            return i
    return None

call_4 = ["tools", "system @09:14:07", "task", "turn 1", "result 1", "turn 2", "result 2"]
call_5 = ["tools", "system @09:14:52", "task", "turn 1", "result 1", "turn 2", "result 2", "turn 3", "result 3"]
print(first_change(call_4, call_5))
```

```text
1
```

A timestamp in the system prompt changed segment 1, so every call rereads the whole conversation at full price. Remove it and `first_change` returns `None`: call 5 only appends.

**The order of the prefix.** As of December 2026, Anthropic documents a fixed order for caching: `tools`, then `system`, then `messages`, and a change at one level invalidates that level and every level after it. OpenAI's guide gives the same advice in other words: the entire rendered prefix must match, so put static content first and dynamic content (timestamps, per-user data) at the end. For an agent that means: tool definitions and the base system prompt first and frozen for the whole run; the task next; then turns, appended and never edited.

**What breaks the cache in an agent.** Most cache misses are harness bugs, not provider limits. The usual causes, from Anthropic's and OpenAI's caching docs as of December 2026, and where they hide in a loop:

| Cause | Where it hides in a harness |
|---|---|
| Changing tool definitions (names, descriptions, parameters) | adding or removing tools mid-run; tool lists built from a set (random order) |
| Dynamic text early in the prompt | the date, the user's name or a request id in the system prompt |
| Unstable serialization | JSON with keys in a different order on each call |
| Changed settings | switching `tool_choice`, thinking or effort settings between calls; on OpenAI, `parallel_tool_calls` and `reasoning.effort` are part of the prefix |
| Rewriting history | compaction, clearing tool results, editing an old turn |

Anthropic's docs warn about the third one directly: keep the key order of `tool_use` input stable, because some languages randomize it when they convert to JSON. The Manus team, writing about their production agent (2025-07-18), describe the same list from the other side: keep the prefix stable, keep the context append-only, make serialization deterministic, and mask tools the model may not use rather than removing them mid-task.

**Rewriting is sometimes worth it.** Compaction ([Lesson 6.2](6-2-context-rot-and-compaction.md)) and tool result clearing both rewrite history, so the next call misses from the rewritten point on. That is a fair trade when it is rare and large: one cache write, then many cheaper reads of a much shorter conversation. It is a bad trade every turn. Anthropic's context editing has a `clear_at_least` setting for exactly this reason: clear only when the saving is worth the new cache write. Put the summary *after* the task, so the task stays in the cached prefix.

**Lifetimes meet people.** A cache entry lives a few minutes. As of December 2026, Anthropic's default lifetime is 5 minutes, refreshed each time it is read, with a 1-hour option (`"ttl": "1h"`) whose writes cost 2 times the base input rate. OpenAI's in-memory retention typically lasts 5 to 10 minutes of inactivity, and an extended `24h` retention exists. An agent that waits 20 minutes for a person to approve a reply ([Lesson 2.2](../m02-the-agentic-loop-by-hand/2-2-writing-the-loop.md)) comes back to a cold cache and pays a full write on the next call. If your runs pause for approvals, measure how long they wait before you choose a lifetime.

**The cache hit ratio.** The number that tells you whether all of this works is the share of input tokens read from the cache:

```text
hit ratio = cache-read tokens / all input tokens
```

Read it per provider. Anthropic reports reads in `cache_read_input_tokens`, and the whole input is that plus `cache_creation_input_tokens` plus `input_tokens`. OpenAI's `input_tokens` already includes `input_tokens_details.cached_tokens`. Here it is on Dispatch's two Lesson 1.2 cassettes:

```text
1.2-long-run         per call ['0.00', '0.87', '0.88', '0.90', '0.91', '0.93']  run 0.79
1.2-long-run-openai  per call ['0.00', '0.87', '0.88', '0.89']  run 0.70
```

The first call always misses: it writes the prefix. After that, a healthy loop climbs toward 1, because each call adds a little to a large cached prefix. Compute the run's ratio from sums, not as an average of the per-call ratios: a short call and a long call do not weigh the same. A run ratio that stays low, or a per-call ratio that drops to near zero in the middle of a run, is a cache break. Find the call, and compare its request with the one before.

## 2 · Why it matters

- **Most of an agent's input is repeated.** The Manus team report about 100 input tokens for every output token in their agent. When most input is a repeat, the hit ratio decides much of the bill and much of the latency.
- **Cache misses are usually your bugs.** A timestamp, a shuffled tool list or a key order is a one-line fix that a hit ratio finds in minutes.
- **Compaction and caching pull in opposite directions.** Knowing that is what makes "compact rarely, and a lot at once" a rule rather than a guess.

## 3 · In Dispatch

No new file in this lesson. Dispatch already sends tool definitions, then the system prompt, then the conversation, and its loop only appends. Two choices from earlier lessons protect the cache: skill bodies arrive as tool results ([Lesson 5.2](../m05-system-prompts-skills-and-plugins/5-2-skills-skill-md-and-progressive-disclosure.md)), so loading one never edits the system prompt; and `loop_v2.py` keeps the task first and puts the summary after it, so the task stays cached through compaction. The cost meter you wrote in [Lesson 1.2](../m01-llm-basics-from-the-loops-seat/1-2-token-pricing-why-a-20-turn-run-costs-more-than-20-calls.md) already splits each call into fresh, written and read tokens; the hit ratio is one division on top of it.

## 4 · Try it

The Code cards in this lesson run in your browser, and they are this lesson's check. This part runs on your computer and takes about 15 minutes.

1. Print the read and total input of every call in both Lesson 1.2 cassettes, using the `split` rule above (Anthropic: add three fields; OpenAI: `input_tokens` is the total):

```bash
cd ~/dispatch
python3 -c "import json; print([s['response']['usage'] for s in json.load(open('cassettes/1.2-long-run.json'))['steps']])"
```

2. Compute the run's hit ratio for each cassette, once from sums and once as the average of the per-call ratios.
3. Open your Dispatch system prompt, `prompts/base.md` from Lesson 5.1, and the catalog that `system_prompt()` in `dispatch/skills.py` appends to it. Search both for anything that changes between runs or between calls: a date, a name, a count.

**What you should see:** (1) Six usage blocks with `cache_read_input_tokens` climbing from 0 to 5,180. (2) From sums: 0.79 and 0.70. As averages of per-call ratios: 0.75 and 0.66, lower because the first call's zero counts as much as a long call. (3) Usually nothing. If you added a date or a user's name, move it to the end of the request: the system prompt comes before the whole conversation.

## 5 · Check yourself

1. What must be true of call k for it to hit the cache from call k − 1? **It must repeat call k − 1's request exactly from the first token, and only add at the end.**
2. Why does a timestamp in the system prompt make every call miss? **The system prompt comes before the conversation, so a change there invalidates everything after it.**
3. Name two harness habits that break the cache without anyone noticing. **Tool lists in a changing order or changed mid-run, and JSON serialized with unstable key order; also dynamic text early in the prompt.**
4. Why compute the run's hit ratio from sums? **Because calls have very different sizes; averaging per-call ratios lets a small first call weigh as much as a large late one.**
5. An approval waits 20 minutes. What happens to the cache? **With a lifetime of a few minutes it expires, and the next call writes the whole prefix again.**

## 6 · Use it at work

For one agent you own or will own, compute the hit ratio of five real runs from the usage fields, and find the call with the lowest per-call ratio after the first. Compare that call's request with the one before it and name the cause. Record the ratio and the fix in section 6 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open, and fill part 3 of the [context and memory policy](../../kit/context-and-memory-policy.md). If you have no agent yet, fill it for Dispatch. What caching does for a person using a coding agent is the Working with AI agents course, [Lesson 4.6](https://github.com/NaguiPinetta/ai-agents-at-work-course/blob/main/course/modules/m04-sessions-context-and-cost/4-6-cost-pricing-usage-limits-caching-and-budgets.md).

<details>

<summary>Sources and further reading</summary>

- Anthropic, Prompt caching: https://platform.claude.com/docs/en/build-with-claude/prompt-caching (prefix order, what invalidates the cache, stable key order, lifetimes and the 1-hour option, usage fields; checked 2026-12-18).
- OpenAI, Prompt caching: https://developers.openai.com/api/docs/guides/prompt-caching (exact prefix match, static content first, settings in the prefix, retention, `cached_tokens`; checked 2026-12-18).
- Anthropic, Context editing: https://platform.claude.com/docs/en/build-with-claude/context-editing (clearing invalidates cached prefixes; `clear_at_least`; checked 2026-12-18).
- Yichao "Peak" Ji, Context Engineering for AI Agents: Lessons from Building Manus (2025-07-18): https://manus.im/blog/Context-Engineering-for-AI-Agents-Lessons-from-Building-Manus (stable prefix, append-only, deterministic serialization, masking tools, about 100:1 input to output; checked 2026-12-18).
- roadmap.sh, AI Agents roadmap: node name "Prompt caching" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

An agent loop is the best customer prompt caching will ever have. Think about it. Call five starts with everything call four sent, and adds one turn. If nothing earlier changed, almost all of it can come from the cache.

That "if" is the whole lesson.

A cache hit needs the new request to repeat the old one exactly, token for token, from the very first token. Change one character early on, and everything after it is new again.

So the question for your harness isn't "is caching on?" It's "does every call repeat the last one exactly, and only add at the end?"

[ pause ]

Here's how that goes wrong. Someone puts the time in the system prompt. "Today is the eighteenth, nine fourteen and seven seconds." Next call, nine fourteen and fifty-two. The system prompt sits before the whole conversation, so the cache breaks right there, every call. You pay full price to reread everything.

The order matters. Tool definitions first, then the system prompt, then the messages. A change at one level breaks that level and everything after it. So freeze the tools and the base prompt for the whole run, put the task next, and only ever append.

[ pause ]

Most cache misses are harness bugs. A tool list built from a set, so the order shuffles. JSON with keys in a different order each call. Tools added or removed in the middle of a run. A setting flipped between calls. And rewriting history: compaction, clearing old results.

That last one is sometimes worth it. One rewrite, one new cache write, then many cheap reads of a much shorter conversation. Fine, if it's rare and big. Terrible if it's every turn. And put the summary after the task, so the task stays cached.

[ pause ]

Caches also expire. A few minutes, by default. Now picture your agent waiting twenty minutes for a person to approve a reply. When it comes back, the cache is cold, and the next call pays for a full write. If your runs wait on people, measure how long, before you pick a lifetime.

How do you know any of this works? One number: the cache hit ratio. Tokens read from the cache, divided by all input tokens. Read the fields right for each provider. And compute the run's ratio from sums, not as an average of per-call ratios.

On Dispatch's recorded runs it's about point seven nine and point seven. The first call always misses. After that, a healthy loop climbs toward one. If a call in the middle drops near zero, that's your cache break. Compare it with the call before, and you'll find it.

Your turn: compute the hit ratio for a few real runs, and hunt down the lowest call.

Next: getting big tool results out of the window altogether.

</details>
