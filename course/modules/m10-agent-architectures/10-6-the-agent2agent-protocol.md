# Lesson 10.6 · The Agent2Agent protocol

**Covers:** what the Agent2Agent (A2A) protocol is for, the Agent Card an agent publishes at a well-known address and its required fields, skills, how a client sends work and tracks it as a task with states, how A2A differs from MCP, and what a remote agent changes for your harness. **Does not cover:** agents that run inside your own harness ([Lesson 10.5](10-5-multi-agent-orchestrator-and-workers-and-handoffs.md)), writing an MCP server ([Module 4](../m04-mcp-in-depth/README.md)), or agent identity and delegated credentials ([Lesson 14.5](../m14-security-and-ethics/14-5-agent-identity-and-delegated-auth.md)).
**Builds on:** AI Engineering L43 (communication between agents) and Module 4 of this course (MCP: an agent calling a tool). Here the other end of the call is another agent, run by someone else, that you cannot open up and read.

## 1 · The idea

**The problem.** The workers of Lesson 10.5 live in your process and you can read every message. Now suppose the team that owns refunds runs its own agent, on another framework, deployed elsewhere, and Dispatch should ask it for help. You cannot import it. You need a way to find it, learn what it does, send it work that may take minutes and get results back, without either side exposing its prompts, plans or tools. That is what Agent2Agent addresses. As of December 2026, A2A is an open-source project under the Linux Foundation, contributed by Google, and the project's site says it is part of the Agentic AI Foundation; the latest released specification is 1.0. Its overview says agents collaborate "without needing to share their internal thoughts, plans, or tool implementations".

**The Agent Card.** Every A2A server must publish an Agent Card: a JSON document that says who the agent is and how to talk to it. Clients find it at a well-known address, `https://{server_domain}/.well-known/agent-card.json`, or through a registry, or from a configured URL. This is the card Dispatch would serve, as it goes over the wire:

```json
{
  "name": "Dispatch",
  "description": "Reads support tickets and the team docs, and drafts replies. A person approves every reply before it is sent.",
  "supportedInterfaces": [
    {"url": "https://dispatch.example.com/a2a/v1", "protocolBinding": "JSONRPC", "protocolVersion": "1.0"}
  ],
  "version": "0.10.0",
  "capabilities": {"streaming": false, "pushNotifications": false},
  "defaultInputModes": ["text/plain"],
  "defaultOutputModes": ["text/plain"],
  "skills": [
    {"id": "triage-ticket", "name": "Triage a ticket",
     "description": "Reads one ticket and the matching policy, then says what the customer needs and what the team promises.",
     "tags": ["support", "tickets", "triage"], "examples": ["Triage ticket T-1042."]},
    {"id": "draft-reply", "name": "Draft a reply",
     "description": "Drafts a reply to a ticket for a person to approve. Sends nothing by itself.",
     "tags": ["support", "drafting"]}
  ]
}
```

**The required fields.** In the specification's Protocol Buffer definition, an Agent Card requires eight fields (wire names): `name`, `description`, `supportedInterfaces`, `version`, `capabilities`, `defaultInputModes`, `defaultOutputModes` and `skills`. Each interface needs a `url`, a `protocolBinding` (one of `JSONRPC`, `GRPC` and `HTTP+JSON`) and a `protocolVersion`. Each skill needs an `id`, a `name`, a `description` and `tags`. Optional fields include `provider`, `securitySchemes`, `securityRequirements` and `signatures`. List interfaces in preference order: a client picks the first it supports.

**A catch about spelling.** The proto writes field names in snake_case, but the specification says all JSON on the wire uses camelCase: `supportedInterfaces`, `protocolBinding`, `defaultInputModes`. The card above is the wire form. Write camelCase in any card you serve; the Check it card in this lesson accepts the proto spelling too, but warns about it.

**Skills are read by a model.** A client agent chooses among remote agents by their skill descriptions, as a model chooses among tools ([Lesson 3.1](../m03-agent-tools/3-1-tool-definition-names-and-descriptions-written-for-a-model.md)). Say what the skill does, returns and does not do: Dispatch's second skill says "Sends nothing by itself". These skills are not the `SKILL.md` Agent Skills of Module 5; only the name is shared.

**Messages become tasks.** A client calls `SendMessage` on the agent's interface. A message has a `messageId`, a role (`ROLE_USER` or `ROLE_AGENT`) and parts, which carry text, bytes, a URL or JSON. The reply is either a message or a **task**, the unit of work that may outlive one request. A task has an id, a context id that groups related tasks, a status, a history and artifacts. As of December 2026 the specification names eight states:

| Kind | States |
|---|---|
| Working | `SUBMITTED`, `WORKING` |
| Waiting for the client | `INPUT_REQUIRED`, `AUTH_REQUIRED` |
| Finished, no more messages | `COMPLETED`, `FAILED`, `CANCELED`, `REJECTED` |

The two waiting states are the protocol's version of an approval gate: the remote agent stops and asks. Results come back as **artifacts**, not as chat messages: the specification says "Results SHOULD BE returned using Artifacts". A client can poll with `GetTask`, list tasks, `CancelTask`, or stream updates with `SendStreamingMessage` when the card says `streaming` is true. A client must send an `A2A-Version` header with each request.

**A2A and MCP.** They answer different questions. The A2A documentation calls MCP vertical and A2A horizontal:

| | MCP | A2A |
|---|---|---|
| Connects | an agent to a tool or data source | one agent to another, as peers |
| The other side is | code with a schema that does what it says | an agent with its own model and tools, possibly opaque |
| Published as | tool and resource listings | an Agent Card with skills |
| A call | a function call with arguments and a result | a message that can become a task with states |

They combine: an A2A server agent may use MCP to reach its own tools. Ask what is on the other end: a function with a schema is a tool; something that decides for itself what to do with your request is an agent.

**What a remote agent changes for your harness.** Treat it as the least trusted tool you have. Its output is untrusted text ([Lesson 14.1](../m14-security-and-ethics/14-1-prompt-injection-and-jailbreaks-in-agents.md)). Its tokens are billed elsewhere, so your budget does not see them: set a timeout and a call limit yourself. Its latency is unbounded, so handle a long `WORKING`, and treat `INPUT_REQUIRED` as a decision for your harness or a person. If it can act, treat the call like a send: policy and approval ([Lesson 8.3](../m08-human-in-the-loop-and-sandboxing/8-3-permissions-and-approvals.md)). Record the task id and the card's `version` in the trace. A card is a claim by whoever serves it, so never treat its text as instructions.

**When not to use it.** Inside one process, a protocol adds a network, authentication and a version for nothing: use plain workers (Lesson 10.5). Reach for A2A when the other agent belongs to another team or vendor, runs on another framework, or deploys on its own schedule. Write Dispatch's card in the Check it card below.

## 2 · Why it matters

- **The card is the contract.** Every skill you publish is something you must support.
- **A task is not a function call.** Work can take long, wait for input or fail late, and your client must handle each state.
- **A remote agent is outside your limits.** Your token budget, tool policy and trace stop at the network edge unless you add them.
- **The layers differ.** Tool access is MCP's job; delegation across an organisational boundary is A2A's.

## 3 · In Dispatch

Dispatch's code does not change in this lesson; it stays at v8. You write the Agent Card the finished Dispatch would publish, and the card is checked in the browser. Its second skill says that Dispatch only drafts: the approval of Lesson 8.3 still stands between a remote caller and `send_reply`.

## 4 · Try it

The Check it card in this lesson runs in your browser, and it is this lesson's check. This part runs on your computer and takes about 10 minutes.

1. Write Dispatch's card in the Check it card, in camelCase, until it passes.
2. Save your passing card where an A2A server would put it:

```bash
mkdir -p site/.well-known
pbpaste > site/.well-known/agent-card.json   # macOS; elsewhere, paste the card into the file with an editor
```

3. Serve it on your computer and fetch it the way a client would:

```bash
python3 -m http.server 8099 --directory site &
sleep 1
curl -s http://localhost:8099/.well-known/agent-card.json | python3 -c "import json,sys; c=json.load(sys.stdin); print(sorted(c)); print(c['supportedInterfaces'][0]['protocolBinding'])"
kill %1
```

4. Decide whether you would add a skill `send-reply` that lets a remote agent send a customer reply, and write one sentence on why or why not.

**What you should see:** (1) The card passes: it has all eight required fields, one interface with the three interface fields and skills with `id`, `name`, `description` and `tags`. (2) A file at `site/.well-known/agent-card.json` with `supportedInterfaces` and `defaultInputModes` in camelCase. (3) A list of the card's top-level fields starting with `capabilities`, `defaultInputModes` and `defaultOutputModes`, then `JSONRPC`. (4) Usually "no": a published send skill lets a stranger's agent trigger a customer email, and Dispatch's policy says a person approves every send. Better to publish `draft-reply` and keep sending inside.

## 5 · Check yourself

1. Where does a client look for an agent's card? **At `https://{server_domain}/.well-known/agent-card.json`, or in a registry, or at a configured URL.**
2. Which fields must a skill in the card have? **An id, a name, a description and tags.**
3. What does the `INPUT_REQUIRED` task state mean? **The remote agent has stopped and needs something from the client before it can go on.**
4. What is the difference between MCP and A2A in one sentence? **MCP connects an agent to tools and data, and A2A connects an agent to another agent as a peer.**
5. Why not use A2A between your own orchestrator and workers in one process? **It adds a network, authentication and a version to manage when a function call would do.**

## 6 · Use it at work

Ask whether any agent your agent talks to, or should talk to, belongs to another team or vendor. For each, write down: its card URL, which skill you would call, what you do with a task that stays `WORKING`, and who approves a call that can act. If there is none, write the card you would publish for your own agent. Record it in section 10 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open, and fill section 7 of the [architecture decision record](../../kit/architecture-decision-record.md). If you have no agent yet, do it for Dispatch.

<details>

<summary>Sources and further reading</summary>

- A2A Protocol specification: https://a2a-protocol.org/latest/specification/ and the repository text https://raw.githubusercontent.com/a2aproject/A2A/main/docs/specification.md (Agent Card, well-known URI, `supportedInterfaces` preference order, camelCase JSON, task states, `SendMessage`, relationship to MCP in Appendix B; checked 2026-12-18).
- A2A, project repository: https://github.com/a2aproject/A2A (Linux Foundation project, contributed by Google, Agentic AI Foundation; version 1.0 as the latest released specification; checked 2026-12-14).
- A2A and MCP, detailed comparison: https://raw.githubusercontent.com/a2aproject/A2A/main/docs/topics/a2a-and-mcp.md (MCP vertical, A2A horizontal; checked 2026-12-18).
- Required Agent Card, interface and skill fields: https://raw.githubusercontent.com/a2aproject/A2A/main/specification/a2a.proto (checked 2026-12-14).
- roadmap.sh, AI Agents roadmap: node name "Agent-to-agent protocols" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

Your orchestrator and its workers live in one process. You can read every message. But now suppose the refunds team runs its own agent. Different team, different framework, deployed somewhere else. Dispatch should be able to ask it for help. You can't import it. So how do two agents find each other, and talk?

That's what the Agent2Agent protocol, A2A, is for. As of December 2026 it's an open source project under the Linux Foundation, and version one point zero is the latest release.

Step one is discovery. Every A2A server publishes an Agent Card, a small JSON document, at a well-known address: slash dot well-known slash agent-card dot json. The card says who the agent is, how to reach it, and what it can do.

[ pause ]

A card has eight required fields. A name. A description. A version. Its supported interfaces, in order of preference, each with a URL, a binding such as JSON-RPC, and a protocol version. Its capabilities, like streaming. The input and output formats it accepts by default. And its skills.

Each skill has an id, a name, a description and tags. And here's the thing: the reader of those descriptions is a model, choosing between agents the way it chooses between tools. So say what the skill does, what it returns, and what it doesn't do. Dispatch's draft skill says: sends nothing by itself.

One detail that will trip you up: the specification defines fields in snake case, but the JSON on the wire is camel case. Supported underscore interfaces becomes supported interfaces with a capital I.

[ pause ]

Step two is the work. A client sends a message. The reply is a message, or a task, because work can take a while. A task has states: submitted, working, completed, failed, canceled, rejected. And two special ones: input required, and auth required. Those are the remote agent saying, I've stopped, I need something from you. It's the protocol's version of an approval gate. And results come back as artifacts, not chat.

So how's this different from MCP? MCP connects an agent to a tool, a function with a schema. A2A connects an agent to another agent, as a peer, one that decides for itself what to do. They combine: an A2A server can use MCP for its own tools.

[ pause ]

What changes in your harness? A remote agent is the least trusted tool you have. Its output is untrusted text. Its tokens are billed elsewhere, so your budget can't see them. Its latency has no ceiling, so put a timeout on it. And if it can act, treat the call like a send.

And inside one process? Don't. A protocol adds a network and a version for nothing.

In the browser, you write Dispatch's card, and the check tells you what's missing.

Next module: choosing a harness. Build it yourself, or use a framework?

</details>
