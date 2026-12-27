# Key points · 7.1 Retries and error recovery

## What this lesson covers
at: the three kinds of failure in an agent run
Three kinds of failure and who handles each, which provider errors to retry, the headers that say when, backoff with jitter, and why the loop retries a call, never a turn.

## Three kinds of failure
at: An agent run can fail in three places
Provider errors: the harness waits and calls again; the model never sees them. Tool errors: a result for the model. Model mistakes: a check, a hook or a limit, not a retry.

## Status and headers decide
at: The status code and the headers matter more than the text.
Read the status first. **`retry-after`** says how long to wait; Anthropic's **`x-should-retry: false`** means do not retry at all (as of December 2026).

## Which errors to retry
at: The last row is the trap.
Retry timeouts, 408, 409, 429 and 5xx (529 included). Never retry 400, 401, 403, 404 or 413. A 429 for a spend cap or empty balance fails until someone pays: classify by status and code.

## Backoff with jitter
at: Wait longer after each failure, double each time, up to a cap.
Double the wait up to a cap, then pick a random value up to it (full jitter), so clients that failed together do not return together. Inject the jitter so tests can remove it.

## Retry the call, never the turn
at: Here is the retry loop around one model call
Wrap only the model call, with `sleep` injected, and give up after `max_retries` or on a non-retryable error.

## Idempotency
at: A model call is safe to repeat
Repeating a model call changes nothing in the world. Repeating a turn re-runs its tools. Only idempotent actions, or ones with an idempotency key, are safe to retry.

## Stacked retries
at: Pick one layer for retries
SDKs already retry twice by default (as of December 2026). Your retries and a job queue multiply that. Keep retries in one layer, stop when the deadline is near, and handle stream errors yourself.

## Not errors at all
at: That is continuing, not retrying.
`pause_turn` means send the content back and continue. `refusal` is not fixed by asking again: stop and report it.

## Why it matters
at: A loop with no retries turns a two-second blip
Overload is normal, a careless retry duplicates side effects, retries without jitter worsen outages, and injected sleep and jitter make retries testable.

## In Dispatch
at: Module 7 has one new loop
`loop_v3.py` gets `call_model()`, which retries `ModelError` with backoff and stops with `provider_error`. Three cassettes script an overload, an outage and a bad request.
