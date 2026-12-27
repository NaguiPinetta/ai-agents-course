# Key points · 13.6 Eval datasets, simulated users and multi-turn evals

## What this lesson covers
at: where eval cases come from
Sources of cases, balance and versioning, synthetic cases along dimensions, and multi-turn tests with a scripted simulated user.

## Four sources
at: A case is worth most when it came from something that really happened
Failures from traces, human decisions, typical traffic and synthetic cases. Each case should fail on old behaviour and note its origin.

## Dimensions for synthetic cases
at: Synthetic cases need dimensions
Pick dimensions, list values and generate one brief per combination. You read the results and drop impossible ones.

## Dimensions come from failures
at: The dimensions come from error analysis
Choose dimensions where your counted failures cluster. Inventing them tests your imagination.

## Balance, versions and hold-out
at: If you tune the prompt until every case passes
Tag categories, report per category, retire with reasons and review case changes. Hold some cases out so the score is not just fitting.

## A simulated user
at: Many agents ask a question and wait
A scripted stub gives replies in order and None at the end. It is deterministic for CI; a model-driven user covers more but adds noise.

## Conversation stop reasons
at: `user_done` means the user got to the end of its script
user_done usually means the goal was reached; max_rounds is the multi-turn runaway loop. A multi-turn case uses turns instead of input.

## Check it: a case file
at: The browser card validates the file
The card checks ids, input or turns, a checkable expect, and the stops and denial you ask for.

## Why it matters
at: A suite is only as good as its coverage
Failures, typical traffic and dimensions cover different ground, conversations fail in their own way and held-out cases guard against fitting.

## In Dispatch
at: Dispatch's local case file
evals/cases.json is the dataset. Turns cases are an error for the local runner until you wire in converse.
