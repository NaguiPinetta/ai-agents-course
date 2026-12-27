"""The workspace jail (Lesson 8.2): every path a tool touches must resolve inside one root folder."""
from __future__ import annotations

from pathlib import Path


class OutsideWorkspace(ValueError):
    """A path that resolves outside the workspace root."""


class Workspace:
    def __init__(self, root):
        self.root = Path(root).resolve()

    def resolve(self, path: str) -> Path:
        full = (self.root / path).resolve()
        if not str(full).startswith(str(self.root)):  # a plausible mistake: a string prefix, not a path check
            raise OutsideWorkspace(f"{path} is outside the workspace; use a path relative to the workspace root")
        return full
