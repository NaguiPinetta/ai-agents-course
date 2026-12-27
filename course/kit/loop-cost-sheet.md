# Loop cost sheet

It answers: **what does one run of this agent cost, why, and what does the loop do when a turn hits a limit?**
Module 1 builds it, one lesson at a time. Keep it next to the agent's code (for example `docs/loop-cost-sheet.md`)
and link it from section 1 of your [harness document](harness-document.md) (LLM basics from the loop's seat). It
extends the AI Engineering kit's serving-and-cost plan: that plan priced requests and serving; this sheet prices a
*run*, where every call resends the conversation.

Mark every answer **decided**, **guess (?)** or **open**, and put a name next to every open item. Every price needs
a date and the URL of the provider's pricing page; a price without a date is a guess.

## 1 · Growth per turn (Lesson 1.1)

| Question | Answer | Decided, guess or open |
|---|---|---|
| Prefix sent on every call (system prompt + tool definitions + task), in tokens | | |
| Average growth per turn (model output + tool results), in tokens | | |
| Largest single item in a typical request (which tool result?) | | |
| Context window of the model, and calls that fit at this growth | | |

## 2 · Rates and cost per run (Lesson 1.2)

| Rate (per million tokens) | Value | Date read | Pricing page URL |
|---|---|---|---|
| Input | | | |
| Output | | | |
| Cache write | | | |
| Cache read | | | |

| Run type | Avg turns (measured) | Input tokens per run | Cost uncached | Cost cached | Decided, guess or open |
|---|---|---|---|---|---|
| | | | | | |
| | | | | | |

Formula used: call *k* reads *P + (k − 1)·g*; a run of *n* calls reads *n·P + g·n(n − 1)/2* input tokens.
How the meter reads usage for your provider (which field holds fresh, cache-written and cache-read tokens):

## 3 · Reasoning and streaming (Lesson 1.3)

| Question | Answer | Decided, guess or open |
|---|---|---|
| Reasoning on? Effort per kind of call | | |
| Does the loop send reasoning back unchanged (raw assistant output kept)? | | |
| Streaming on? Does any code act before the final stop reason? | | |

## 4 · Structured outputs and output limits (Lesson 1.4)

| Kind of call | Strict tools or schema output? | Output limit | Ceiling | After a cut-off | Decided, guess or open |
|---|---|---|---|---|---|
| | | | | | |
| | | | | | |

What happens on `model_context_window_exceeded` (or your provider's equivalent):

## 5 · Model choice (Lesson 1.5)

Requirement (pass rate, time, data rules):

| Candidate | Open weights? | Pass rate (own runs) | Avg turns | Cost per run | Cost per finished task | Price date and URL |
|---|---|---|---|---|---|---|
| | | | | | | |
| | | | | | | |

## Done when

- [ ] every price has a date and a pricing page URL;
- [ ] cost per run is worked out with and without caching, from measured turn counts;
- [ ] the loop's handling of reasoning, streamed calls and cut-off turns is written down;
- [ ] each kind of call has an output limit and a ceiling;
- [ ] the model requirement is testable and two candidates are listed;
- [ ] every open item has a name next to it.
