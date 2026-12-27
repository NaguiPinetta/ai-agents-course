# Module 12 · Observability

A run you cannot read is a run you cannot fix. This module gives Dispatch traces in the OpenTelemetry GenAI shape,
with content off by default, then turns those traces into the numbers a lead needs, chooses a tool to read them in,
and uses them to find the one step where a run went wrong.

| | Page | Time |
|---|---|---|
| 12.1 | [Logging and tracing an agent](12-1-logging-and-tracing-an-agent.md) | 30 min |
| 12.2 | [Metrics that matter for agents](12-2-metrics-that-matter-for-agents.md) | 25 min |
| 12.3 | [OpenTelemetry GenAI conventions](12-3-opentelemetry-genai-conventions.md) | 25 min |
| 12.4 | [Tools: LangSmith, Langfuse, DeepEval and Arize Phoenix](12-4-tools-langsmith-langfuse-deepeval-and-arize-phoenix.md) | 25 min |
| 12.5 | [Debugging from a trace](12-5-debugging-from-a-trace.md) | 25 min |

**Builds on:** AI Engineering L27 (observability and logging: logs vs traces, metrics) and L52 (monitoring AI in
production: traces and spans, AI vital signs). Lesson 10.5's one-span-per-agent trace is generalised here.
**Dispatch after this module:** v10, a tracer that writes one OpenTelemetry-shaped trace per run as JSONL, with
content off unless you switch it on.
**Adds to the kit:** the [trace schema](../../kit/trace-schema.md).

## Milestone: use it at work

- **At work you can now:** open one run of an agent as a tree of model calls and tool calls, count what matters
  across many runs, and say which step went wrong and why.
- **Tool:** [Trace schema](../../kit/trace-schema.md), kept next to the agent's code.
- **Harness document section:** 12, the span names and attributes, the content rules, the metrics, the backend and
  the debug routine.
- **Done when:**
  - [ ] one run produces one trace with a single root, and model and tool calls are its children;
  - [ ] prompts, tool arguments and error texts are not recorded unless someone switched that on, on purpose;
  - [ ] completion rate, turns, cost, tool error rate and p95 latency are computed from spans, not from a dashboard
        nobody can explain;
  - [ ] the choice of backend has a date, a licence check and a plan for swapping it;
  - [ ] a teammate found the failing step of one recorded run using only the trace.
- **Local check:** `python -m check 12.1` runs two cassettes through your tracer and verifies the JSONL file: one
  root, a `chat` and an `execute_tool` span per call, token counts from the model's usage, an ERROR span for a
  failing tool, timing, and that content is recorded only when asked.
