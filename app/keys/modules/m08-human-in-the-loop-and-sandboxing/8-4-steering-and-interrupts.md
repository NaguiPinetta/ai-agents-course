# Key points · 8.4 Steering and interrupts

## What this lesson covers
at: the three things a person can do to a run
Steer, cancel, or pause and resume a run that is already going; an inbox read at safe points; and approvals that wait without holding a process open.

## A run is not a function call
at: That works at a terminal.
At work the person is elsewhere and the run takes minutes. Without a way in, the only options are waiting for a bad run or killing it and losing its state.

## Three controls
at: before the next tool call or model call
**Steer** adds a user message, **cancel** stops before the next step, **pause** saves the run until someone resumes it.

## An inbox at safe points
at: The chat thread or review page writes control messages
The loop checks a queue of control messages itself, so the same code works for a terminal, a web page and a test.

## Safe points
at: There are two safe points in every turn
Before the model call and before each tool call, never inside a tool. Calls a cancel stops still get a cancelled result, so the conversation stays valid.

## Steering is a user message
at: Put the guidance at the end of the conversation
Append labelled guidance after the last tool results; never edit the system prompt mid-run. Guidance does not bypass the policy.

## State on disk
at: A paused run is its state
Messages, turns, budget, decisions and the waiting call, saved as JSON by run id, so the process can end.

## A waiting approval
at: Here the run parks on a reply
Park the run with the pending call; the answer arrives later and is recorded once. A second answer is refused.

## Resuming
at: When the run resumes, it reads the decision
It runs or rejects exactly the parked call and continues from the saved turn count.

## No repeated side effects
at: Two things go wrong on resume.
Refuse a second answer, record each side effect around the call, and pass the call id as an idempotency key. Frameworks warn that resume can rerun code.

## Two questions for any framework
at: where does the paused state live, and what runs again on resume
SDKs pause with interruptions, deferred requests or `interrupt()`, and resume from saved state. Check where it is stored and what repeats.

## Why it matters
at: A run that can be steered or cancelled costs one message to fix
Waiting must not hold a process, safe points keep the record valid, and resume is where duplicates happen.

## In Dispatch
at: In this lesson you add an inbox to a copy of your v6 loop
Dispatch answers approvals on the spot; you add an inbox to a copy of the loop and watch a cancel land at a safe point.
