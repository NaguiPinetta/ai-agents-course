# Key points · 12.1 Logging and tracing an agent

## What this lesson covers
at: why an agent run needs a trace and not only a log
Why a run needs a trace, the three span types (run, model call, tool call), parent links, usage, errors and timing, and why content is off by default.

## Logs and traces
at: A span is one timed piece of work with a start
A **span** has a start, an end, a status and a parent. A **trace** is the tree of spans of one run. A log line is a fact; a trace shows what caused what.

## Three span types
at: Dispatch uses three kinds of span.
The root `invoke_agent Dispatch` is the run. Under it: one `chat {model}` span per model call and one `execute_tool {tool}` span per tool call.

## Parent links
at: The root has no parent.
Each span has the run's `trace_id`, its own `span_id` and its parent's id. Tools hang off the root because they run after the model call ended. Spans are written when they end, so the root is last.

## Tokens once
at: The conventions warn that agent and model spans can report the same tokens
Take token counts from the `Turn` onto `chat` spans, and count them there only. Summing every span counts them twice.

## Success leaves status unset
at: A span that worked leaves its status
On success the status stays unset (UNSET), never OK; only a failure sets ERROR. The conventions say the description should be the exception message; Dispatch omits it while content is off.

## Errors
at: A failing tool is an ERROR span
The tool span gets status ERROR and an `error.type`; the tracer re-raises so the loop sends an error result. The run's status stays unset (not ERROR) when the model recovers. A span that worked is never set to OK: success is left unset. The status description should be the exception message; Dispatch leaves it out when content is off.

## Content is off by default
at: Prompts, tool arguments and tool results are the most useful data in a trace
They hold customer data. The conventions say not to capture them by default and to offer an opt-in. Error texts count too. Record them as structured values, not JSON strings (the conventions say SHOULD NOT serialize to JSON strings); Dispatch's message shape simplifies the conventions' parts schema.

## Time and wrapping
at: Spans need start and end in nanoseconds.
Take the clock as an argument so a check can fake it. The tracer wraps the model and the tools, so the loop stays unchanged.

## Why it matters
at: A trace shows the step, a log shows the symptom.
One schema serves debugging, metrics and the error analysis of Module 13. Content off by default makes a trace safe to share.

## In Dispatch
at: The local check runs your tracer on two cassettes
Finish `tracing.py` in six TODOs; the check reads the JSONL file and verifies eight facts.
