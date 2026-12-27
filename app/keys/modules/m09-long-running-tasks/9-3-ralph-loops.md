# Key points · 9.3 Ralph loops

## What this lesson covers
at: the Ralph pattern (the same prompt, a fresh context on every iteration
Run the same prompt in a fresh context each time, with the state on disk, until an independent check says done. It needs stops you write yourself.

## The shortest harness
at: In a post dated 2025-07-14, Geoffrey Huntley describes a
Ralph is a shell loop that feeds one prompt file to a coding agent again and again. Every iteration starts with an empty context window, so there is no rot, and all knowledge lives on disk.

## Three things on disk
at: what "done" means, written once, read every time
The spec says what done means, the progress file says what is done and next, and the tests say whether the work is right. Each fresh run reads all three.

## Backpressure
at: Huntley's word for what pushes back on bad work
Tests, type checkers and a fast feedback cycle push back on poor work. Without them a fresh run can leave placeholders and call it finished.

## The driver
at: the fingerprint is a hash of the files that matter
The driver starts a run, then asks an independent check whether the work is done. A fingerprint of the files that matter shows when runs change nothing.

## When it works
at: Ralph fits work with a clear spec, a cheap
A clear spec, a cheap and trustworthy check, visible progress and tasks small enough for one context. Huntley rates it best for greenfield and would not use it on an existing codebase.

## When it burns money
at: Here is what a loop costs, with example rates
A vague spec, a check the agent can fool, a task bigger than one context, a flaky test. With example rates one run costs $0.22, fifty cost $11 and a stuck night costs $44.

## Stop conditions you write down
at: When the codebase breaks, Huntley chooses between
Done, max iterations, budget checked before a run, stall, and a blocked task. Say what the loop may reset to and who decides.

## Why it matters
at: A loop that restarts has no rot and no
A restart trades memory for freshness, its cost is iterations times one run, and the check sets the quality. The driver, files and checks are the harness.

## In Dispatch
at: This lesson changes no Dispatch file and has no
No local check: the Code card is the check. The `state.json` of 9.1 and 9.2 is the state on disk, and `python -m check 9.2` is a cheap done check.
