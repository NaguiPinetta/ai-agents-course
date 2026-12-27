# Trace schema

It answers: **what does one run of this agent write down, in which shape, with what kept out, and who can read it?**
Module 12 builds it, one lesson at a time. Keep it next to the agent's code (for example `docs/trace-schema.md`) and
link it from section 12 of your [harness document](harness-document.md) (Observability). It extends the AI Engineering
kit's monitoring plan (the logs, metrics and traces it asked you to list): that plan said what to watch; this schema
fixes the span names, attributes, content rules and the metrics computed from them, so a run can be read, counted and
debugged the same way by every tool.

Vendor facts are as of December 2026. The OpenTelemetry GenAI conventions are still at status Development, so
write down the date you read them. Mark every answer **decided**, **guess (?)** or **open**, and put a name next to
every open item.

## 1 · Spans (Lessons 12.1 and 12.3)

| Span | Name | Parent | Required attributes | Kind | Decided, guess or open |
|---|---|---|---|---|---|
| One per run | `invoke_agent {agent}` | none | `gen_ai.operation.name`, `gen_ai.agent.name`, `gen_ai.provider.name` | | |
| One per model call | `chat {model}` | the run | operation, provider, request model, token counts | | |
| One per tool call | `execute_tool {tool}` | the run | operation, tool name | | |
| Your own spans (approvals, retries, compaction) | | | | | |

- Extra attributes of your own live in your own namespace (Dispatch uses `dispatch.*`), never inside `gen_ai.*`.
- Status: a span that worked leaves its status unset (`UNSET`), never `OK`; only a failure sets `ERROR`, with `error.type`. The status description (the exception message) is content: leave it out unless content is on.
- Version: set `gen_ai.agent.version` on the root span (Dispatch: `Tracer(..., agent_version=...)`) so a trace says which agent version produced it.
- Date the conventions were read, and where the pinned copy of the attribute list is kept:

## 2 · Content rules (Lesson 12.3)

| Content | Default | Who may switch it on, where, for how long | Where it lives when on | Decided, guess or open |
|---|---|---|---|---|
| Prompts and messages (`gen_ai.input.messages`, `gen_ai.output.messages`) | off | | | |
| Tool arguments and results | off | | | |
| Error texts | off | | | |
| Personal data in anything that stays on | | | | |

## 3 · Metrics (Lesson 12.2)

| Metric | How it is computed from spans | Window | Alert threshold | Owner | Decided, guess or open |
|---|---|---|---|---|---|
| Completion rate (not the same as task success) | | | | | |
| Turns per run | | | | | |
| Tokens and cost per run | | | | | |
| Tool error rate | | | | | |
| Approval rate | | | | | |
| p50 and p95 run latency (nearest rank) | | | | | |
| Stop-reason mix | | | | | |

## 4 · Backend (Lesson 12.4)

| Question | Answer | Decided, guess or open |
|---|---|---|
| Where do spans go (endpoint, protocol)? | | |
| Which tool reads them, and why that one? | | |
| Self-hosted or hosted; licence checked on (date) | | |
| Retention, and who may open a trace | | |
| What changes if we swap the backend? | | |

## 5 · Debug routine (Lesson 12.5)

| Failure shape | First sign in the trace | First question to ask | Decided, guess or open |
|---|---|---|---|
| A tool call with wrong arguments | | | |
| A loop that repeats | | | |
| Context that grows too fast | | | |
| A reply cut off or a limit stop | | | |

## Done when

- [ ] A run of the agent produces one trace with one root span, and every model and tool call is a child of it.
- [ ] Content is off by default, and the rule for switching it on is written down with a name next to it.
- [ ] Every metric in section 3 can be computed from the spans alone, and one was computed on real or recorded runs.
- [ ] The backend choice has a date, a licence check and a swap plan.
- [ ] A teammate used section 5 to find the failing step of one recorded bad run.
- [ ] Every open item has a name next to it.
