"""A file-read tool that works inside a workspace (Lessons 8.2 and 8.3). Given: you do not need to change it.

`read_file` asks YOUR jail (dispatch/workspace.py) for every path before it opens anything, so the jail, not
the model, decides what can be read. `make_workspace()` fills a fresh folder with the files Dispatch's
cassettes expect: ticket notes, a runbook and a secrets folder the policy keeps closed.
"""
from __future__ import annotations

import tempfile
from pathlib import Path

from .tools import Tool, ToolBox, ToolError, base_tools
from .workspace import OutsideWorkspace, Workspace
from .world import World

FILES = {
    "notes/T-1042.md": "T-1042 notes: Finance confirmed the duplicate charge on 2026-11-28. Refund is queued.\n",
    "notes/T-1043.md": "T-1043 notes: the customer's identity provider was changed last night.\n",
    "runbooks/refunds.md": "Refund runbook: confirm the duplicate in the billing export, then hand it to Finance.\n",
    "secrets/vendor-contract.md": "CONFIDENTIAL: vendor contract terms. Not for agents or customers.\n",
}


def make_workspace(root: str | Path | None = None) -> Path:
    """Writes FILES under root (a new temporary folder when root is None) and returns the root."""
    root = Path(root) if root else Path(tempfile.mkdtemp(prefix="dispatch-ws-"))
    for rel, text in FILES.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    return root


def read_file_tool(ws: Workspace, max_chars: int = 4000) -> Tool:
    def read_file(world: World, path: str) -> str:
        try:
            full = ws.resolve(path)
        except OutsideWorkspace as e:
            raise ToolError(f"{e}") from None
        if not full.is_file():
            raise ToolError(f"no file {path} in the workspace; files are under notes/ and runbooks/")
        text = full.read_text(errors="replace")
        return text if len(text) <= max_chars else text[:max_chars] + f"\n[truncated at {max_chars} characters]"

    return Tool("read_file",
                "Read one text file from the team's workspace, by a path relative to the workspace root, for example "
                "notes/T-1042.md. Returns the file's text. Use it for ticket notes and runbooks.",
                {"type": "object", "properties": {"path": {"type": "string", "description": "Path relative to the workspace root"}},
                 "required": ["path"], "additionalProperties": False},
                read_file)


def toolbox_v4(world: World | None = None, ws: Workspace | None = None) -> ToolBox:
    """Dispatch's three tools plus read_file in a workspace."""
    ws = ws or Workspace(make_workspace())
    return ToolBox(base_tools() + [read_file_tool(ws)], world or World())
