# Key points · 7.2 Feedback loops and verification

## What this lesson covers
at: checks that read the world back after an action
Why a tool result is weak feedback, checks after an action, a gate before "done", how to feed a failure back, and what each check costs.

## A result says the tool ran
at: It does not say the goal was met.
A tool can report success and change nothing. A check that reads the world back after the action catches it, and adds the truth to the result.

## A feedback loop
at: act, observe what really happened, adjust
With the check in the result, the model sees the real state and fixes its call next turn. Agents need ground truth from the environment at each step.

## Two places for checks
at: A third place, before an action, is a guard
After an action: did it do what it says? Before "done": does the answer claim something the run did not do? Guards before an action are hooks (7.4).

## The done gate
at: Runs when the model says it is done.
Compare the answer's claims with the outbox, the ticket and the trace. No problems: accept `done`. Problems: send them back and call the model again.

## Cheap checks that always run
at: String matching is crude, and that is fine here
A crude rule is fine when it is cheap, runs every time and shows when it fires. For coding agents the done gate is "run the tests".

## Feeding a failure back
at: A gate that fails forever is a loop with no exit
Say what was checked and found, say what would pass, keep it short, and bound the rounds: after one or two, stop with a reason such as `unverified`.

## Harness check or tool
at: The harness version always runs
A harness-run check cannot be skipped but costs time every call. A tool the model calls is cheaper and may be forgotten. Deterministic rules first, a judge model after.

## Why it matters
at: A confident summary hides an update that never happened.
"Looks done" is common; reading the world back is the only proof. Feedback inside the run costs one turn instead of a reopened ticket.

## In Dispatch
at: Dispatch has no verification yet
The loop trusts every result today. The Code card builds an after-action check; in 7.4 such checks become `after_tool` and `stop` hooks.
