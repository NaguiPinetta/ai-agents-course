# Lesson 4.4 · Creating MCP servers: local desktop bundles and remote servers

**Covers:** the parts of a minimal MCP server written with no SDK, Dispatch's own stdio server for its ticket tools, packaging a local server as an MCPB desktop bundle, and describing a server in a `server.json` for the MCP Registry. **Does not cover:** protecting a remote server with OAuth ([Lesson 4.5](4-5-authorization-with-oauth-2-1.md)), bundling servers inside a plugin ([Lesson 5.4](../m05-system-prompts-skills-and-plugins/5-4-plugins-bundling-skills-commands-hooks-and-servers.md)), or connecting ready-made servers to a coding agent, which the "Working with AI agents" course covers in its Module 10.
**Builds on:** AI Engineering L71 (a server built with an SDK, tested with a script and no model). Here you write the server with the standard library only, so you see every rule the SDK applies for you, and then ship it two ways.

## 1 · The idea

**A server is a dispatcher.** Strip away the SDK and an MCP server is a loop and a table. The loop reads one line, parses it, answers it and flushes. The table maps each method to a handler. Everything from [Lesson 4.1](4-1-the-2026-protocol-hosts-clients-servers-stateless-requests-and-discovery.md) sits between them: check `_meta`, refuse unknown versions, answer notifications with nothing.

```python
METHODS = {"server/discover": discover, "tools/list": list_tools, "tools/call": call_tool}

def main() -> None:
    for line in sys.stdin:                     # ends when the client closes stdin
        if not line.strip():
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            out = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}
        else:
            out = handle(msg)                  # None for a notification
        if out is not None:
            sys.stdout.write(json.dumps(out) + "\n")
            sys.stdout.flush()
```

Three details are easy to miss. `json.dumps` writes one line by default, which stdio requires. `flush()` matters, because a pipe buffers output and the client would wait forever. And the loop ends by itself when the client closes stdin, which is the polite shutdown from [Lesson 4.3](4-3-transports-stdio-and-streamable-http.md).

**Mapping a tool.** Dispatch already has its tools as Python objects with a name, a description and a JSON Schema. Serving them over MCP is a translation, not a rewrite. This is what your server will return in `tools/list` for one of them:

```json
{"name": "lookup_ticket",
 "description": "Look up one support ticket by its id. Use it before answering anything about a ticket. Returns the status, subject, customer and the customer's messages.",
 "inputSchema": {"type": "object", "properties": {"ticket_id": {"type": "string", "description": "Ticket id, for example T-1042"}},
                 "required": ["ticket_id"], "additionalProperties": false},
 "annotations": {"readOnlyHint": true, "openWorldHint": false}}
```

Note the camelCase `inputSchema`. As of December 2026, the Anthropic Messages API spells the same field `input_schema`, so a tool definition cannot be copied between the two unchanged. When the tool raises Dispatch's `ToolError`, the server returns that text with `isError: true`. When the name is not one of its tools, it returns JSON-RPC error `-32602`. That is the split from [Lesson 4.2](4-2-server-primitives-client-features-and-multi-round-trip-requests.md).

**By hand or with an SDK.** At work you will usually use an SDK, and it is worth knowing what you are trusting it with. Check three things before you pick one: which protocol revision it speaks and whether it can also serve legacy clients, whether it keeps any state per connection, and what it writes to stdout.

**Local: a desktop bundle.** A user should not have to install Python packages by hand to try your server. As of December 2026, an MCP Bundle (`.mcpb`) is a zip archive holding a local server and a `manifest.json` that tells the host how to start it. The `mcpb` command line tool writes the manifest (`mcpb init`) and builds the archive (`mcpb pack`). The manifest spec's current version is 0.3. Its required fields are `manifest_version`, `name`, `version`, `description`, `author` (with a `name`) and `server`, and `server` needs `type` (`node`, `python` or `binary`), `entry_point` and `mcp_config`:

```json
{"manifest_version": "0.3", "name": "dispatch-tickets", "version": "0.4.0",
 "description": "Read-only access to support tickets and the team docs.",
 "author": {"name": "Your Team"},
 "server": {"type": "python", "entry_point": "dispatch/mcp_server.py",
            "mcp_config": {"command": "python3", "args": ["-m", "dispatch.mcp_server"],
                           "env": {"PYTHONPATH": "${__dirname}"}}}}
```

`${__dirname}` becomes the folder the bundle was unpacked to. A secret, such as an API key, goes in `user_config` with `"sensitive": true` and reaches the server as `${user_config.api_key}` in `env`, so the host asks the user for it and stores it securely. A v0.4 schema also exists, and the `uv` server type needs it; validate against the version you declare.

**Remote: a server.json for the registry.** A remote server is found, not installed. The official MCP Registry holds metadata only: a `server.json` per server. As of December 2026 it is still in preview, and breaking changes or data resets may happen before general availability. The latest released `server.json` schema is dated 2025-12-11. Its required fields are `name`, `description` (at most 100 characters) and `version`. The name has a namespace: `io.github.your-org/dispatch-tickets` if you sign in with GitHub, or reverse DNS such as `com.example/tickets` if you prove a domain. `packages` says how to run it locally (`registryType` such as `pypi` or `npm`, an `identifier` and a `transport`), and `remotes` says where to reach it (`type: "streamable-http"` and a `url`). A remote-only server may leave `packages` out. You publish with `mcp-publisher init`, `mcp-publisher login github` and `mcp-publisher publish`. The registry checks that you own the namespace. It does not check that you control the URL.

<!-- diagram: one server shipped two ways: an .mcpb bundle on a laptop, a server.json in the registry -->

## 2 · Why it matters

- **Writing it once by hand makes every SDK readable.** When a host rejects your server, you can read the failing message yourself instead of guessing what the SDK did.
- **Packaging decides who can use your server.** A one-click bundle reaches people who will never edit a JSON config file, and asks them for secrets in a proper form.
- **Registry metadata is a contract.** Clients and aggregators read `server.json` to decide how to run you, so a wrong transport or a missing package makes the server invisible, even when the code is fine.

## 3 · In Dispatch

This lesson adds `dispatch/mcp_server.py`, the start of Dispatch v2: the read-only ticket tools served over MCP. It imports `lookup_ticket` and `search_docs` from `dispatch.tools` and the in-memory `World`, and changes neither. `send_reply` is not served: it sends mail, so it stays in the harness behind approval. The starter has the loop and the error plumbing, and five TODOs: check `_meta` (1), answer `server/discover` (2), map the tools (3), call them (4), and handle bad input (5). The local check starts your server as a subprocess, exactly as a client would, and talks to it over stdin and stdout, with no model and no network.

## 4 · Try it

The Check it cards in this lesson run in your browser; this part runs on your computer and takes about 20 minutes.

1. Run the check before writing anything:

```bash
cd ~/dispatch
python3 -m check 4.4
```

2. Open `dispatch/mcp_server.py` and work through TODO 1 to TODO 5, running the check after each one. The hints name the TODO to fix.
3. Run your client from Lesson 4.3 against the finished server:

```bash
python3 client.py
```

4. Pipe one bad line into the server by hand and read the answer:

```bash
echo '{"jsonrpc": "2.0", "id": 9, "method": "tools/call", "params": {"name": "send_reply"}}' | python3 -m dispatch.mcp_server
```

**What you should see:** (1) `0/8 checks pass`, each with a why and a hint. (2) TODO 1 turns on the two `_meta` checks, TODO 2 and 3 the discovery and listing checks, TODO 4 the three call checks, and TODO 5 the last one. The final line reads `8/8 checks pass`. (3) `1 complete`, `2 complete`, `3 complete` and `stderr: (empty)`. (4) Error `-32602` about the missing `_meta`, because that check runs before the tool lookup. Add the `_meta` from `requests.jsonl` and the answer becomes `-32602` "Unknown tool: send_reply".

`python -m check 4.4` verifies: discovery lists `2026-07-28` with cache hints; exactly two tools, each a valid MCP definition marked read-only; a call returns text content; a `ToolError` becomes `isError: true`; an unknown tool, a request without `_meta`, an old version, bad JSON and an unknown method each get the right JSON-RPC error; a notification gets no answer.

## 5 · Check yourself

1. Why does a stdio server call `flush()` after every message? **Because stdout to a pipe is buffered, and the client would wait for an answer that sits in the buffer.**
2. How does MCP spell a tool's argument schema field? **`inputSchema`, in camelCase.**
3. Which fields does an MCPB v0.3 manifest require? **`manifest_version`, `name`, `version`, `description`, `author` with a name, and `server` with `type`, `entry_point` and `mcp_config`.**
4. Where does an API key for a bundled server belong? **In `user_config` with `"sensitive": true`, passed to the server through `${user_config.KEY}` in `env`.**
5. What does the registry verify when you publish a `server.json`? **That you own the namespace in `name`; not that you control the remote URL.**

## 6 · Use it at work

Pick one internal API your agent at work calls directly today. Decide whether it should become an MCP server, and if so, how people would get it: a bundle, a package, a remote URL, or several. Write the decision and the namespace you would publish under in section 4 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open. If you have no agent yet, fill it for Dispatch.

<details>

<summary>Sources and further reading</summary>

- MCP specification 2026-07-28: basic protocol, stdio and tools (`_meta` rules, framing, what may go to stdout, error kinds): https://modelcontextprotocol.io/specification/2026-07-28/basic/index.md, https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/stdio.md and https://modelcontextprotocol.io/specification/2026-07-28/server/tools.md (checked 2026-12-18).
- MCPB: https://github.com/modelcontextprotocol/mcpb (README: zip archive, `mcpb init`, `mcpb pack`) and https://raw.githubusercontent.com/modelcontextprotocol/mcpb/main/MANIFEST.md (version 0.3, required fields, `${__dirname}`, `user_config`; checked 2026-12-18); schemas v0.3 and v0.4 (checked 2026-12-14).
- MCP Registry: https://modelcontextprotocol.io/registry/about.md (preview, metadata only; checked 2026-12-14), https://modelcontextprotocol.io/registry/quickstart.md and https://modelcontextprotocol.io/registry/authentication.md (`mcp-publisher`, namespaces, remote-only servers; checked 2026-12-18).
- `server.json` schema 2025-12-11: https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json (required fields and limits; checked 2026-12-14).
- Anthropic, tool definitions (`input_schema`): https://platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools (checked 2026-12-14).
- roadmap.sh, AI Agents roadmap: node names "Creating MCP servers: local desktop" and "Creating MCP servers: remote/cloud" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

In AI Engineering you built an MCP server with an SDK. Today you build one with nothing but the standard library. Not because you'll ship it that way, but because afterwards, no SDK will be a mystery.

Strip everything away and a server is a loop and a table. The loop reads one line from standard input, parses it, answers it, writes one line to standard output, and flushes. Don't forget the flush. Output to a pipe is buffered, and without it the client waits forever for an answer that's sitting in a buffer. The table maps method names to handlers: discover, list tools, call a tool.

And between the loop and the table go the rules from lesson four point one. Check the meta on every request. Refuse a version you don't speak. Never answer a notification.

[ pause ]

Dispatch already has its tools: lookup ticket and search docs, each with a name, a description and a schema. Serving them is translation, not rewriting. Watch one spelling: MCP says input schema in camel case. Mark both read only. And keep the two kinds of error apart. A ticket that doesn't exist is a tool error, a normal result with is error true. A tool that doesn't exist is a protocol error.

Send reply stays out. It sends email. It stays in the harness, behind the approval gate.

The local check starts your server exactly as a real client would: as a child process. It sends discover, list, good calls and bad ones, garbage JSON, an old version. Eight checks, no model, no network.

[ pause ]

Then, shipping. Two ways.

For a server that runs on someone's laptop, there's the MCP Bundle. A zip file with your code and a manifest dot json. The manifest says what kind of server it is, where the entry point is, and the exact command to start it. Need an API key? Declare it as user config, marked sensitive, and the host asks the user in a proper form and stores it safely. No more pasting secrets into config files.

For a server that runs as a service, there's server dot json and the MCP Registry. As of December 2026 the registry is still in preview. It holds metadata only: a name with a namespace you own, a short description, a version, and then packages, how to run it, and remotes, where to reach it. One thing to remember: the registry checks your namespace. It does not check that you control the URL you list. Clients still have to decide whom to trust.

In the Check it cards you'll write both files and validate them against the official schemas. Then a remote server needs a lock on its door. Next lesson: OAuth.

</details>
