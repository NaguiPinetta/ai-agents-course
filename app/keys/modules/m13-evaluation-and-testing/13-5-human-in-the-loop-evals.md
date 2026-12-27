# Key points · 13.5 Human-in-the-loop evals

## What this lesson covers
at: the people part of evaluation
Review queues, reviewer labels, a labelling guide, and turning recorded approvals and denials into eval cases.

## Scarce ground truth
at: People are the ground truth, and they are the scarce part
Rules and judges scale; reviewers do not. The question is which runs deserve a person's time and how to get a usable label.

## Sampling the queue
at: Ran in the course's reference copy
Always include risky runs plus a seeded random slice of the rest. Record where each run came from; do not drop a denial to keep a round number.

## Whole run, small question
at: Show reviewers the whole run, and ask a small question
Show task, steps, approvals and answer; ask binary questions. Free notes sit beside a pass or fail label.

## A labelling guide
at: A labelling guide is a document, not a feeling
Define fail, give real examples of fail and pass, and a grey-area rule. Check two reviewers on 20 runs and fix the guide where they differ.

## Approvals are labels
at: In Module 8 the loop records every approval decision
A denial becomes a case where the tool must not run, with approvals deny; an approval becomes a case where it does run.

## Care and closing the loop
at: A denial often says more about one customer
Read the reason before keeping a denial, remove personal data, and send each failure to a case, a guide fix or an agent change.

## Why it matters
at: A judge needs labels to be trusted
Labels calibrate judges, production reveals what test data cannot, approvals are already paid for, and a guide keeps labels consistent.

## In Dispatch
at: The loop from Lesson 8.3
loop_v4 records decision, rule and approval per tool step. You write cases_from_approvals; the output uses the Lesson 13.3 format.
