# Lesson 4.2 · Server primitives, client features and multi round-trip requests

**Covers:** the messages behind tools, resources and prompts, what tool annotations promise and what they do not, the two kinds of error a tool call can return, which client features survive in spec revision 2026-07-28, and how a server asks for input with a multi round-trip request. **Does not cover:** writing tool descriptions and schemas for a model ([Lesson 3.1](../m03-agent-tools/3-1-tool-definition-names-and-descriptions-written-for-a-model.md) and [Lesson 3.2](../m03-agent-tools/3-2-input-and-output-schemas-and-strict-mode.md)), long-running work that outlives a request ([Lesson 4.6](4-6-extensions-mcp-apps-and-mcp-tasks.md)), or skills served as resources ([Lesson 5.5](../m05-system-prompts-skills-and-plugins/5-5-skills-over-mcp.md)).
**Builds on:** AI Engineering L71 (choose a tool, a resource or a prompt by who decides when it is used). Here you see the requests behind each one, and the new way a server asks the client for help.

## 1 · The idea

**Three primitives, six methods.** A server offers up to three kinds of thing, and declares each in the `capabilities` of its `server/discover` result. Each has a list method and a use method:

| Primitive | Controlled by | List | Use | Use returns |
|---|---|---|---|---|
| Tools | the model | `tools/list` | `tools/call` (`name`, `arguments`) | `content`, `isError` |
| Resources | the application | `resources/list`, `resources/templates/list` | `resources/read` (`uri`) | `contents` |
| Prompts | the user | `prompts/list` | `prompts/get` (`name`, `arguments`) | `messages` |

As of December 2026 (revision 2026-07-28), list results and `resources/read` must carry the caching hints `ttlMs` and `cacheScope`. The tool list must not change per connection, but may change with the authorization on the request, and should come in a stable order so clients and prompt caches can reuse it. A missing resource is error `-32602`. Revisions up to 2025-11-25 used `-32002`, which clients should still accept from older servers.

**Tools, with hints.** An MCP tool definition has two required fields, `name` and `inputSchema`, and optional `title`, `description`, `outputSchema`, `icons` and `annotations`. A schema without `$schema` is JSON Schema 2020-12. Annotations describe behaviour, and every one is a hint:

| Annotation | Default when missing | Says |
|---|---|---|
| `readOnlyHint` | false | the tool changes nothing |
| `destructiveHint` | true | a change may destroy or overwrite data |
| `idempotentHint` | false | calling twice equals calling once |
| `openWorldHint` | true | the tool reaches outside systems |

The defaults are the cautious answer: a tool that says nothing is assumed to write, destroy and reach out. The spec adds a rule for clients: treat annotations as untrusted unless the server is trusted. A hint can decide how a tool is shown to a person. It must not decide on its own that no approval is needed. Your host keeps that list in code ([Module 8](../m08-human-in-the-loop-and-sandboxing/README.md)).

**Two kinds of error.** A call can fail in two ways, and they go to different readers. A **protocol error** is a JSON-RPC error: an unknown tool or params that break the request schema. Example code: `-32602`. The model is unlikely to fix those. A **tool execution error** is a normal result with `"isError": true`: the API was down, the date was in the past, the ticket does not exist. Its text is written for the model, which can read it and try again:

```json
{"jsonrpc": "2.0", "id": 4, "result": {"resultType": "complete", "isError": true,
  "content": [{"type": "text", "text": "No ticket T-9999. Ticket ids look like T-1042."}]}}
```

**Client features.** A server sometimes needs something only the client has. As of revision 2026-07-28, **elicitation** (ask the user) is the only client feature that is not deprecated. It has a `form` mode, a message plus a JSON Schema the client renders as a form, and a `url` mode that sends the user to a web page for anything sensitive. Form mode must never ask for passwords. **Sampling** (ask the client's model), **roots** (ask which folders are in scope) and **logging** were deprecated in 2026-07-28, and the earliest removal is the first revision on or after 2027-07-28. The suggested replacements: call your model provider directly instead of sampling, take folders as tool parameters or config instead of roots, and log to stderr or OpenTelemetry. A client declares what it supports in `clientCapabilities` on every request, and a server must not use a feature the client did not declare.

**Multi round-trip requests.** In 2025 a server asked for input by sending the client a request. In 2026 it cannot send requests at all. It answers the original request with an interim result instead:

```json
{"jsonrpc": "2.0", "id": 11, "result": {"resultType": "input_required",
  "inputRequests": {"confirm": {"method": "elicitation/create", "params": {
     "mode": "form", "message": "Close T-1044 for Lindqvist AB?",
     "requestedSchema": {"type": "object", "properties": {"ok": {"type": "boolean"}}, "required": ["ok"]}}}},
  "requestState": "eyJ0IjoiVC0xMDQ0In0.c2ln"}}
```

The client asks the user, then sends the same `tools/call` again, with a new `id`, the answers in `inputResponses` keyed like `inputRequests`, and `requestState` copied back exactly. The retry carries everything the server needs, so a different server instance can finish it. Only `tools/call`, `resources/read` and `prompts/get` may answer this way. Because `requestState` passes through the client, the server must treat it as attacker-controlled. When it affects authorization or business logic, the server signs or encrypts it, and should bind it to the user, a short expiry and the original request.

<!-- diagram: tools/call, input_required with an elicitation, user answers, retry with inputResponses and requestState, complete -->

## 2 · Why it matters

- **Annotations are not a permission system.** A server that lies about `readOnlyHint` costs you nothing if your host decides approvals from its own list and uses hints only for display.
- **The right error kind saves a turn.** An `isError` result with a clear message lets the model recover on its own; a protocol error usually ends the attempt.
- **Deprecated features are still in the field.** Servers built in 2025 may use sampling or roots. Your client decides whether to support them during the deprecation window, and you should know what breaks if it does not.
- **Asking for input no longer needs a held connection.** Multi round-trip requests work through any load balancer, which is what makes confirmation steps practical on remote servers.

## 3 · In Dispatch

In [Lesson 4.4](4-4-creating-mcp-servers-local-desktop-bundles-and-remote-servers.md) Dispatch's server offers two tools, both read-only, so they get `readOnlyHint: true` and return a missing ticket as `isError: true`. `send_reply` stays out of the server: it sends mail, so it stays in the harness behind the approval gate. A `close_ticket` tool would be the natural place for a confirmation by elicitation. The Code card writes the client side of that exchange.

## 4 · Try it

The Code card and the Check it card in this lesson run in your browser, and they are this lesson's check. This part runs on your computer and takes about 15 minutes.

1. Open `dispatch/tools.py`. For each of the three tools, write down the four annotations you would give it, and why.
2. Open `dispatch/world.py` and look at `DOCS`. Decide whether the docs should be a tool (`search_docs`), resources (one URI per doc, such as `docs://refund-policy`) or both. Write one sentence on who should decide when a doc enters the context.
3. Write the `inputRequests` object a `close_ticket` tool would return to confirm with the user, as one line in `requests.jsonl` (the file from Lesson 4.1).

**What you should see:** (1) `lookup_ticket` and `search_docs` read only and stay inside Dispatch's world: `readOnlyHint` true, `openWorldHint` false. `send_reply` is not read-only, not idempotent (two calls send two emails) and open-world. (2) Most teams keep the search tool for the model and add resources when the host or the user should pick docs. (3) An `elicitation/create` request in `form` mode, with a boolean in its `requestedSchema`.

## 5 · Check yourself

1. A tool has no `annotations`. What should a client assume about it? **The cautious defaults: not read-only, destructive, not idempotent and open-world.**
2. A model calls `lookup_ticket` for a ticket that does not exist. Protocol error or tool execution error? **Tool execution error: a result with `isError: true` whose text helps the model retry.**
3. Which client feature is still active in revision 2026-07-28? **Elicitation; sampling, roots and logging are deprecated.**
4. On the retry of a multi round-trip request, what must stay the same and what must change? **The method, name and arguments stay; the `id` is new, and `inputResponses` and the exact `requestState` are added.**
5. Why must a server sign `requestState` when it affects business logic? **Because it passes through the client, so the server must treat it as attacker-controlled input.**

## 6 · Use it at work

Pick one MCP server your agent at work uses, or will use. List its tools with their annotations, and mark which ones your host asks a person about, and where that list lives in code. Write it in section 4 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open. If you have no agent yet, fill it for Dispatch.

<details>

<summary>Sources and further reading</summary>

- MCP specification 2026-07-28, tools: https://modelcontextprotocol.io/specification/2026-07-28/server/tools.md (tool fields, `isError`, protocol versus execution errors, list rules, untrusted annotations, input-required tool results; checked 2026-12-18).
- Schema for 2026-07-28: https://raw.githubusercontent.com/modelcontextprotocol/modelcontextprotocol/main/schema/2026-07-28/schema.ts (required tool fields, annotation defaults; checked 2026-12-14).
- Resources and prompts: https://modelcontextprotocol.io/specification/2026-07-28/server/resources.md and https://modelcontextprotocol.io/specification/2026-07-28/server/prompts.md (methods, `-32602` for a missing resource; checked 2026-12-18).
- Elicitation: https://modelcontextprotocol.io/specification/2026-07-28/client/elicitation.md (form and URL modes; checked 2026-12-18). Deprecated features: https://modelcontextprotocol.io/specification/2026-07-28/deprecated.md (checked 2026-12-14).
- Multi round-trip requests: https://modelcontextprotocol.io/specification/2026-07-28/basic/patterns/mrtr.md (which methods, `requestState` rules; checked 2026-12-18).
- roadmap.sh, AI Agents roadmap: node names "Server primitives" and "Client features" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

An MCP server can offer three kinds of thing. You met them in AI Engineering: tools the model picks, resources the application picks, and prompts the user picks. Today, the messages behind them.

Each has a list method and a use method. Tools list and tools call. Resources list and resources read, plus templates for families of resources. Prompts list and prompts get. As of the July 2026 revision, every list answer carries caching hints, and the tool list comes in a stable order, so your client, and your prompt cache, can reuse it.

[ pause ]

A tool definition needs two things: a name and an input schema. Then optional extras, and the interesting ones are annotations. Read only. Destructive. Idempotent. Open world. Notice the defaults. A tool that says nothing is assumed to write, to destroy, to repeat badly, and to reach the outside world. Cautious by design.

And here's the rule that matters: annotations are hints. The spec says clients treat them as untrusted unless they trust the server. So use them to show things to a person. Never let a server's own label decide that nobody needs to approve a call. That list lives in your host, in your code.

[ pause ]

Tool calls fail in two ways. A protocol error is a JSON-RPC error: unknown tool, broken request. The model can't do much with that. A tool execution error is a normal result with is error set to true, and a message written for the model. No ticket T-9999, ticket ids look like T-1042. The model reads that and tries again.

Now, what if the server needs something from the client? In the July 2026 revision, one client feature stays active: elicitation, asking the user. A form with a schema, or a link to a web page for anything sensitive. Sampling, roots and logging are deprecated. Call your model provider yourself, pass folders as parameters, log to standard error.

[ pause ]

And here's the clever bit. A server can't send the client a request any more. So how does it ask the user to confirm? It answers the tool call with a result whose type is input required. Inside: the questions, and an opaque blob called request state. The client asks the user, then sends the same tool call again: new id, the answers, and the blob copied back exactly. Any server instance can finish it, because everything it needs is in that retry.

One warning. That blob went through the client. Treat it as attacker controlled. If it affects who can do what, sign it, and give it a short life.

In the Code card you'll write the client side of that retry loop, and in the Check it card, two tool definitions whose annotations tell the truth.

Next: the bytes underneath. Standard input and output, and Streamable HTTP.

</details>
