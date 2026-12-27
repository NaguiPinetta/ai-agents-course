# Key points · 6.2 Context rot and compaction

## What this lesson covers
at: what context rot is and what the evidence says
Context rot, three compaction moves inside a loop, the rule that a tool call stays with its result, a usage threshold as the trigger, server-side options, and tests on the requests sent.

## Context rot is measured
at: the best public evidence is a technical report from Chroma
Chroma's report (2025-07-14) tested 18 models: quality drops as input grows, even on simple tasks, well before the window is full. Distractors make it worse, and agent history is full of them.

## Three moves, cheapest first
at: Keep the tool call and replace the old result's content
Clear old tool results (no model call, same output every time), summarise old turns (saves most, can lose things), and pin the task and decisions word for word.

## Never separate a call from its result
at: Cut by message count and you cut through a turn
Cutting by count can keep results whose call is gone: a malformed request. Group an assistant turn with its results, then cut between groups.

## When to compact
at: Compacting every turn is wasteful
Each compaction rewrites history and breaks the prompt cache; waiting for the edge is too late. Use a threshold well below the window, from usage, and compact a lot at once.

## What the summary must hold
at: In a loop add two items
Beyond L66's must-preserve list: what was tried and failed, so the model does not retry it, and which tools gave which facts, so it can call them again.

## Server-side options
at: Providers now do some of this for you.
As of December 2026: Anthropic context editing clears old tool results server-side; Anthropic and OpenAI both offer compaction. Convenient, but you cannot read, test or replay their summaries.

## Test from the requests
at: A compactor bug does not crash.
Assert on what the harness sent: the task still first, no orphan results, fewer messages, and the results a later step needs still present.

## Why it matters
at: Long runs degrade before they fail.
Compaction is a quality feature. The pairing rule is binary and easy to test. Every summary decides what the model may forget, so pin and test what must survive.

## In Dispatch
at: It keeps the task, adds one summary message
`compaction.py` keeps the task, one summary from an injected `summarise`, and the last turns. `loop_v2.py` compacts when the last turn's usage crosses `compact_at`; the check replays a seven-call run.
