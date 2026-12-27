# Key points · 11.1 Manual or framework: the decision

## What this lesson covers
at: how to decide between a hand-written loop and a framework
Decide part by part with five criteria, run the port test, and write the choice in a harness decision record.

## Per part, not per project
at: hides the real question
For each of the ten harness parts ask: built in, configurable or yours? The options run from a hand-written loop to a hosted harness.

## Know what you are buying
at: Both say: know what you are buying.
Vendor and engineering advice agree: start simple, and know what a framework hides. Neither says never use one.

## Five criteria
at: Can you see and change every prompt, every model request
Control, lock-in, model portability, what it gives and what it hides. Use the same five for every candidate.

## Same word, different default
at: a limit of 10 and a limit of 500 are not comparable
Default loop limits differ in size and in unit: turns, model calls, steps, super-steps. Read what each counts.

## The port test
at: One criterion decides whether you can keep a framework honest
Replay the 2.2 cassettes through a fake model in the candidate. If you cannot, every test needs a live model.

## Trajectory
at: the part of a run that must stay the same
Compare the tool calls in order with arguments, who was asked, the stop reason and the answer.

## The decision record
at: Write the choice down as a short document
Decision, criteria, port test result, what it hides and an exit plan, kept next to the agent.

## Why it matters
at: Frameworks move faster than your agent
Frameworks change under you, hidden defaults cause incidents, and a record outlives the person who chose.

## In Dispatch
at: Dispatch is your baseline
No code changes. Dispatch's loop is the baseline; Lesson 11.7 ports it and runs the port test.
