# Lesson 6.1 · Context in a loop: what fills the window turn by turn

**Covers:** the four parts of every request an agent sends (prefix, task, model turns, tool results), measuring how they grow from `Turn.usage` alone, reading the change between two calls, a ledger of tokens per source, and the number of turns a run has left before it hits the window. **Does not cover:** why a request grows at all and what tokens cost ([Lesson 1.1](../m01-llm-basics-from-the-loops-seat/1-1-transformers-tokenization-and-context-windows-inside-a-loop.md), [Lesson 1.2](../m01-llm-basics-from-the-loops-seat/1-2-token-pricing-why-a-20-turn-run-costs-more-than-20-calls.md)), what to do when the window gets full ([Lesson 6.2](6-2-context-rot-and-compaction.md)), or cache hits ([Lesson 6.3](6-3-prompt-caching-for-agents.md)).
**Builds on:** AI Engineering L64 and L65 (the context layer, six kinds of source, budgets with floors and ceilings). That was the assembly of one window. Here the window is rebuilt by a loop on every call, and you measure it as it changes.

## 1 · The idea

**Four parts, one request.** Every call your loop makes carries the same four parts. The **prefix** is the system prompt and the tool definitions: the same on every call. The **task** is the user's message. The **model turns** are everything the model wrote so far: text and tool calls. The **tool results** are everything the tools returned. AI Engineering L65 named six kinds of source for one window. In a running agent, most of them collapse into these four, and two of them grow: model turns and tool results.

Here is the first call after one turn of a Dispatch run, counted with a rough counter (about four characters a token):

```python
import json

def ledger(system, specs, messages, count=lambda s: len(s) // 4):
    parts = {"system": count(system), "tool definitions": count(json.dumps(specs)),
             "task": count(messages[0]["content"]), "model turns": 0, "tool results": 0}
    for m in messages[1:]:
        if m["role"] == "tool":
            parts["tool results"] += count(m["content"])
        elif m["role"] == "assistant":
            parts["model turns"] += count(m["text"] + json.dumps(m["calls"]))
    return parts
```

```text
system              16
tool definitions   318
task                16
model turns         43
tool results        86
```

The user's task is 16 tokens. The tool definitions are twenty times that, and they go out on every call. After one turn, tool results already outweigh the task five to one. This is a small world with short tickets; at work the tool results are where the volume is.

**Usage gives the total; the difference gives the turn.** The ledger above is an estimate. The real count is in every response: `Turn.usage.input_tokens` is what the provider counted for the request you just sent. You do not need a tokenizer to see what each turn added. Call *k* holds everything call *k − 1* held, plus that call's output, plus the tool results that came back. So:

```text
new since the last call = input(k) − input(k − 1) − output(k − 1)
```

If the prefix did not change, that number is the size of the tool results, in the provider's own tokens. Here it is on the long run Dispatch replays in Lesson 6.2:

```python
usage = [(6200, 60), (11800, 40), (17900, 70), (24100, 40), (30600, 180), (7400, 50), (8300, 90)]
for k in range(1, len(usage)):
    (prev_in, prev_out), (now_in, _) = usage[k - 1], usage[k]
    added = now_in - prev_in - prev_out
    print(f"turn {k + 1}: {now_in:>6,} in, {added:>+7,} new since the last call")
```

```text
turn 2: 11,800 in,  +5,540 new since the last call
turn 3: 17,900 in,  +6,060 new since the last call
turn 4: 24,100 in,  +6,130 new since the last call
turn 5: 30,600 in,  +6,460 new since the last call
turn 6:  7,400 in, -23,380 new since the last call
turn 7:  8,300 in,    +850 new since the last call
```

Each turn adds about 6,000 tokens of tool results. Turn 6 is negative: the harness removed something. That is compaction, the subject of the next lesson. A negative difference you did not plan is a bug: something dropped part of the conversation.

**Read the cached fields too.** With prompt caching, one provider splits the input across three fields. As of December 2026, Anthropic reports `input_tokens`, `cache_creation_input_tokens` and `cache_read_input_tokens`, and all three count toward the window; OpenAI's `input_tokens` already includes its cached tokens. If your meter reads only `input_tokens` from the first shape, a 30,000-token request looks like 20 tokens, and every difference above is wrong. Normalise first, as the cost meter in [Lesson 1.2](../m01-llm-basics-from-the-loops-seat/1-2-token-pricing-why-a-20-turn-run-costs-more-than-20-calls.md) does.

**Hidden content counts.** Two things fill the window without showing up in your conversation list. Tool definitions sit in the prefix. On some models, earlier reasoning stays in context: as of December 2026, Anthropic's newer models keep prior turns' thinking and bill it as input. Your ledger misses both; the usage difference does not. When the two disagree by a lot, look there first.

**Turns left.** The window is not all yours. Take out the output limit you set and a margin for the next tool result; what remains is the room for input. With the average growth per turn you get a forecast:

```python
def turns_left(totals, last_output, window, reserve):
    growth = [b - a for a, b in zip(totals, totals[1:])]
    room = window - reserve - (totals[-1] + last_output)
    return int(room // (sum(growth) / len(growth)))
```

With a 200,000-token window, a 32,000 reserve and the first five turns above, the run has about 22 turns left. That number is the input to every decision in this module: when to compact, how much to keep, and when to stop and start a fresh run.

## 2 · Why it matters

- **You cannot manage what you do not measure.** "The context is getting big" is a feeling. "Each turn adds 6,000 tokens of search results and we have 22 turns left" is a design input.
- **The difference finds the culprit.** A turn that adds 40,000 tokens points at one tool call. You find it from two usage numbers, with no tokenizer and no guessing.
- **Your harness writes most of the window.** Tool definitions and tool results are code you own. The task is the one part you do not control, and it is usually the smallest.
- **A forecast beats an error.** A run that knows it has three turns left can compact or hand over cleanly. A run that hits the window at turn 40 fails with nothing to show.

## 3 · In Dispatch

Nothing in Dispatch changes in this lesson. Every `Turn` already carries `usage`, and the 2.2 loop already records one trace step per model call. You read the numbers from the cassette that Lesson 6.2 uses, `cassettes/6.2-long-run.json`: seven calls over three tickets, with usage written for a team whose tickets and docs are much longer than Dispatch's. Lesson 6.2's `loop_v2.py` turns these numbers into a trigger for compaction.

## 4 · Try it

The Code card in this lesson runs in your browser, and it is this lesson's check. This part runs on your computer and takes about 10 minutes.

1. Print the usage of every call in the long run:

```bash
cd ~/dispatch
python3 -c "import json; c=json.load(open('cassettes/6.2-long-run.json')); print([(s['response']['usage']['input_tokens'], s['response']['usage']['output_tokens']) for s in c['steps']])"
```

2. Work out the "new since the last call" number for every call after the first, by hand or with the snippet above.
3. Open the same cassette and find the call whose number is negative. Read the `expect` block on that step.
4. Do the same for `cassettes/1.2-long-run.json`, which uses cache fields. Compute it once with `input_tokens` only and once with all three input fields.

**What you should see:** (1) Seven pairs, from `(6200, 60)` to `(8300, 90)`. (2) Four numbers between 5,500 and 6,500, then a negative one, then 850. (3) Step 6: its `expect` asks for at most 7 messages and a last user message containing "Summary of earlier work": a compacted conversation. (4) With `input_tokens` only, every difference is negative or zero, because that field holds just 20 fresh tokens per call. With all three fields each call adds 380 to 455 tokens.

## 5 · Check yourself

1. What are the four parts of every request an agent sends? **The prefix (system prompt and tool definitions), the task, the model turns, and the tool results.**
2. Call 4 reports 24,100 input tokens, call 3 reported 17,900 in and 70 out. What did call 3's tools add? **About 6,130 tokens: 24,100 minus 17,900 minus 70, if the prefix did not change.**
3. The difference between two calls is negative. What happened? **The harness removed part of the conversation, for example by compaction; if nobody planned it, something dropped messages.**
4. Why can't you read only input_tokens from an Anthropic response that used caching? **Because cached reads and writes are in two other fields, and all three count toward the window.**
5. Which two parts of the request grow during a run? **The model turns and the tool results; the prefix and the task stay the same.**

## 6 · Use it at work

For one agent you own or will own, log `usage` per call for five real runs and compute the "new since the last call" number for each turn. Name the tool whose results add the most, and the turns left at a typical growth. Record both in section 6 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open, and fill part 1 of the [context and memory policy](../../kit/context-and-memory-policy.md). If you have no agent yet, use Dispatch's cassettes.

<details>

<summary>Sources and further reading</summary>

- Anthropic, Context windows: https://platform.claude.com/docs/en/build-with-claude/context-windows (what counts toward the window, cached fields count too; checked 2026-12-14).
- Anthropic, Prompt caching: https://platform.claude.com/docs/en/build-with-claude/prompt-caching (the three input fields and their sum; checked 2026-12-14).
- OpenAI, Prompt caching: https://developers.openai.com/api/docs/guides/prompt-caching (`cached_tokens` inside `input_tokens`; checked 2026-12-14).
- Anthropic, Thinking: https://platform.claude.com/docs/en/build-with-claude/thinking (prior turns' thinking kept in context and billed as input on newer models; checked 2026-12-14).
- roadmap.sh, AI Agents roadmap: node name "Memory and context" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

Here's a question for any agent you run. On its tenth turn, what is it actually sending to the model?

Four things. The prefix: the system prompt and the tool definitions, the same on every call. The task: what the user asked. The model turns: everything the model has written so far. And the tool results: everything your tools returned.

Two of those grow. The model turns, and the tool results. And of the two, tool results are almost always the big one.

Let me show you with Dispatch. After a single turn, I count each part roughly. The task is sixteen tokens. The tool definitions are over three hundred, and they go out every single call. The tool results are already five times the task. And that's a tiny world with short tickets.

[ pause ]

Now, estimates are fine for a first look. But you don't need them, because every response tells you the real count. The usage field says how many input tokens the provider counted for the request you just sent.

And here's the trick. Call k holds everything call k minus one held, plus that call's output, plus whatever the tools returned. So subtract. Input now, minus input before, minus the output before. What's left is the size of the tool results, in the provider's own tokens. No tokenizer needed.

On the long run Dispatch replays next lesson, that number is about six thousand, turn after turn. Then on turn six it's minus twenty-three thousand. Something was removed. That's compaction, and we'll build it. But remember the rule: a negative number you didn't plan is a bug.

[ pause ]

One catch. With prompt caching, one provider splits the input across three fields: fresh, written to the cache, and read from the cache. All three count. Read only the first and a thirty-thousand-token request looks like twenty tokens. Normalise first.

And two things fill the window without showing up in your conversation list: the tool definitions, and, on some models, earlier reasoning kept in context. Your estimate misses them. The usage difference doesn't.

[ pause ]

Last step: a forecast. Take the window. Subtract your output limit and a margin. Divide what's left by the average growth per turn. That's how many turns this run has left. On our example, about twenty-two.

That one number drives the rest of this module. When to compact. How much to keep. When to stop and start fresh.

Your turn: log usage per call on a few real runs, find the tool that adds the most, and write down your turns left.

Next: context rot, and compaction.

</details>
