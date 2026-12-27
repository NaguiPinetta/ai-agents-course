# Key points · 2.2 Writing the loop

## What this lesson covers
at: the loop that turns a model into an agent
The loop that makes a model an agent: the conversation, the **stop reason**, every tool call in a turn, errors and denials as results, and two limits from the first line.

## The loop in one sentence
at: Send the conversation to the model.
Send the conversation; no tool requested means done; otherwise run the tools, add their results, send again. Everything else in the course wraps these lines.

## The model asks, the harness acts
at: The model never runs anything.
The model returns a request such as "call lookup_ticket with T-1042". The harness decides whether it happens, runs it and records the result.

## Two provider shapes
at: Two shapes cover most of the industry.
Anthropic returns content blocks (`tool_use` with `id`, `name`, `input`) and a `stop_reason`. OpenAI Responses returns `function_call` items with a `call_id` and `arguments` as a JSON string.

## One neutral turn
at: Dispatch hides both behind one small type
An **adapter** turns each response into a `Turn` (text, calls, stop reason) and the conversation back into a request. The loop never sees provider JSON.

## Read the stop reason first
at: The model tells you why it stopped
`tool_use`: run the calls. `end_turn`: finished. `max_tokens` (or a full context window): cut off, so never act on it; stop and let the caller retry with a higher limit.

## Answer every call
at: A turn can hold several tool calls
One result per call, in order, tagged with its call id. The adapter groups them: Anthropic wants them together, results first; OpenAI wants one `function_call_output` each.

## Errors are results
at: Models call tools that do not exist
Send unknown tools and bad arguments back as an error result written for the model, not an exception. The model reads it and retries.

## A denial is a normal answer
at: Some tools leave the building
Before a sending tool, ask `approve(name, args)` with the exact arguments. A no means the tool does not run and the model gets a plain, non-error result.

## Two limits from line one
at: A model can loop forever
`max_turns` caps model calls. The loop reports why it ended: `done`, `max_turns` or `max_tokens`. Hitting a limit is a result, not a crash.

## Why it matters
at: The loop is yours, whatever you build on.
Every SDK runs this loop for you; knowing it is how you read their settings. Most agent bugs are loop bugs, and a stop reason is a number you can track.

## In Dispatch
at: the heart of Dispatch v0
You write `dispatch/loop.py`. The course gives the `Turn` type, both adapters, cassette replay and three tools; `send_reply` needs approval.

## Five recorded runs
at: The local check replays five cassettes against your loop
A happy path, a denied reply, a runaway model, fumbled tool calls and a cut-off reply. Hand-written in real provider formats; not captured live.
