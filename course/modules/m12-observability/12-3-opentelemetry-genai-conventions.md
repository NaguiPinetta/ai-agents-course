# Lesson 12.3 · OpenTelemetry GenAI conventions

**Covers:** what the OpenTelemetry GenAI semantic conventions fix (span names, operation names, attribute names, span kinds), what they leave open, their status as of December 2026, the opt-in rule for content, events versus attributes, and how Dispatch's JSONL relates to what an OpenTelemetry exporter sends. **Does not cover:** writing the tracer ([Lesson 12.1](12-1-logging-and-tracing-an-agent.md)), computing metrics ([Lesson 12.2](12-2-metrics-that-matter-for-agents.md)), the backends that read these spans ([Lesson 12.4](12-4-tools-langsmith-langfuse-deepeval-and-arize-phoenix.md)), or the Model Context Protocol and Agent2Agent conventions that live beside them in the same repository.
**Builds on:** Lesson 12.1 (the three span types and the opt-in content switch) and AI Engineering L52 (traces and spans, distributed tracing). That lesson taught why spans share a trace; this one is the dictionary every tool agrees on.

## 1 · The idea

**A convention is a shared spelling.** OpenTelemetry is the open standard for traces, metrics and logs. Its **semantic conventions** say what to call things: a span that calls a model is named one way, the token count is stored under one key, the provider under another. Any tool that knows the spelling can draw your trace, count your tokens and group by model without a custom adapter. That is the entire value, and it is why Dispatch's spans use these names instead of inventing its own.

**Where it stands.** As of December 2026 the GenAI conventions live in their own repository, `open-telemetry/semantic-conventions-genai`, split out from the main conventions repository. Their status is **Development**: the root page and the span pages say so (checked 2026-12-19). In practice, names can still change and tools support different versions. Pin the attribute names you use in one file, write the date you read the spec in your [trace schema](../../kit/trace-schema.md), and expect to migrate once.

**The span names.** Each span type has a fixed name pattern, and the names are how a backend recognises what it is looking at.

| Span | Name | Kind | Operation (`gen_ai.operation.name`) |
|---|---|---|---|
| A model call | `{operation} {model}`, for example `chat claude-sonnet-5-5` (just `{operation}` if there is no model) | CLIENT | `chat`, `generate_content`, `text_completion`, `embeddings` |
| A tool call | `execute_tool {tool name}` | INTERNAL | `execute_tool` |
| An agent run, in process | `invoke_agent {agent name}` | INTERNAL | `invoke_agent` |
| A workflow or fixed pipeline | `invoke_workflow {name}` | INTERNAL | `invoke_workflow` |
| Creating an agent on a remote service | `create_agent {agent name}` | CLIENT | `create_agent` |

The facts file lists more operations (`plan`, `retrieval`, memory operations and others; checked 2026-12-14), and the course's Check it card below warns, but does not fail, on an operation outside the well-known list. The choice between `invoke_agent` and `invoke_workflow` follows who controls the flow: when a model decides the next step, it is an agent; when your code fixes the steps, it is a workflow. This is the same split as Lesson 2.3.

**The attribute names.** Required on a model span: `gen_ai.operation.name` and `gen_ai.provider.name`. The request model, `gen_ai.request.model`, is conditionally required; `gen_ai.response.model` and the token counts `gen_ai.usage.input_tokens` and `gen_ai.usage.output_tokens` are recommended. A tool span needs `gen_ai.tool.name`, and may carry `gen_ai.tool.call.id`, `gen_ai.tool.type` and a description. An agent span uses `gen_ai.agent.name`. `gen_ai.conversation.id` ties spans of one conversation across several runs. Your own facts go in your own namespace: Dispatch's `dispatch.stop` and `dispatch.turns` are not part of the conventions and no backend will understand them, but none will be confused by them either.

One warning from the conventions applies directly to Lesson 12.2: agent spans and model spans can report the same tokens, so a sum over all spans counts them twice. Filter by operation name.

**Content is opt-in, in three patterns.** Instructions, messages and tool arguments are "considered sensitive and are often large in size", and the conventions say instrumentation "SHOULD NOT capture them by default" but should offer an opt-in (checked 2026-12-19). They describe three ways to run: record nothing (the default); record on the spans with `gen_ai.system_instructions`, `gen_ai.input.messages`, `gen_ai.output.messages`, `gen_ai.tool.call.arguments` and `gen_ai.tool.call.result`, which suits pre-production; or store content outside the trace and put only a reference on the span, which the conventions recommend "in production environments where telemetry volume is a concern" (checked 2026-12-19). The course adds its own point: an external store can also have its own access rules and retention, which a span file cannot. If the option is an environment variable, it must be named `OTEL_INSTRUMENTATION_GENAI_CAPTURE_CONTENT`, with the values `NO_CONTENT` (the default), `SPAN_ONLY`, `EVENT_ONLY` and `SPAN_AND_EVENT`.

**Events versus attributes.** The same content can be sent as span attributes or as separate **events** (timestamped records attached to a trace), depending on that setting. The conventions define events such as `gen_ai.client.inference.operation.details`, which carries the request details including the chat history, and exception events for failed calls. Spans-only is simplest and keeps content next to the step it belongs to. Events let you ship content through a different pipeline or drop it first. The message attributes also have a rule that surprises people: they are structured values (maps and arrays), and the conventions say instrumentation "SHOULD NOT serialize these values to JSON strings". If your backend shows a long escaped string, something serialized it. Dispatch's `{role, content, tool_calls}` message is a simplification of the conventions' schema, which splits a message into typed parts; it keeps the structured-value rule, not the full shape.

**Dispatch's file is shaped like a span, not an OTLP message.** The JSONL from Lesson 12.1 uses the OpenTelemetry names (`trace_id`, `span_id`, `parent_span_id`, `start_time_unix_nano`, attributes). It is a flat teaching format any script can read. The wire format that backends accept is OTLP, sent over HTTP or gRPC, and an OpenTelemetry SDK builds it for you. Moving Dispatch to a real SDK changes where spans are *emitted*, not what they are called. That is the point of a convention.

## 2 · Why it matters

- **A swap is a config change.** Spans in the shared spelling can go to any backend that reads it. Spans in a private spelling need a converter per tool, and the converter is the part nobody maintains.
- **Names are the contract between teams.** If one team's tool span is `tool.run` and another's is `execute_tool`, the cost dashboard shows half the agents. A written naming rule, with a check, prevents that.
- **A Development status is a planning fact.** You can use the conventions today, but budget for a rename. A single pinned file of names turns a migration into a one-hour change.
- **The content switch is a legal question.** Whether prompts may sit in a trace store is for your privacy and security people to decide, not the person debugging. The convention gives you the vocabulary to ask: spans, events, external storage, or nothing.

## 3 · In Dispatch

Dispatch v10's `dispatch/tracing.py` already uses these names: `invoke_agent Dispatch`, `chat {model}`, `execute_tool {tool}`, `gen_ai.provider.name`, the usage attributes, and the opt-in content attributes. This lesson adds no code to it. It adds a validator: the browser Check it card runs the same rules as the course's span validator on a trace you write by hand. The local check from Lesson 12.1 verifies your tracer; this card verifies you can read and write the format.

## 4 · Try it

The Check it card in this lesson runs in your browser; this part runs on your computer.

1. Print your Dispatch trace from Lesson 12.1 and read three spans: the root, a `chat` span and a tool span.

```bash
cd ~/dispatch
python3 -c "
import json
for l in open('trace.jsonl'):
    s = json.loads(l); print(s['name'], '|', s['kind'], '|', sorted(s['attributes']))
"
```

2. For each attribute key, say whether it comes from the conventions or from Dispatch (`dispatch.*`). Which attributes would a backend not understand?
3. Open the Check it card below. Write a short trace of your own by hand: one `invoke_agent` root, one `chat` span and one `execute_tool` span, both children of the root, with no content attributes. Run the check. Then add `gen_ai.input.messages` to the chat span and run it again.

**What you should see:** (1) three names: `invoke_agent Dispatch`, `chat claude-sonnet-5-5` and `execute_tool lookup_ticket`, with kinds INTERNAL, CLIENT and INTERNAL. (2) Only `dispatch.stop` and `dispatch.turns` are Dispatch's own; every other key starts with `gen_ai.` or is `error.type`. A backend ignores the two `dispatch.*` keys, or shows them as plain custom attributes. (3) The first run passes with "3 spans in one tree". With `gen_ai.input.messages` added, the card reports that message content is recorded but capture should be off by default.

## 5 · Check yourself

1. How is a model-call span named, and what is its kind? **`{operation} {model}`, such as `chat claude-sonnet-5-5`, and kind CLIENT.**
2. When is a run an `invoke_workflow` and not an `invoke_agent`? **When your code fixes the steps; it is an agent when a model decides the next step.**
3. What is the status of the GenAI conventions as of December 2026, and what follows for you? **Development: names can change, so pin the ones you use in one file and plan one migration.**
4. Name the three ways the conventions describe for handling content. **Record nothing (the default), record on the spans, or store content externally and record references.**
5. Why do `dispatch.stop` and `dispatch.turns` live in their own namespace? **They are not part of the conventions; a private prefix avoids clashing with, or being misread as, a `gen_ai.*` attribute.**

## 6 · Use it at work

Take the spans your agent writes today, or would write, and list each name and attribute next to its convention name. Mark every row **decided** (same as the convention), **guess (?)** (close) or **open** (private, needs a reason), and write the date you read the spec. Record it in the span table of the [trace schema](../../kit/trace-schema.md) and a line in section 12 of your [harness document](../../kit/harness-document.md). If you have no agent yet, fill it for Dispatch.

<details>

<summary>Sources and further reading</summary>

- OpenTelemetry, GenAI semantic conventions (root page, "Capturing instructions, inputs, and outputs"): https://github.com/open-telemetry/semantic-conventions-genai/blob/main/docs/README.md (status Development; opt-in content; `OTEL_INSTRUMENTATION_GENAI_CAPTURE_CONTENT` and its four values; message attributes as structured values; token aggregation warning; checked 2026-12-19).
- OpenTelemetry, client inference and execute tool pages: https://github.com/open-telemetry/semantic-conventions-genai/blob/main/docs/gen-ai/client-inference.md and https://github.com/open-telemetry/semantic-conventions-genai/blob/main/docs/gen-ai/execute-tool.md (events and spans, Development; checked 2026-12-19).
- Span names, kinds and the list of well-known operations: `docs/facts/2026-12-14-oss-observability-terms.md`, section B1 (checked 2026-12-14); the move of the conventions to their own repository is recorded there too.
- OpenTelemetry docs entry point: https://opentelemetry.io/docs/specs/semconv/gen-ai/ (says the page has moved; checked 2026-12-14).
- roadmap.sh, AI Agents roadmap: node name "Observability" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

What's the name of a span that calls a model? And where does the token count go? If every team answers differently, every tool needs a translator. A semantic convention is a shared spelling, so you don't need one.

OpenTelemetry is the open standard for traces. Its generative AI conventions say: a model call is named with the operation and the model, like chat, then the model name. A tool call is execute tool, then the tool's name. A run of an agent is invoke agent, then the agent's name. Each span carries an operation name attribute, and a provider name. Model spans carry the model and the token counts under fixed keys.

[ pause ]

Honest status, as of December 2026: these conventions are still in development. They've moved to their own repository. Names can change. So you pin the ones you use in a single file, you write down the date you read the spec, and you plan on one migration.

Now the content. Prompts, messages, tool arguments. The convention says: don't capture them by default, and give users an opt-in. It describes three ways to run. Record nothing. Record content on the spans. Or store the content somewhere else, with its own access rules, and put only a reference on the span. That third one is the pattern the spec recommends for production, where telemetry volume is a concern. Our own addition: it also lets you give the content its own access rules.

[ pause ]

The same content can travel as attributes on the span, or as separate events. A setting decides which. And one detail catches people out: message content is meant to be a structured value, a map or a list, not a string of JSON. If your backend shows a wall of escaped quotes, something serialised it.

One more trap, from the metrics lesson. Agent spans and model spans can report the same tokens. Sum over everything, and you count them twice. Filter by operation.

Dispatch's file is shaped like these spans, but it isn't the wire format. Backends accept OTLP, and an SDK builds that for you. Moving to an SDK changes where spans are sent, not what they're called. That's the point of a convention.

In the Check it card, you write a small trace by hand: a root, a model call, a tool call, no content. Then you add a prompt to a span and watch the card tell you why that's off by default.

Next: the tools that read these traces.

</details>
