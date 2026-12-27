# Key points · 15.5 Inference engineering

## What this lesson covers
at: what happens on the serving side of an agent's model call
Prefill on every turn, the KV cache and prefix caching, session memory, batching, quantization, speculative decoding and self-hosting.

## Why look inside
at: Most agents call an API and never see a GPU.
The server explains the price of a cached token, the first-token wait, how many long sessions fit and what a smaller model changes. Agent traffic: long input, short output, many calls, repeating prefix.

## Prefill every turn
at: Prefill happens every turn, unless it is skipped.
Call k repeats the first thousands of tokens of call k − 1. With reuse, a 20,000-token prompt waits 0.09 s instead of 2 s (example speeds).

## Prefix caching
at: the server remembers what it computed
The server keeps the KV cache of a processed prefix and computes only the rest. The match must be on the start, so one early changed token loses everything after it.

## Memory arithmetic
at: The KV cache is why long sessions are expensive to hold.
2 × layers × KV heads × head size × bytes per value, per token. The example: 128 KiB a token, 1.05 GB for 8,000 tokens, 16.8 GB for 128,000.

## An example model
at: Take an example configuration
An example 8B model with 32 layers, 8 KV heads and head size 128 needs 128 KiB of cache per token, 16 GB of weights at 16 bits and 4 GB at 4 bits.

## Sessions that fit
at: On an 80 GB GPU, keep 10 percent for the runtime
53 sessions of 8,000 tokens with 16-bit weights, 64 with 4-bit. Only 13 of 32,000 tokens and 3 of 128,000. Agent sessions grow every turn.

## Two levers
at: Fewer bytes per weight leaves more room for cache
Fewer bits per weight and per cached value fit more sessions at some quality cost. Each is a new version that needs evals.

## Batching and the pause
at: While your tool runs for two seconds
Bigger batches are cheaper per token and slower per request. While a tool runs, the server keeps the cache (memory) or drops it (a cold prefill next turn). A long approval loses it.

## Quantization
at: model stores its weights in fewer bits
Memory is exact: 8 billion weights are 16, 8 or 4 GB. Speed and quality are not: measure, and compare cost per finished task after evals.

## Speculative decoding
at: a cheap draft proposes k tokens
The big model checks all k in one pass, so output is identical and only time changes. With acceptance α, a pass yields (1 − α^(k+1)) / (1 − α) tokens.

## Acceptance matters most
at: Acceptance matters more than draft length
At 0.6, drafting 8 tokens yields 2.5; at 0.9, 4 tokens already yield 4.1. The formula ignores the draft's cost.

## Self-hosted or API
at: AI Engineering L81 gave the break-even method
Ask in order: an open model that passes your evals and data rules; cost per finished task measured under load on your prompts; what you give up, and who is on call.

## Why it matters
at: Pricing reads as engineering.
Cache and long-prompt prices follow from prefill and KV memory; long sessions are expensive; every model-side change is a release.

## In Dispatch
at: There is no new Dispatch code in this lesson.
The cassettes already show prefix caching through `cache_read_input_tokens`. The Code card makes the memory arithmetic runnable.
