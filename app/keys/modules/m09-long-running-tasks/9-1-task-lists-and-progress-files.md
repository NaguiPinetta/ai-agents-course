# Key points · 9.1 Task lists and progress files

## What this lesson covers
at: why a run longer than one context window needs its plan and its history outside the window
A long run keeps its plan in a JSON task list and its history in a progress log. The model asks for changes through a tool, the harness decides, and every save is atomic.

## The plan outlives the window
at: Give Dispatch forty open tickets and the instruction
After compaction a summary stands where the plan was, and "about a dozen done" cannot be checked. A long run needs a record that does not depend on what the model remembers.

## Four statuses
at: cannot go on, and the note says why
Each task has an id, a title, notes and a status: pending, in_progress, done or blocked. The list answers "what is left?" for the model, the harness and a person.

## The progress log
at: the list is small and strict, so the harness can check it
The list says what is left; the append-only log says what happened and why. Keep them apart: the list is strict, the log is loose text for a reader.

## The harness owns the transitions
at: so the model does not write the file
The model calls `update_task`; the harness decides whether the move is legal. Otherwise a model could mark work done that it never did, or delete a hard task.

## The tool in code
at: def update_task
`update_task` looks up the task, then checks the move table, the one-at-a-time rule and the note on `blocked`, and returns an `ok:` or `error:` line the model can read.

## What the model is told
at: four calls print the lines below
An illegal move comes back as an error the model can read: what the task is now and what it can become. The model fixes its call and carries on.

## Small rules, on purpose
at: a task cannot jump from pending to done
No jump from pending to done; one task in progress; blocked needs a reason; done is final. The given `progress.py` does not enforce the middle two; the card does. The model may add tasks but never rename or delete one.

## Atomic writes
at: write the new text to a temporary file in the same folder
Write a temporary file, flush it, then rename it over the real one. A reader sees the old file or the new one, never half. The log is only appended to.

## What each new context reads first
at: an agent that rewrites its to-do list keeps its plan
A new or compacted context starts with the task list and the last log lines. Re-planning appends tasks and blocks the failed one; done tasks are never rewritten.

## Why it matters
at: a list with statuses can be counted, diffed and shown
A list can be audited, a summary cannot. Changes behind a tool stop claimed work, and one atomic save separates "resume from task 13" from "cannot start".

## In Dispatch
at: in Lesson 9.2 you write the other half of the file
`progress.py` is given its state machine. In 9.2 you write `save()` and `load()` into one `state.json`. The Code card is this lesson's check.
