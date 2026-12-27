# MCP server checklist

It answers: **is this MCP server correct on the wire, safe to connect, and ready to ship?** Module 4 builds it,
one lesson at a time. Keep one copy per server you own or connect, next to the server's code (for example
`docs/mcp-server-checklist.md`), and link it from section 4 of your [harness document](harness-document.md) (MCP
in depth). It extends sections 1 (The register) and 2 (Servers and trust) of the AI Engineering kit's tool and MCP
register: the register lists servers and their trust level; this checklist adds the protocol revision, the wire
rules, packaging, authorization, extensions and pinned definitions for each one.

Facts are as of December 2026 (MCP revision 2026-07-28). Mark every answer **decided**, **guess (?)** or **open**,
and put a name next to every open item.

## 1 · Identity and protocol (Lessons 4.1 and 4.2)

| Question | Answer | Decided, guess or open |
|---|---|---|
| Server name and namespace (for example `io.github.your-org/tickets`) | | |
| Owner (person or team) | | |
| Protocol revisions it serves (modern, legacy, or both) | | |
| Capabilities declared in `server/discover` | | |
| Tools, with annotations (`readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint`) | | |
| Resources and prompts, if any | | |
| Client features it needs (elicitation; any deprecated sampling or roots?) | | |

## 2 · Wire rules (Lessons 4.1, 4.3 and 4.4)

- [ ] Rejects a request without `protocolVersion` or `clientCapabilities` in `_meta` with `-32602`.
- [ ] Answers an unsupported version with `-32022` and `data.supported`.
- [ ] Every result has `resultType`; discover and list results have `ttlMs` and `cacheScope`.
- [ ] Unknown tool: JSON-RPC error. Failing tool: result with `isError: true` and text the model can act on.
- [ ] Keeps no state per connection; cross-call state uses explicit handles, bound to the user.
- [ ] stdio: nothing but MCP messages on stdout, logs on stderr, exits when stdin closes.
- [ ] HTTP: one POST endpoint, checks `Origin`, requires `MCP-Protocol-Version`, `Mcp-Method` (and `Mcp-Name`), binds to `127.0.0.1` when local.
- [ ] Tested with no model (a script or `python -m check 4.4`), including bad JSON and an unknown method.

## 3 · Packaging and publishing (Lesson 4.4)

| Question | Answer | Decided, guess or open |
|---|---|---|
| Local bundle (`.mcpb`, manifest version) or package (registry type, identifier) | | |
| Secrets: declared as sensitive `user_config` or environment variables, never in files | | |
| Remote URL and transport (`streamable-http`; not the deprecated SSE) | | |
| `server.json` validated against the 2025-12-11 schema; registry namespace verified | | |

## 4 · Authorization (Lesson 4.5)

| Question | Answer | Decided, guess or open |
|---|---|---|
| Authorization server (who runs it) | | |
| Protected resource metadata URL | | |
| Scopes, and which tool needs which | | |
| How clients register (pre-registered, CIMD; DCR only for old servers) | | |

- [ ] Every request checks the token's audience and scopes; `401` and `403` carry `resource_metadata`.
- [ ] The server never accepts or forwards a token issued for another service.

## 5 · Extensions (Lesson 4.6)

| Extension | Used? Stage as of today | Fallback when the client lacks it | Decided, guess or open |
|---|---|---|---|
| MCP Apps (`io.modelcontextprotocol/ui`) | | | |
| Tasks (`io.modelcontextprotocol/tasks`) | | | |
| Other | | | |

## 6 · Overload and security (Lesson 4.7)

- [ ] Tool names are prefixed per server in the host; tools beyond the always-needed few are loaded on demand.
- [ ] Approved tool definitions are pinned by hash (description, input schema, annotations); this server's pins: ____
- [ ] A changed or new tool is blocked until a named person reviews it.
- [ ] Local install shows the full command before consent and runs in a sandbox (Module 8).
- [ ] Proxy servers: per-client consent, exact `redirect_uri` match, `state` checked.
- [ ] URLs from metadata are fetched over HTTPS only, with private address ranges blocked.

## Done when

- [ ] Sections 1 to 6 are filled for every server the agent uses, each answer marked.
- [ ] Every open item has a name and a date.
- [ ] The server passes a no-model test of every rule in section 2.
- [ ] A lead can read this page in 15 minutes and say whether the server may be connected.
