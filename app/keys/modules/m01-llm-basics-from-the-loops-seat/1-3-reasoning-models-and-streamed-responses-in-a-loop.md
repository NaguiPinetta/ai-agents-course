# Key points · 1.3 Reasoning models and streamed responses in a loop

## What this lesson covers
at: what the harness must send back across tool calls
What reasoning adds to each turn, what must go back across tool calls so the model keeps its reasoning, and how streamed tool calls are assembled before acting.

## Reasoning is billed but hidden
at: A reasoning turn has a hidden part.
Thinking tokens are billed as output. As of December 2026, Anthropic returns `thinking` blocks whose text is empty or a summary, with a `signature` holding the full reasoning.

## Send it back untouched
at: Send the reasoning back, untouched.
Pass thinking blocks back complete and unmodified with the tool results. OpenAI: pass reasoning items back, or use `previous_response_id`; with `store: false` they carry `encrypted_content`.

## Keep the raw turn
at: the assistant turn is not just text and calls
Rebuilding the assistant message from text and calls drops the reasoning. Keep the provider's raw output and send it back verbatim. Kept thinking also adds to input growth.

## Effort per turn
at: Both providers let you set how hard the model thinks.
Effort is paid on every turn, easy ones included. Thinking counts toward the output limit, so a turn can stop before its tool call.

## Streams arrive in pieces
at: With streaming on, the provider sends server-sent events
Blocks start, receive deltas and stop; the stop reason arrives last in `message_delta`. Tool input streams as `input_json_delta` pieces. Ignore `ping` and unknown events.

## Assemble, parse, then act
at: The harness keeps one buffer per block index
Append pieces per block, parse at `content_block_stop`, and run nothing until the final stop reason. OpenAI streams `function_call_arguments` deltas per output index.

## The collector
at: The collector returns the stop reason with the calls
Returning the stop reason with the calls lets the caller refuse a cut-off turn. SDK helpers also reassemble thinking blocks and signatures.

## Why stream
at: A person watching the agent sees text as it is written
Streaming shows progress and avoids timeouts on large outputs. It does not make the model faster; the loop still waits for the whole turn.

## Why it matters
at: Dropped reasoning fails quietly.
Lost reasoning gives errors or confused models, effort multiplies by turns, half-streamed calls must never run, and parsers must survive new event types.

## In Dispatch
at: Dispatch's cassettes hold whole responses, not streams
`to_anthropic` rebuilds turns from text and calls only: fine for the cassettes, wrong for a thinking model. `Turn.raw` keeps the full response.
