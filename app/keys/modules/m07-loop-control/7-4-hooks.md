# Key points · 7.4 Hooks

## What this lesson covers
at: a hook system built into your own harness
Five events, three answers (carry on, change, block), hook order, where tool hooks sit next to the approval gate, and what happens when a hook fails.

## A hook is a callback at a named point
at: The loop announces an event, passes a small dict of data
Dispatch's events: `before_model`, `after_model`, `before_tool` (before approval), `after_tool` (for calls that ran) and `stop` (once, at the end).

## Three answers
at: A hook knows nothing about the loop, so you test it alone
A hook returns `None` (carry on), a dict (change the data) or `Block(reason)`. The refund rule from Lesson 0.2 is one, tested with a good and a bad draft.

## What the loop does with a block
at: Nobody should approve a reply that a rule already forbids.
Block before the approval gate. Send `blocked: <reason>` as an error result, with a reason written for the model. Record status `blocked` in the trace. A denial stays a normal result.

## Order
at: Dispatch runs hooks in the order they were added
The first Block ends the round, and changes flow to later hooks. The Claude Agent SDK runs hooks in parallel and lets deny beat defer, ask and allow (as of December 2026).

## When a hook fails
at: A hook is code, and code raises.
A crashing guard must not let the action through; a crashing logger must not stop the run. Dispatch fails closed for `before_*`, open for the rest. Know your harness's default.

## Changing, not only blocking
at: Changes are the quieter power of hooks.
`before_tool` can fix arguments; `after_tool` can redact or annotate a result. Log changes so the trace stays readable. The `stop` hook saves, notifies or counts; some harnesses let it refuse to stop.

## Hooks you do not control
at: check that the hook can actually stop anything
Some frameworks' hooks only observe. A rule in a hook that cannot block is a comment; use that framework's guardrails or approvals instead.

## Why it matters
at: The hook makes it impossible to send.
A prompt asks; a hook decides. Each repeated mistake can become a hook, failure defaults are security decisions, and plugins extend agents through hooks.

## In Dispatch
at: Dispatch reaches v5 with hooks.
You write `hooks.py` and wire its five events into `loop_v3.py`. The check replays a reply promising 2 days: blocked, fixed, sent once, with one approval.
