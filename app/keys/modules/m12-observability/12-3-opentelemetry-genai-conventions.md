# Key points · 12.3 OpenTelemetry GenAI conventions

## What this lesson covers
at: what the OpenTelemetry GenAI semantic conventions fix
Span names, operation names, attribute names and kinds; their status as of December 2026; opt-in content; events versus attributes; how Dispatch's JSONL relates to OTLP.

## A shared spelling
at: A convention is a shared spelling.
Any tool that knows the names can draw your trace, count tokens and group by model with no adapter. As of December 2026 the status is **Development**: pin the names you use in one file and plan one migration.

## Span names
at: Each span type has a fixed name pattern
Model call `{operation} {model}` (CLIENT); tool `execute_tool {tool}` (INTERNAL); run `invoke_agent {agent}`; fixed pipeline `invoke_workflow {name}`; remote `create_agent {agent}` (CLIENT).

## Agent or workflow
at: The facts file lists more operations
`invoke_agent` when a model decides the next step; `invoke_workflow` when your code fixes the steps. The course card warns on an operation outside the well-known list.

## Attribute names
at: Your own facts go in your own namespace
Model spans need `gen_ai.operation.name` and `gen_ai.provider.name`, plus model and token counts; tool spans need `gen_ai.tool.name`. Custom keys use a private prefix such as `dispatch.*`.

## Content is opt-in
at: Content is opt-in, in three patterns.
Record nothing (default); record on spans; or store content outside the trace and keep a reference, which is recommended for production where telemetry volume is a concern. The env var is `OTEL_INSTRUMENTATION_GENAI_CAPTURE_CONTENT`.

## Events and attributes
at: The same content can be sent as span attributes or as separate
A setting picks spans, events, both or neither. Message content is structured data, not a JSON string. An escaped wall of text means something serialized it.

## Dispatch's file
at: Dispatch's file is shaped like a span, not an OTLP message.
The JSONL uses the OpenTelemetry names; backends take OTLP, which an SDK builds. Moving to an SDK changes where spans are sent, not their names.

## Why it matters
at: Names are the contract between teams.
A swap becomes a config change; a Development status means budgeting for a rename; the content switch is a privacy decision.

## In Dispatch
at: This lesson adds no code to it.
Dispatch v10 already uses these names. The Check it card validates a trace you write by hand.
