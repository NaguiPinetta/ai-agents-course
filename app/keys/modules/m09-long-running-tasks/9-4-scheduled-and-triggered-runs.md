# Key points · 9.4 Scheduled and triggered runs

## What this lesson covers
at: the three ways a run starts without a person
A schedule, a webhook or a queue event starts a run. Give it an input contract, deduplicate by event id, lock per key and record what happened.

## Three ways to start
at: A run with no person at the keyboard begins
A schedule starts it at a time, a webhook is an HTTP request, a queue event is a message. All three hand the run a small piece of input.

## Twice, late or overlapping
at: They all go wrong the same way
Schedulers and senders can start a run twice, late, or while the last one is going. Kubernetes says Jobs should be idempotent; GitHub wants a 2xx within 10 seconds.

## The input contract
at: id is the sender's unique id for this event
An event has an id, a kind, a key naming the thing worked on, and a validated payload. No id means rejection, because duplicates cannot be recognised.

## The payload is untrusted
at: A ticket's text was typed by a customer
Pass identifiers and let the run read content through its tools, under the policy. Never paste payload text into the task title or the system prompt.

## Two guards
at: Mark it earlier, and a "busy" or a failed run would swallow
Drop duplicates, say busy for a held key, mark the event only after a successful run. Marking early lets a busy or failed run swallow its own redelivery.

## What this does not cover
at: An in-memory table only protects one process
Several workers need a shared store with an atomic set-if-absent. The lease must outlast the run's time limit. Dedup does not stop a repeated effect: use the outbox.

## What a run reports
at: Also watch for the run that never happened
A result record per run: event id, status, stop reason, summary, cost, trace. Failures go to a person, and a missing record is an alert.

## Why it matters
at: A run that cannot take the same event twice
At-least-once delivery is normal, overlap makes two agents fight, the input is a trust boundary and the record is the interface.

## In Dispatch
at: Dispatch has no trigger yet, so this lesson changes
No Dispatch file and no local check; the Code card is the check. `resume()` is how a worker picks up the same event again.
