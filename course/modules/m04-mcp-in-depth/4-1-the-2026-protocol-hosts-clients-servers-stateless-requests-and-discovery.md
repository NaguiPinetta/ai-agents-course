# Lesson 4.1 · The 2026 protocol: hosts, clients, servers, stateless requests and discovery

**Covers:** what one MCP request carries on the wire in spec revision 2026-07-28, why there is no handshake or session any more, how a client discovers a server and agrees on a version, and how a modern client tells a modern server from a legacy one. **Does not cover:** what a server offers (tools, resources, prompts) and how it asks the client for input ([Lesson 4.2](4-2-server-primitives-client-features-and-multi-round-trip-requests.md)), the byte-level transports ([Lesson 4.3](4-3-transports-stdio-and-streamable-http.md)), or authorization ([Lesson 4.5](4-5-authorization-with-oauth-2-1.md)).
**Builds on:** AI Engineering L71 and L72 (the three roles, an SDK client that lists and calls tools, consent in the host). There an SDK hid the wire. Here you read and write the messages yourself.

## 1 · The idea

**Three roles, one wire.** A **host** is the application the user runs: your agent, an IDE, a chat app. Inside it, one **client** per connected server holds the conversation with that server. A **server** is a program that offers capabilities. As of December 2026, the current revision of the Model Context Protocol is 2026-07-28, and its messages are JSON-RPC 2.0. Traffic has a direction: the client sends requests and the server answers. In the spec's words, "servers do not initiate JSON-RPC requests and clients do not send JSON-RPC responses". When a server needs something from the client, it says so inside a result ([Lesson 4.2](4-2-server-primitives-client-features-and-multi-round-trip-requests.md)).

**Every request stands alone.** Here is a complete request to list a server's tools:

```json
{"jsonrpc": "2.0", "id": 7, "method": "tools/list",
 "params": {"_meta": {
   "io.modelcontextprotocol/protocolVersion": "2026-07-28",
   "io.modelcontextprotocol/clientCapabilities": {"elicitation": {}},
   "io.modelcontextprotocol/clientInfo": {"name": "dispatch", "version": "0.4.0"}}}}
```

The `_meta` object is the whole agreement between client and server: which protocol version this request speaks, which client features it supports, and (optionally) who is asking. The first two keys are required on every request. A request that lacks one is malformed, and the server must reject it with JSON-RPC error `-32602` (Invalid params). The server must not remember any of it from an earlier request, even one on the same connection. An open stdio process "is not a conversation or session". If a server needs state across calls, a shopping cart or an open transaction, it returns an explicit handle from one tool and takes it as an argument on the next.

**Every result says what it is.** A response carries the same `id` and either `error` (`code`, `message`, optional `data`) or `result`. Every result now has a `resultType`: `"complete"` for a final answer, `"input_required"` when the server needs more input first. A notification is a message with no `id`, and nobody answers it.

**What changed since 2025.** You will meet servers written for earlier revisions, so know the differences:

| | 2025-11-25 and earlier ("legacy") | 2026-07-28 ("modern") |
|---|---|---|
| Starting | `initialize` handshake, then `notifications/initialized` | none: each request carries its version and capabilities |
| State | `Mcp-Session-Id` session on HTTP | no protocol sessions; handles in tool arguments |
| Server asks the client | server-sent requests (sampling, roots, elicitation) | input requests inside a result, then a client retry |
| Results | no `resultType` | `resultType` required |
| Other | `ping`, `logging/setLevel` | removed; log level per request in `_meta` |

**Discovery.** Every modern server must implement `server/discover`. Its request carries only `_meta`. Its result tells the client everything it needs up front:

```json
{"jsonrpc": "2.0", "id": 1, "result": {
  "resultType": "complete",
  "supportedVersions": ["2026-07-28"],
  "capabilities": {"tools": {}},
  "instructions": "Read-only access to support tickets and docs.",
  "_meta": {"io.modelcontextprotocol/serverInfo": {"name": "dispatch-tickets", "version": "0.4.0"}},
  "ttlMs": 60000, "cacheScope": "public"}}
```

`ttlMs` and `cacheScope` are caching hints. They are required on discover and list results: the client may reuse this answer for 60 seconds, and `"public"` allows shared caches. Calling `server/discover` is optional for a client. It can send any request straight away and handle a version error.

**Version mismatch.** If a request asks for a version the server does not implement, the answer is `UnsupportedProtocolVersionError`:

```json
{"jsonrpc": "2.0", "id": 7, "error": {"code": -32022, "message": "Unsupported protocol version",
  "data": {"supported": ["2026-07-28"], "requested": "2027-01-01"}}}
```

The client should retry with a version from `supported`. Codes `-32020` to `-32099` are reserved for the spec; the three defined in this revision are `-32020` (header mismatch), `-32021` (missing client capability) and `-32022`.

**Meeting older servers.** A legacy server expects `initialize` first and does not know `server/discover`. A client that speaks both eras sends `server/discover` as a probe. A `DiscoverResult` means modern. A `-32022` error also means modern: retry with a shared version. Any other error, or silence, means legacy, so fall back to `initialize`. The spec forbids keying the fallback to one error code, because legacy servers answer unknown requests with many codes, or not at all. A server can also be dual-era: it answers `initialize` with legacy behaviour and per-request `_meta` with modern behaviour.

<!-- diagram: a dual-era client probing three servers: DiscoverResult (modern), -32022 then retry, other error then initialize -->

## 2 · Why it matters

- **Stateless servers scale like web services.** Any server instance can answer any request, so a remote server sits behind a plain load balancer with no sticky sessions.
- **Bugs move from timing to content.** With no handshake there is no "called before initialized" class of error. Every failure is a property of one request you can log and replay.
- **You will run mixed fleets for a while.** Servers built on 2025 SDKs keep working only if your client probes and falls back. Knowing the probe rules is how you read a "server not initialized" error in a log.
- **Discovery is cheap and cacheable.** One `server/discover` gives you versions, capabilities and instructions, with a TTL that says how long to trust it.

## 3 · In Dispatch

Nothing in Dispatch changes in this lesson. In [Lesson 4.4](4-4-creating-mcp-servers-local-desktop-bundles-and-remote-servers.md) you write `dispatch/mcp_server.py`, a stdio server that serves `lookup_ticket` and `search_docs`, and its first job is this lesson's rules: check `_meta` on every request, answer `server/discover`, and refuse unknown versions with `-32022`. The Code cards here write those rules in isolation first. By the end of the module, Dispatch reaches v2: its read-only ticket tools served over MCP.

## 4 · Try it

The Code cards in this lesson run in your browser, and they are this lesson's check. This part runs on your computer and takes about 10 minutes.

1. In your Dispatch copy, create `requests.jsonl` with three lines, each a complete request: `server/discover`, `tools/list`, and `tools/call` for `lookup_ticket` with `ticket_id` T-1042. Give each its own `id` and the full `_meta`.
2. Check that every line parses on its own:

```bash
cd ~/dispatch
python3 -c "import json; [json.loads(l) for l in open('requests.jsonl')]; print('ok')"
```

3. Copy line 2 and remove `clientCapabilities` from it. Write next to it, as a comment in your notes, the error a 2026-07-28 server must return.

**What you should see:** (1) Three lines, none with a line break inside a message: stdio requires that. (2) `ok`. (3) Error `-32602`, because both `protocolVersion` and `clientCapabilities` are required. Keep `requests.jsonl`: you will pipe it into your server in Lesson 4.4.

## 5 · Check yourself

1. Which two `_meta` keys must every 2026-07-28 request carry? **`io.modelcontextprotocol/protocolVersion` and `io.modelcontextprotocol/clientCapabilities`.**
2. A request asks for version 2027-01-01, which the server does not implement. What does it answer? **Error `-32022` (UnsupportedProtocolVersionError), with `data.supported` and `data.requested`.**
3. Your dual-era client probes with `server/discover` and gets error `-32601`. Modern or legacy? **Legacy: any error other than a recognised modern one means fall back to `initialize`.**
4. Where does a stateless server keep a shopping cart between two tool calls? **Behind an explicit handle that one tool returns and the next takes as an argument.**
5. What do `ttlMs` and `cacheScope` on a discover result tell the client? **How long it may reuse the answer, and whether shared caches may store it.**

## 6 · Use it at work

List the MCP servers your agent at work connects to, or will. For each one, find out which protocol revision it speaks and whether your client handles both eras. Write the answers in section 4 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open. If you have no agent yet, fill it for Dispatch.

<details>

<summary>Sources and further reading</summary>

- MCP specification 2026-07-28, overview and basic protocol: https://modelcontextprotocol.io/specification/latest and https://modelcontextprotocol.io/specification/2026-07-28/basic/index.md (roles, JSON-RPC, `_meta` keys, `-32602` for missing fields, statelessness, `resultType`, error code ranges; checked 2026-12-18).
- Changelog for 2026-07-28: https://modelcontextprotocol.io/specification/latest/changelog (handshake and sessions removed, `server/discover`, `resultType`, `ping` and `logging/setLevel` removed; checked 2026-12-14).
- Discovery: https://modelcontextprotocol.io/specification/2026-07-28/server/discover.md; caching: https://modelcontextprotocol.io/specification/2026-07-28/server/utilities/caching.md (checked 2026-12-18).
- Versioning and compatibility, and the stdio probe: https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning.md and https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/stdio.md (`-32022`, modern, legacy and dual-era; checked 2026-12-18).
- Transports overview (one-way message flow quote): https://modelcontextprotocol.io/specification/2026-07-28/basic/transports.md (checked 2026-12-14).
- roadmap.sh, AI Agents roadmap: node names "MCP hosts", "MCP clients" and "MCP servers" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

If you used MCP in 2025, the first thing you did was a handshake. Initialize, agree on a version, then start talking. In the revision that is current as of December 2026, dated July 28th 2026, that handshake is gone.

Let's look at one request. It's JSON-RPC: a version, an id, a method, say tools slash list, and params. Inside params there's an object called underscore meta. It says which protocol version this request speaks, which client features it supports, and, optionally, who's asking. Every request carries that. Every single one.

Why? Because the server is no longer allowed to remember. Not the version, not the capabilities, not who you are. Each request stands alone. Leave out the version or the capabilities and the server answers with an error, minus thirty-two six-oh-two, invalid params.

[ pause ]

That sounds like a lot of repetition. Here's what it buys you. Any server instance can answer any request. A remote server sits behind an ordinary load balancer. No sticky sessions. And if a request fails, the failure lives in that request. You can log it and replay it.

What if a server needs state? A cart, an open transaction? It hands back an explicit handle from one tool, and the model passes it into the next. The state has a name you can see.

[ pause ]

Every result now says what kind of result it is. Complete means final. Input required means the server needs something from you first. We'll do that one in the next lesson.

So how does a client learn what a server can do? It sends server slash discover. The answer lists the versions the server supports, its capabilities, some instructions for the model, and two caching hints: how long the answer stays fresh, and whether shared caches may keep it.

Discovery is optional, though. A client can just send its request. If the server doesn't speak that version, it answers minus thirty-two oh twenty-two, unsupported protocol version, and lists the versions it does support. The client picks one and tries again.

[ pause ]

Now the messy part. Not every server you meet will be modern. Servers built on older SDKs still expect the handshake. So a client that speaks both sends discover first, as a probe. A real discover result: modern. A version error: still modern, just retry. Any other error, or no answer at all: that's a legacy server, so fall back to initialize. And don't key that decision to one error code. Old servers answer in many different ways.

In the Code cards you'll write both sides of this: a server dispatcher that checks every request, and a client that classifies a probe. Then in lesson four point four, those rules become the heart of Dispatch's own MCP server.

Next: what a server actually offers, and how it can ask you for input without ever sending you a request.

</details>
