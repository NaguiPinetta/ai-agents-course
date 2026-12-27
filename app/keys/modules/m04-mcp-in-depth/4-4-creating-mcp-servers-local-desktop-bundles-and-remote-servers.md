# Key points · 4.4 Creating MCP servers: local desktop bundles and remote servers

## What this lesson covers
at: the parts of a minimal MCP server written with no SDK
A minimal MCP server with no SDK, Dispatch's stdio server for its ticket tools, an MCPB desktop bundle, and a `server.json` for the MCP Registry.

## A server is a dispatcher
at: Strip away the SDK and an MCP server is a loop and a table.
A loop reads a line, answers it and flushes; a table maps methods to handlers. One-line JSON, `flush()` after each message, and exit when stdin closes.

## Mapping a tool
at: Dispatch already has its tools as Python objects
Serving Dispatch's tools is translation: `name`, `description`, camelCase `inputSchema`, `annotations`. A `ToolError` becomes `isError: true`; an unknown name is error `-32602`.

## Choosing an SDK
at: At work you will usually use an SDK
Before trusting an SDK, check which revision it speaks (and legacy support), whether it keeps per-connection state, and what it writes to stdout.

## Local: a desktop bundle
at: becomes the folder the bundle was unpacked to
An `.mcpb` is a zip with the server and `manifest.json` (v0.3): `manifest_version`, `name`, `version`, `description`, `author`, `server`. `${__dirname}` and sensitive `user_config` keep paths and secrets out of files.

## Remote: a server.json for the registry
at: A remote server is found, not installed.
The MCP Registry (preview) holds `server.json` metadata: namespaced `name`, short `description`, `version`, `packages` and `remotes`. `mcp-publisher` publishes; the registry verifies the namespace, not the URL.

## Why it matters
at: When a host rejects your server, you can read the failing message
Writing a server by hand makes SDKs readable, packaging decides who can use it, and registry metadata decides whether clients can run it.

## In Dispatch
at: the start of Dispatch v2
`dispatch/mcp_server.py` serves `lookup_ticket` and `search_docs`, not `send_reply`. Five TODOs; the check starts it as a subprocess, with no model and no network.
