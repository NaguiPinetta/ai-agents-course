# Key points · 12.2 Metrics that matter for agents

## What this lesson covers
at: the seven numbers that describe an agent in production
Seven per-run numbers computed from spans: completion, turns, tokens and cost, tool errors, approvals, latency percentiles and the stop-reason mix.

## The run is the unit
at: So every metric below starts from the root span of a run
Group spans by `trace_id`. A model call has a latency; a task is many calls, so cost, time and completion belong to the run.

## Completion is not success
at: Completion is not success.
"Done" means the model stopped asking for tools. The answer can still be wrong. Call the number completion until something judges the outcome.

## Tokens and cost
at: Count tokens on chat spans only, as Lesson 12.1 said.
Cost is input tokens times the input rate plus output tokens times the output rate, per run. Keep rates in config with the date read.

## Approvals need a span
at: A denied call never ran, so it has no tool span.
Record the person's answer yourself, for example `dispatch.approval` set to `granted` or `denied`. A rate near 100% may mean nobody reads what they approve.

## Nearest-rank percentiles
at: A mean latency hides the tail
Sort, take rank `ceil(p/100 * n)` (at least 1), return that value. It always returns a value that occurred. With fewer than 20 runs, p95 is the maximum.

## Stop-reason mix
at: The stop-reason mix is the most telling table.
A shift in `max_turns` or `budget` after a prompt change shows up here before customers complain.

## Why it matters
at: An agent that makes twice the calls per task costs twice as much
Per run, rates not counts, watch the tail, and give every threshold an owner.

## In Dispatch
at: This lesson adds no file to Dispatch.
The Code card's `summarize()` reads the JSONL spans from Lesson 12.1. The v10 tracer does not record approvals yet.

## The table
at: root span end minus start
Completion from `dispatch.stop`; turns from `dispatch.turns` or counting `chat` spans; tokens and cost from `chat` spans; tool error rate from ERROR tool spans; latency from the root span.
