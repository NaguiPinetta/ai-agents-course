# Key points · 10.3 Self-critique

## What this lesson covers
at: a critic pass that reviews a draft and sends notes back
A critic pass, why the same model shares the drafter's blind spots, a ladder of checks from code to a person, and the rule that an external check ends the loop.

## A critic is a second pass
at: It looks like proofreading
A critic reviews the draft and the agent revises. Stopping when the critic is happy let a wrong promise of "tomorrow" through.

## Why the same model misses it
at: the same training, usually the same context
A critic that is the drafter has the same gap that made the mistake. Huang and co-authors found models struggle to self-correct without external feedback.

## When a critic helps
at: A critic helps when it carries something the drafter did not
The policy text, a rubric, a failing test's output, or a narrow job. "Check your work" alone helps less.

## The ladder of checks
at: Put the strongest evidence first
Tests and validators first, then fact checks against the source, then a rubric critic, then a person.

## Code checks
at: It is crude, and it catches the exact mistake the critic missed.
A few lines of code check the ticket id, the policy's refund time, early dates and email addresses, every round, at no cost.

## Who gets the last word
at: Wire the loop so that the check decides when to stop.
If the check passes, stop and skip the critic. If it fails, the failures become feedback and the critic adds notes. An approving critic changes nothing.

## What a round costs
at: Three rounds is up to six model calls
Each draft call re-reads earlier drafts and feedback. Set the round limit from the data.

## Failure modes
at: The critic rubber-stamps everything.
Rubber stamps, a critic that is never satisfied, and revisions that break what passed. Rerun the whole check every round.

## In Dispatch
at: is the first external check for the drafter
`check_reply` is the first external check for the drafter; a person's approval stays the last one.

## The checks are the old ones
at: Lesson 7.2 called these checks that read the world back
Tests, validators and fact checks are the checks of Lessons 7.2 and 2.4; prefer code wherever the criterion allows.

## Why it matters
at: "The critic approved" is weak evidence.
A critic's approval is weak evidence, code checks are cheap insurance, critique has a bill, and written rules belong in checks.
