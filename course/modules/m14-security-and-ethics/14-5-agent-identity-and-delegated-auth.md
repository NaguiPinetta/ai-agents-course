# Lesson 14.5 · Agent identity and delegated auth

**Covers:** the difference between an agent acting as itself and acting on behalf of a person, why handing the agent the user's token is the wrong default, token exchange (RFC 8693) for a narrow, short-lived token per tool, how the MCP authorization of Module 4 fits, and what an audit log must say about who did what. **Does not cover:** the OAuth 2.1 flow for an MCP server step by step ([Lesson 4.5](../m04-mcp-in-depth/4-5-authorization-with-oauth-2-1.md)), sandboxing the process that holds credentials ([Lesson 8.1](../m08-human-in-the-loop-and-sandboxing/8-1-sandboxing-process-container-vm-and-network.md)), or choosing an identity provider.
**Builds on:** [Lesson 4.5](../m04-mcp-in-depth/4-5-authorization-with-oauth-2-1.md) (a client gets a token for an MCP server, the server validates its audience) and Lesson 8.3 (a policy says which tool calls run). AI Engineering L74 told you to record, for each tool, whose authority it uses. This lesson is that column, made concrete.

## 1 · The idea

**Three parties in every action.** When Dispatch looks up a ticket, three parties are involved: the **person** who asked (a support lead, or a customer), the **agent** that does the work, and the **service** that owns the data. The service must decide whether to allow the call, and it can only decide well if it knows who is asking and on whose behalf. Two designs answer that, and each has a failure.

*The agent acts as itself.* It has its own credential, a service account, and every call carries that identity. This is simple, and it is the only option when no person is present (a nightly job). The failure is the **confused deputy**: the service account can read every ticket, so a request from a person who may see only their own tickets can make the agent read others. The agent has more authority than the person who asked it, and nothing in the call says who asked.

*The agent acts on behalf of a person.* The call carries the person's identity, so the service applies the person's permissions. The failure here is how you get that identity to the service. The easy way is to give the agent the person's own token. Do not.

**Why not hand over the user's token.**

- It sits in the agent's context or arguments, where an injected instruction can repeat it. A stolen token is a stolen login.
- It carries everything the person can do (email, files, billing). The agent needs one ticket.
- It lives as long as the person's session, far longer than a run.
- The audit log shows the person did it, and nobody can tell which actions were the agent's.

The rule that follows is the one that matters most in this lesson: **credentials belong to the harness, never to the model.** The model asks for `lookup_ticket`. The harness attaches the credential when it makes the call. The token never appears in a prompt, a tool argument or a result.

**Token exchange: a narrow token for one job.** OAuth 2.0 Token Exchange, RFC 8693 (January 2020, a Proposed Standard), lets a party trade one token for another. The harness sends the person's token as the `subject_token`, its own as the `actor_token`, and asks for a token for one service with one scope:

```
POST /token
grant_type=urn:ietf:params:oauth:grant-type:token-exchange
subject_token=<the person's token>   subject_token_type=urn:ietf:params:oauth:token-type:access_token
actor_token=<the agent's own token>  actor_token_type=urn:ietf:params:oauth:token-type:access_token
audience=https://tickets.example.com
scope=tickets:read
```

The answer is a new token that says who the person is, and, in its `act` claim, that the agent is acting for them. The RFC calls this **delegation**: the actor keeps its own identity. Its other mode, **impersonation**, makes the actor indistinguishable from the person, which is what you want to avoid, because you can no longer tell the two apart in an audit. Only the outermost `act` matters for access decisions; earlier actors are history.

Here is the idea in a toy you can run. It is not a security product (it uses one shared demo key and no real identity provider), only the shape: a token made per tool, valid for one audience and one scope, for two minutes, naming the person and the agent.

```python
import base64, hashlib, hmac, json, time

KEY = b"demo-only-not-a-secret"

# A toy: one token per tool call, for one audience and one scope, valid for minutes.
def mint(user, agent, audience, scope, ttl=120, now=None):
    claims = {"sub": user, "act": {"sub": agent}, "aud": audience, "scope": scope,
              "exp": int((now or time.time()) + ttl)}
    body = base64.urlsafe_b64encode(json.dumps(claims, sort_keys=True).encode()).decode()
    return body + "." + hmac.new(KEY, body.encode(), hashlib.sha256).hexdigest()

def verify(token, audience, needed, now=None):
    body, sig = token.rsplit(".", 1)
    if not hmac.compare_digest(sig, hmac.new(KEY, body.encode(), hashlib.sha256).hexdigest()):
        return "rejected: bad signature"
    c = json.loads(base64.urlsafe_b64decode(body))
    if c["aud"] != audience:
        return f"rejected: made for {c['aud']}, not {audience}"
    if (now or time.time()) >= c["exp"]:
        return "rejected: expired"
    if needed not in c["scope"].split():
        return f"rejected: scope {needed!r} not granted"
    return f"ok: {c['act']['sub']} acting for {c['sub']}"
```

With a token minted for `tickets:read` on the ticket service at time 0:

```
30 s later, read a ticket              ok: agent:dispatch acting for user:u-501
30 s later, send a reply               rejected: scope 'replies:send' not granted
30 s later, call the mail service      rejected: made for https://tickets.example.com, not https://mail.example.com
500 s later, read a ticket             rejected: expired
```

Each rejection is a different design property: **scope** (what), **audience** (where), **lifetime** (how long). If an injection steals this token, it can read tickets on one service for another minute and a half. That is a smaller disaster than a session token.

**How MCP fits.** As of December 2026, the MCP authorization spec (revision 2026-07-28) makes an HTTP MCP server an OAuth 2.1 resource server and the client an OAuth client. Clients must use resource indicators (RFC 8707), so a token names the server it is for, and servers must check the audience and must not accept or pass on any other token. The spec's security guidance names **token passthrough**, a server forwarding the client's token to another service, as forbidden, and **scope minimisation** as a practice: ask for the scopes you need and step up when the server answers `insufficient_scope`. For agents with no person present, the MCP authorization extensions include OAuth Client Credentials, listed Stable as of December 2026, which is the "agent acts as itself" case done properly. A stdio server takes credentials from its environment instead, so whatever you put in that environment is as exposed as the process is: give it only the one narrow credential that server needs.

**One identity per agent.** Give each agent, and each sub-agent of Module 10, its own identity, not a shared key. Then a log line says which agent acted, a leak can be revoked for one agent, and a worker can hold fewer scopes than its orchestrator. A shared service account makes all three impossible.

**What the audit says.** An audit entry for a tool call answers five questions: which agent, for which person, on which service, with which scope, and who approved (the person, a policy rule, or nobody). When something goes wrong, those lines show whether the agent misbehaved, the person asked for it, or the policy let it through. A user should also be able to see them: "an assistant read your ticket at 14:02 on your behalf".

**Whose responsibility.** An agent has no standing of its own. When it promises a refund or reads a record, a person or an organisation is accountable, and identity is how that becomes visible: the log must lead from an action to the person who authorised it.

## 2 · Why it matters

- **A confused deputy needs no attacker.** An over-privileged service account turns every request into one by the most powerful user, and often nobody planned it.
- **Where the credential lives is a security decision.** In the harness, an injection is limited to the calls the harness lets through. In the context, it is handed over.
- **Short, narrow tokens shrink the loss.** You cannot prevent every theft, so make a stolen token worth little.
- **Audit needs two names.** A log that says only "user did it" or only "agent did it" cannot support a review or an apology.

## 3 · In Dispatch

Dispatch has no real identity provider, and this lesson adds no local check. In Dispatch v12 the idea lands as a plan and one habit. The plan is a section of your [agent threat model](../../kit/agent-threat-model.md): each tool, which identity it uses (agent, person, or both), its scope, its audience and its lifetime. The habit is that `lookup_ticket`, `send_reply` and `send_email` get their credentials from the harness, and a test asserts that no credential-shaped string ever appears in a message sent to the model.

The Check it card below takes a short identity plan and checks that it has the sections a reviewer needs.

## 4 · Try it

The Check it card in this lesson runs in your browser; this part runs on your computer.

1. Run the toy token in a Python shell (copy the code above) and reproduce the four results. Change `ttl` to 600 and the audience to the mail service, and predict each result before you run it.
2. For Dispatch, write one row per tool: `lookup_ticket`, `search_docs`, `send_reply`, `send_email`, `fetch_url`: who acts (agent or person), the scope, the audience, and the lifetime.
3. Write the identity plan in the Check it card below as five short sections, using your table.

**What you should see:** (1) With `ttl=600` the 500-second call is accepted; with the mail service audience, the first call is rejected on audience. (2) A table in which `send_email` has no row you are comfortable with, because it can reach any address: that is the tool to question first. (3) The card accepts a plan with all five sections: Identities, Tokens and scopes, Lifetime and revocation, What the model never sees, Audit.

## 5 · Check yourself

1. What is a confused deputy in an agent? **An agent with more authority than the person who asked, so a request from a low-privilege person gets done with high-privilege access.**
2. Why not give the agent the user's own token? **It sits in the context where an injection can repeat it, carries everything the person can do, lives too long, and hides which actions were the agent's.**
3. Delegation and impersonation, in one line each. **Delegation: the agent keeps its own identity and acts for the person, so both are visible. Impersonation: the agent becomes the person and the two cannot be told apart.**
4. Name the three properties that make a stolen token worth little. **A narrow scope, a single audience, and a short lifetime.**
5. Where do credentials live, and what must the model never see? **In the harness, attached when it makes the call; the model never sees a token, in a prompt, an argument or a result.**

## 6 · Use it at work

For an agent you own or will own, find out how each tool authenticates: with the agent's own credential, a shared key, or a person's token. Do not assume. Ask the owner of each service what scope the credential has and when it expires. Put the answers in section 14 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open, with a name next to each open one. If you have no agent yet, fill it for Dispatch.

<details>

<summary>Sources and further reading</summary>

- IETF, RFC 8693, OAuth 2.0 Token Exchange, January 2020 (Proposed Standard): https://www.rfc-editor.org/rfc/rfc8693 (grant type, `subject_token`, `actor_token`, `audience`, `resource`, `scope`, delegation versus impersonation, the `act` claim; checked 2026-12-19).
- Model Context Protocol, Authorization, revision 2026-07-28: https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization.md (resource server and client roles, resource indicators, audience validation, "MUST NOT accept or transit any other tokens"; checked 2026-12-14).
- Model Context Protocol, Security best practices: https://modelcontextprotocol.io/docs/2026-07-28/tutorials/security/security_best_practices.md (confused deputy, token passthrough, scope minimisation; checked 2026-12-14).
- Model Context Protocol, Extensions overview: https://modelcontextprotocol.io/extensions/overview.md (OAuth Client Credentials and Enterprise-Managed Authorization listed Stable; checked 2026-12-14). See [facts](../../../docs/facts/2026-12-14-mcp-a2a-skills.md).
- roadmap.sh, AI Agents roadmap: node names "Agent identity" and "Delegated auth" only.

All text and examples in this lesson are original. The token code is a toy for teaching.

</details>

<details>

<summary>Video script</summary>

Who is acting? That sounds like a philosophy question. For an agent, it's a security design.

When Dispatch looks up a ticket, three parties are involved. The person who asked. The agent that does the work. And the service that owns the data. The service has to decide whether to allow the call, and it can only decide well if it knows who is asking, and on whose behalf.

Two designs. In the first, the agent acts as itself. It has a service account. Simple. And it's the only option when nobody is there, like a nightly job. The failure is the confused deputy. The service account can read every ticket. A person who may only see their own can ask the agent for someone else's. The agent has more authority than the person who asked, and nothing in the call says who asked.

In the second, the agent acts on behalf of a person. The service applies the person's permissions. The failure is how you get the person's identity there. And the easy way is to hand the agent the person's own token. Don't. It sits in the context, where an injected sentence can repeat it. It carries everything the person can do. It lives as long as their session. And the log says the person did it.

[ pause ]

One rule. Credentials belong to the harness, never to the model. The model asks for lookup ticket. The harness attaches the credential when it makes the call. The token never appears in a prompt, an argument or a result.

So how does the harness get a narrow token? Token exchange. RFC 8693. The harness sends the person's token as the subject, its own as the actor, and asks for one audience and one scope. What comes back names the person, and in an actor claim, the agent acting for them. That's delegation. The agent keeps its own identity. Impersonation, the other mode, makes the agent look just like the person. Avoid it. You'll never tell them apart in an audit.

Then three properties make a stolen token worth little. Scope: what it can do. Audience: where it works. Lifetime: how long. In the toy code, a token for reading tickets is rejected for sending replies, rejected at the mail service, and rejected after it expires. Each rejection is a design property.

[ pause ]

MCP follows the same ideas. The server is a resource server. The client names the server it wants a token for. The server checks the audience, and must not accept or pass on any other token. Passing the client's token along to another service is forbidden. Ask for the scopes you need, step up when you must.

And give every agent its own identity. Not a shared key. Then logs say which agent acted, a leak can be revoked for one agent, and a worker can have fewer rights than its orchestrator.

An audit line needs five answers. Which agent. For which person. On which service. With which scope. Approved by whom. Because an agent has no standing of its own. Somewhere, a person is accountable, and identity is how the log leads you to them.

</details>
