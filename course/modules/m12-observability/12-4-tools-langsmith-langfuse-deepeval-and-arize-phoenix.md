# Lesson 12.4 · Tools: LangSmith, Langfuse, DeepEval and Arize Phoenix

**Covers:** what four widely used tools are for (LangSmith, Langfuse, DeepEval and Arize Phoenix), how each takes spans in, what each costs in licence and hosting terms as of December 2026, and how to choose one for a team without tying the agent to it. **Does not cover:** installing or configuring any of them (nothing in this course needs an account), writing eval suites ([Module 13](../m13-evaluation-and-testing/README.md)), the span shape ([Lesson 12.3](12-3-opentelemetry-genai-conventions.md)), or tools that come inside a framework ([Module 11](../m11-choosing-a-harness/README.md) and the tracing rows of its harness sheets).
**Builds on:** AI Engineering L27 (observability tools) and L52 (monitoring in production). Those lessons listed what such tools do. Here you compare four of them on the questions that decide a purchase: how spans get in, who may host it, and what you can leave.

## 1 · The idea

**A trace backend does four things.** It takes spans in (ingest), keeps them (storage), shows a run as a tree or a table (a UI), and lets you slice many runs (query, filter, dashboards). Some also add evaluation, datasets and prompt management. The tools differ in which of those they started from, and that is the useful way to tell them apart.

**What each one is for.** As of December 2026, from the vendors' own pages (checked 2026-12-14):

| Tool | Started from | Takes spans via | Hosting and licence |
|---|---|---|---|
| **LangSmith** | A platform for tracing, evaluation, prompts and deployment that works across frameworks (its pages list OpenAI, Anthropic, CrewAI, the Vercel AI SDK and Pydantic AI) | Its own SDK, and OTLP at `<API URL>/otel`, mapping `gen_ai.*` attributes (for example the usage attributes) to its own fields | Hosted by the vendor; self-hosting "is an add-on to the Enterprise plan". The client SDK is MIT; the platform's licence was not stated on the pages read |
| **Langfuse** | An open-source "AI engineering platform" built on OpenTelemetry: traces, prompts, evals | OTLP at `/api/public/otel`, over HTTP (JSON or protobuf); "gRPC is not supported yet". It aims to follow the GenAI conventions | Hosted, or self-hosted with containers: needs Postgres, ClickHouse, Redis or Valkey, and blob storage. Core MIT; some directories and add-on features carry a separate licence or need a key |
| **DeepEval** | An evaluation framework first: metrics, test cases and pytest-style runs, with tracing included | Its own `@observe()` tracing; its hosted companion platform, Confident AI, accepts standard OTLP over HTTP | Apache-2.0 library you run yourself; the hosted platform is optional |
| **Arize Phoenix** | Tracing, evaluation, datasets, experiments and a prompt playground in one app | Built on OpenTelemetry and OpenInference | "Every feature is free to self-host". Licence: **Elastic License 2.0**, source-available, which bars offering it as a hosted service |

Read the last column twice. "Open source" is used loosely. An MIT core is one thing. Source-available under a licence that limits what you may do with it is another. A feature behind a licence key is a third. None of these is a defect, and each is a question to ask legal before you build on it.

**Two ways spans arrive, and why it matters.** A tool's own SDK gives you the richest view of that tool, and ties your code to it. OTLP, the standard transport from Lesson 12.3, gives you a plain exporter and a tool you can change. The cost of OTLP is that each tool reads the standard attributes its own way. LangSmith documents a mapping for `gen_ai.*` attributes. Langfuse says it aims to comply with the conventions. For Phoenix, the pages read say it is built on OpenTelemetry and OpenInference, a separate set of conventions for the same job; the pages read do not say how it handles the `gen_ai.*` names, and that is exactly the kind of fact you test yourself.

**Test the pipe with three spans.** Before choosing, send a trace of three Dispatch spans (root, one `chat`, one tool) to each candidate, and look: is the tree right? Are tokens and the model shown? Is content hidden when you did not capture it? Does the cost column use your rates or its own table of prices? One afternoon with a recorded JSONL file answers more than a feature matrix.

**Pick by what you must keep.** Start from your constraints, not from the tools.
- *Content may not leave our network.* That points to self-hosting: Langfuse or Phoenix, or a hosted tool only with content off (the default in Lesson 12.1). Price the operations work: Langfuse's stack has four stores.
- *The team already writes evals in pytest.* DeepEval fits that habit, and its traces feed the evals. It is not a general trace store for every service.
- *One person, a pilot, no ops budget.* A local Phoenix on one machine is the shortest path. Check the licence if the pilot may become a service you offer to others.
- *The agents are built with LangGraph.* LangGraph's own documentation names LangSmith as its platform for tracing, so that path is well trodden, at the price of a hosted dependency unless you buy the Enterprise add-on.

**Leave the door open.** Whichever you pick, three habits keep the exit cheap: emit spans in the shared spelling; keep your own metrics code (Lesson 12.2) reading your own file as well as the tool's; and write the swap plan on the decision record. A tool you can replace in a day is one you can afford to try.

## 2 · Why it matters

- **A licence is a feature.** Whether you may self-host, resell or run it inside a customer's network decides the architecture. Learn it on day one, not at the audit.
- **The ops cost hides in the stack.** A tool that needs four data stores is a service you now run. A tool you run on one laptop is a pilot. Both are fine; naming which one you chose is the point.
- **Dated facts go stale.** Prices, plans and licences change. Every line in the decision record needs a date and a URL, so the next reader can re-check it instead of trusting it.
- **Evaluation and tracing pull together.** The tools that began as eval frameworks and the tools that began as trace stores are growing towards each other. Choosing one with an exit lets you follow the better product later.

## 3 · In Dispatch

Dispatch writes JSONL and sends nothing anywhere, and this lesson keeps it that way: no tool is installed and no check uses the network. The deliverable is a decision record in the [trace schema](../../kit/trace-schema.md), section 4, for the team that would run the agent. The trace file from Lesson 12.1 is the test input: it is what you would send to each tool in step 3 of "Try it" if you decided to try one.

## 4 · Try it

The Check it card in this lesson runs in your browser; this part runs on your computer and needs no account.

1. Write down three constraints for an agent at your work (or for Dispatch): where content may be stored, who runs the service, and how many runs a day. Mark each decided, guess (?) or open.
2. For each of the four tools, open its own documentation page (linked in the sources) and note: how spans get in, the licence of the part you would run, and whether self-hosting is free. Write the date you read it.
3. Say which tool you would try first, and write the three-span test you would run on it.
4. Open the Check it card below and paste a decision record with the sections Need, Options, Decision, Risks and Review date.

**What you should see:** (1) three constraints, at least one marked open. (2) Four short entries, each with a date. If two of the answers surprise you, the surprise is the finding. (3) One tool and a test, for example "send `trace.jsonl` through an OTLP exporter and check the tree, token counts and that no message content appears". (4) The card reports each required section as present. If you leave out Risks or Review date it names the missing one.

## 5 · Check yourself

1. What is the difference between sending spans with a tool's own SDK and sending OTLP? **The SDK gives the richest view of that tool and ties your code to it; OTLP is the standard transport and keeps the backend replaceable.**
2. Which of the four tools started as an evaluation framework? **DeepEval.**
3. Why must you read the licence of a tool called "free to self-host"? **Free to self-host is not the same as open source: Phoenix, for example, uses a source-available licence that bars offering it as a hosted service.**
4. What is the cheapest way to test a backend before choosing it? **Send a recorded trace of a few spans and check the tree, the token counts and that no content appears.**
5. Why does the decision record carry a review date? **Prices, plans and licences change; the date says when to re-check.**

## 6 · Use it at work

Write a one-page decision record for your agent's observability: your needs, the options you compared with the date you read each, the decision, the risks and a review date. Put it in section 4 of the [trace schema](../../kit/trace-schema.md) and a line in section 12 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open. If you have no agent yet, fill it for Dispatch.

<details>

<summary>Sources and further reading</summary>

All checked 2026-12-14 unless marked; vendor pages are undated.
- LangSmith: https://docs.langchain.com/langsmith (what it is), https://docs.langchain.com/langsmith/self-hosted (self-hosting is an Enterprise add-on), https://docs.langchain.com/langsmith/trace-with-opentelemetry (OTLP at `<API URL>/otel`, `gen_ai.*` mapping); SDK licence MIT from the package index.
- Langfuse: https://github.com/langfuse/langfuse/blob/main/LICENSE (core MIT, separate licence for `ee` directories), https://langfuse.com/self-hosting (components, licence key for add-ons), https://langfuse.com/docs/opentelemetry/get-started (OTLP endpoint, HTTP only).
- DeepEval: https://deepeval.com/docs/getting-started (Apache-2.0, pytest, `@observe()`), https://www.confident-ai.com/docs/integrations/opentelemetry (OTLP over HTTP to the hosted platform).
- Arize Phoenix: https://arize.com/docs/phoenix (features, "Every feature is free to self-host", OpenTelemetry and OpenInference), https://github.com/Arize-ai/phoenix/blob/main/LICENSE (Elastic License 2.0).
- Course facts: `docs/facts/2026-12-14-oss-observability-terms.md`, section B2.
- Not verified, left out: the LangSmith platform's own licence terms, the terms of Langfuse's non-core directories, and how Phoenix treats `gen_ai.*` names.
- roadmap.sh, AI Agents roadmap: node names "LangSmith", "Langfuse", "DeepEval" and "Arize Phoenix" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

You have traces. Now you need somewhere to look at them. Four names come up again and again: LangSmith, Langfuse, DeepEval, and Arize Phoenix. They overlap, so don't compare them by feature list. Ask what each one started from.

A trace backend does four jobs. It takes spans in. It stores them. It shows a run as a tree. And it lets you slice many runs.

[ pause ]

LangSmith is a platform for tracing, evaluation and prompts that works across frameworks. It takes OTLP, and maps the standard attributes to its own fields. Self-hosting, as of December 2026, is an add-on to the enterprise plan.

Langfuse is an open source platform built on OpenTelemetry. It takes OTLP over HTTP, and says plainly that gRPC isn't supported yet. You can host it yourself, but it needs four stores: Postgres, ClickHouse, a cache, and blob storage. The core is MIT; some parts have a separate licence.

DeepEval started from evaluation. It's a library you run, with pytest-style tests and metrics, and tracing to support them. Apache two.

Phoenix does tracing, evaluation and experiments in one app. It's free to self-host. But read the licence: Elastic License two. That's source-available, and it bars offering Phoenix as a hosted service.

[ pause ]

So how do you choose? Start from your constraints. Content can't leave the network? Self-host, or keep content off. The team writes evals in pytest? DeepEval fits that habit. One person, a pilot? A local Phoenix is the shortest path. Built on LangGraph? Its own docs name LangSmith as the tracing platform.

And test the pipe before you decide. Send three recorded spans to the candidate. Is the tree right? Are tokens shown? Is content hidden when you didn't capture it? One afternoon beats a feature matrix.

A word on why one afternoon matters. Features are easy to claim and quick to test. What you can't see from a feature list is how your own spans look on the screen, and whether the numbers match the ones you computed yourself. If they don't, find out why before you trust a dashboard. Whatever you pick, keep the exit cheap: spans in the shared spelling, your own metrics code, and a swap plan on the decision record, with a review date.

Treat the decision as reversible, and write down what would make you reverse it. A tool that was right for ten runs a day may be wrong for ten thousand. In the exercise, you write that decision record. Next: reading a bad run in a trace.

</details>
