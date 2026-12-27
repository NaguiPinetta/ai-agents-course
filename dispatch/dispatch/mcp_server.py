"""Dispatch's ticket tools as a stdio MCP server (spec revision 2026-07-28), standard library only.  Lesson 4.4.

Run it:    python -m dispatch.mcp_server
Check it:  python -m check 4.4

It reads one JSON-RPC message per line on stdin and writes one per line on stdout. Anything else you want to
print goes to stderr: one stray print() on stdout breaks the client. It serves the two read-only tools from
dispatch.tools (import them; do not edit tools.py). send_reply stays in the harness, behind approval.
"""
from __future__ import annotations

import json
import sys

from .tools import ToolError, base_tools, validate_args  # noqa: F401  (you will need all three)
from .world import World

VERSION = "2026-07-28"
SUPPORTED = [VERSION]
SERVER_INFO = {"name": "dispatch-tickets", "version": "0.4.0"}
META = "io.modelcontextprotocol/"          # prefix of the reserved _meta keys
SERVED = ("lookup_ticket", "search_docs")

WORLD = World()
TOOLS = {t.name: t for t in base_tools() if t.name in SERVED}


class RpcError(Exception):
    """Raise it anywhere in a handler; handle() turns it into a JSON-RPC error response."""

    def __init__(self, code: int, message: str, data=None):
        super().__init__(message)
        self.code, self.message, self.data = code, message, data


def complete(body: dict, cacheable: bool = False) -> dict:
    """A final result: resultType "complete", the server's identity in _meta and, for discover and list
    results, the caching hints the spec requires."""
    out = {"resultType": "complete", **body, "_meta": {META + "serverInfo": SERVER_INFO}}
    if cacheable:
        out.update(ttlMs=60_000, cacheScope="public")
    return out


def check_meta(params: dict) -> None:
    # TODO 1: every request carries params["_meta"] with META + "protocolVersion" and META + "clientCapabilities".
    #   Missing either -> raise RpcError(-32602, "Invalid params: ...").
    #   A version not in SUPPORTED -> raise RpcError(-32022, "Unsupported protocol version",
    #                                                {"supported": SUPPORTED, "requested": <the version asked>}).
    pass


def discover(params: dict) -> dict:
    # TODO 2: return complete({...}, cacheable=True) with "supportedVersions" and "capabilities" ({"tools": {}}).
    raise RpcError(-32601, "server/discover is not written yet")


def tool_definition(t) -> dict:
    # TODO 3: an MCP tool definition: name, description, inputSchema (camelCase) and
    #   annotations {"readOnlyHint": True}. t is a dispatch.tools.Tool (name, description, input_schema, fn).
    return {"name": t.name}


def list_tools(params: dict) -> dict:
    return complete({"tools": [tool_definition(t) for t in TOOLS.values()]})   # TODO 3: cacheable


def call_tool(params: dict) -> dict:
    # TODO 4: read params["name"] and params.get("arguments", {}).
    #   Not one of TOOLS -> raise RpcError(-32602, "Unknown tool: ...")      (a protocol error)
    #   Otherwise validate_args(tool.input_schema, args), then text = str(tool.fn(WORLD, **args)).
    #   A ToolError is a tool execution error: return it as content with "isError": True.
    #   Success: complete({"content": [{"type": "text", "text": text}], "isError": False}).
    raise RpcError(-32601, "tools/call is not written yet")


METHODS = {"server/discover": discover, "tools/list": list_tools, "tools/call": call_tool}


def handle(msg) -> dict | None:
    """One parsed message in, one response out (None for a notification)."""
    # TODO 5a: a message that is not {"jsonrpc": "2.0", "method": <str>, ...} -> error -32600 "Invalid Request".
    # TODO 5b: a message without "id" is a notification: return None (never answer it).
    rid = msg.get("id")
    try:
        params = msg.get("params") or {}
        if msg.get("method") not in METHODS:
            raise RpcError(-32601, f"Method not found: {msg.get('method')}")
        check_meta(params)
        return {"jsonrpc": "2.0", "id": rid, "result": METHODS[msg["method"]](params)}
    except RpcError as e:
        err = {"code": e.code, "message": e.message}
        if e.data is not None:
            err["data"] = e.data
        return {"jsonrpc": "2.0", "id": rid, "error": err}


def main() -> None:
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue   # TODO 5c: answer {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}
        out = handle(msg)
        if out is not None:
            sys.stdout.write(json.dumps(out) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
