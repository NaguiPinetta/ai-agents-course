# Key points · 2.5 Limits as code: steps, tokens, money and time

## What this lesson covers
at: the four limits a loop needs
Turns, tokens, money and wall-clock time; where the loop checks each; a clock tests can control; and limits reported as stop reasons.

## Four limits, four units
at: It does not cap what you care about.
Turns count model calls. Tokens come from `Turn.usage`. Money is tokens times your rates. Time is seconds on a clock. Each protects against a different failure.

## Tokens grow faster than turns
at: so each turn's input includes every earlier tool result
Every call re-sends the whole conversation, so each turn costs more than the one before.

## A quarter of a million tokens
at: Four turns, a quarter of a million tokens.
In the example run, four turns use 258,200 tokens. A turn limit says almost nothing about cost.

## Read usage, price it with your rates
at: Counting characters or running your own tokenizer gives a guess
Add the provider's usage after every call. Pass rates in, with their source and date. A money limit with no rates must be refused.

## Where the loop checks
at: The order of the checks is the design.
Before each call: is there time? After it: add usage, keep a finished answer. Before the tools: is the budget still there?

## One call of overshoot
at: A finished answer is kept even when it crossed a limit
The over-budget turn's tools never run. A limit can be passed by one call; keep a margin or estimate the next call if that matters.

## A clock you control
at: Take the clock as a parameter
Use `time.monotonic`, inject the clock so tests are deterministic, start it when the task is created, and set a separate request timeout.

## Stop reasons, not exceptions
at: Frameworks differ here
A limit returns `max_tokens_budget`, `max_cost` or `deadline` for the caller to act on. Frameworks differ in defaults and in result versus exception.

## Choosing the numbers
at: A limit you did not choose is a guess someone else made
Set each limit a little above what good runs use, and write the reason next to the number in the loop contract.

## Why it matters
at: A runaway loop that stays under its turn limit
Bills come per token, not per turn. Late answers can be worthless. A deadline read from the real clock is never tested.

## In Dispatch
at: You write two new files.
`limits.py` holds a `Budget`; `loop_v1.py` is your 2.2 loop consulting it. The check replays an expensive run and a slow one on a fake clock.
