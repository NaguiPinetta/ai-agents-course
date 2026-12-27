# Key points · 1.1 Transformers, tokenization and context windows inside a loop

## What this lesson covers
at: every call resends the whole conversation, so the window fills turn by turn
Tokens, transformers and context windows seen from a loop: each call resends everything, so the window fills turn by turn, mostly with the harness's own text.

## No memory between calls
at: The model has no memory between calls.
Nothing stays in the model after a call. On every turn the harness resends the system prompt, tools, task and every earlier turn and tool result.

## What fills the window
at: The request grows by one step each turn
The window holds input plus output. In an agent it is mostly tool definitions and tool results, sent again on every call; the user's message may be the smallest item.

## Tokens are not words
at: A tokenizer cuts text into the pieces the model reads.
JSON, ids, hashes and paths cost many tokens, and each provider tokenizes differently. Count with the response's `usage` or a token counting endpoint, not with estimates.

## The edge of the window
at: Put the two ideas together.
Input over the window fails with a 400. On newer models a reply that runs out of room stops with `model_context_window_exceeded`; treat it like a cut-off reply.

## Bigger is not better
at: Size is a limit, not a target.
Accuracy and recall drop as context grows (context rot), and every kept token is paid again on every later turn.

## Attention and the harness
at: Attention lets the model use any token in the window
Attention is why turn 3 can shape turn 9. Nothing in the model decides what stays in the window: that is the harness's job (Module 6).

## Why it matters
at: The harness writes most of the prompt.
Your own code is where context gets smaller. Window limits show up late in long runs, usage is free data, and a new model means a recount.

## In Dispatch
at: Dispatch keeps its whole conversation in one list
In `2.2-happy` the first call reads 812 input tokens and the second 1,290, because it carries the first turn and both tool results.
