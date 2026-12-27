# Lesson 4.3 · Transports: stdio and Streamable HTTP

**Covers:** how MCP messages travel over stdio (framing, stderr, shutdown, cancellation and crashes) and over Streamable HTTP in revision 2026-07-28 (one endpoint, a POST per message, JSON or a request-scoped event stream, the required headers and status codes), what changed from the 2025 transports, and how to choose. **Does not cover:** tokens and the 401 flow on HTTP ([Lesson 4.5](4-5-authorization-with-oauth-2-1.md)), packaging a server for users ([Lesson 4.4](4-4-creating-mcp-servers-local-desktop-bundles-and-remote-servers.md)), or the security of local servers ([Lesson 4.7](4-7-managing-tool-overload-and-mcp-security.md)).
**Builds on:** AI Engineering L71 (stdout belongs to the protocol, log to stderr; check `Origin` and bind to localhost). Here you see the exact rules each side must follow, and the 2026 changes.

## 1 · The idea

**Two transports, same messages.** As of December 2026, MCP defines two standard transports, and custom ones are allowed. The JSON-RPC messages from [Lesson 4.1](4-1-the-2026-protocol-hosts-clients-servers-stateless-requests-and-discovery.md) are identical on both. Only the carrying changes.

**stdio framing.** The client starts the server as a subprocess. It writes requests to the server's stdin, one message per line, and reads the server's stdout the same way. A message must not contain a newline, so every message is one compact JSON line. The server must not write anything to stdout that is not a valid MCP message, and it never writes requests there. Logs go to stderr, which the client may show, store or ignore, and must not read as an error signal. A client reads stdout in chunks, and a chunk can end halfway through a line, so it keeps the unfinished tail for the next read. Here is a whole client in ten lines, run against Dispatch's server:

```python
import json, subprocess, sys

with open("requests.jsonl") as f:
    lines = f.read()
p = subprocess.run([sys.executable, "-m", "dispatch.mcp_server"], input=lines,
                   capture_output=True, text=True, timeout=10)
for line in p.stdout.splitlines():
    msg = json.loads(line)
    print(msg["id"], msg.get("error") or msg["result"].get("resultType"))
print("stderr:", p.stderr.strip() or "(empty)")
```

```
1 complete
2 complete
3 complete
stderr: (empty)
```

**Ending and failing.** To stop a server, the client closes its stdin, waits, and only then terminates the process. A good server exits when its input ends, which is also the only shutdown signal that works on every operating system. To cancel one request, the client sends a `notifications/cancelled` naming its id. If the server crashes, the client should restart it and retry. Because the protocol is stateless, nothing is lost but the requests in flight.

**Streamable HTTP: one endpoint, one POST per message.** A remote server exposes one URL, the MCP endpoint, for example `https://tickets.example.com/mcp`. Every client message is its own POST to it. The client's `Accept` header lists both `application/json` and `text/event-stream`. For a request, the server picks per request: a single JSON response, or a Server-Sent Events stream that belongs to that request alone. The stream may carry progress notifications and ends with the response. A notification POST gets `202 Accepted` with no body. Closing a request's stream cancels it. Change notifications, such as a new tool list, come only on the stream of a long-lived `subscriptions/listen` request.

**Headers that mirror the body.** Load balancers and gateways should route without parsing JSON, so revision 2026-07-28 copies key fields into headers:

```http
POST /mcp HTTP/1.1
Content-Type: application/json
Accept: application/json, text/event-stream
MCP-Protocol-Version: 2026-07-28
Mcp-Method: tools/call
Mcp-Name: lookup_ticket
```

`MCP-Protocol-Version` goes on every POST and must match `_meta`. `Mcp-Method` goes on every request. `Mcp-Name` carries `params.name` for `tools/call` and `prompts/get`, and `params.uri` for `resources/read`. A tool can also mark one of its parameters with `x-mcp-header`, and the client then copies that argument into an `Mcp-Param-{name}` header.

**Status codes.** A version mismatch between header and body is `400` with error `-32020`. An unsupported version is `400` with `-32022`. An unknown method is `404` with `-32601`, which a client can tell apart from a `404` of a server that has no modern endpoint at all. The server must check the `Origin` header and answer `403` when it is invalid, because a web page could otherwise reach a local server through DNS rebinding. Run locally, it should bind to `127.0.0.1`, not to every interface.

**What changed since 2025.** If you read an older server, expect these differences. The `GET` stream endpoint is gone. So are protocol sessions and the `Mcp-Session-Id` header. Resuming a broken stream with `Last-Event-ID` is not supported: a client re-sends the request with a new id. Server-to-client requests on the event stream are replaced by input requests in results. The older HTTP+SSE transport, deprecated since revision 2025-03-26, is now formally on the path to removal.

**Choosing.**

| | stdio | Streamable HTTP |
|---|---|---|
| Who starts it | the client, as a child process | you, as a service |
| Who can reach it | only the client that started it | anyone who can reach the URL |
| Credentials | from the environment; the OAuth spec does not apply | OAuth 2.1 bearer tokens ([Lesson 4.5](4-5-authorization-with-oauth-2-1.md)) |
| Scaling | one process per client | stateless instances behind a load balancer |
| Main risk | runs with the user's own rights | an internet-facing API |

<!-- diagram: stdio child process with three streams beside an HTTP endpoint answering JSON or an event stream -->

## 2 · Why it matters

- **One stray print breaks a stdio server.** A debug line on stdout makes the client fail to parse, often with an error far from the cause. Logging to stderr from the first line avoids a whole class of support tickets.
- **Statelessness reaches the transport.** With no sessions, any instance can answer any POST, and gateways can route on `Mcp-Method` and `Mcp-Name` alone.
- **Headers are where policy lives.** A gateway can block `tools/call` with `Mcp-Name: delete_everything` without parsing JSON, and a log line can say which tool was called.
- **The transport sets the threat model.** stdio trusts whoever started it; HTTP must assume anyone on the network.

## 3 · In Dispatch

Dispatch's server in [Lesson 4.4](4-4-creating-mcp-servers-local-desktop-bundles-and-remote-servers.md) speaks stdio, because that is all a check without a network can test, and because a local server needs no authorization. The same `handle()` function would sit behind an HTTP endpoint unchanged: that is the point of a stateless protocol. The client above is the one you will use to try your server by hand.

## 4 · Try it

The Code cards in this lesson run in your browser, and they are this lesson's check. This part runs on your computer and takes about 10 minutes.

1. In your Dispatch copy, save the ten-line client above as `client.py`, next to your `requests.jsonl` from Lesson 4.1.
2. Run it against the starter server:

```bash
cd ~/dispatch
python3 client.py
```

3. Add `print("loading tickets")` as the first line of `main()` in `dispatch/mcp_server.py`, run the client again, then move the print to stderr: `print("loading tickets", file=sys.stderr)`.

**What you should see:** (1) Nothing yet. (2) Three lines: errors for `server/discover` and `tools/call`, which you write in Lesson 4.4, and `complete` for `tools/list`, then `stderr: (empty)`. (3) With the print on stdout, the client stops with a `JSONDecodeError` on the first line: the client cannot tell a log line from a message. Moved to stderr, the three lines come back and the client prints `stderr: loading tickets`.

## 5 · Check yourself

1. Where may a stdio server write log lines? **To stderr only; stdout carries nothing but MCP messages.**
2. How does a client stop a stdio server politely? **It closes the server's stdin, waits for it to exit, and only then terminates it.**
3. Which headers does a `tools/call` POST carry in revision 2026-07-28, beyond content type and accept? **`MCP-Protocol-Version`, `Mcp-Method: tools/call` and `Mcp-Name` with the tool name.**
4. A client's SSE response stream breaks halfway. How does it recover in 2026-07-28? **It sends the request again with a new id; `Last-Event-ID` resumption is not supported.**
5. Why must a local HTTP server check `Origin`? **To stop web pages from reaching it through DNS rebinding.**

## 6 · Use it at work

For each MCP server your agent at work uses, write down its transport, who starts or hosts it, and where its logs go. Mark any remote server that is still on the deprecated HTTP+SSE transport. Record it in section 4 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open. If you have no agent yet, fill it for Dispatch.

<details>

<summary>Sources and further reading</summary>

- MCP specification 2026-07-28, transports overview: https://modelcontextprotocol.io/specification/2026-07-28/basic/transports.md (two standard transports, custom allowed, cancellation per transport; checked 2026-12-14).
- stdio: https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/stdio.md (framing, stderr, shutdown, crash and restart; checked 2026-12-18).
- Streamable HTTP: https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http.md (one endpoint, POST per message, JSON or SSE, headers, status codes, `Origin`, no resumability; checked 2026-12-18).
- `x-mcp-header`: https://modelcontextprotocol.io/specification/2026-07-28/server/tools.md (checked 2026-12-14). Deprecated HTTP+SSE: https://modelcontextprotocol.io/specification/2026-07-28/deprecated.md (checked 2026-12-14).
- roadmap.sh, AI Agents roadmap: node name "Transports" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

MCP has two standard ways to carry a message. The messages are the same on both. Only the road changes.

The first is standard input and output. Your client starts the server as a child process. It writes requests into the server's standard input, one per line, and reads answers from standard output, one per line. That's it. No ports, no network.

So there's one rule you can't break. Standard output carries protocol messages and nothing else. One debug print, and the client tries to read "loading tickets" as JSON, and fails, often with an error that points nowhere near your print. Logs go to standard error. The client can show them or ignore them, but it won't confuse them with a message.

[ pause ]

Two more stdio habits. To stop a server, the client closes its input and waits. A good server notices the end of its input and exits. That's the one shutdown signal that works everywhere. And if the server crashes, the client restarts it and retries. Nothing to rebuild, because the protocol keeps no state.

The second road is Streamable HTTP. One URL. Every message is its own POST. The client says it accepts plain JSON or an event stream, and for each request the server picks: a single JSON answer, or a short stream that belongs to that request alone, with progress updates and then the result.

[ pause ]

The July 2026 revision adds headers that copy parts of the body. The protocol version on every request. The method. And for a tool call, the tool's name. Why? So a gateway can route, block or log a call without opening the JSON. "No tool calls to delete everything" becomes a header rule.

The status codes are specific. A version the server doesn't speak: four hundred, with an error that lists what it does speak. A method it doesn't know: four oh four. And a local server must check the Origin header, so a random web page can't reach it from your browser.

If you meet an older server, you'll see things that are gone now. A separate GET stream. Session ids. Resuming a broken stream from the last event. In 2026 a broken stream means you just send the request again, with a new id.

[ pause ]

So which one? Standard I/O for a server that runs on the user's machine, started by their client, with the user's own rights. HTTP for a shared service that many clients reach, behind a load balancer, with real authorization. That's the next-but-one lesson.

In the Code cards you'll read a stdio stream that arrives in chunks, and build the headers for an HTTP post. Next, you build Dispatch's own server.

</details>
