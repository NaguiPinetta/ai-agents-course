# Key points · 4.1 The 2026 protocol: hosts, clients, servers, stateless requests and discovery

## What this lesson covers
at: what one MCP request carries on the wire
What one MCP request carries in revision 2026-07-28, why the handshake and sessions are gone, how a client discovers a server and agrees on a version, and how it tells modern servers from legacy ones.

## Three roles, one wire
at: is the application the user runs
The **host** is the app the user runs; it holds one **client** per **server**. Messages are JSON-RPC 2.0, and only clients send requests: a server asks for things inside its results.

## Every request stands alone
at: object is the whole agreement between client and server
Each request's `_meta` carries `protocolVersion` and `clientCapabilities` (required) and `clientInfo`. Missing ones get `-32602`. The server remembers nothing between requests; cross-call state lives in explicit handles.

## What changed since 2025
at: You will meet servers written for earlier revisions
Legacy (2025-11-25 and earlier): `initialize` handshake, `Mcp-Session-Id`, server-sent requests, no `resultType`. Modern (2026-07-28): per-request `_meta`, no sessions, input requests inside results, `resultType` required.

## Discovery and version errors
at: are caching hints. They are required on discover and list results
`server/discover` returns supported versions, capabilities, instructions and cache hints (`ttlMs`, `cacheScope`). An unsupported version gets `-32022` with `data.supported`; the client retries with one of them.

## Meeting older servers
at: A legacy server expects
A dual-era client probes with `server/discover`. A result or `-32022` means modern; any other error or silence means legacy, so fall back to `initialize`. Never key the fallback to one error code.

## Why it matters
at: Any server instance can answer any request
Stateless servers scale behind plain load balancers, every failure belongs to one replayable request, and mixed fleets of 2025 and 2026 servers need the probe.

## In Dispatch
at: Nothing in Dispatch changes in this lesson.
Lesson 4.4's `dispatch/mcp_server.py` applies these rules first: check `_meta`, answer `server/discover`, refuse unknown versions. The Code cards practise them in isolation.
