# Key points · 9.6 Harnesses for long-running agents

## What this lesson covers
at: the five questions every long-running harness must answer
Five questions, one published design, how its parts map onto Module 9 and its failure modes, and the runbook that answers all five.

## Five questions
at: each lesson of this module is one of them
Where am I, what if I am killed, when do I stop, who starts me and what if twice, and who watches and cancels.

## One published design
at: As of December 2026, Anthropic's engineering post
An initializer session writes a JSON feature list, a progress file, `init.sh` and a first commit. Later coding runs each do one feature and leave an update.

## How each coding run starts
at: Run pwd, to know where it is
Check the directory, read the git log and progress file, pick the top unfinished feature, then start the server and run an end-to-end test before new work. Only `passes` may be edited.

## Map it onto the module
at: a resume that verifies before it continues
The feature list is the task list, the progress file and git are log and checkpoint, a session is one iteration, and the starting test is a check before new work.

## What the design does not need
at: Notice what the post's design does not need
Its side effects are file edits under git, which can be reverted. Dispatch sends email, which cannot, so it needs an outbox.

## Failure modes and defences
at: one task per run or per iteration
Doing it all at once, declaring victory early, leaving a mess, passing without testing and wasting time on setup each have a defence from 9.1 to 9.3.

## Read any design with five questions
at: When you meet a framework, a template or a
Ask who changes the task list, what is saved and when, what decides done, what a double trigger does, and who can cancel. Whatever is unanswered is still yours.

## When a run needs none of this
at: A task that fits in one window and a
One window and a few minutes needs only the limits of 2.5. Add parts in the order the questions hurt.

## Why it matters
at: Frameworks change names; the five questions do not
The questions outlast tools, a published design shows the parts are not arbitrary, and gaps are cheaper on paper.

## In Dispatch
at: Module 9 ends with Dispatch v7
Dispatch v7 saves atomically, saves twice per step, keeps an outbox and resumes. Check 9.2 kills it after every tool call.
