# Key points · 0.2 Harness engineering: agent = model + harness

## What this lesson covers
at: where the terms "agent harness" and "harness engineering" come from
What a harness is, agent = model + harness, where the terms come from, and fixing repeated agent mistakes in the harness, not only the prompt.

## Everything that is not the model
at: and the actions' results into its next input
The **harness** is the program around a model: it sends the conversation, describes tools, runs them, returns results, counts turns and stops.

## Two columns
at: Swap the model and most of the right column stays.
The model column is one API call, repeated. The harness column holds your code, bugs and decisions; the same model behaves differently in another harness.

## Where the terms come from
at: these are the ones with dates we could check
Anthropic called its Agent SDK an agent harness (November 2025). Hashimoto named "harness engineering" (February 2026): engineer a fix so a mistake never repeats. OpenAI used it days later.

## A mistake becomes a harness fix
at: But a prompt is a request, not a guarantee.
Dispatch promised refunds too fast. A check before `send_reply` blocks the draft and tells the model why. A prompt line only asks.

## The ladder of fixes
at: Add a regression test with the bad draft
Description, instructions, a check in code, a limit, a person's approval, or removing the tool. Softer is cheaper; harder is certain. Test that the fix holds.

## Why it matters
at: You choose a model; you write, configure or buy the harness.
Most agent failures are harness failures. Every SDK is a harness with defaults you can read. Fixes in code run every time.

## In Dispatch
at: Look at its folder with harness eyes
`tools.py` holds descriptions, schemas and the approval rule; `model.py` the adapters; `loop.py` the loop of Lesson 2.2. Each module adds a harness part.
