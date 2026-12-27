# Lesson 15.5 · Inference engineering

**Covers:** what happens on the serving side of an agent's model call and why an agent builder cares: prefill repeated on every turn, the KV cache and prefix caching, how much memory a session takes and how that limits concurrency, batching, quantization memory arithmetic, speculative decoding, and when self-hosting with software such as vLLM or SGLang is worth asking about. **Does not cover:** GPUs, kernels and hardware buying, training or fine-tuning ([Lesson 1.5](../m01-llm-basics-from-the-loops-seat/1-5-choosing-models-for-agents.md) has the fine-tuning decision), caller-side latency fixes ([Lesson 15.2](15-2-latency.md)), or provider prompt caching from the harness side ([Lesson 6.3](../m06-context-and-memory/6-3-prompt-caching-for-agents.md)).
**Builds on:** AI Engineering L80 (prefill and decode, the KV cache, continuous batching, the formula for KV bytes per token) and L81 (the self-host break-even method). Those lessons used a chat request. An agent is a different load: long prompts, short answers, many turns in a row, and sessions that sit still while a tool runs.

## 1 · The idea

**Why look inside the server at all?** Most agents call an API and never see a GPU. But the serving side explains four numbers you pay for or wait for: the price of a cached token, the delay before the first token, how many long sessions fit at once, and what a smaller or quantized model changes. An agent's traffic has a recognisable shape: **long input, short output, many calls in sequence, and a repeating prefix**.

**Prefill happens every turn, unless it is skipped.** L80 split a request into prefill (read the whole prompt, in parallel) and decode (write one token at a time). In an agent, call *k* has the same first 6,000 to 100,000 tokens as call *k − 1*. Without reuse, the server does the prefill again every turn. With invented but typical speeds, prefill at 10,000 tokens per second on this model:

```
20,000-token prompt, no reuse:   20,000 / 10,000 = 2.0 s before the first token
same prompt, prefix reused:         900 / 10,000 = 0.09 s (only the new tokens)
```

The numbers are examples. The wait before the first token comes from the part of the prompt the server has not seen, so reuse removes it.

**Prefix caching: the server remembers what it computed.** To produce each token, the model uses the stored keys and values (the **KV cache**) of every earlier token. If the next request starts with the same tokens as one the server has already processed, the server can keep that part of the cache and compute only the rest. That is **prefix caching**. As of December 2026, the vLLM and SGLang documentation both list prefix caching. A provider's prompt caching is the same idea sold with a price: a read costs a fraction of normal input (Lesson 1.2 had the multipliers). The matching rule is the one from Lesson 6.3.

**Memory arithmetic.** The KV cache is why long sessions are expensive to hold. Per token, the model stores one key and one value for every layer and every KV head:

```
KV bytes per token = 2 x layers x kv_heads x head_dim x bytes per value
```

Take an example configuration (not a real model): 8 billion weights, 32 layers, 8 KV heads, head size 128, values stored in 16 bits (2 bytes). Then:

```
per token:                2 x 32 x 8 x 128 x 2 = 131,072 bytes (128 KiB)
a 8,000-token session:    131,072 x 8,000     = 1,048,576,000 bytes, about 1.05 GB
a 128,000-token session:  131,072 x 128,000   = 16.8 GB
weights at 16 bits:       8e9 x 16 / 8        = 16 GB
weights at 4 bits:        8e9 x 4 / 8         = 4 GB
```

On an 80 GB GPU, keep 10 percent for the runtime: 72 GB. With 16-bit weights, `(72 − 16) / 1.048576 = 53` sessions of 8,000 tokens fit. With 4-bit weights, `(72 − 4) / 1.048576 = 64`. What matters for agents: the same GPU holds only 13 sessions of 32,000 tokens and 3 of 128,000 at 16-bit weights, because the cache grows with every turn. The Code card does this arithmetic as three small functions. When a provider limits long sessions or charges more for a long prompt (Anthropic prices Haiku 5.5 higher above 100,000 prompt tokens, as of December 2026), this is the cost passed on.

**Two levers.** Fewer bytes per weight leaves more room for cache (4-bit weights gave 11 more sessions above). Storing the cache in 1 byte instead of 2 turns 53 sessions into 106. Both cost some quality, so each is a new version of the agent (Lesson 15.4) and a new eval run (Module 13).

**The tool pause.** While your tool runs for two seconds, that session is not decoding, but its KV cache may sit in memory, taking room another session could use. The server keeps it (memory pressure) or drops it and runs a cold prefill next turn (a longer wait, or a cache miss you pay for). A person who takes ten minutes to approve a `send_reply` has lost a five-minute cache. This is the server's side of Lesson 6.3's "cache lifetimes meet people".

**Quantization.** A **quantized** model stores its weights in fewer bits: 8 billion weights take 16 GB at 16 bits, 8 GB at 8 bits, 4 GB at 4 bits. Speed is not exact: decode reads the weights for every token, so fewer bytes often means faster decode, but it depends on runtime and format, so measure. As of December 2026, vLLM's documentation lists formats including FP8, INT8, INT4, GPTQ, AWQ and GGUF. Quality is uneven too: tool calls need exact names and valid JSON, and an error a person would miss does not show up in an average. Treat a quantized model as a different model: run your agent evals on it ([Lesson 13.3](../m13-evaluation-and-testing/13-3-trajectory-evaluation.md)) and compare cost per finished task, not tokens per second.

**Speculative decoding: guess ahead, verify in one pass.** Decode is slow because each token needs a full pass of the big model. In **speculative decoding**, a cheap draft proposes *k* tokens, and the big model checks all *k* in a single pass, accepting the ones it agrees with. As of December 2026, Leviathan, Kalman and Matias (2022) report "2X-3X acceleration" on a large model "with identical outputs": the answers do not change, only the time. Chen et al. (2023) proposed the same idea independently. A simple model of the gain: if each drafted token is accepted independently with probability α, a pass produces on average `(1 − α^(k+1)) / (1 − α)` tokens.

```python
def tokens_per_pass(alpha, k):
    return (1 - alpha ** (k + 1)) / (1 - alpha)

for alpha in (0.6, 0.8, 0.9):
    print(alpha, [round(tokens_per_pass(alpha, k), 2) for k in (2, 4, 8)])
# 0.6 [1.96, 2.31, 2.47]
# 0.8 [2.44, 3.36, 4.33]
# 0.9 [2.71, 4.1, 6.13]
```

Acceptance matters more than draft length: at 0.6, drafting 8 tokens gives 2.5; at 0.9, drafting 4 already gives 4.1. The formula ignores the draft's own cost. As of December 2026, vLLM lists several speculative methods, including n-gram and EAGLE. Agent output is structured (JSON tool calls, repeated names), which tends to be easy to guess; measure it for yours.

**Self-hosted or API, for an agent.** AI Engineering L81 gave the break-even method; agents change its inputs, not its shape. Ask three questions in order. (1) Is there an open-weight model that **passes your evals**, and must your data stay put? Without the first, stop; the second can decide alone. (2) What do you measure under load on your own prompts: cost per finished task with your prefix reuse, not price per token? (3) What do you give up, and who carries the pager? You lose the provider's caching, batch discount and rate-limit headroom; capacity, cold starts and upgrades become yours, and an upgrade is a new version and a regression run. Many teams use the API for the main loop and self-host one narrow, high-volume step.

## 2 · Why it matters

- **Pricing reads as engineering.** A cache hit is cheap because the server skips prefill; a long prompt costs more because its KV cache takes memory.
- **Long sessions are the expensive thing.** Compaction and offloading (Module 6) save money as well as quality, because every token you keep is cache a GPU holds.
- **Every model-side change is a release.** A quantized model, a new runtime or a speculative-decoding setting can change outputs or tool-call validity, so it goes through evals.

## 3 · In Dispatch

There is no new Dispatch code in this lesson. Dispatch already shows prefix caching from the API side: the cassettes from Lesson 6.3 report `cache_read_input_tokens` climbing as the prefix repeats. The Code card makes the memory arithmetic runnable, and in "Try it" you apply it to a model whose configuration you can read.

## 4 · Try it

The Code card in this lesson runs in your browser; this part runs on your computer.

1. Choose an open-weight model you might host. On its model card or `config.json`, find the number of layers, the number of KV heads (`num_key_value_heads` in many Hugging Face configs), the head size, and the number of parameters. If you cannot find one of them, write "open" for it.
2. Run this, with your numbers:

```python
def weights_bytes(params, bits): return params * bits // 8
def kv_bytes(layers, kv_heads, head_dim, tokens, bytes_per_value=2):
    return 2 * layers * kv_heads * head_dim * bytes_per_value * tokens
def max_sessions(gpu_gb, weights, session_kv, overhead=0.10):
    return max(0, int((gpu_gb * 1e9 * (1 - overhead) - weights) // session_kv))

layers, kv_heads, head_dim, params = 32, 8, 128, 8_000_000_000     # the example; use your own
for bits in (16, 8, 4):
    w = weights_bytes(params, bits)
    print(bits, "bit weights", w / 1e9, "GB;",
          [max_sessions(80, w, kv_bytes(layers, kv_heads, head_dim, t)) for t in (8_000, 32_000, 128_000)])
```

3. Replace the context lengths with the typical and the longest contexts of your own agent (the prefix plus growth, from your loop cost sheet), and the GPU size with the card you are pricing.
4. Write down which of the six self-hosting questions you can answer today, and which one would decide it.

**What you should see:** (2) Three lines for the example: `16 bit weights 16.0 GB; [53, 13, 3]`, `8 bit weights 8.0 GB; [61, 15, 3]` and `4 bit weights 4.0 GB; [64, 16, 4]`. (3) Your own numbers: the session count falls steeply as contexts grow. (4) A short list; for most teams question 1 (evals) or 2 (data rules) is the one that decides.

## 5 · Check yourself

1. Why does the server skip most of the prefill on turn 8 of a run? **It keeps the KV cache of the prefix it already processed, and the new prompt starts with the same tokens (prefix caching), so only the new tokens need prefill.**
2. One changed token at the start of the system prompt: what is lost? **The cache for everything after it, because a prefix match must be identical from the start.**
3. Why does the same GPU hold far fewer 128,000-token sessions than 8,000-token ones? **The KV cache grows linearly with tokens in the session, so sessions compete for the memory left after the weights.**
4. Does speculative decoding change the model's answers? **No. The big model verifies the guesses, so the output matches what it would have written alone; only the time changes.**
5. What must you do before moving to a quantized model? **Treat it as a new version: run your agent evals and compare cost per finished task and quality, not only speed.**

## 6 · Use it at work

For one agent you own, write down its typical and longest context in tokens, who serves its model (provider or you), and the answer to the first self-hosting question: is there an open-weight model that passes your evals? Record it in section 15 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open; the [production readiness checklist](../../kit/production-readiness-checklist.md) has a serving section. If you have no agent yet, fill it for Dispatch.

<details>

<summary>Sources and further reading</summary>

- vLLM documentation: https://docs.vllm.ai/en/latest/ ("a fast and easy-to-use library for LLM inference and serving"; features: PagedAttention, continuous batching, chunked prefill, prefix caching, speculative decoding with n-gram, suffix, EAGLE and DFlash methods, quantization formats including FP8, INT8, INT4, GPTQ and AWQ, GGUF; checked 2026-12-19).
- SGLang documentation: https://docs.sglang.io/ ("High-performance serving framework for large language and multimodal models", with RadixAttention, prefix caching and multi-GPU parallelism; checked 2026-12-19).
- Leviathan, Kalman and Matias, Fast Inference from Transformers via Speculative Decoding, arXiv 2211.17192, 2022-11-30: https://arxiv.org/abs/2211.17192 (abstract: "2X-3X acceleration compared to the standard T5X implementation, with identical outputs"; checked 2026-12-19).
- Chen et al., Accelerating Large Language Model Decoding with Speculative Sampling, arXiv 2302.01318, 2023: https://arxiv.org/abs/2302.01318 (the same idea proposed independently; checked 2026-12-19).
- Anthropic, Pricing: https://platform.claude.com/docs/en/about-claude/pricing (Haiku 5.5 long-prompt pricing; checked 2026-12-19). Course facts: docs/facts/2026-12-14-m15-extra.md.
- roadmap.sh, AI Agents roadmap: node name "Inference engineering" only.

The example model configuration, the prefill speeds and the formula for tokens per pass are original and illustrative. All text in this lesson is original.

</details>

<details>

<summary>Video script</summary>

Most agents call an API and never see a GPU. So why learn what happens inside the server?

Because it explains four numbers you pay for or wait for. The price of a cached token. The wait before the first token. How many long sessions can be held at once. And what a smaller model changes.

An agent has a recognisable shape: long input, short output, many calls in a row, and a prefix that repeats.

Start with prefill. Every turn sends the same first six thousand to a hundred thousand tokens. If the server reads them again each time, a twenty-thousand-token prompt costs two seconds before the first word. If the server remembers the prefix, only the new nine hundred tokens need reading. Under a tenth of a second. That's prefix caching, and it's what a provider's prompt caching sells you. It matches the start of the prompt exactly, so one changed token early on throws away everything after it.

[ pause ]

Now memory. For every token, the server stores a key and a value in every layer. Multiply it out for an example model: a hundred and twenty-eight kilobytes a token. An eight-thousand-token session takes about a gigabyte. On an eighty-gigabyte GPU with sixteen-bit weights, fifty-three of those fit. Make the sessions a hundred and twenty-eight thousand tokens, and three fit. Agent sessions grow every turn. That's why long prompts cost more.

Two levers: store the weights in fewer bits, store the cache in fewer bits. Both cost some quality. So both are a new version of your agent, and both go through your evals.

[ pause ]

Speculative decoding: a cheap draft guesses a few tokens ahead, and the big model checks them all in one pass. The answers don't change. Only the time. How much depends on how often the guesses are accepted.

And self-hosting. Ask in order. Is there an open model that passes your evals? Can your data leave? What does a finished task cost with your prefix reuse? What throughput do you measure, under load, on your own prompts? What do you give up? And who carries the pager?

In the Code card you'll do the memory arithmetic yourself. Then try it with the configuration of a real open model: how many of your agent's longest sessions fit on one card? That one number often settles the self-hosting question before any benchmark does.

Next: where the loop actually runs.

</details>
