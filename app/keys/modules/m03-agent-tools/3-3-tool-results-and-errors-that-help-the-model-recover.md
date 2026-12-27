# Key points · 3.3 Tool results and errors that help the model recover

## What this lesson covers
at: what a tool result should hold so the model's next step
What goes in a result, its **size budget** and truncation with a pointer, the kinds of failure and how each shape marks them, and **errors the model can fix**.

## A result is the next input
at: Whatever a tool returns becomes part of the prompt
Results stay in the conversation for the rest of the run. Return names a person would use and the fields the next step needs, not opaque ids.

## Size budget
at: A result that is too large does three kinds of damage
Big results cost tokens every later turn, bury useful context and can break the request. The API may not truncate for you: set a limit per tool.

## Truncate with a pointer
at: Silent truncation is worse than none
Say it was cut, how much was left out and how to get the rest: an offset, a page token or advice to search more narrowly.

## Three kinds of failure
at: Not every failure is the model's fault
A wrong call (fix it), a failing world (retry once, then tell the user), or not allowed (a denial, not an error).

## How each shape marks errors
at: Each shape marks errors differently
Anthropic `is_error` (server tools report inside the result block), OpenAI only through the text, MCP `isError` for tool errors and JSON-RPC errors for protocol errors.

## Errors written for the model
at: name what was wrong, show what a valid value looks like
Name what was wrong, show a valid value, say what to do next (even another tool), keep it short, never send a traceback. Limit retries in the loop.

## Recovery is testable
at: If your error text does not contain what the model needs
A cassette that expects the failed call and the fixed one fails exactly where a live model would have guessed.

## Why it matters
at: Strict schemas stop malformed calls; they cannot stop a wrong
Good errors turn a wrong id into one extra turn; big results are paid for again and again; silent truncation produces confident wrong answers.

## In Dispatch
at: which stays as it is, and builds a new toolbox with
`dispatch/tools_v2.py` is Dispatch v1: better descriptions, recoverable `lookup_ticket` errors, truncated `search_docs`, and `update_ticket` behind approval. Check: `python -m check 3.3`.
