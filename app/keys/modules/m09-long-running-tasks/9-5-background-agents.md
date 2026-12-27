# Key points · 9.5 Background agents

## What this lesson covers
at: a run that is detached from whoever started it
A detached run with a job table, heartbeats, polling and notifications, a cancel that depends on state, and a place for people to review.

## A run that lets go
at: In a foreground run the caller waits
A background caller submits and gets a job id at once. State on disk lets the job outlive the caller, and a restarted worker can resume it.

## The job table
at: The caller sends the id with the task
One row per job: id, task, state, result or error, updated. The caller picks the id, so a retried submit returns the same job.

## Status polling
at: A status line for a person or a program
State, task counts from the list and the last log line. Poll the table, never the model, slower as the job ages.

## A worker that goes quiet
at: A stale job may not be dead, so set
Workers heartbeat after each step; a sweeper lists running jobs not updated for a set age. A stale job is failed, or resumed from its state on disk.

## Cancel is a request
at: The worker checks the table at the safe points
Queued becomes cancelled at once; running becomes cancelling until the worker stops at a safe point. Final jobs stay as they are, and unrun calls get a cancelled result.

## Tell people sparingly
at: Nobody waits for a background job
Notify on a final state, a failure or a blocked task, not each step. Send the job id and a pointer, never raw untrusted text.

## Where people review
at: The result of a background job is a proposal
The result lands in an output folder, a diff or a draft queue. Anything that leaves the building still goes through approval.

## The same shape in a protocol
at: MCP Tasks (Lesson 4.6) describe a background job between
As of December 2026, MCP Tasks is a beta extension: a handle, polling with `tasks/get`, cooperative cancel and five states. Use it behind an MCP server; use your table when your harness runs the job.

## Why it matters
at: An agent that works for twenty minutes cannot hold
A job id and a table outlast a request. Without heartbeats a dead worker looks slow, a cancel must be visible, and review is where risk goes.

## In Dispatch
at: This lesson has no local check of its own
No local check: the Code card is the check. `resume()` is what a fresh worker runs for a stale job; the job table is the next layer on top.
