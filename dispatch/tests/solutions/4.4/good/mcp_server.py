"""Dispatch's ticket tools as a stdio MCP server (spec revision 2026-07-28), standard library only.

Run it:   python -m dispatch.mcp_server
It reads one JSON-RPC message per line on stdin and writes one per line on stdout. Logs go to stderr.
"""
from __future__ import annotations

import json
import sys

from .tools import ToolError, base_tools, validate_args
from .world import World

VERSION = "2026-07-28"
SUPPORTED = [VERSION]
SERVER_INFO = {"name": "dispatch-tickets", "version": "0.4.0"}
META = "io.modelcontextprotocol/"
SERVED = ("lookup_ticket", "search_docs")   # read-only; send_reply stays in the harness, behind approval

WORLD = World()
TOOLS = {t.name: t for t in base_tools() if t.name in SERVED}


class RpcError(Exception):
    def __init__(self, code: int, message: str, data=None):
        super().__init__(message)
        self.code, self.message, self.data = code, message, data


def tool_definition(t) -> dict:
    return {"name": t.name, "description": t.description, "inputSchema": t.input_schema,
            "annotations": {"readOnlyHint": True, "openWorldHint": False}}


def complete(body: dict, cacheable: bool = False) -> dict:
    out = {"resultType": "complete", **body, "_meta": {META + "serverInfo": SERVER_INFO}}
    if cacheable:
        out.update(ttlMs=60_000, cacheScope="public")
    return out


def check_meta(params: dict) -> None:
    meta = params.get("_meta")
    if not isinstance(meta, dict) or META + "protocolVersion" not in meta or META + "clientCapabilities" not in meta:
        raise RpcError(-32602, "Invalid params: _meta needs io.modelcontextprotocol/protocolVersion and clientCapabilities")
    asked = meta[META + "protocolVersion"]
    if asked not in SUPPORTED:
        raise RpcError(-32022, "Unsupported protocol version", {"supported": SUPPORTED, "requested": asked})


def discover(params: dict) -> dict:
    return complete({"supportedVersions": SUPPORTED, "capabilities": {"tools": {}},
                     "instructions": "Read-only access to Dispatch support tickets and the team's docs."}, cacheable=True)


def list_tools(params: dict) -> dict:
    return complete({"tools": [tool_definition(t) for t in TOOLS.values()]}, cacheable=True)


def call_tool(params: dict) -> dict:
    name, args = params.get("name"), params.get("arguments", {})
    if not isinstance(name, str):
        raise RpcError(-32602, "Invalid params: tools/call needs a tool name")
    if name not in TOOLS:
        raise RpcError(-32602, f"Unknown tool: {name}")
    tool = TOOLS[name]
    try:
        validate_args(tool.input_schema, args)
        text, failed = str(tool.fn(WORLD, **args)), False
    except ToolError as e:
        text, failed = f"{e}", True
    return complete({"content": [{"type": "text", "text": text}], "isError": failed})


METHODS = {"server/discover": discover, "tools/list": list_tools, "tools/call": call_tool}


def handle(msg) -> dict | None:
    """One parsed message in, one response out (None for a notification)."""
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0" or not isinstance(msg.get("method"), str):
        rid = msg.get("id") if isinstance(msg, dict) else None
        return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32600, "message": "Invalid Request"}}
    if "id" not in msg:
        return None                                    # a notification: never answer it
    rid = msg["id"]
    try:
        params = msg.get("params") or {}
        if not isinstance(params, dict):
            raise RpcError(-32602, "Invalid params: params must be an object")
        if msg["method"] not in METHODS:
            raise RpcError(-32601, f"Method not found: {msg['method']}")
        check_meta(params)
        return {"jsonrpc": "2.0", "id": rid, "result": METHODS[msg["method"]](params)}
    except RpcError as e:
        err = {"code": e.code, "message": e.message}
        if e.data is not None:
            err["data"] = e.data
        return {"jsonrpc": "2.0", "id": rid, "error": err}
    except Exception as e:                             # a bug in the server, not in the request
        print(f"[dispatch-tickets] internal error: {e!r}", file=sys.stderr)
        return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32603, "message": "Internal error"}}


def main() -> None:
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            out = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}
        else:
            out = handle(msg)
        if out is not None:
            sys.stdout.write(json.dumps(out) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
