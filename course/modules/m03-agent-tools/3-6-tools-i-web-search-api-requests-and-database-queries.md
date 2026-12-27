# Lesson 3.6 · Tools I: web search, API requests and database queries

**Covers:** tools that reach outside the harness to read: server-side tools the provider runs versus client-side tools you run, web search as a server tool, API requests and how narrow to make them, database queries, and why each starts read-only. **Does not cover:** sandboxes and network isolation ([Lesson 8.1](../m08-human-in-the-loop-and-sandboxing/8-1-sandboxing-process-container-vm-and-network.md)), prompt injection defences ([Module 14](../m14-security-and-ethics/README.md)), or retrieval pipelines and vector databases ([Lesson 6.6](../m06-context-and-memory/6-6-maintaining-memory-rag-vector-databases-user-profiles-and-files.md)).
**Builds on:** AI Engineering L20 (tools that return data, and their failures) and L46 (tool ecosystems), plus the AI Engineering kit's tool and MCP register. Here you decide who runs each outside tool and how much it may touch.

## 1 · The idea

**Who runs the tool?** Every tool so far ran in your harness: the model asked, your code ran it. Providers also run some tools themselves. As of December 2026, Anthropic's tool reference names the two kinds: **server tools** "that run on Anthropic's infrastructure", such as web search, web fetch and code execution, and **client tools** "where Anthropic defines the schema but your application handles execution", such as bash and computer use. OpenAI's Responses API has built-in tools such as `web_search` and `file_search` next to the `function` tools you run yourself.

| | Server-side tool | Client-side tool |
|---|---|---|
| Who runs it | the provider, inside the request | your harness, between requests |
| What you see | its call and result blocks in the response | a tool call you must answer |
| Approval before it runs | not possible per call; you configure limits up front | your loop asks, as in Lesson 2.2 |
| Errors | inside the result block | your `is_error` result |
| Network and data | the provider's | yours |

The trade is control for convenience. A server tool needs no code from you, but your loop never sees the call before it happens. That makes its configuration the place where your rules live.

**Web search as a server tool.** As of December 2026, Anthropic's web search tool is declared in the `tools` list with a dated type and a few settings:

```json
{"type": "web_search_20250305", "name": "web_search", "max_uses": 3,
 "allowed_domains": ["status.example.com", "docs.example.com"]}
```

The API runs the searches and returns `server_tool_use` and `web_search_tool_result` blocks, then text with citations. `max_uses` caps searches per turn, `allowed_domains` or `blocked_domains` (not both) limit sources, and errors arrive inside a successful response as codes such as `max_uses_exceeded`. A long search turn can stop with `pause_turn`; you send the paused message back unchanged to continue, a stop reason your loop must now handle. Search results count as input tokens, in that turn and every later one.

**What comes back is not yours.** A web page, an API response or a database row written by a customer is text from outside. Anthropic's docs warn that tool results "often carry content from sources outside your control" and should be treated as untrusted. The model reads instructions wherever they appear. So a reading tool is not harmless just because it only reads: what it reads can steer what the model does next with the tools that write.

**API requests: narrow beats general.** The tempting tool is `http_request(method, url, body)`. It can do anything, so the model can be talked into doing anything: post to another host, delete through an API that allows it, or send customer data out in a query string. Prefer one tool per task, `get_invoice(invoice_id)`, that builds the request in code, with the host, method and credentials fixed. When a general tool is truly needed, guard it in code before the request leaves: HTTPS only, hosts on an allowlist, methods per host, and no credentials taken from the model's arguments.

**Guard the request.** URL checks are easy to get wrong with string matching: `api.example.com.evil.net` starts with an allowed host, and a URL can carry a user name before the `@`. Parse the URL and compare the host exactly. The Code card writes the guard.

**Database queries: read-only by default.** A query tool is powerful for counts and lists across many tickets, and dangerous for the same reason. Make the database itself enforce read-only, rather than trusting a prompt or a regular expression:

```python
import sqlite3

def query_tickets_db(sql: str, max_rows: int = 50) -> str:
    db = sqlite3.connect("file:tickets.db?mode=ro", uri=True)   # the connection itself cannot write
    try:
        cur = db.execute(sql)
        rows = cur.fetchmany(max_rows + 1)
    except sqlite3.Error as e:
        return f"error: {e}. Only one SELECT on tables tickets(id, status, customer) is allowed."
    finally:
        db.close()
    head = ",".join(d[0] for d in cur.description)
    more = "\n[truncated: more rows exist; add a WHERE clause or a LIMIT]" if len(rows) > max_rows else ""
    return "\n".join([head] + [",".join(map(str, r)) for r in rows[:max_rows]]) + more

print(query_tickets_db("SELECT status, COUNT(*) AS n FROM tickets GROUP BY status"))
print(query_tickets_db("UPDATE tickets SET status = 'closed'"))
# status,n
# open,2
# error: attempt to write a readonly database. Only one SELECT on tables tickets(id, status, customer) is allowed.
```

In production the same idea is a database user with read grants only, on a replica, with a statement timeout. Free SQL is still a wide door: named queries (`count_tickets_by_status()`) are narrower, and parameters keep the model's text out of the SQL itself.

**Read-only by default.** Say in the definition which tools only read. As of December 2026, MCP tools carry annotations such as `readOnlyHint` (default false), `destructiveHint` (default true) and `openWorldHint` (default true), and the spec says clients MUST treat annotations as untrusted unless they come from trusted servers. A hint helps a host decide what to ask about; your own harness still enforces effects in code, as Dispatch does with `effect`. Mark three tools in the card below.

## 2 · Why it matters

- **Server tools move the control point.** You cannot approve a server-side search per call. Your rules have to live in its configuration: domains, use limits, and whether to offer it at all.
- **Reading tools carry other people's text.** Every page, response and row is input the model may obey. Plan for it before the first write tool shares the context.
- **General tools are general for attackers too.** A `http_request` or free SQL tool turns any successful injection into anything the credentials allow.
- **The database is the best guard.** A read-only connection fails closed; a prompt saying "only SELECT" fails open.

## 3 · In Dispatch

Dispatch's tools read an in-memory world, so nothing reaches outside yet. In this lesson you do not change a file. You write down, for Dispatch, which outside tools it will need (status pages, the billing API, a tickets database) and for each one: server or client side, read or write, and the guard in code. That list goes on the [tool contract card](../../kit/tool-contract-card.md), and Module 4 turns Dispatch's tools into MCP servers that carry these annotations.

## 4 · Try it

The Code and Check it cards in this lesson run in your browser; this part runs on your computer.

1. Save the `query_tickets_db` example above as `ro_demo.py` in a scratch folder, with this setup before the function:

```python
setup = sqlite3.connect("tickets.db")
setup.executescript("DROP TABLE IF EXISTS tickets; CREATE TABLE tickets (id TEXT, status TEXT, customer TEXT);"
                    "INSERT INTO tickets VALUES ('T-1042','open','Rivera Labs'), ('T-1043','open','Okafor & Sons');")
setup.commit(); setup.close()
```

2. Run it with `python3 ro_demo.py`, then add a third call that tries `DELETE FROM tickets` and run it again.
3. List the outside systems your agent at work reads, and for each, write whether the tool is server or client side and what makes it read-only today: the credentials, the code, or only the prompt.

**What you should see:** (1) A file in your scratch folder, not in Dispatch. (2) The count of open tickets, then an error for the UPDATE and another for the DELETE, both "attempt to write a readonly database": the connection refuses, whatever the SQL says. (3) For many agents, at least one tool is read-only only because the prompt says so. That one is the first to fix.

## 5 · Check yourself

1. What is the difference between a server tool and a client tool? **The provider runs a server tool inside the request; your harness runs a client tool between requests.**
2. Can your loop ask a person before a server-side web search runs? **No. You control it through its configuration, such as domains and use limits.**
3. Why is a read-only tool still a risk? **What it reads can carry instructions that steer the model's next actions.**
4. Why prefer get_invoice over http_request? **The narrow tool fixes the host, method and credentials in code, so the model cannot be steered to other requests.**
5. Where should "read-only" be enforced for a database tool? **In the database: a read-only connection or user, not a prompt or a pattern check.**

## 6 · Use it at work

For each outside system your agent at work reads or calls, write one row: server or client side, read or write, and what enforces read-only today (credentials, code or prompt). Put the rows in section 3 of your [harness document](../../kit/harness-document.md) and on the [tool contract card](../../kit/tool-contract-card.md), each marked decided, guess (?) or open.

<details>

<summary>Sources and further reading</summary>

- Anthropic, Tool reference: https://platform.claude.com/docs/en/agents-and-tools/tool-use/tool-reference (server and client tools; checked 2026-12-18).
- Anthropic, Web search tool: https://platform.claude.com/docs/en/agents-and-tools/tool-use/web-search-tool (declaration, `max_uses`, domain lists, error codes, `pause_turn`, token use; checked 2026-12-18).
- Anthropic, Handle tool calls: https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls (tool results as untrusted content; checked 2026-12-18).
- OpenAI, Tools guide: https://developers.openai.com/api/docs/guides/tools (built-in tools; checked 2026-12-18).
- MCP specification 2026-07-28, Tools and schema: https://modelcontextprotocol.io/specification/2026-07-28/server/tools.md (annotations and their defaults, untrusted annotations; checked 2026-12-14).
- Python, sqlite3 URI filenames: https://docs.python.org/3/library/sqlite3.html (read-only `mode=ro`; standard library).
- roadmap.sh, AI Agents roadmap: node names "Web search", "API requests" and "Database queries" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

Until now, every tool ran in your harness. The model asked, your code ran it. Now the tools reach outside: the web, other teams' APIs, a database. And the first question is: who runs the tool?

Some tools the provider runs itself, inside the request. Web search is the classic one. You declare it, the provider runs the searches, and the response comes back with the calls, the results and citations. Other tools the provider only describes. You run them, between requests, like everything you've built so far.

The trade is control for convenience. A server-side search needs no code. But your loop never sees the call before it happens. You can't ask a person first. So the rules live in the configuration: which domains, how many searches per turn, and whether to offer the tool at all. And your loop has a new stop reason to handle: a long server-side turn can pause, and you send it back to continue.

[ pause ]

Next: what comes back isn't yours. A web page, an API response, a database row a customer wrote. It's text from outside, and the model reads instructions wherever they appear. A tool that only reads is not harmless. What it reads can steer what the model does with the tools that write.

[ pause ]

API requests. The tempting tool is one generic HTTP request: any method, any URL, any body. It can do anything, so the model can be talked into anything. Prefer one tool per task, get invoice, that builds the request in code, with the host, the method and the credentials fixed. If you truly need the general one, guard it before the request leaves. HTTPS only. Hosts on an allowlist, compared after parsing, because a hostile host can start with your host's name. Methods per host.

[ pause ]

Databases. A query tool is great for counts across many tickets, and dangerous for the same reason. Don't trust a prompt that says "only select". Make the database refuse. Open a read-only connection, or use a read-only user on a replica. Then an update fails, whatever the SQL says. Cap the rows, and say when you cut them.

And say which tools only read. MCP has annotations for that: read-only, destructive, open world. They're hints, and clients are told not to trust them from servers they don't trust. Your own harness still enforces effects in code.

In Dispatch, nothing reaches outside yet. You list the outside tools it will need, who runs each one, and what keeps it read-only.

Next: the most powerful tools of all. Bash, code execution, files, and computer and browser use.

</details>
