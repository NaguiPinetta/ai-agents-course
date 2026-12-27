# Lesson 2.5 · Limits as code: steps, tokens, money and time

**Covers:** the four limits a loop needs (turns, tokens, money and wall-clock time), why tokens grow faster than turns, where in the loop each limit is checked, a clock you can control in tests, and limits reported as stop reasons. **Does not cover:** the token arithmetic itself ([Lesson 1.2](../m01-llm-basics-from-the-loops-seat/1-2-token-pricing-why-a-20-turn-run-costs-more-than-20-calls.md)), circuit breakers and doom loops ([Lesson 7.5](../m07-loop-control/7-5-control-flow-budgets-circuit-breakers-and-doom-loops.md)), or cost management across many runs ([Lesson 15.1](../m15-agents-in-production/15-1-cost-management-and-model-routing.md)).
**Builds on:** AI Engineering L24 (a loop with a step limit and a cost limit, stopping with `cost_limit`). Here you add token and time limits, decide exactly where each check sits, and make the clock testable.

## 1 · The idea

**Four limits, four units.** The turn limit from [Lesson 2.2](2-2-writing-the-loop.md) caps model calls. It does not cap what you care about. One turn can cost a hundred times another, and a turn that waits on a slow provider can take a minute. A loop needs four limits, each in its own unit:

| Limit | Unit | Protects against | Read from |
|---|---|---|---|
| Turns | model calls | a model that never stops asking | the loop's counter |
| Tokens | input + output tokens per run | a conversation that grows until each call is huge | `Turn.usage` |
| Money | dollars per run | a run that is technically fine and far too expensive | tokens times your rates |
| Time | seconds of wall clock | a run that misses the moment its answer is useful | a clock |

**Tokens grow faster than turns.** Every call re-sends the whole conversation, so each turn's input includes every earlier tool result. Here is the expensive run from this lesson's check, priced with example rates:

```python
RATES = {"input": 2.00, "output": 10.00}   # EXAMPLE dollars per million tokens, not a real price
usage = [(30_000, 1_500), (52_000, 1_800), (74_000, 2_000), (96_000, 900)]

total_in = total_out = 0
for turn, (n_in, n_out) in enumerate(usage, start=1):
    total_in, total_out = total_in + n_in, total_out + n_out
    cost = (total_in * RATES["input"] + total_out * RATES["output"]) / 1_000_000
    print(f"turn {turn}: {n_in + n_out:>6} tokens  run total {total_in + total_out:>7}  ${cost:.3f}")
```

```
turn 1:  31500 tokens  run total   31500  $0.075
turn 2:  53800 tokens  run total   85300  $0.197
turn 3:  76000 tokens  run total  161300  $0.365
turn 4:  96900 tokens  run total  258200  $0.566
```

Four turns, a quarter of a million tokens. Each turn costs more than the one before, so a turn limit of 8 says almost nothing about what the run will cost.

**Read usage; do not estimate it.** Both provider shapes return token counts with every response, and Dispatch's adapters copy them into `Turn.usage` (`input_tokens`, `output_tokens`). Add those after every call. Counting characters or running your own tokenizer gives a guess; the provider's count is what you pay for.

**Money is tokens times rates you pass in.** The budget takes rates as a parameter, in dollars per million input and output tokens. The rates in this lesson are examples chosen for round numbers. Real rates differ by model, change over time, and include extra lines such as cached input ([Lesson 6.3](../m06-context-and-memory/6-3-prompt-caching-for-agents.md)). Keep yours in one configuration file, with the date you read them and the page you read them on. One more rule: a money limit with no rates can never fire, so the budget should refuse that combination at once rather than run without a limit.

**Where the loop checks.** The order of the checks is the design. Here it is with a stub model and the token limit:

```python
import time

def run(model, run_tools, max_turns=8, max_tokens=100_000, deadline_s=60, clock=time.monotonic):
    started, tokens = clock(), 0
    for n in range(1, max_turns + 1):
        if clock() - started > deadline_s:          # 1. before the call: is there time left?
            return "deadline", n - 1
        turn = model()
        tokens += turn["in"] + turn["out"]          # 2. after the call: count what was used
        if not turn["calls"]:
            return "done", n                        # 3. a finished answer is kept: it is paid for
        if tokens > max_tokens:                     # 4. before the tools: is the budget still there?
            return "max_tokens_budget", n
        run_tools(turn["calls"])
    return "max_turns", max_turns

turns = iter([{"in": 30_000, "out": 1_500, "calls": ["search_docs"]},
              {"in": 52_000, "out": 1_800, "calls": ["lookup_ticket"]},
              {"in": 74_000, "out": 2_000, "calls": ["search_docs"]}])
ran = []
print(run(lambda: next(turns), run_tools=ran.extend), ran)
# ('max_tokens_budget', 3) ['search_docs', 'lookup_ticket']
```

The check before the call stops the run from starting work it has no time for. The check after the call, before the tools, stops the tools of an over-budget turn from running: the third `search_docs` never happens. A finished answer is kept even when it crossed a limit, because the money is already spent and throwing the answer away helps nobody. Notice the cost of this design: a limit can be passed by one call. If one call could be very large, add a margin, or estimate the next call's input from the conversation size and stop before it.

**Time needs a clock you can control.** Read time from `time.monotonic`, not `time.time`: the wall clock can jump when the system clock is corrected, and a monotonic one cannot. Take the clock as a parameter, so a test can pass a fake one and move it by exactly 20 seconds per call. Start the clock when the task is created, not when the loop starts: a task that waited 90 seconds in a queue has already spent that time. And a budget only checks between calls. It cannot interrupt a model call that hangs, so also set a timeout on the request itself ([Lesson 7.1](../m07-loop-control/7-1-retries-and-error-recovery.md)).

**A limit is a stop reason, not an exception.** When a limit fires, the loop returns, with a reason the caller can act on: show the partial work, hand the ticket to a person, or retry later with a bigger budget. Frameworks differ here, as of December 2026. The Claude Agent SDK has `max_turns` (no limit by default) and `max_budget_usd`, and reports a hit as a result with subtype `error_max_turns` or `error_max_budget_usd`. The OpenAI Agents SDK raises `MaxTurnsExceeded`, with a default of 10 turns in its source. LangChain's `create_agent` sets its recursion limit to 9,999 steps, and Microsoft Agent Framework allows 40 model round trips by default. Read which one you have before you trust its defaults.

**Choosing the numbers.** A limit you did not choose is a guess someone else made. Look at runs that went well: how many turns, tokens and seconds did the slowest of them use? Set each limit a little above that, and write the reason next to the number. That reason goes in the [loop contract](../../kit/loop-contract.md).

## 2 · Why it matters

- **The bill comes per token, not per turn.** A runaway loop that stays under its turn limit can still cost ten times a normal run, because every turn re-sends everything before it.
- **Late answers can be worthless.** A triage answer that arrives after the customer has phoned in did not help. A deadline makes "too slow" a result you can count.
- **Untested limits do not work.** A deadline read from the real clock is never tested, because tests finish fast. An injected clock makes the check deterministic.

## 3 · In Dispatch

You write two new files. `dispatch/limits.py` holds a `Budget`: the four limits, the running token totals, `cost()`, `elapsed()` and `exceeded()`, which returns the first limit that is over as a stop reason. `dispatch/loop_v1.py` is your 2.2 loop, copied, that takes a `Budget` instead of `max_turns` and can stop with `max_tokens_budget`, `max_cost` or `deadline`. Your `loop.py` does not change, so the 2.2 check still passes. Dispatch reaches v0 with limits: a hand-written loop that stops on turns, tokens, money and time.

The local check replays two new cassettes: an expensive run whose usage grows as in the table above, and a slow run where each response takes 20 to 30 seconds on a fake clock. It also replays two 2.2 cassettes to check that nothing else broke.

## 4 · Try it

This part runs on your computer, in your Dispatch copy, and takes about 20 minutes.

1. Run the check before writing anything:

```bash
python3 -m check 2.5
```

2. Open `dispatch/limits.py` and work through TODO 1 to TODO 6. Run the check again: the first two checks should pass.
3. Open `dispatch/loop_v1.py`. Paste the body of `run()` from your `dispatch/loop.py`, then work through TODO A to TODO D.
4. Run the check until it passes, then run the 2.2 check to confirm your first loop still works:

```bash
python3 -m check 2.5
python3 -m check 2.2
```

5. Open `cassettes/2.5-slow.json` and find the `latency_s` on each step.

**What you should see:** (1) `0/9 checks pass`, each with a why and a hint naming a TODO. (2) "Adds up tokens and cost with the example rates" and "Refuses a money limit without rates" pass. (3) After TODO C, "The loop adds every turn's usage to the budget" passes; after TODO D, the token and money checks stop the run before the over-budget turn's tools. (4) `9/9 checks pass`, and the 2.2 check still shows `8/8 checks pass`. (5) 20, 25, 30 and 10 seconds: with a 60-second deadline, time runs out during the third call, so the check expects three model calls and two tool calls.

## 5 · Check yourself

1. Why does a turn limit not cap cost? **Each call re-sends the whole conversation, so later turns cost much more than early ones.**
2. Where does the loop check the budget after a model call? **After adding the turn's usage and keeping a finished answer, and before running any of that turn's tools.**
3. Why pass the clock into the budget? **So tests can use a fake clock and check the deadline deterministically.**
4. Why refuse a money limit that has no rates? **It could never fire, so the run would have no money limit while looking as if it had one.**
5. Can a budget stop a model call that hangs? **No. It checks between calls; the request itself needs a timeout.**

## 6 · Use it at work

For your agent at work, write down its four limits: turns, tokens, money and time. For each, note whether it exists in code, its number and the reason for that number. Record them in section 2 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open. If you have no agent yet, do it for Dispatch.

<details>

<summary>Sources and further reading</summary>

- Claude Agent SDK, The agent loop: https://code.claude.com/docs/en/agent-sdk/agent-loop (`max_turns`, `max_budget_usd`, result subtypes `error_max_turns` and `error_max_budget_usd`; checked 2026-12-14).
- OpenAI Agents SDK, Running agents: https://openai.github.io/openai-agents-python/running_agents/ (`MaxTurnsExceeded`), and `run_config.py` on GitHub: https://github.com/openai/openai-agents-python/blob/main/src/agents/run_config.py (default of 10 turns; checked 2026-12-14).
- LangChain, Agents: https://docs.langchain.com/oss/python/langchain/agents (`create_agent` recursion limit of 9,999; checked 2026-12-14).
- Microsoft Agent Framework, `_tools.py` on GitHub: https://github.com/microsoft/agent-framework (`DEFAULT_MAX_ITERATIONS = 40`; checked 2026-12-14).
- Python documentation, `time.monotonic`: https://docs.python.org/3/library/time.html#time.monotonic.
- roadmap.sh, AI Agents roadmap: node name "Building agents: manual (from scratch)" only.

All text and examples in this lesson are original. All rates in this lesson are examples, not prices.

</details>

<details>

<summary>Video script</summary>

In Lesson 2.2, your loop got its first limit: a maximum number of turns. It's a good start, but it doesn't cap the things you actually care about. Turns aren't money, and turns aren't time.

Look at a run where the model pulls big documents into the conversation. Every call sends the whole conversation again. So turn one is about thirty thousand tokens. Turn two, fifty-four thousand. Turn three, seventy-six thousand. Four turns, and the run has used a quarter of a million tokens. With a turn limit of eight, you'd have no idea what this run would cost.

So a loop needs four limits, each in its own unit. Turns, in model calls. Tokens, added up from the usage every response reports. Money, which is those tokens times rates you pass in. And time, in seconds on a clock.

[ pause ]

Two details about money. Read usage from the response; don't estimate it. The provider's count is what you're billed for. And keep your rates in one config file with the date you read them, because they change. The rates in this lesson are examples, picked for round numbers. One more rule: if someone sets a money limit but no rates, refuse. That limit could never fire.

[ pause ]

Now, where do the checks go? The order is the design. Before each model call: is there still time? After each call: add the usage. If the model has finished, keep the answer. It's paid for. Otherwise, before running any tool: is the budget still there? If not, stop, and the tools of that turn never run.

There's a cost to this. A limit can be passed by one call. If one call could be huge, keep a margin.

[ pause ]

Time needs a clock you control. Use a monotonic clock, which can't jump when the system time is corrected. And take the clock as a parameter. Then a test can pass a fake clock and move it exactly twenty seconds per call. Without that, your deadline is never really tested, because tests run fast. Start the clock when the task is created, so time spent waiting in a queue counts. And a budget only checks between calls. A model call that hangs needs its own request timeout.

Finally: hitting a limit is a stop reason, not a crash. Max tokens budget, max cost, deadline. The caller decides what to do: show partial work, hand the ticket to a person, try later. Frameworks differ here. Some return a result, some raise an exception, and their defaults range from ten turns to nearly ten thousand steps. Check yours.

In the exercise, you write a budget and a new loop that uses it. The check replays an expensive run and a slow one on a fake clock.

Next: the harness map, the ten parts the rest of this course builds.

</details>
