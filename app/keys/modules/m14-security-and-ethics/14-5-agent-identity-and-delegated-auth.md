# Key points · 14.5 Agent identity and delegated auth

## What this lesson covers
at: the difference between an agent acting as
Acting as itself against on behalf of a person, why not to hand over the user's token, token exchange, MCP authorization, and audit.

## Three parties
at: Three parties in every action. When Dispatch
The person, the agent and the service. An agent acting as itself risks a confused deputy: more authority than the person who asked.

## Acting for a person
at: The agent acts on behalf of a
The call carries the person's identity, but the easy way, giving the agent their token, is the wrong one: it can be repeated, carries too much, lives too long and hides who acted.

## Credentials belong to the harness
at: The rule that follows is the one
The model asks for a tool; the harness attaches the credential. A token never appears in a prompt, argument or result.

## Token exchange (RFC 8693)
at: The answer is a new token that
The harness trades the person's token and its own for a narrow token for one audience and scope. Delegation keeps both identities; impersonation hides the agent.

## A toy you can run
at: A toy: one token per tool call, for one audience
A token per tool, with an audience, a scope and a two-minute lifetime, naming the person and the agent.

## Three rejections
at: If an injection steals this token, it
Wrong scope, wrong audience and expired tokens are each rejected. Together they make a stolen token worth little.

## How MCP fits
at: makes an HTTP MCP server an OAuth
The server is a resource server; clients name the server with a resource indicator; servers check audience and must not pass tokens on. Client Credentials covers an agent acting as itself.

## One identity per agent
at: identity per agent. Give each agent, and
Own identity per agent and sub-agent: the log names who acted, a leak is revoked for one, and workers hold fewer scopes. Audit answers five questions.

## Whose responsibility
at: Whose responsibility. An agent has no standing
An agent has no standing of its own; identity makes the accountable person visible.

## Why it matters
at: A confused deputy needs no attacker. An
A confused deputy needs no attacker, the credential's home is a security decision, narrow tokens shrink the loss, and audit needs two names.

## In Dispatch
at: Dispatch has no real identity provider, and
No local check. The identity plan joins your threat model, a test asserts no credential reaches the model, and a Check it card reviews the plan.
