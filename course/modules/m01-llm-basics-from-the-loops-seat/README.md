# Module 1 · LLM basics from the loop's seat

A refresher at agent depth: what tokens, context windows, pricing, reasoning, streaming, structured outputs and
model choice mean once a model is called again and again inside a loop. Dispatch gains a cost meter.

| | Page | Time |
|---|---|---|
| 1.1 | [Transformers, tokenization and context windows inside a loop](1-1-transformers-tokenization-and-context-windows-inside-a-loop.md) | 20 min |
| 1.2 | [Token pricing: why a 20-turn run costs more than 20 calls](1-2-token-pricing-why-a-20-turn-run-costs-more-than-20-calls.md) | 30 min |
| 1.3 | [Reasoning models and streamed responses in a loop](1-3-reasoning-models-and-streamed-responses-in-a-loop.md) | 25 min |
| 1.4 | [Structured outputs and output limits](1-4-structured-outputs-and-output-limits.md) | 25 min |
| 1.5 | [Choosing models for agents](1-5-choosing-models-for-agents.md) | 20 min |

**Builds on:** AI Engineering L03 How LLMs Work; L04 Tokens, Context Windows and Costs; L05 Embeddings; Module 03 RAG.
**Dispatch after this module:** a cost meter (`dispatch/cost.py`) that prices every turn from the provider's usage block, cached tokens included.
**Adds to the kit:** the [loop cost sheet](../../kit/loop-cost-sheet.md).

## Milestone: use it at work

- **At work you can now:** say what one run of your agent costs, why it grows faster than its turn count, and
  what the loop must do with reasoning, streamed tool calls, strict outputs and cut-off turns.
- **Tool:** [Loop cost sheet](../../kit/loop-cost-sheet.md), kept next to the agent's code (for example `docs/loop-cost-sheet.md`).
- **Harness document section:** 1, the per-turn growth, the cost per run with and without caching, the output limits and cut-off policy, and the model requirement.
- **Done when:**
  - [ ] every price on the sheet has a date and the provider's pricing page URL;
  - [ ] the cost per run is worked out with and without caching, from measured turn counts;
  - [ ] the loop keeps the provider's raw assistant output and never acts on a streamed or cut-off call before the final stop reason;
  - [ ] each kind of call has an output limit and a ceiling, with what happens after a cut-off;
  - [ ] the model choice is written as a testable requirement, with two dated candidates.
- **Local check:** `python -m check 1.2` replays two cassettes (Anthropic and OpenAI usage formats) and verifies that the cost meter splits fresh, cache-written, cache-read and output tokens with nothing counted twice, and adds up a run.
