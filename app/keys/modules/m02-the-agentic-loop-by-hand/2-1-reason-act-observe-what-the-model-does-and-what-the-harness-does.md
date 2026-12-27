# Key points · 2.1 Reason, act, observe: what the model does and what the harness does

## What this lesson covers
at: the three moves of every agent step and who owns each one
Every agent step has three moves. The model reasons and asks; the **harness** decides and acts; the harness writes the observation the model reads next.

## The model asks for a call
at: Here is one step of Dispatch
A model's reply holds a structured request: a call id, a tool name and arguments. Nothing has run yet.

## The harness's half
at: That dict goes back into the conversation
The harness decides whether the call may run, runs it and writes one result tagged with the call id. The next model call reads it.

## Who can guarantee what
at: a call that runs, or one that is refused
Reasoning can only be made likely. Acting is code, so it can be guaranteed. What is written back is certain; how the model uses it is not.

## What the model does
at: On each call the model reads everything it is sent
It reads the system prompt, tool specs and conversation, then produces tokens: text, tool requests, sometimes reasoning. It keeps nothing between calls and cannot run tools.

## What the harness does
at: It parses the reply into a neutral turn
Everything else: build the request, parse the reply, decide which calls run, run them, catch errors, write observations, count limits, trace, stop.

## The model's words are not facts
at: Only the harness knows what ran
A model can claim it sent a reply in a turn with no tool call. The harness's own log is the record, never the model's text.

## A prompt is a request; code is a rule
at: It does not make the behaviour certain
A prompt rule makes behaviour likely; an `if` before the call makes it certain. Rules that protect money, data or customers belong in code.

## The observation is ground truth
at: The model's next move can only be as good as what you wrote back
Write observations for the model: short, true, with what to do next on failure. Cap their size. Treat their content as untrusted input.

## Why it matters
at: When a run goes wrong, ask first
Ask whether the model asked for the wrong thing or the harness mishandled a good request. Guarantees live in code, and the harness is where you have leverage.

## In Dispatch
at: Read the split in the files you already have
No code changes. `Turn` in `model.py` holds what the model produced; `tools.py` and `loop.py` are the harness.
