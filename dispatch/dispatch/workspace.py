"""The workspace jail. YOU write this file (Lessons 8.2 and 8.3).

Every path a file tool touches goes through Workspace.resolve() first. It returns the full path when the path
lands inside the workspace root, and raises OutsideWorkspace otherwise. dispatch/files_tool.py (given) calls it
before it opens anything.

The order matters: resolve first, then check. Resolving follows "..", turns an absolute path into itself, and
follows symbolic links, so the check sees where the path really goes.

  TODO 1: in __init__, resolve the root once; in resolve(), build (root / path).resolve().
  TODO 2: refuse anything that is not inside the root with OutsideWorkspace. Compare paths, not strings:
          "/work/ws-evil" starts with the string "/work/ws" but is not inside it (Path.is_relative_to).

Check your work:  python -m check 8.3
"""
from __future__ import annotations

from pathlib import Path


class OutsideWorkspace(ValueError):
    """A path that resolves outside the workspace root."""


class Workspace:
    def __init__(self, root):
        self.root = Path(root)  # TODO 1

    def resolve(self, path: str) -> Path:
        # TODO 1 and TODO 2: this starter trusts the path as given.
        return self.root / path
