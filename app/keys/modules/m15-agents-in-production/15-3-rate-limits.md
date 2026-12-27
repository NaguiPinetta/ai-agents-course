# Key points · 15.3 Rate limits

## What this lesson covers
at: the limits a provider puts on requests and tokens per minute
Provider limits, which one binds, 429 versus 529, `retry-after`, backoff with jitter, a token bucket, queueing runs and one router that retries in one place.

## What a provider limits
at: Anthropic measures its Messages API limits in three numbers
Requests, input tokens and output tokens per minute, per model class and tier, shared by the whole organization. Sonnet 5.5 Start: 4,000 RPM, 2M ITPM, 400k OTPM.

## Buckets and the cache
at: the API uses a token bucket
Capacity refills continuously, so bursts are refused. Cache reads do not count toward ITPM, so caching raises your throughput.

## Which limit binds first
at: Use the 12-turn run from Lesson 15.1
A 12-turn run allows 333 runs a minute by RPM, 222 by OTPM, 15 by uncached ITPM and 125 with the conversation cached each turn.

## Cache and fan-out
at: Input binds by a wide margin.
Caching lifts the binding limit about eight times, if the hit rate holds. Parallel runs arrive in the same second.

## Three failures that look alike
at: All three come back as an error status
Each error needs a different answer, so classify by status and code before you retry.

## Wait, stop or back off
at: means you went over RPM, ITPM or OTPM
429 with `retry-after`: wait, then grow gradually. 429 with the spend-cap code: stop, nothing clears it. 529: the provider is busy; back off or fall back.

## Wait as long as the provider says
at: `retry-after` is the provider telling you when capacity returns
Use `retry-after` exactly; without it, double each wait up to a cap and apply full jitter. Impatience counts against your limit.

## Inject sleep and random
at: Taking `rnd` and `sleep` as parameters
Injecting `sleep` and `random` lets a test run an outage instantly and exactly. `max_attempts` ends it with a clean stop reason.

## A token bucket on your side
at: A client-side **token bucket** spends before it sends
Spend tokens before sending: drip at limit/60 per second to a ceiling, below the real limit because others share it. One bucket per limit; correct it with real usage.

## Queue runs
at: Waiting call by call lets many runs start
Limit runs in flight, put interactive before batch, share fairly, tell the person what is happening and count queue time against the deadline.

## One place for the waiting
at: The router owns three jobs
The router picks a model, holds the budget and retries. Set SDK retries to zero so layers do not multiply.

## Why it matters
at: The first outage is a rate limit.
Rate limits arrive with growth; retries without `retry-after` are noise; limits are shared; a clean stop reason is a product feature.

## The router in Dispatch
at: looks like a model to the loop
The router wraps small and large models, picks by rule, holds the budget with the Meter and retries. It raises Stop; run() turns that into a stop reason.

## The check
at: The local check `15.3` replays a small model
A small Anthropic-format and a large OpenAI-format model, scripted errors, a list for sleep and a constant for random.
