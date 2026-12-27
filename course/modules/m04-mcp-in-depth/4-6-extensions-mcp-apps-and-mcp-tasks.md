# Lesson 4.6 · Extensions: MCP Apps and MCP Tasks

**Covers:** how MCP extensions are named, negotiated and staged in revision 2026-07-28, MCP Apps (an interactive interface a tool shows inside the host, in a sandboxed frame), MCP Tasks (a durable handle for work that outlives a request, polled until done), and what each one costs the host. **Does not cover:** skills served over MCP ([Lesson 5.5](../m05-system-prompts-skills-and-plugins/5-5-skills-over-mcp.md)), designing agents that run for hours ([Module 9](../m09-long-running-tasks/README.md)), or the authorization extensions ([Lesson 4.5](4-5-authorization-with-oauth-2-1.md)).
**Builds on:** AI Engineering L72 (how a tool result reaches the model, and why consent is the host's job). Extensions change both: a result can now be an interface a person clicks, or a handle that becomes a result later.

## 1 · The idea

**Extensions: optional, named, negotiated.** Revision 2026-07-28 makes extensions an official part of MCP. Each has an identifier `{vendor-prefix}/{name}`: official ones use `io.modelcontextprotocol`, others a reverse domain such as `com.example/audit`. A client lists the extensions it supports under `extensions` in the `clientCapabilities` of each request; a server lists its own in the `server/discover` result. When only one side supports an extension, the side that does must fall back to core behaviour or reject the request. Extensions move from Experimental to Beta to Stable, and may be promoted into the core spec. As of December 2026:

| Extension | Identifier | Stage |
|---|---|---|
| MCP Apps | `io.modelcontextprotocol/ui` | Stable |
| Tasks | `io.modelcontextprotocol/tasks` | Beta, headed for core |
| Skills over MCP | `io.modelcontextprotocol/skills` | Beta |
| OAuth Client Credentials; Enterprise-Managed Authorization | (authorization extensions) | Stable |
| Server Cards; Events | | Beta |

**MCP Apps: an interface next to the result.** Some answers are better clicked than read: a ticket queue to sort, a form with twenty options, a chart to drill into. An MCP App is a tool plus an HTML resource. The tool names the resource in its `_meta`:

```json
{"name": "show_queue", "description": "Show open tickets as an interactive queue the user can sort and filter.",
 "inputSchema": {"type": "object", "additionalProperties": false},
 "_meta": {"ui": {"resourceUri": "ui://dispatch/queue.html", "visibility": ["model", "app"]}}}
```

The `ui://` resource has the MIME type `text/html;profile=mcp-app`. Because the tool declares its resource up front, a host can fetch it before the tool is even called. When the model calls the tool, the host renders the page in a sandboxed iframe and passes it the tool's input and result. The app talks to the host over `postMessage`, in a JSON-RPC dialect with `ui/` methods such as `ui/initialize`, `ui/message` and `ui/update-model-context`, and it can ask the host to call tools on its own server. The resource's `_meta.ui` can declare a content security policy (which domains the app may connect to or load from) and permissions such as camera or clipboard. The older flat key `_meta["ui/resourceUri"]` is deprecated; you will still see it in older servers.

**What an app costs the host.** A host that renders apps runs third-party HTML. The sandbox keeps the page away from the host's DOM, cookies and storage, and the host decides which tools an app may call. Everything the app sends back, a message or a change to the model's context, comes from the server's author, and gets the same distrust as any tool result.

**Tasks: a handle instead of a wait.** A CSV export of 40,000 tickets, a CI run, an approval that waits for a manager: none of these fit in one HTTP request. With the Tasks extension, a server that decides a call will take long answers with a handle instead of a result:

```json
{"jsonrpc": "2.0", "id": 21, "result": {"resultType": "task", "taskId": "786512e2-9e0d",
  "status": "working", "ttlMs": 3600000, "pollIntervalMs": 5000}}
```

The client polls `tasks/get` with the `taskId`, waiting `pollIntervalMs` between polls, until the status is terminal: `completed` (the task's `result` holds what the call would have returned), `failed` (its `error` holds the JSON-RPC error) or `cancelled`. If the task needs a person midway, its status becomes `input_required` and `tasks/get` carries `inputRequests`; the client answers with `tasks/update`. That is not a multi round-trip retry: input needed before the task exists uses the retry from [Lesson 4.2](4-2-server-primitives-client-features-and-multi-round-trip-requests.md), input needed during the task goes through `tasks/update`. `tasks/cancel` asks the server to stop, and the server may still finish. A server can also push status as `notifications/tasks` on a `subscriptions/listen` stream, but polling is the default. Two rules keep it safe: the server never returns a task to a client that did not declare the extension, and it creates the task durably before it answers, so the first `tasks/get` always finds it. The client stores task ids durably too, so it can resume polling after a restart.

**What changed since 2025.** Tasks first appeared as an experimental part of the core spec in revision 2025-11-25. In 2026-07-28 they moved into the extension. The blocking `tasks/result` call was replaced by polling `tasks/get`, `tasks/update` was added, and `tasks/list` was removed. A 2025 server that answers `tasks/result` speaks the old design.

<!-- diagram: task states: working, input_required back to working, then completed, failed or cancelled -->

## 2 · Why it matters

- **Long work stops timing out.** A handle survives dropped connections, proxies with short timeouts and client restarts. Blocking calls survive none of these.
- **People can act without a chat round trip.** An app turns "which of these 12 tickets should I close?" into checkboxes, and the model gets the answer as context.
- **Every extension is a new surface to review.** An app is third-party code in your interface; a task is a promise that outlives the request. Both need a decision, not a default.
- **Stages tell you what to build on.** Stable means safe to depend on; Beta may still change before it reaches core.

## 3 · In Dispatch

Dispatch's server declares no extensions, and its tools answer quickly, so nothing changes in code. Two future tools show where each extension fits. `export_tickets` would return a task, because an export of a large queue can take minutes. `show_queue` would be an app, because sorting and picking tickets is faster with a mouse than in prose. The Code card writes the client side of the first.

## 4 · Try it

The Code card in this lesson runs in your browser, and it is this lesson's check. This part runs on your computer and takes about 10 minutes.

1. List three things a support agent like Dispatch might do: one quick, one slow, one that needs a person to pick from many items.
2. For each, choose: plain tool, task, or app. Write one line on why.
3. Write the `_meta` your `show_queue` tool would carry, and the MIME type of the resource it points to.

**What you should see:** (1) For example: look up a ticket (quick), export last month's tickets (slow), merge duplicate tickets (pick from many). (2) A plain tool, a task, an app. A slow job that also needs a choice can be a task whose status goes to `input_required`. (3) `{"ui": {"resourceUri": "ui://..."}}`, and `text/html;profile=mcp-app`.

## 5 · Check yourself

1. Where does a client declare that it supports an extension in revision 2026-07-28? **Under `extensions` in the `clientCapabilities` of each request's `_meta`.**
2. How does a tool point to its MCP App? **With `_meta.ui.resourceUri`, a `ui://` resource of type `text/html;profile=mcp-app`.**
3. A task's status becomes `input_required`. How does the client answer? **It reads `inputRequests` from `tasks/get` and sends the answers with `tasks/update`.**
4. Which task statuses are terminal? **`completed`, `failed` and `cancelled`.**
5. Why must a server create a task durably before returning its handle? **So the first `tasks/get` for that id always finds it.**

## 6 · Use it at work

Find one operation in your agent at work that is slow, or one where a person picks from many options. Write down whether a task or an app would fit, and whether your host supports that extension today. Record it in section 4 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open. If you have no agent yet, fill it for Dispatch.

<details>

<summary>Sources and further reading</summary>

- MCP extensions overview: https://modelcontextprotocol.io/extensions/overview.md (identifiers, negotiation, stages, the official extensions and their stages; checked 2026-12-14). Fallback rule: https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning.md (checked 2026-12-18).
- MCP Apps: https://modelcontextprotocol.io/extensions/apps/overview.md (preloading, sandboxed iframe, postMessage, host controls; checked 2026-12-18) and https://raw.githubusercontent.com/modelcontextprotocol/ext-apps/main/specification/2026-01-26/apps.mdx (`_meta.ui.resourceUri`, MIME type, visibility, CSP and permissions, `ui/` methods; checked 2026-12-14).
- MCP Tasks: https://modelcontextprotocol.io/extensions/tasks/overview.md and https://raw.githubusercontent.com/modelcontextprotocol/ext-tasks/main/specification/2026-07-28/tasks.md (CreateTaskResult, `tasks/get`, `tasks/update`, `tasks/cancel`, statuses, durability, task input versus retries; checked 2026-12-18).
- Changelogs for 2025-11-25 and 2026-07-28: https://modelcontextprotocol.io/specification/2025-11-25/changelog.md and https://modelcontextprotocol.io/specification/latest/changelog (Tasks experimental, then moved to an extension; checked 2026-12-14).
- roadmap.sh, AI Agents roadmap: node names "MCP Apps" and "MCP Tasks" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

The core of MCP is small on purpose. Everything else comes as extensions. And since the July 2026 revision, extensions are an official part of the protocol.

Each one has a name with a prefix. Official ones start with io dot model context protocol. A client lists the extensions it supports in its capabilities, on every request. A server lists its own in its discover answer. If only one side supports an extension, that side falls back to plain MCP, or refuses. Each extension has a stage: experimental, beta, stable. Two matter most for an agent builder today.

[ pause ]

First, MCP Apps. Stable as of December 2026. Some answers are better clicked than read. A queue of tickets to sort. A form with twenty options. So a tool can point, in its meta, to a UI resource: an HTML page with a special MIME type. When the model calls the tool, the host shows that page right in the conversation, inside a sandboxed frame. The page gets the tool's input and result, talks to the host through post message, and can even ask the host to call more tools.

But think about what that means for a host. It's running someone else's HTML. The sandbox keeps the page away from the host's cookies and storage, and the host decides which tools the app may call. Whatever the app sends back is treated like any tool result: as data, from a stranger.

[ pause ]

Second, Tasks. Beta, on its way into the core. Some work doesn't fit in one request. An export of forty thousand tickets. A CI run. A manager's approval. So instead of a result, the server hands back a task: an id, a status, and how often to check.

The client polls. Tasks get, wait, tasks get again. Working. Working. Then one of three endings: completed, with the result inside; failed, with the error; or cancelled. And if the task needs a person halfway, its status turns to input required. The client answers with tasks update, and the task carries on.

Two safety rules. A server never hands a task to a client that didn't ask for the extension. And it saves the task before it answers, so the first poll always finds it. The client saves task ids too, so it can pick up polling after a restart.

[ pause ]

If you used tasks in 2025, note the changes. They were an experiment inside the core spec. Now they're an extension. The blocking call that waited for a result is gone; you poll instead. And there's no list of all tasks any more.

In the Code card you'll write a client that polls a task to the end, answers its question midway, and stops cleanly when it fails.

Next: the last lesson of the module. Too many tools, and the attacks that come with them.

</details>
