# Module 4 · MCP in depth

You read and write the Model Context Protocol at the wire, as revision 2026-07-28 defines it: stateless requests,
discovery, primitives, multi round-trip requests, both transports, OAuth 2.1, and the Apps and Tasks extensions.
Then you build Dispatch's own MCP server with the standard library, ship it two ways, and secure it.

| | Page | Time |
|---|---|---|
| 4.1 | [The 2026 protocol: hosts, clients, servers, stateless requests and discovery](4-1-the-2026-protocol-hosts-clients-servers-stateless-requests-and-discovery.md) | 25 min |
| 4.2 | [Server primitives, client features and multi round-trip requests](4-2-server-primitives-client-features-and-multi-round-trip-requests.md) | 25 min |
| 4.3 | [Transports: stdio and Streamable HTTP](4-3-transports-stdio-and-streamable-http.md) | 25 min |
| 4.4 | [Creating MCP servers: local desktop bundles and remote servers](4-4-creating-mcp-servers-local-desktop-bundles-and-remote-servers.md) | 40 min |
| 4.5 | [Authorization with OAuth 2.1](4-5-authorization-with-oauth-2-1.md) | 25 min |
| 4.6 | [Extensions: MCP Apps and MCP Tasks](4-6-extensions-mcp-apps-and-mcp-tasks.md) | 25 min |
| 4.7 | [Managing tool overload, and MCP security](4-7-managing-tool-overload-and-mcp-security.md) | 25 min |

**Builds on:** AI Engineering L71 Building an MCP Server; L72 MCP Clients and Hosts; lab-13.
**Dispatch after this module:** v2, the read-only ticket tools (`lookup_ticket`, `search_docs`) served by a stdio
MCP server, `dispatch/mcp_server.py`; `send_reply` stays in the harness behind approval.
**Adds to the kit:** the [MCP server checklist](../../kit/mcp-server-checklist.md).

## Milestone: use it at work

- **At work you can now:** write, package and publish an MCP server that follows revision 2026-07-28, and review
  someone else's server for protocol bugs and the named MCP attacks.
- **Tool:** [MCP server checklist](../../kit/mcp-server-checklist.md), one copy per server, next to its code.
- **Harness document section:** 4, the servers the agent uses, their transport, revision, auth, extensions and
  pinned tool definitions.
- **Done when:**
  - [ ] every server the agent uses is listed with its transport, protocol revision and owner;
  - [ ] every server you own answers `server/discover`, checks `_meta` and passes a no-model test like `python -m check 4.4`;
  - [ ] every remote server checks token audience and scopes, and never forwards a token;
  - [ ] approved tool definitions are pinned, and a changed or new tool is blocked until reviewed.
- **Local check:** `python -m check 4.4` starts your server as a subprocess and verifies discovery, the tool list,
  tool results and tool errors, and the JSON-RPC errors for a missing `_meta`, an old version, an unknown tool,
  bad JSON and an unknown method.
