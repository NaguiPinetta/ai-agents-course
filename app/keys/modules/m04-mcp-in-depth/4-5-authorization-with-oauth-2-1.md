# Key points · 4.5 Authorization with OAuth 2.1

## What this lesson covers
at: the three OAuth 2.1 roles around a remote MCP server
The OAuth 2.1 roles around a remote MCP server, discovery from a `401` to a token, client registration in 2026, PKCE, resource indicators, issuer checks, scopes, step-up and the server's checks.

## Who is who
at: MCP authorization is optional, and when a server uses HTTP
The MCP server is the **resource server**, the MCP client the OAuth **client**, and an **authorization server** issues tokens. stdio servers take credentials from the environment instead.

## From a 401 to a token
at: It fetches that document, which names the authorization servers
A `401` points to protected resource metadata, which names the authorization server, whose metadata gives its endpoints. Then authorize, redeem the code, and send `Authorization: Bearer` on every request.

## Which client are you?
at: An authorization server must know the client before it issues a code.
Order: pre-registered credentials, then a Client ID Metadata Document (an HTTPS URL as `client_id`), then the deprecated dynamic registration, then ask the user. Key credentials by issuer.

## Locks on the flow
at: Three checks stop a stolen or misdirected code
PKCE makes an intercepted code useless, the `resource` parameter binds the token to one server, and checking `iss` on the callback blocks mix-up attacks.

## The server's checks
at: validates each token the way any OAuth resource server does
The token's audience must be this server; other tokens are refused and never forwarded. Invalid or expired: `401`. Valid but missing a scope: `403` with `insufficient_scope`.

## Scopes and step-up
at: For its first request the client asks for the scopes
Start with the challenged or supported scopes. On `403` the server names every scope needed at once; the client requests the union, re-authorizes and retries a few times. Stable extensions cover machine and enterprise access.

## Why it matters
at: Without it, any token your users hold for any service
The audience check stops token reuse, discovery needs only a URL, registration is moving away from dynamic registration, and small scopes keep consent honest.

## In Dispatch
at: so it takes no tokens, and the course runs no authorization server
Dispatch's stdio server takes no tokens. Served over HTTP, the Code card's gate would check audience and scopes before any tool runs.
