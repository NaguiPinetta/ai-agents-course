# Key points · 1.2 Token pricing: why a 20-turn run costs more than 20 calls

## What this lesson covers
at: grow roughly with the square of the turn count
Input tokens of a run grow roughly with the square of its turns; price a run with and without caching, and read each provider's usage block correctly.

## Example rates
at: made up for the course and not any provider's price
The lesson's rates are examples. At work use your provider's current rates and write down the date and pricing page.

## The square term
at: For long runs the growth term takes over.
Call k reads P + (k − 1)·g, so a run of n calls reads n·P + g·n(n − 1)/2. The second part grows with n².

## Twenty calls versus one run
at: because each call carries all the calls before it
Twenty single calls read 60,000 tokens; one 20-turn run reads 145,500. Output is the same, so the whole difference is resending input.

## Caching
at: stores a prefix the provider has already processed
As of December 2026, both major providers document cache writes at 1.25x and reads at 0.1x the input rate on recent models. Each loop call can read the previous call's input.

## Caching is not free
at: The cached run costs about a quarter of the uncached one.
Reads still grow with n², ten times more slowly, and cached tokens still count toward the context window.

## Two usage formats
at: Both say "20 fresh tokens".
Anthropic's `input_tokens` excludes cache reads and writes; OpenAI's includes `cached_tokens` and `cache_write_tokens`. Mix them up and you double-count or undercount. Reasoning is billed as hidden output.

## Why it matters
at: Turn count is a cost lever.
Fewer turns save more than proportionally. Cost per run is the planning unit, cache hits break on small prefix changes, and a wrong meter misleads.

## In Dispatch
at: Dispatch's cost meter
You write `dispatch/cost.py`: `split_usage` (fresh, cache write, cache read, output), `turn_cost` and a `Meter`, checked with `python -m check 1.2` on two cassettes.
