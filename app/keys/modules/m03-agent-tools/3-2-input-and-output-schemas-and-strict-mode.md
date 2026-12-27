# Key points · 3.2 Input and output schemas, and strict mode

## What this lesson covers
at: input schemas designed so a model cannot express an invalid call
Schemas that make invalid calls impossible, what to leave out of them, how **strict mode** differs per provider when you design, and **output schemas**.

## Two readers
at: The model reads it to fill in arguments.
The model fills arguments from the schema; the harness checks them against it before the tool runs. Design for both.

## Enums prevent invalid states
at: A free-text status invites
An `enum` limits the model to valid values, and a wrong one fails with the list of valid values. `additionalProperties: false` does the same for argument names.

## Schema habits
at: Flat beats deep.
Flat arguments, one meaning per argument, ids as strings with a stated format and example.

## Leave out what the harness knows
at: If the agent works for one customer account
Ids and scopes from the session, not from arguments: whatever the model fills, a prompt injection can fill too.

## Strict mode differs by provider
at: means the API tries strict and falls back
Anthropic strict tools allow optional arguments; OpenAI strict wants every field required and optional ones nullable; MCP has no strict flag.

## Generate the strict version
at: Converting a schema to OpenAI's strict profile is mechanical
Keep one source schema and generate the strict one in code, so the two never drift.

## Output schemas
at: An output schema describes what the tool returns.
MCP tools may declare `outputSchema`; results then carry matching `structuredContent` plus the same JSON as text.

## No output schema in the two APIs
at: function tool definitions have no output schema field
In your own harness, validate tool results in code and tests. Structured outputs shape the final answer, not tool results.

## Why it matters
at: Every free-text field is a parsing problem later.
Enums save later parsing, the schema is a permission boundary, generated variants do not drift, and output schemas make results testable.

## In Dispatch
at: and an optional argument for the first time
`update_ticket` brings an enum and Dispatch's first optional argument; the 3.3 check replays a model that invents a status.
