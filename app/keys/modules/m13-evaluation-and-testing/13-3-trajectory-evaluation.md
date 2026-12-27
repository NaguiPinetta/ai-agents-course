# Key points · 13.3 Trajectory evaluation

## What this lesson covers
at: scoring what an agent did, not only what it said
Score the trajectory: tools in order, arguments, approvals, stop reason, turns and answer, with cases, a suite runner and an exit code that fails CI.

## A trajectory is data
at: After a run, the loop's trace already holds what happened
A trajectory is the trace cut down for an eval. A fluent answer can hide a send before a read; a trajectory check sees it.

## A case is input plus expectations
at: The browser card reads YAML
A case has id, input and expect; the local file is JSON with the same structure because Dispatch is stdlib only. Cassette and limit are local keys.

## The expect keys
at: | Key | Passes when |
Seven keys: tools, tools_in_order, not_tools, stop, answer_contains, max_turns and approvals. A tool ran only if its status is ok.

## Order is a partial order
at: Most agent tasks have steps that must come before others
tools means must appear; tools_in_order means must appear in this order, gaps allowed. That is a subsequence test, not a set comparison.

## Constraints, not one golden path
at: The iterator is the trick
Write the constraints that matter and accept every path that keeps them, rather than comparing to one expected trajectory.

## The suite and the gate
at: The suite is a loop over cases
run_suite replays each cassette, checks every key and returns a result per case; a case that raises fails with a message. main returns 1 on any failure or no cases.

## Why it matters
at: The final answer hides the behaviour
Trajectory checks catch unrequested sends and skipped reads, a red build names its reason, replay is fast and free, and a suite that cannot fail is decoration.

## In Dispatch
at: This lesson writes `dispatch/evals.py`, Dispatch v11
You write evals.py: trajectory, order, check_expect, run_suite and the exit code. Five cases ship, one a bad trajectory on purpose.
