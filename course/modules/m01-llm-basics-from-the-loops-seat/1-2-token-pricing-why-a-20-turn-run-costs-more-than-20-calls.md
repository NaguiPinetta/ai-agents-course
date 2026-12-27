# Lesson 1.2 · Token pricing: why a 20-turn run costs more than 20 calls

**Covers:** why the input tokens of an agent run grow roughly with the square of the turn count, how to price a run with and without a cached prefix, and why cached and uncached counts must be read differently per provider. **Does not cover:** designing a prompt for cache hits ([Lesson 6.3](../m06-context-and-memory/6-3-prompt-caching-for-agents.md)), budgets that stop a run ([Lesson 2.5](../m02-the-agentic-loop-by-hand/2-5-limits-as-code-steps-tokens-money-and-time.md)), or model routing to cut cost ([Lesson 15.1](../m15-agents-in-production/15-1-cost-management-and-model-routing.md)).
**Builds on:** AI Engineering L04 (pricing one request from input and output tokens, reading a pricing table) and L51 (cost engineering). Here the request repeats, and that changes the arithmetic.

## 1 · The idea

**One request, priced.** AI Engineering L04 priced a single call: input tokens times the input rate, plus output tokens times the output rate. This lesson uses **example rates**, made up for the course and not any provider's price: input $2.00, output $10.00, cache write $2.50 and cache read $0.20, each per million tokens. At work, replace them with your provider's current rates, and write down the date you read them.

**A run repeats the prefix.** Lesson 1.1 showed that call *k* reads the prefix plus every earlier turn. With a prefix *P* and a growth *g* per turn, call *k* reads *P + (k − 1)·g* input tokens. Add that up over *n* calls:

```text
total input = n·P + g·n·(n − 1)/2
```

The first part grows with *n*. The second grows with *n²*. For short runs the prefix dominates. For long runs the growth term takes over. The same arithmetic in Python:

```python
def input_tokens(prefix, growth, turns):
    return sum(prefix + (k - 1) * growth for k in range(1, turns + 1))

for n in (1, 5, 10, 20, 40):
    print(f"{n:>2} turns: {input_tokens(3_000, 450, n):>9,} input tokens")
```

```text
 1 turns:     3,000 input tokens
 5 turns:    19,500 input tokens
10 turns:    50,250 input tokens
20 turns:   145,500 input tokens
40 turns:   471,000 input tokens
```

Twice the turns, about three times the input. Twenty single calls with the same prefix would read 60,000 tokens. The 20-turn run reads 145,500, because each call carries all the calls before it.

**Price the run.** Say each turn writes 150 output tokens, so 3,000 output tokens in 20 turns. Note that the growth of 450 already includes those 150: the model's output becomes input on the next call.

```text
                    input tokens   input $   output $   total
20 single calls         60,000      0.120      0.030    0.150
one 20-turn run        145,500      0.291      0.030    0.321
```

Output costs the same in both. The difference is all input, and it comes from resending. Output is the expensive rate per token, but in an agent the input volume usually decides the bill.

**Caching changes the slope, not the shape.** **Prompt caching** stores a prefix the provider has already processed, so a later request that starts with the same tokens pays a reduced rate for them. In a loop, call *k* starts with everything call *k − 1* sent, so most of each request can be a cache hit. As of December 2026, both Anthropic and OpenAI document the same default multipliers on recent models: a cache write costs 1.25 times the input rate, and a cache read 0.1 times. Anthropic's default cache lifetime is 5 minutes, refreshed each time it is used.

Assume each call reads the previous call's whole input from the cache and writes only the new 450 tokens:

```text
                    read      written    input $   output $   total
cached 20-turn run  133,950    11,550     0.056      0.030    0.086
```

The cached run costs about a quarter of the uncached one. The cache read term still grows with *n²*, only ten times more slowly. Caching makes long runs affordable. It does not make them free, and it does nothing for the context window: a cached token still counts toward the limit.

**Read the usage block, per provider.** The cost meter has to read what each response reports, and the two major APIs count differently. As of December 2026, Anthropic returns three separate input counts. `input_tokens` holds only the tokens that were neither read from nor written to the cache, and the whole input is `input_tokens + cache_creation_input_tokens + cache_read_input_tokens`. OpenAI returns one `input_tokens` that already includes `input_tokens_details.cached_tokens` and, on recent models, `cache_write_tokens`. Treat OpenAI's number like Anthropic's and you count cached tokens twice. Treat Anthropic's like OpenAI's and your run looks almost free.

```json
{"input_tokens": 20, "cache_creation_input_tokens": 470, "cache_read_input_tokens": 3720, "output_tokens": 45}
```

```json
{"input_tokens": 3560, "input_tokens_details": {"cached_tokens": 3080, "cache_write_tokens": 460}, "output_tokens": 40}
```

Both say "20 fresh tokens". Only one says it in `input_tokens`.

**Hidden output.** Reasoning models also bill their thinking as output tokens, often without showing them ([Lesson 1.3](1-3-reasoning-models-and-streamed-responses-in-a-loop.md)). On some models that thinking is kept in later turns and billed again as input. Read the usage numbers; do not count the visible text.

## 2 · Why it matters

- **Turn count is a cost lever.** Halving the turns of a long run cuts its input by more than half. A better tool that answers in one call instead of three saves more than two calls.
- **Per-run cost is the unit that matters.** A price per million tokens tells you little. "A refund ticket costs about $0.09 and a bug report about $0.40" is a number a team can plan with, and it comes from multiplying turn counts, not calls.
- **Cache hits are fragile.** Anything that changes early in the request, such as a timestamp in the system prompt or reordered tools, turns every read into a write at 1.25 times the input rate. A cost meter shows it the same day.
- **A wrong meter is worse than none.** Double-counted cached tokens make caching look useless; missing ones make a runaway loop look cheap. The meter must normalise each provider's usage block.

## 3 · In Dispatch

You write `dispatch/cost.py`, Dispatch's cost meter. `split_usage` turns one turn's raw usage into four counts (fresh, cache write, cache read, output) with no token counted twice. `turn_cost` prices them at four rates, and a `Meter` adds up a run. The rates in the file are the example rates above, labelled as such. Dispatch reaches the "cost meter" stage. A limit on money, like the ones in [Lesson 2.5](../m02-the-agentic-loop-by-hand/2-5-limits-as-code-steps-tokens-money-and-time.md), needs a meter like this one to read. The local check replays two hand-written cassettes with each provider's documented cache fields: a six-call Anthropic run and a four-call OpenAI run.

## 4 · Try it

The Code cards in this lesson run in your browser; this part runs on your computer.

1. Run the check before writing anything:

```bash
cd ~/dispatch
python3 -m check 1.2
```

2. Open `dispatch/cost.py` and work through TODO 1 to TODO 4. Run the check after each TODO.
3. Compare the six-call run with and without caching:

```bash
python3 -c "
from dispatch.cassette import ReplayModel
from dispatch.cost import Meter
m, meter = ReplayModel('cassettes/1.2-long-run.json'), Meter('anthropic')
for _ in m.steps: meter.add(m.complete([{'role': 'user', 'content': m.task}]))
t = meter.tokens
print(round(meter.total, 6), round(((t['fresh'] + t['cache_write'] + t['cache_read']) * 2 + t['output'] * 10) / 1e6, 6))"
```

**What you should see:** (1) `0/6 checks pass`, each with a why and a hint. (2) TODO 1 passes the Anthropic split; TODO 2 the OpenAI split; the last line reads `6/6 checks pass`. (3) Two numbers: `0.021298` with caching and `0.05642` if every input token were billed at the full rate. The first call is the most expensive one in the cached run, because it writes the whole prefix.

## 5 · Check yourself

1. Why does a 20-turn run read more input than 20 single calls? **Each call resends every earlier turn, so the input grows with each call and the total grows roughly with the square of the turn count.**
2. Doubling the turns of a long run multiplies its input by about how much? **About four in the growth term; in practice between two and four, depending on how big the prefix is.**
3. Does caching remove the square growth? **No. Cache reads still grow with the square of the turns, only at a tenth of the rate.**
4. An OpenAI response says input_tokens 3,560 with cached_tokens 3,080 and cache_write_tokens 460. How many fresh tokens? **20, because OpenAI's input_tokens already includes the cached and written tokens.**
5. Does a cached token still take room in the context window? **Yes. Caching changes the price of a token, not whether it counts.**

## 6 · Use it at work

For one agent you own or will own, find the provider's current input, output, cache write and cache read rates, and write them down with today's date and the pricing page URL. Measure the average turn count of a real run and price it with and without caching. Record the cost per run in section 1 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open, and keep the arithmetic in the [loop cost sheet](../../kit/loop-cost-sheet.md).

<details>

<summary>Sources and further reading</summary>

- Anthropic, Prompt caching: https://platform.claude.com/docs/en/build-with-claude/prompt-caching (usage fields and total input formula, 1.25x write and 0.1x read multipliers, 5-minute default lifetime; checked 2026-12-14).
- OpenAI, Prompt caching: https://developers.openai.com/api/docs/guides/prompt-caching (`cached_tokens` and `cache_write_tokens` inside `input_tokens`, 0.1x read and 1.25x write on recent models; checked 2026-12-14).
- Anthropic, Context windows: https://platform.claude.com/docs/en/build-with-claude/context-windows (cached tokens still count toward the window; checked 2026-12-14).
- roadmap.sh, AI Agents roadmap: node name "Token pricing" only.

The rates in this lesson are examples, not any provider's price. All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

Here's a question that surprises people. Why does a twenty-turn agent run cost so much more than twenty separate calls?

Start with what you know. One call costs its input tokens times the input rate, plus its output tokens times the output rate. In this lesson the rates are made up, round numbers for the arithmetic. Two dollars per million input tokens, ten dollars per million output. At work you'll put in your provider's real rates, with the date you read them.

[ pause ]

Now remember the last lesson. Every call in a loop resends everything before it. Call one reads the prefix: system prompt, tools, task. Call two reads the prefix plus turn one. Call twenty reads the prefix plus nineteen turns.

Add that up and you get two parts. One part grows with the number of turns. The other grows with the square of the number of turns. With a three-thousand-token prefix and four hundred and fifty tokens of growth per turn, ten turns read about fifty thousand input tokens. Twenty turns read a hundred and forty-five thousand. Twice the turns, almost three times the input.

Twenty separate calls would read sixty thousand. The run reads more than twice that, and the output is the same in both. The whole difference is resending.

[ pause ]

Prompt caching helps a lot. The provider keeps the processed prefix, and the next request that starts with the same tokens pays much less for them. In a loop, each call starts with everything the last call sent, so most of every request can come from the cache. On recent models, both major providers document the same default: writing to the cache costs a quarter more than normal input, and reading costs a tenth.

Run the numbers again with caching, and the twenty-turn run drops to about a quarter of the price. But look closely. The cache reads still grow with the square of the turns. Just ten times more slowly. And a cached token still takes up room in the context window. Caching changes the price, not the space.

[ pause ]

There's a trap when you measure this. The two big APIs report cached tokens differently. One gives you three separate counts: fresh input, cache writes and cache reads. The other gives you one input number that already includes the cached and written tokens. Mix them up and you either count the cache twice, or your run looks almost free.

So in Dispatch you write a cost meter. It splits each turn's usage into four numbers: fresh, written, read and output, with nothing counted twice. It prices them, and it adds up the run. The check replays a six-call run and a four-call run, one in each provider's format.

Turn count is a cost lever. Cut a long run in half and you save more than half. Next: reasoning models and streaming, and what the loop has to send back between tool calls.

</details>
