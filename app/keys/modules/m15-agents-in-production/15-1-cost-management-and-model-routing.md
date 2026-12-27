# Key points · 15.1 Cost management and model routing

## What this lesson covers
at: the price of a task instead of the price of a call
Price a **task**, not a call: cost per finished task, routing easy steps to a small model with escalation on failure, per-task and per-day budgets, and caching and batching across runs.

## Cost per task, not per call
at: Providers bill per token, so every dashboard shows cost per call.
A task is one run plus anything rerun because it failed. A 12-turn example run costs $0.28 uncached, $0.069 with the conversation cached each turn and $0.004 on a small model.

## The cache and the model are levers
at: The cache bought a factor of four.
Caching gave four times; the small model seventeen times. At 10,000 tasks a day that is $693 against $40.

## Cost per finished task
at: The cheapest run is the one that fails on turn two.
Divide everything spent, failures included, by tasks that finished. "Finished" must be testable: an eval pass, a check, or a person's acceptance.

## Price the whole task
at: Dividing by calls or by all tasks hides the waste
A task's cost is every call made for it, on any model. Dividing by calls or by all tasks hides the waste.

## Route by step
at: Not every turn needs the best model.
Reads and lookups go to the small model; planning, drafting and anything leading to a side effect go to the large one.

## A dumb rule you can test
at: Start small; move to the large model after a tool error
Start small; escalate on a tool error or after three turns. A plain rule can be tested, reviewed and changed with an eval.

## When routing pays
at: Say the small model finishes a share
Routing beats always-large when p > c_small / c_large, about 6 percent in the example, if you can detect the small model's failure.

## The three strategies compared
at: The last row finishes more tasks than the large model alone
With invented pass rates, small-first costs $0.0368 per finished task against $0.0770 for always-large. Do not assume the cache carries across models.

## Budgets
at: A budget turns a bill into a stop reason.
A per-task cap comes from your finished tasks' cost distribution. A per-day cap alerts at 80 percent and stops or downgrades at 100.

## Caching and batching
at: Anthropic prices a cache hit on Sonnet 5.5 at 0.05 times the input price
Batch takes 50 percent off and stacks with caching; use it for work nobody waits for.

## Why it matters
at: The bill grows with the square of the turns
Cost grows faster than turns; routing is the biggest lever outside the prompt; a budget needs a stop reason; finance wants a unit.

## In Dispatch
at: Dispatch v13 puts the cost meter from Lesson 1.2
The cost meter and budget sit behind a router, written in 15.3. Here you only price recorded runs on each model.
