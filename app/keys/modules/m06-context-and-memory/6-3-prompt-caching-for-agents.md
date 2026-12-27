# Key points · 6.3 Prompt caching for agents

## What this lesson covers
at: why an agent loop is a natural fit for prompt caching
A loop resends its last request plus one turn, so it can hit the cache on every call, if the harness keeps the prefix stable. You learn what breaks it and how to measure the hit ratio.

## Starts with, exactly
at: A loop is a cache waiting to happen.
A cache hit needs the new request to repeat the earlier one token for token from the first token. One early change makes everything after it new again.

## Find the first change
at: A timestamp in the system prompt changed segment 1
Compare two requests segment by segment: the first segment that differs is where the cache breaks. A healthy call only appends.

## Order of the prefix
at: Anthropic documents a fixed order for caching
Tools, then system, then messages; a change at one level invalidates it and all later ones. Freeze tools and the base prompt, put the task next, and only append turns.

## Most misses are harness bugs
at: Anthropic's docs warn about the third one directly
Changed or reordered tools, dynamic text early in the prompt, unstable JSON key order, settings switched between calls, and rewritten history all break the cache. Mask tools rather than remove them.

## Rewriting is a trade
at: That is a fair trade when it is rare and large
Compaction and clearing rewrite history: one new cache write, then cheaper reads of a shorter conversation. Worth it rarely, never every turn. Keep the summary after the task.

## Lifetimes meet people
at: A cache entry lives a few minutes.
Default lifetimes are minutes (as of December 2026), with longer options. An approval that waits 20 minutes comes back to a cold cache and a full write.

## The hit ratio
at: Compute the run's ratio from sums
Hit ratio = cache-read tokens / all input tokens, read per provider. Sum before dividing; the first call always misses. A mid-run drop to near zero marks a cache break.

## Why it matters
at: Most of an agent's input is repeated.
With about 100 input tokens per output token, the hit ratio decides much of cost and latency. Misses are usually one-line harness fixes, and compaction pulls against caching.

## In Dispatch
at: Two choices from earlier lessons protect the cache
Dispatch sends tools, system, then messages, and only appends. Skill bodies arrive as tool results, and compaction keeps the task first, so the prefix stays cached.
