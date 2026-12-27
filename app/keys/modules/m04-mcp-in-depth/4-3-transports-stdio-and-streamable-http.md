# Key points · 4.3 Transports: stdio and Streamable HTTP

## What this lesson covers
at: how MCP messages travel over stdio
How messages travel over stdio and over Streamable HTTP in revision 2026-07-28, the headers and status codes, what changed from 2025, and how to choose a transport.

## stdio framing
at: The client starts the server as a subprocess.
One compact JSON message per line on stdin and stdout. Nothing but MCP messages on stdout, logs on stderr. A client keeps an unfinished tail between reads.

## Ending and failing
at: To stop a server, the client closes its stdin
Shutdown: close stdin, wait, then terminate. Cancel with `notifications/cancelled`. After a crash, restart and retry: a stateless protocol loses only requests in flight.

## Streamable HTTP
at: A remote server exposes one URL, the MCP endpoint
One endpoint; every message is its own POST. The server answers a request with JSON or an event stream for that request alone; a notification gets `202`. Closing the stream cancels.

## Headers and status codes
at: goes on every POST and must match
`MCP-Protocol-Version`, `Mcp-Method` and `Mcp-Name` mirror the body. Version mismatch `400`/`-32020`, unsupported version `400`/`-32022`, unknown method `404`/`-32601`. Check `Origin`; bind locally to `127.0.0.1`.

## What changed since 2025
at: If you read an older server, expect these differences.
No GET stream, no sessions or `Mcp-Session-Id`, no `Last-Event-ID` resumption, no server requests on streams. HTTP+SSE is deprecated. stdio suits a local child process; HTTP suits a shared service with OAuth.

## Why it matters
at: A debug line on stdout makes the client fail to parse
One stray print breaks stdio, sessionless HTTP routes on headers alone, headers are where gateways apply policy, and the transport sets the threat model.

## In Dispatch
at: speaks stdio, because that is all a check without a network can test
Dispatch's server speaks stdio; the same `handle()` could sit behind HTTP unchanged. The ten-line client is how you try it by hand.
