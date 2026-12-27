# Lesson 15.1 · Cost management and model routing

**Covers:** the price of a task instead of the price of a call, cost per finished task, sending easy steps to a small model and escalating when it fails, per-task and per-day budgets, and caching and batching as cost levers across many runs. **Does not cover:** the token arithmetic of one run ([Lesson 1.2](../m01-llm-basics-from-the-loops-seat/1-2-token-pricing-why-a-20-turn-run-costs-more-than-20-calls.md)), how to order a prompt so the cache hits ([Lesson 6.3](../m06-context-and-memory/6-3-prompt-caching-for-agents.md)), the stop-at-a-limit code in the loop ([Lesson 2.5](../m02-the-agentic-loop-by-hand/2-5-limits-as-code-steps-tokens-money-and-time.md)), or the retry code around a model call ([Lesson 15.3](15-3-rate-limits.md)).
**Builds on:** AI Engineering L51 (cost engineering: where the money goes, and the levers), L32 (a gateway with routing rules) and the kit's serving-and-cost plan (price every route, date every price). Here the unit is a task made of many calls, and a routing rule has to survive a model that fails halfway.

## 1 · The idea

**Cost per task, not per call.** Providers bill per token, so every dashboard shows cost per call. A person who asked Dispatch to answer a ticket cares that it was answered, and you care what that cost. A task is one run of the loop, plus any rerun after a failure.

Here is one Dispatch-shaped task with invented but plausible sizes: a 6,000-token prefix (system prompt and tool definitions), 900 new tokens added per turn, 150 output tokens per turn, 12 turns. Lesson 1.2 gave the formula: call *k* reads the prefix plus every earlier turn, so the run reads 131,400 input tokens in total. Each turn writes its 900 new tokens to the cache and reads the rest, so 6,000 + 11 × 900 = 15,900 tokens are written and 115,500 are read. Priced with the rates in the table, as of December 2026 (Anthropic pricing page, checked 2026-12-19):

| Setup | Input rate | Output rate | Cost of the run |
|---|---|---|---|
| Mid-size model (Sonnet 5.5), no cache | $2 per million | $10 per million | $0.2808 |
| Same model, conversation cached each turn (breakpoint moves forward) | $2 (cache write $2.50, hit $0.10) | $10 | $0.0693 |
| Small model (Haiku 5.5), conversation cached each turn | $0.10 (write $0.125, hit $0.01) | $0.50 | $0.0040 |

The cache bought a factor of four. The model bought a factor of seventeen. At 10,000 tasks a day the second row is $693 a day and the third is $40.

**Cost per finished task.** The cheapest run is the one that fails on turn two. So compare setups on what a finished task costs:

```
cost per finished task = (all money spent on all tasks) / (tasks that finished)
```

The Code card builds it from a list of calls. Dividing by calls or by all tasks hides the waste; dividing the whole bill by the tasks that finished puts it on the price, where it belongs. "Finished" must be testable: a Module 13 eval pass, a passed check, a person who accepted the draft. `done` with a wrong answer is not finished.

**Route by step, not by task.** Not every turn needs the best model. A turn that reads a ticket and calls `lookup_ticket` is easy. The turn that decides to send a customer a refund promise is not. One idea is a model per kind of step: lookups to the small model; planning, drafting and any step that leads to a side effect to the large one. The other lets the loop decide as it goes. Lesson 15.3 writes that one, with a rule you can state in one line:

```python
def pick(messages, escalate_after=3):
    turns = sum(1 for m in messages if m["role"] == "assistant")
    failed = any(m["role"] == "tool" and m.get("is_error") for m in messages)
    return "large" if failed or turns >= escalate_after else "small"
```

Start small; move to the large model after a tool error, or after three turns, which usually means the task is not easy. The rule is deliberately dumb: it can be tested, reviewed and changed with an eval, and a model that routes models is one more call to pay for.

**When routing pays.** Say the small model finishes a share *p* of tasks at *c_small*; a failed task reruns on the large model at *c_large*. The expected cost is `c_small + (1 − p) × c_large`. It beats always using the large model when `p > c_small / c_large`. With the table above that is 0.0040 / 0.0693, about 6 percent. In the example the small model only has to finish about one task in seventeen to break even on cost. The break-even assumes you can **tell** that the small model failed. A tool error, a failed verification ([Lesson 7.2](../m07-loop-control/7-2-feedback-loops-and-verification.md)) and a turn limit are signals. A confident wrong answer is not, so a step whose mistakes cannot be caught and undone stays on the large model, behind approval.

With invented pass rates (small 55 percent, large 90 percent; measure yours on your own evals), the three strategies compare like this:

| Strategy | Cost per run | Finished | Cost per finished task |
|---|---|---|---|
| Always the large model | $0.0693 | 90% | $0.0770 |
| Always the small model | $0.0040 | 55% | $0.0073 (but 45% unanswered) |
| Small first, large on failure | $0.0352 | 95.5% | $0.0368 |

The last row finishes more tasks than the large model alone, because a second attempt sometimes succeeds: routing buys cost and, with escalation, some reliability back.

One cost the table leaves out. When the loop moves from the small model to the large one mid-run, the large model has not seen this conversation. Do not assume the cache carries across models. Read `cache_read_input_tokens` on the first large call ([Lesson 6.3](../m06-context-and-memory/6-3-prompt-caching-for-agents.md)) and price what you see.

**Budgets: per task and per day.** A budget turns a bill into a stop reason. A **per-task budget** is the dollar version of the limits in Lesson 2.5: the loop stops with `budget` instead of running on. Choose the number from your finished tasks: if the 99th percentile costs $0.15, a cap of $0.30 rarely hurts a good run, and a run that crosses it is probably lost. A **per-day budget** protects the month: add every task's cost to a counter, alert at 80 percent, and at 100 percent stop starting tasks or route everything to the small model. Both budgets need a written number and an owner who can change it.

**Caching and batching across runs.** As of December 2026, Anthropic prices a cache hit on Sonnet 5.5 at 0.05 times the input price and a five-minute cache write at 1.25 times; the Batch API takes 50 percent off input and output, and the discounts stack. Batch is for work nobody is waiting for, such as the nightly triage of last week's tickets or an eval run.

## 2 · Why it matters

- **The bill grows with the square of the turns, and with every retry.** A 30-turn loop reads more than four times the tokens of a 12-turn run. Cost per task shows it.
- **Routing is the largest lever that does not touch the prompt.** It also moves risk, so it needs an eval, not a guess.
- **A budget without a stop reason is a wish.** The day the cap is hit, the question is what the loop does. Decide it before.
- **Finance asks for a unit.** "$0.037 per finished ticket" can be planned with.

## 3 · In Dispatch

Dispatch v13 puts the cost meter from Lesson 1.2 (`dispatch/cost.py`) and the budget idea from Lesson 2.5 (`dispatch/limits.py`) behind a router. The router is `dispatch/router.py`, and Lesson 15.3 is where you write it and pass `python -m check 15.3`. In this lesson you only look at what the router will decide with: the cost of a run on each model, from the recorded cassettes, using the meter you already have. Nothing in the loop changes.

The rates in `router.py` are example rates in dollars per million tokens, shaped like a small and a mid-size model's prices. They are not a provider's prices.

## 4 · Try it

The Code card in this lesson runs in your browser; this part runs on your computer. You need the finished `cost.py` from Lesson 1.2 (`python -m check 1.2` passes).

1. From your Dispatch folder, price two recorded runs, one per model:

```python
from dispatch.cassette import CassetteExhausted, ReplayModel
from dispatch.cost import Meter, Rates

SMALL = Rates(input=0.10, output=0.50, cache_write=0.125, cache_read=0.01)   # example rates
LARGE = Rates(input=2.00, output=10.00, cache_write=2.50, cache_read=0.10)   # example rates

def price(cassette, provider, rates):
    model, meter = ReplayModel(f"cassettes/{cassette}.json"), Meter(provider, rates)
    while True:
        try:
            meter.add(model.complete([{"role": "user", "content": model.task}], []))
        except CassetteExhausted:
            return meter

for name, provider, rates in [("15.3-small-easy", "anthropic", SMALL), ("15.3-large-finish", "openai", LARGE)]:
    m = price(name, provider, rates)
    print(f"{name}: {m.turns} turns, ${m.total:.6f}")
```

2. Replace the two example rate lines with your provider's prices from its pricing page. Write the page's URL and today's date in a comment above them.
3. Using three of your own agent's recent runs (or the Dispatch cassettes if you have none), write down for each: calls, input tokens, output tokens, and whether the task finished. Work out cost per finished task.
4. Decide which two kinds of step in your agent could go to a smaller model, and which one must not.

**What you should see:** (1) `15.3-small-easy: 2 turns, $0.000255` and `15.3-large-finish: 2 turns, $0.006500`: the same kind of task costs about 25 times more on the large model. (2) The same script with your own prices. (3) A three-row table. (4) Two named step kinds and one that stays on the large model, with a reason.

## 5 · Check yourself

1. A routed task makes a small-model call and then a large-model call. Which cost is the task's? **Both. A task's cost is the sum of every call made for it, whichever model made them.**
2. Small-first routing costs $0.004 on the small model and $0.07 on the large one. At what small-model success rate does it start to beat always using the large model? **Above c_small / c_large, about 6 percent, provided you can detect when the small model failed.**
3. Why divide the whole bill by finished tasks, and not by calls? **Because failed and abandoned work is paid for too; dividing by finished tasks puts that waste on the price of what the user got.**
4. What does a per-day budget do at 100 percent? **It stops new tasks, or routes everything to the small model; you decide which before the day it happens.**
5. Why keep every price with a date and a URL? **Prices and tokenizers change, so a number without a date is a guess.**

## 6 · Use it at work

Take one agent you own. Work out its cost per finished task from three real runs, name a per-task cap and a per-day cap with an owner for each, and list the price table with its dates. Record them in section 15 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open. Prices go in the [production readiness checklist](../../kit/production-readiness-checklist.md). If you have no agent yet, fill it for Dispatch.

<details>

<summary>Sources and further reading</summary>

- Anthropic, Pricing: https://platform.claude.com/docs/en/about-claude/pricing (model prices for Sonnet 5.5 and Haiku 5.5, cache multipliers, Batch API 50 percent, fast mode, tokenizer note, Managed Agents billing; checked 2026-12-19).
- OpenAI, Pricing: https://developers.openai.com/api/docs/pricing (checked 2026-12-19; only the existence of a 50 percent batch rate is used here).
- Course facts: docs/facts/2026-12-14-m15-extra.md and docs/facts/2026-12-14-m01-extra.md.
- roadmap.sh, AI Agents roadmap: node names "Cost management" and "Model routing" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

Your dashboard shows cost per call. Your user asked for one thing: answer the ticket. So the number you want is cost per task.

Take a twelve-turn run with a six-thousand-token prefix. On a mid-size model with no cache it costs about twenty-eight cents. Cache the conversation each turn and it drops to seven cents. Run it on a small model and it costs four tenths of a cent. At ten thousand tasks a day, that is the difference between seven hundred dollars and forty.

[ pause ]

But cheap runs that fail are not cheap. The number to track is cost per finished task: everything you spent, failed tasks included, divided by the tasks that actually finished. And finished has to be something you can test. An eval pass. A check. A person who accepted the draft.

Now routing. Not every turn needs your best model. Reading a ticket is easy. Promising a refund is not. So start with the small model, and move to the large one when a tool call fails, or when the task has already taken three turns. That rule is dumb on purpose. You can test it, explain it, and change it with an eval.

When does it pay? If the small model finishes a share p of tasks, routing wins when p is bigger than the small model's cost divided by the large model's cost. Here, about six percent. The catch: you have to know when the small model failed. A tool error is a signal. A confident wrong answer is not. So steps whose mistakes you cannot catch stay on the large model, behind an approval.

[ pause ]

Budgets turn a bill into a stop reason. A per-task budget: the loop stops with budget, instead of running on. Pick the number from your own finished tasks. A per-day budget: alert at eighty percent, and at a hundred, stop starting new tasks, or send everything to the small model. Decide which before that day.

And across many runs, two levers. Caching, which you earned in Module 6. And batch, which takes half off for work nobody is waiting for, like the nightly triage of last week's tickets.

Keep one price table, with a date and a URL for every rate. Prices change. Tokenizers change. A number from memory is a guess.

In the Code card, you'll write cost per finished task. Then work it out for your own agent from three real runs, and name who owns the per-task and per-day caps.

Next: latency. Where the time goes in a loop.

</details>
