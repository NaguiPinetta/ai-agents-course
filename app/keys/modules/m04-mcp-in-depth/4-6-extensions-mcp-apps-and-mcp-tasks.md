# Key points · 4.6 Extensions: MCP Apps and MCP Tasks

## What this lesson covers
at: how MCP extensions are named, negotiated and staged
How extensions are named, negotiated and staged in 2026-07-28, MCP Apps (an interface in a sandboxed frame), MCP Tasks (a durable handle polled until done), and their cost to the host.

## Extensions
at: makes extensions an official part of MCP
Identifiers are `{vendor-prefix}/{name}`. Clients list extensions in `clientCapabilities`, servers in `server/discover`; a one-sided extension falls back to core or is refused. MCP Apps is Stable, Tasks Beta.

## MCP Apps
at: Some answers are better clicked than read
A tool points to a `ui://` resource through `_meta.ui.resourceUri`. The host renders it in a sandboxed iframe and talks to it over `postMessage` with `ui/` methods.

## How an app runs
at: Because the tool declares its resource up front
The host can preload the resource, then passes input and result to the app, which may ask the host to call tools. CSP and permissions live in the resource's `_meta.ui`.

## What an app costs the host
at: A host that renders apps runs third-party HTML.
The sandbox isolates the page and the host limits which tools it may call. What the app sends back is as untrusted as any tool result.

## Tasks
at: The client polls
A long call returns `resultType: "task"` with a `taskId`. Poll `tasks/get` every `pollIntervalMs` until `completed`, `failed` or `cancelled`; answer `input_required` with `tasks/update`. Store task ids durably.

## What changed since 2025
at: Tasks first appeared as an experimental part of the core spec
Experimental in core in 2025-11-25, an extension in 2026-07-28: blocking `tasks/result` replaced by polling, `tasks/update` added, `tasks/list` removed.

## Why it matters
at: A handle survives dropped connections
Tasks stop long work from timing out, apps let people pick instead of typing, each extension is a new surface to review, and stages tell you what to depend on.

## In Dispatch
at: Dispatch's server declares no extensions
No code changes. A future `export_tickets` would be a task; a `show_queue` would be an app.
