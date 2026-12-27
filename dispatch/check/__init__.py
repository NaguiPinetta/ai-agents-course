"""`python -m check <exercise>`: runs your Dispatch against recorded model responses (cassettes), offline.

Every check is one fact about what your harness did: the tools it called and in what order (trajectory),
why it stopped (limits), whether side effects waited for a yes (approvals), and what it recorded (trace).
Network access is blocked while checks run, so nothing here can call a model or need an API key.
"""
from __future__ import annotations

import importlib
import socket
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable


class NetworkBlocked(RuntimeError):
    pass


def block_network() -> None:
    def refuse(*a, **k):
        raise NetworkBlocked("network access is blocked during checks (the course checks run offline)")
    socket.socket.connect = refuse
    socket.socket.connect_ex = refuse
    socket.create_connection = refuse
    socket.getaddrinfo = refuse


@dataclass
class Check:
    name: str
    test: Callable  # test(ctx) -> None; raise Problem (or AssertionError) with a short reason to fail
    hint: str


class Problem(AssertionError):
    pass


def need(cond, why: str) -> None:
    if not cond:
        raise Problem(why)


class Ctx:
    """What a check can use. `root` is the learner's Dispatch folder."""

    def __init__(self, root: Path):
        self.root = root
        self._cache: dict = {}

    def module(self, name: str):
        if name not in self._cache:
            for k in [k for k in sys.modules if k == name or k.startswith(name + ".")]:
                del sys.modules[k]
            self._cache[name] = importlib.import_module(name)
        return self._cache[name]

    def cassette(self, name: str):
        from dispatch.cassette import ReplayModel
        return ReplayModel(self.root / "cassettes" / f"{name}.json")

    def world_and_tools(self):
        from dispatch.tools import toolbox
        from dispatch.world import World
        w = World()
        return w, toolbox(w)


def run_checks(checks: list[Check], root: Path) -> list[dict]:
    ctx = Ctx(root)
    out = []
    for c in checks:
        try:
            c.test(ctx)
            out.append({"name": c.name, "pass": True})
        except AssertionError as e:
            out.append({"name": c.name, "pass": False, "why": str(e) or "condition not met", "hint": c.hint})
        except NetworkBlocked as e:
            out.append({"name": c.name, "pass": False, "why": str(e), "hint": "Use the model you are given; do not call a provider in a check."})
        except Exception as e:  # noqa: BLE001 - the learner's code raised
            out.append({"name": c.name, "pass": False, "why": f"your code raised {type(e).__name__}: {e}", "hint": c.hint})
    return out
