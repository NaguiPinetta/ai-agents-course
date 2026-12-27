# Lesson 1.1 · Transformers, tokenization and context windows inside a loop

**Covers:** what a transformer, a tokenizer and a context window mean once a model sits inside a loop: every call resends the whole conversation, so the window fills turn by turn, and what fills it is mostly not what the user typed. **Does not cover:** what each turn costs ([Lesson 1.2](1-2-token-pricing-why-a-20-turn-run-costs-more-than-20-calls.md)), deciding what stays in the window ([Lesson 6.1](../m06-context-and-memory/6-1-context-in-a-loop-what-fills-the-window-turn-by-turn.md)) and compaction ([Lesson 6.2](../m06-context-and-memory/6-2-context-rot-and-compaction.md)), or the loop itself ([Lesson 2.2](../m02-the-agentic-loop-by-hand/2-2-writing-the-loop.md)).
**Builds on:** AI Engineering L03 (how a transformer predicts the next token) and L04 (tokens, context windows and costs for one request). Here you look at the same ideas from the seat of a loop that calls the model again and again.

## 1 · The idea

**The model has no memory between calls.** A transformer reads a sequence of tokens and predicts the next one, then the next, until it stops. When the call ends, nothing stays behind. There is no session inside the model. So when an agent takes its fifth turn, the harness sends everything again: the system prompt, the tool definitions, the task, and every turn and tool result so far. The model reads all of it, from the first token, every time.

```python
prefix = 3_000      # system prompt + tool definitions + task, in tokens
growth = 450        # one assistant turn + its tool results, on average

for turn in range(1, 6):
    sent = prefix + (turn - 1) * growth
    print(f"turn {turn}: the model reads {sent:,} tokens")
```

```text
turn 1: the model reads 3,000 tokens
turn 2: the model reads 3,450 tokens
turn 3: the model reads 3,900 tokens
turn 4: the model reads 4,350 tokens
turn 5: the model reads 4,800 tokens
```

The numbers are an example, but the shape is not. The request grows by one step each turn, and it never shrinks unless your harness removes something.

**What fills the window.** A **context window** is the most tokens one call can hold: the input plus the output the model writes. As of December 2026, Anthropic's docs say it plainly: everything in the request counts, including the system prompt, every message, every tool result and the tool definitions, and the output counts too, including thinking. In a chat app most of the window is the conversation. In an agent it is mostly the harness's own text. Tool definitions are sent on every call. Tool results are often the biggest items: a ticket with its full history, a search result with ten documents, a stack trace. The user's message may be the smallest thing in the request.

**Tokens are not words.** A **tokenizer** cuts text into the pieces the model reads. AI Engineering L04 covered the basics. Inside a loop, three details matter. JSON costs more tokens than prose of the same length, because braces, quotes and keys are tokens too, and tool results are usually JSON. Ids, hashes, URLs and file paths break into many small tokens. And each provider uses its own tokenizer, so the same tool result is a different number of tokens on two models. Do not estimate with "four characters per token" when you can count. Providers return the real count in every response's `usage` field, and as of December 2026 Anthropic also offers a token counting endpoint that counts a request before you send it.

**The window fills turn by turn.** Put the two ideas together. Each turn adds the model's own output and every tool result to the conversation, and the next call reads all of it. With the numbers above, turn 20 reads 11,550 tokens, and far more when tool results are large, yet it is still "one task" to the user. As of December 2026, Anthropic documents what happens at the edge. If the input alone is larger than the window, the request fails with a 400 error. On newer models, if the input fits but input plus your output limit does not, the call is accepted and stops with the stop reason `model_context_window_exceeded` when it runs out of room. Your loop must treat that like a reply cut off by the output limit ([Lesson 2.2](../m02-the-agentic-loop-by-hand/2-2-writing-the-loop.md)).

**Bigger is not the same as better.** As of December 2026, several models offer a 1M-token window. Size is a limit, not a target. Anthropic's docs name the effect *context rot*: as the token count grows, accuracy and recall go down. A loop that keeps every tool result forever pays twice: once in tokens on every later turn, and once in a model that pays less attention to what matters. The window tells you when the run must stop. It does not tell you how much is useful.

**What the transformer gives you, and what it does not.** Attention lets the model use any token in the window when it writes the next one. That is why the loop works at all: the result of turn 3 can shape the call in turn 9. It is also why the order and the size of what you send matter. Nothing in the architecture decides what deserves to stay in the window. That decision belongs to the harness, and Module 6 builds it.

## 2 · Why it matters

- **The harness writes most of the prompt.** In an agent the system prompt, the tool definitions and the tool results usually outweigh the user's words many times over. If you want a smaller, sharper context, the place to work is your own code.
- **Window limits show up late.** A run that fits in testing can overflow in production on the one ticket with a long history. The failure appears at turn 18, not at turn 1, so test with long runs too.
- **Token counts are data you already get.** Every response reports its usage. Logging it per turn shows you how fast each kind of run fills the window, long before anyone hits the limit.
- **Same text, different model, different count.** Moving to another provider changes the token count of every tool result. Budgets written in tokens need a recount when the model changes.

## 3 · In Dispatch

Dispatch keeps its whole conversation in one list, and every model call sends that list again. You can see it in the 2.2 cassettes: the first Anthropic response in `2.2-happy` reports 812 input tokens, and the second reports 1,290, because the second call carries the first turn and both tool results. In this module Dispatch gains a cost meter ([Lesson 1.2](1-2-token-pricing-why-a-20-turn-run-costs-more-than-20-calls.md)) that reads those usage numbers for every turn. Nothing in the loop changes in this lesson.

## 4 · Try it

The Code card in this lesson runs in your browser; this part runs on your computer.

1. Open your Dispatch copy and read the usage of every step in one cassette:

```bash
cd ~/dispatch
python3 -c "import json; c=json.load(open('cassettes/2.2-bad-calls.json')); print([s['response']['usage'] for s in c['steps']])"
```

2. Work out how many input tokens each turn added. Write the four numbers down.
3. Measure the tool definitions that go out with every call:

```bash
python3 -c "import json; from dispatch.tools import base_tools; print([len(json.dumps(t.spec())) for t in base_tools()])"
```

**What you should see:** (1) Four usage blocks whose `input_tokens` climb: 520, 610, 700, 820. (2) Each call added about 90 to 120 tokens: the model's previous turn plus one tool result. Even a failed call grows the conversation. (3) Three numbers near 400 characters each, about 1,300 in all: roughly a few hundred tokens that go out on every call of every run, before the model has read a word of the task.

## 5 · Check yourself

1. Turn 6 of a run. What does the model read? **Everything: the system prompt, the tool definitions, the task, and all five earlier turns with their tool results.**
2. Does the model's own output count toward the window? **Yes. The output of this call counts, and it becomes input on the next call.**
3. Why does a JSON tool result use more tokens than prose of the same length? **Braces, quotes, keys and ids are tokens too, so structure costs tokens.**
4. Where should you get token counts: an estimate or the response? **The response's usage field, or the provider's token counting endpoint; estimates drift between tokenizers.**
5. Is a larger context window always better for an agent? **No. It raises the limit, but accuracy and recall drop as the context grows, and every kept token is paid again on every later turn.**

## 6 · Use it at work

Pick one agent you own or will own. Log the input tokens of every model call for five real runs, and note how much each turn adds and what the largest single item in the request is. Record the typical growth per turn in section 1 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open. If you have no agent yet, use Dispatch's cassettes.

<details>

<summary>Sources and further reading</summary>

- Anthropic, Context windows: https://platform.claude.com/docs/en/build-with-claude/context-windows (what counts toward the window, context rot, 1M windows, the 400 error and `model_context_window_exceeded`; checked 2026-12-14).
- Anthropic, Token counting: https://platform.claude.com/docs/en/build-with-claude/token-counting (counting a request before sending it; checked 2026-12-14).
- Anthropic, Handling stop reasons: https://platform.claude.com/docs/en/build-with-claude/handling-stop-reasons (`model_context_window_exceeded`; checked 2026-12-14).
- roadmap.sh, AI Agents roadmap: node names "Transformers and LLMs", "Tokenization" and "Context windows" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

You already know how a transformer works. It reads a sequence of tokens and predicts the next one. Today, look at that from a different seat: the seat of a loop that calls the model again and again.

Here's the first fact that matters. The model has no memory between calls. When a call ends, nothing stays behind. So on turn five of an agent run, your harness sends everything again. The system prompt. The tool definitions. The task. Every earlier turn. Every tool result. The model reads it all, from the first token, every single time.

[ pause ]

So the request grows. Say the fixed part is three thousand tokens, and each turn adds about four hundred and fifty: the model's own reply, plus what the tools returned. Turn one reads three thousand. Turn five reads four thousand eight hundred. Turn twenty reads more than eleven thousand. To the user it's still one task.

Now look at what's in that request. In a chat app it's mostly the conversation. In an agent it's mostly your harness's own text. Tool definitions go out on every call. Tool results are often the biggest thing in the window: a ticket with its whole history, ten search results, a stack trace. The user's message can be the smallest item there.

[ pause ]

Tokens aren't words, and inside a loop three details bite. JSON costs more than prose of the same length, because braces and quotes and keys are tokens too. Ids, hashes and paths break into lots of tiny tokens. And every provider has its own tokenizer, so the same tool result is a different count on another model. Don't estimate when you can count. Every response tells you its usage, and some providers will count a request before you send it.

What happens when the window fills up? If the input alone is too big, the request fails. On newer models, if the input fits but there's no room left for the full reply, the model stops early with a stop reason that says the context window was exceeded. Your loop treats that like any cut-off reply. Don't act on it.

[ pause ]

And bigger isn't better. Some models now take a million tokens. That's a limit, not a goal. As the context grows, accuracy and recall drop. Providers call it context rot. Every token you keep is paid for again on every later turn, and it competes for the model's attention.

Attention is why the loop works at all: the result from turn three can shape what happens on turn nine. But nothing inside the model decides what deserves to stay. That decision is yours. It lives in the harness.

In Dispatch, you can see the growth in the recorded runs. The first call reads eight hundred and twelve tokens. The second reads twelve hundred and ninety, because it carries the first turn and both tool results.

Next: what all that resending costs. Why a twenty-turn run costs a lot more than twenty calls.

</details>
