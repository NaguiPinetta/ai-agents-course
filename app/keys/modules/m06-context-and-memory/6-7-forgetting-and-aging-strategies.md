# Key points · 6.7 Forgetting and aging strategies

## What this lesson covers
at: forgetting as code in a harness
Expiry checked at read time, decay with a half-life, reinforcement on use, supersede with an archive, deletion of every copy, and write-path controls against memory poisoning.

## A store that only grows gets worse
at: Every memory store starts helpful and drifts
Facts go stale and wrong ones stay in. Each forgetting strategy is a few lines of code plus a number someone chose: how long, how fast, by whom.

## Decay with a half-life
at: lowers a memory's weight as it ages
Weight = 0.5 to the power of age over half-life. Multiplied into the retrieval score, a fresh decent match outranks an old strong one. Choose the half-life from how fast your domain changes.

## Reinforcement and supersede
at: Count age since last
Count age from the last real use, so facts the agent relies on stay strong. A new value for a key archives the old one: the model sees one value, a person can roll back.

## Deletion means every copy
at: When a person asks to be forgotten
Delete the value, archive entries, embeddings, cached profiles and summaries, then rebuild indexes. Log that a deletion happened, never what was deleted.

## Memory poisoning
at: Memory turns one bad input into a lasting one.
OWASP ASI06: seeded or corrupted memory biases later runs. The usual route is the write path: injected text the model saves with `remember`, then read as a team fact.

## Controls that do not need the model
at: None of these needs the model to spot the attack.
Record the source of every memory, give unverified model writes a short TTL, block self-ingestion, gate high-impact writes, keep namespaces and snapshots.

## Test with a fake clock
at: Aging bugs only appear after weeks
Write a fact, move the clock past its TTL, assert it expired; write two values, assert only the newer returns; forget one, assert the archive is empty too.

## Why it matters
at: Stale memory is confidently wrong.
Old facts look like true ones, a poisoned memory hits every later run, the writer's identity is the cheapest defence, and forgetting is a promise to a person.

## In Dispatch
at: already records `source` and `updated_at` on every entry
Dispatch's memory file has the fields expiry and decay need, supersedes by key, forgets for real, and asks before the model writes.
