# Key points · 14.3 Input and output guardrails

## What this lesson covers
at: user's input, tool results, tool arguments, the
Where guardrails sit around an agent, deterministic against model-based checks, what a judge costs, false positives as a computed cost, and what to do when a check fires.

## Five places to check
at: Five places to check. An agent run
User input, tool result, tool arguments, final reply, and the action behind an approval. Each takes a different kind of check.

## Where the danger enters
at: Most guardrail products and tutorials stop at
Dangerous text arrives in tool results, so an input classifier on the user's message misses it. Ask which seams your framework's guardrails cover.

## Deterministic first
at: Arguments. Beyond the JSON Schema of Lesson
Use code where you can write the rule: free, repeatable, and a hostile text cannot argue with it. Check argument meaning, reply content and a canary string.

## Compare host parts
at: Compare hosts by their parts, not by
`notexample.com` contains `example.com` as text and is not a subdomain. Compare hosts by their parts.

## Pass, retry or escalate
at: Pass, retry or escalate. A check that
Return the reasons to the model for one retry; after a second failure a person takes it. A broken guard blocks.

## False positives have a price
at: False positives are a cost you can
1,200 replies a day at a 2% false-positive rate is 24 held replies and 1.2 hours. When bad replies are rare, fewer than a third of blocks are real.

## Layers add
at: Layers add, they do not multiply. Two
Two checks that look for the same thing the same way do not multiply. Use different mechanisms in different layers.

## Why it matters
at: The check must sit where the danger
Put the check where the danger enters, keep rules as free tests, treat a false positive as someone's day, and let cheap layers protect the expensive ones.

## In Dispatch
at: lesson adds no new local check. In
The output guardrail becomes a `before_tool` hook on `send_reply` and `send_email`, closing the reply-carries-data gap of 14.2.
