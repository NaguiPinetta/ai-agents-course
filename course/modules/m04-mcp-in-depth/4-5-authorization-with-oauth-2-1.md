# Lesson 4.5 · Authorization with OAuth 2.1

**Covers:** the three OAuth 2.1 roles around a remote MCP server, the discovery chain from a `401` to an access token, how a client registers in 2026 (pre-registration, Client ID Metadata Documents, and the deprecated dynamic registration), the locks on the flow (PKCE, resource indicators, issuer checks), scopes and step-up, and what the server must check on every request. **Does not cover:** running an authorization server (you use one; you do not write one), credentials for stdio servers ([Lesson 4.3](4-3-transports-stdio-and-streamable-http.md)), or the confused deputy and token passthrough as attacks ([Lesson 4.7](4-7-managing-tool-overload-and-mcp-security.md)).
**Builds on:** AI Engineering L71 (a remote server is the resource server; it must not accept or forward tokens meant for others). Here you follow the whole flow, step by step, as revision 2026-07-28 specifies it.

## 1 · The idea

**Who is who.** As of December 2026, MCP authorization is optional, and when a server uses HTTP it should follow the spec's OAuth 2.1 profile. A stdio server should not: it takes credentials from its environment. Three roles take part. The **MCP server** is the OAuth **resource server**: it holds the tools and checks tokens. The **MCP client** is the OAuth **client**: it gets a token on the user's behalf and sends it. The **authorization server** signs the user in, asks for consent and issues tokens. It may run inside the MCP server's deployment or be a separate identity provider, which is the common case at work.

**From a 401 to a token.** A client that knows only a URL can find everything else:

1. It calls the server with no token and gets `401` with a pointer to the server's **protected resource metadata** (RFC 9728):

```http
HTTP/1.1 401 Unauthorized
WWW-Authenticate: Bearer resource_metadata="https://tickets.example.com/.well-known/oauth-protected-resource",
                         scope="tickets:read"
```

2. It fetches that document, which names the authorization servers for this resource. Every MCP server that uses authorization must publish it.
3. It fetches the authorization server's metadata (RFC 8414, or OpenID Connect Discovery; clients must support both) to learn its endpoints.
4. It registers or identifies itself (next paragraph), then sends the user's browser to the authorization endpoint, and redeems the returned code for a token.
5. It calls the MCP server again with `Authorization: Bearer <token>` on every HTTP request, and never puts a token in a URL.

<!-- diagram: 401, metadata, authorization with PKCE and resource, callback with iss, token, retry with Bearer -->

**Which client are you?** An authorization server must know the client before it issues a code. Revision 2026-07-28 gives an order to try. First, pre-registered credentials, if your organisation set them up. Second, a **Client ID Metadata Document** (CIMD), if the authorization server advertises `client_id_metadata_document_supported`. Here the `client_id` is an HTTPS URL, and the document at that URL lists at least `client_id`, `client_name` and `redirect_uris`, with `client_id` exactly equal to its own URL. Third, **Dynamic Client Registration** (RFC 7591), which revision 2026-07-28 deprecates and keeps only for older authorization servers. Last, ask the user. Credentials belong to the authorization server that issued them: a client keys them by issuer and registers again when the issuer changes.

**Locks on the flow.** Three checks stop a stolen or misdirected code from becoming a useful token. **PKCE**: the client sends a hash of a one-time secret with the authorization request and the secret itself with the token request, so a code intercepted on the way back is useless alone. **Resource indicators** (RFC 8707): the client sends `resource=<the server's canonical URI>` in both requests, so the token is minted for this server only. **Issuer check** (RFC 9207, new in 2026-07-28): the client records which authorization server it sent the user to, and when the callback carries `iss`, it must match. That blocks a mix-up attack, where a malicious authorization server tricks the client into sending another server's code to it.

**The server's side: check every request.** The MCP server validates each token the way any OAuth resource server does, and adds one MCP rule: the token's audience must be this server. A token issued for the mail API is refused, even if it is valid there. In the spec's words, servers "MUST NOT accept or transit any other tokens". An invalid or expired token gets `401`. A valid token that lacks a scope gets `403`:

```http
HTTP/1.1 403 Forbidden
WWW-Authenticate: Bearer error="insufficient_scope", scope="tickets:read tickets:write",
                         resource_metadata="https://tickets.example.com/.well-known/oauth-protected-resource"
```

**Scopes and step-up.** For its first request the client asks for the scopes in the `401` challenge, or else for those the metadata lists as supported. Ask for less, and the user sees a smaller consent screen. When a later call needs more, the server answers `403` and should name every scope this operation needs in one challenge, not one at a time. The client then asks for the union of what it asked for before and the new scopes, re-authorizes and retries, a limited number of times.

**Beyond the user flow.** Two official extensions, both Stable as of December 2026, cover the cases where no person signs in: OAuth Client Credentials, for machine-to-machine access, and Enterprise-Managed Authorization, for access granted by a company's identity provider.

## 2 · Why it matters

- **The audience check is the whole defence against token reuse.** Without it, any token your users hold for any service could open your server, and your server could pass it on.
- **Discovery means no hand-configured URLs.** A host can connect to a server it has never seen, from a URL alone, and still end up with a narrowly scoped token.
- **Registration is moving.** Clients and authorization servers built in 2025 often rely on dynamic registration. Knowing it is deprecated tells you what to plan for, and what to ask your identity team.
- **Small scopes keep consent honest.** A user who approves `tickets:read` has not approved `tickets:write`, and step-up makes the difference visible.

## 3 · In Dispatch

Dispatch's server speaks stdio, so it takes no tokens, and the course runs no authorization server. If you later serve the same `handle()` over HTTP, the gate from the Code card sits in front of it: no request reaches a tool until the token's audience and scopes are checked. Add the two scopes you would use, `tickets:read` and `tickets:write`, to the MCP server checklist for this module.

## 4 · Try it

The Code card in this lesson runs in your browser, and it is this lesson's check. This part runs on your computer and takes about 10 minutes, with no auth server.

1. Write the protected resource metadata URL for a server at `https://tickets.example.com/mcp`, and the `resource` value a client sends for it.
2. For each Dispatch tool and the `close_ticket` tool from Lesson 4.2, choose the scope it needs.
3. Write the `WWW-Authenticate` header your server sends when a token has `tickets:read` but the call is `close_ticket`.

**What you should see:** (1) `https://tickets.example.com/.well-known/oauth-protected-resource`, and the canonical URI of the server itself as `resource`. (2) `tickets:read` for `lookup_ticket` and `search_docs`; `tickets:write` for `close_ticket`. (3) A `403` challenge with `error="insufficient_scope"`, a `scope` listing every scope the call needs, and `resource_metadata`.

## 5 · Check yourself

1. Which OAuth role does an MCP server play? **The resource server: it receives tokens and checks them.**
2. A request carries a valid token issued for another API. What does the server do? **Refuses it with `401`: the token's audience must be this server, and it must never pass the token on.**
3. In revision 2026-07-28, which registration method comes right after pre-registered credentials? **A Client ID Metadata Document, when the authorization server supports it.**
4. What attack does checking `iss` on the callback stop? **A mix-up attack, where a code meant for one authorization server is sent to another.**
5. On step-up, which scopes does the client ask for? **The union of the scopes it asked for before and the scopes in the new challenge.**

## 6 · Use it at work

For one remote MCP server your agent at work uses, or will, find out who runs its authorization server, how your client registers, and which scopes your agent holds. Write them in section 4 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open. If you have no agent yet, fill it for Dispatch.

<details>

<summary>Sources and further reading</summary>

- MCP specification 2026-07-28, authorization: https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization.md (roles, protected resource metadata, discovery, PKCE, `resource`, bearer header, audience check, quote on other tokens, 401 and 403, step-up; checked 2026-12-18).
- Client registration: https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization/client-registration.md (priority, CIMD fields, DCR deprecated; checked 2026-12-14).
- Changelog for 2026-07-28: https://modelcontextprotocol.io/specification/latest/changelog (issuer check, credentials keyed by issuer, `application_type`; checked 2026-12-18).
- Extensions overview: https://modelcontextprotocol.io/extensions/overview.md (OAuth Client Credentials and Enterprise-Managed Authorization, both Stable; checked 2026-12-14).
- Basic protocol, auth section: https://modelcontextprotocol.io/specification/2026-07-28/basic/index.md (optional, HTTP should conform, stdio takes credentials from the environment; checked 2026-12-18).
- roadmap.sh, AI Agents roadmap: node name "Authorization with OAuth" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

A local server trusts whoever started it. A remote server can't. Anyone who finds the URL can knock. So the MCP spec borrows OAuth 2.1, and gives each side a role.

Your MCP server is the resource server. It holds the tools and checks tokens. Your client, inside the host, is the OAuth client. It gets a token on the user's behalf. And then there's the authorization server, which signs the user in and issues the tokens. At work, that's usually your company's identity provider.

[ pause ]

Here's the clever part: the client needs nothing but the server's URL. It calls without a token and gets a four oh one. That answer carries a pointer to the server's protected resource metadata. That document names the authorization server. The authorization server publishes its own metadata, with its endpoints. Follow the chain and you're ready to sign in.

Next: who is this client? As of the July 2026 revision, the order is: pre-registered credentials first. Then a client ID metadata document: the client ID is simply an HTTPS URL, and the document there describes the client. Dynamic registration, which a lot of 2025 software relies on, is now deprecated.

[ pause ]

Three locks protect the flow. PKCE: a one-time secret, so an intercepted code is useless on its own. A resource indicator: the client names exactly which server the token is for. And new this year, an issuer check: the client remembers which authorization server it sent you to, and refuses a callback from a different one.

Now the server's side, the part you write. Every request carries a bearer token in the header, never in the URL. The server checks it like any OAuth resource server, plus one MCP rule. The token's audience must be this server. A perfectly valid token for the mail API? Refused. And the server never passes a token on to anyone else.

[ pause ]

Scopes. Ask for little at first. When a call needs more, the server answers four oh three, insufficient scope, and names every scope that call needs, in one go. The client asks for the union, what it had plus what's new, signs in again, and retries. A few times at most.

And for machines with no user at all, there are official extensions: client credentials, and enterprise-managed authorization.

In the Code card you'll write the gate that sits in front of a remote server: four answers, two hundred, four oh one twice, and four oh three. Plus the client's scope union for step-up.

Next: extensions. Interfaces inside the chat, and tasks that outlive a request.

</details>
