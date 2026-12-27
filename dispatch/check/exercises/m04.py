"""Module 4 · MCP in depth.

4.4: the learner's stdio MCP server (dispatch/mcp_server.py) is started as a subprocess, exactly as an MCP client
would start it, and spoken to in newline-delimited JSON-RPC (spec revision 2026-07-28). No model, no network.
"""
from __future__ import annotations

import json
import subprocess
import sys

from .. import Check, need

VERSION = "2026-07-28"
META = {"io.modelcontextprotocol/protocolVersion": VERSION,
        "io.modelcontextprotocol/clientInfo": {"name": "dispatch-check", "version": "1.0"},
        "io.modelcontextprotocol/clientCapabilities": {}}


def req(rid, method, params=None, meta=META):
    p = dict(params or {})
    if meta is not None:
        p["_meta"] = meta
    return {"jsonrpc": "2.0", "id": rid, "method": method, "params": p}


def talk(ctx, *messages):
    """Starts `python -m dispatch.mcp_server` in the learner's folder, sends every message as one line, closes
    stdin (the stdio shutdown signal) and returns the parsed stdout lines in order."""
    lines = [m if isinstance(m, str) else json.dumps(m) for m in messages]
    try:
        p = subprocess.run([sys.executable, "-m", "dispatch.mcp_server"], cwd=ctx.root, input="\n".join(lines) + "\n",
                           capture_output=True, text=True, timeout=20)
    except subprocess.TimeoutExpired:
        need(False, "the server did not exit after its stdin was closed: loop over sys.stdin and return at end of input")
    out = []
    for i, line in enumerate(x for x in p.stdout.splitlines() if x.strip()):
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            need(False, f"stdout line {i + 1} is not JSON ({line[:60]!r}). Only MCP messages may go to stdout; log to stderr")
    if p.returncode != 0 and not out:
        tail = (p.stderr.strip().splitlines() or ["(no stderr)"])[-1]
        need(False, f"the server exited with code {p.returncode} and wrote nothing: {tail}")
    return out


def by_id(responses, rid):
    hits = [r for r in responses if isinstance(r, dict) and r.get("id") == rid]
    need(hits, f"no response with id {rid!r}; got {len(responses)} response(s)")
    need(len(hits) == 1, f"{len(hits)} responses with id {rid!r}; answer each request exactly once")
    return hits[0]


def result_of(responses, rid):
    r = by_id(responses, rid)
    need("result" in r, f"request {rid!r} should succeed, got error {r.get('error')}")
    need(r.get("jsonrpc") == "2.0", "every response needs \"jsonrpc\": \"2.0\"")
    res = r["result"]
    need(res.get("resultType") == "complete", f"a final result needs \"resultType\": \"complete\", got {res.get('resultType')!r}")
    return res


def error_of(responses, rid):
    r = by_id(responses, rid)
    need("error" in r and "result" not in r, f"request {rid!r} should get a JSON-RPC error, got {json.dumps(r)[:160]}")
    need(isinstance(r["error"].get("code"), int) and r["error"].get("message"), "an error needs an integer code and a message")
    return r["error"]


def cacheable(res, what):
    need(isinstance(res.get("ttlMs"), int) and res["ttlMs"] >= 0, f"{what} needs \"ttlMs\", an integer >= 0")
    need(res.get("cacheScope") in ("public", "private"), f"{what} needs \"cacheScope\": \"public\" or \"private\"")


def discover(ctx):
    res = result_of(talk(ctx, req(1, "server/discover")), 1)
    need(VERSION in (res.get("supportedVersions") or []), f"supportedVersions should include {VERSION!r}, got {res.get('supportedVersions')!r}")
    need(isinstance(res.get("capabilities"), dict) and "tools" in res["capabilities"], "capabilities should declare \"tools\"")
    cacheable(res, "the server/discover result")


def lists_tools(ctx):
    res = result_of(talk(ctx, req("a", "tools/list")), "a")
    tools = res.get("tools")
    need(isinstance(tools, list), "the tools/list result needs a \"tools\" array")
    names = [t.get("name") for t in tools]
    need(sorted(names) == ["lookup_ticket", "search_docs"], f"serve exactly lookup_ticket and search_docs, got {names}")
    for t in tools:
        s = t.get("inputSchema")
        need(isinstance(s, dict) and s.get("type") == "object", f"{t['name']}: \"inputSchema\" must be a JSON Schema object with \"type\": \"object\"")
        need("input_schema" not in t, f"{t['name']}: MCP spells it inputSchema (camelCase), not input_schema")
        need(isinstance(t.get("description"), str) and len(t["description"].split()) >= 8, f"{t['name']}: keep the full description; the model chooses tools by it")
        need(s.get("required"), f"{t['name']}: keep the required argument from dispatch.tools")
        need((t.get("annotations") or {}).get("readOnlyHint") is True, f"{t['name']} only reads: set annotations.readOnlyHint to true")
    cacheable(res, "the tools/list result")


def calls_tool(ctx):
    res = result_of(talk(ctx, req(2, "tools/call", {"name": "lookup_ticket", "arguments": {"ticket_id": "T-1042"}})), 2)
    content = res.get("content")
    need(isinstance(content, list) and content and content[0].get("type") == "text", "a tool result needs \"content\": [{\"type\": \"text\", \"text\": ...}]")
    need("double charge" in content[0].get("text", ""), "the text should be what dispatch.tools.lookup_ticket returns for T-1042")
    need(res.get("isError") is False, "a call that worked should say \"isError\": false")


def tool_error(ctx):
    res = result_of(talk(ctx, req(3, "tools/call", {"name": "lookup_ticket", "arguments": {"ticket_id": "T-9999"}})), 3)
    need(res.get("isError") is True, "a ToolError (no ticket T-9999) is a tool execution error: a normal result with \"isError\": true")
    text = " ".join(c.get("text", "") for c in res.get("content") or [])
    need("T-9999" in text, "put the tool's error text in content, so the model can read it and recover")


def unknown_tool(ctx):
    e = error_of(talk(ctx, req(4, "tools/call", {"name": "send_reply", "arguments": {"ticket_id": "T-1042", "body": "hi"}})), 4)
    need(e["code"] == -32602, f"an unknown tool is a protocol error with code -32602, got {e['code']}")


def needs_meta(ctx):
    e = error_of(talk(ctx, req(5, "tools/list", meta=None)), 5)
    need(e["code"] == -32602, f"a request without the required _meta fields gets -32602 (Invalid params), got {e['code']}")


def old_version(ctx):
    old = dict(META, **{"io.modelcontextprotocol/protocolVersion": "2025-11-25"})
    e = error_of(talk(ctx, req(6, "tools/list", meta=old)), 6)
    need(e["code"] == -32022, f"an unsupported version gets UnsupportedProtocolVersionError (-32022), got {e['code']}")
    data = e.get("data") or {}
    need(VERSION in (data.get("supported") or []) and data.get("requested") == "2025-11-25",
         "the error's data needs \"supported\" (your versions) and \"requested\" (what the client asked for)")


def bad_messages(ctx):
    out = talk(ctx, "{not json", {"jsonrpc": "2.0", "method": "notifications/cancelled", "params": {"requestId": 99}},
               req(7, "no/such_method"), req(8, "server/discover"))
    parse = [r for r in out if r.get("id") is None and "error" in r]
    need(parse and parse[0]["error"].get("code") == -32700, "a line that is not JSON gets a -32700 Parse error with \"id\": null")
    e = error_of(out, 7)
    need(e["code"] == -32601, f"an unknown method gets -32601 (Method not found), got {e['code']}")
    result_of(out, 8)
    need(len(out) == 3, f"4 lines in, 3 answers expected (a notification gets none); got {len(out)}")


EXERCISES = {
    "4.4": {
        "title": "Lesson 4.4 · A stdio MCP server for Dispatch's tickets",
        "checks": [
            Check("Answers server/discover with versions, capabilities and cache hints", discover,
                  "TODO 2: return resultType, supportedVersions, capabilities {\"tools\": {}}, ttlMs and cacheScope."),
            Check("Lists lookup_ticket and search_docs as valid MCP tools", lists_tools,
                  "TODO 3: map each dispatch Tool to name, description, inputSchema and annotations.readOnlyHint; add ttlMs and cacheScope."),
            Check("tools/call runs the tool and returns text content", calls_tool,
                  "TODO 4: call tool.fn(WORLD, **arguments) and wrap the text in content, with isError false."),
            Check("A failing tool is a result with isError true", tool_error,
                  "TODO 4: catch ToolError and return its text as content with isError true; do not turn it into a JSON-RPC error."),
            Check("An unknown tool is a JSON-RPC error -32602", unknown_tool,
                  "TODO 4: a name that is not one of your tools raises RpcError(-32602, ...)."),
            Check("A request without _meta is rejected with -32602", needs_meta,
                  "TODO 1: check params._meta for protocolVersion and clientCapabilities on every request."),
            Check("An unsupported protocol version gets -32022 with the supported list", old_version,
                  "TODO 1: raise RpcError(-32022, 'Unsupported protocol version', {'supported': [...], 'requested': ...})."),
            Check("Bad lines, unknown methods and notifications are handled", bad_messages,
                  "TODO 5: answer bad JSON with -32700 and id null, unknown methods with -32601, and never answer a notification."),
        ],
    }
}
