# Key points · 4.2 Server primitives, client features and multi round-trip requests

## What this lesson covers
at: the messages behind tools, resources and prompts
The methods behind tools, resources and prompts, what annotations promise, the two kinds of tool error, which client features remain in 2026-07-28, and multi round-trip requests.

## Three primitives, six methods
at: A server offers up to three kinds of thing
Tools (`tools/list`, `tools/call`), resources (`resources/list`, `resources/templates/list`, `resources/read`) and prompts (`prompts/list`, `prompts/get`). Lists carry cache hints and a stable order; a missing resource is `-32602`.

## Annotations are hints
at: An MCP tool definition has two required fields
A tool needs `name` and `inputSchema`. Annotations default to the cautious answer (not read-only, destructive, not idempotent, open-world) and are untrusted unless the server is: never let them skip approval.

## Two kinds of error
at: A call can fail in two ways
A **protocol error** (unknown tool, broken params) is a JSON-RPC error. A **tool execution error** is a result with `isError: true` and text the model can act on.

## Client features
at: A server sometimes needs something only the client has
Elicitation (form or URL mode) is the only active client feature. Sampling, roots and logging are deprecated: call your provider, pass folders as parameters, log to stderr or OpenTelemetry.

## Multi round-trip requests
at: In 2025 a server asked for input by sending
The server answers `input_required` with `inputRequests` and an opaque `requestState`. The client retries the same call with a new id, `inputResponses` and the exact `requestState`, which the server must treat as attacker-controlled.

## Why it matters
at: Annotations are not a permission system.
Approvals come from the host's own list, the right error kind lets the model recover, older servers may still use deprecated features, and input no longer needs a held connection.

## In Dispatch
at: offers two tools, both read-only
Dispatch's two read-only tools get `readOnlyHint: true` and report a missing ticket as `isError`. `send_reply` stays in the harness; a `close_ticket` tool would confirm by elicitation.
