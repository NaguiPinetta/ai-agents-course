"""Dispatch's tools and the toolbox the loop calls them through.

A tool is a plain function plus what the model needs to know about it (name, description, JSON Schema) and
what the harness needs to know (its effect: read, write or send). The toolbox checks arguments before a tool
runs and logs every call, so a check can compare what happened with what should have happened.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

from .world import World


class ToolError(Exception):
    """A tool call that cannot run: unknown tool, bad arguments, or the tool itself refused."""


@dataclass
class Tool:
    name: str
    description: str
    input_schema: dict
    fn: Callable
    effect: str = "read"  # "read" | "write" | "send"

    def spec(self) -> dict:
        return {"name": self.name, "description": self.description, "input_schema": self.input_schema}


_TYPES = {"string": str, "integer": int, "number": (int, float), "boolean": bool, "object": dict, "array": list}


def validate_args(schema: dict, args) -> None:
    """A small JSON Schema subset: object, required, property types, enum, additionalProperties false."""
    if not isinstance(args, dict):
        raise ToolError("arguments must be a JSON object")
    props = schema.get("properties", {})
    missing = [k for k in schema.get("required", []) if k not in args]
    if missing:
        raise ToolError(f"missing required argument(s): {', '.join(missing)}")
    for k, v in args.items():
        if k not in props:
            if schema.get("additionalProperties") is False:
                raise ToolError(f"unknown argument: {k}")
            continue
        t = props[k].get("type")
        if t and not (isinstance(v, _TYPES[t]) and not (t in ("integer", "number") and isinstance(v, bool))):
            raise ToolError(f"argument {k} should be {t}, got {type(v).__name__}")
        if "enum" in props[k] and v not in props[k]["enum"]:
            raise ToolError(f"argument {k} must be one of {props[k]['enum']}")


@dataclass
class ToolBox:
    tools: list
    world: World
    log: list = field(default_factory=list)  # {"name", "args", "status": "ok" | "error"}

    def __post_init__(self):
        self.by_name = {t.name: t for t in self.tools}

    def specs(self) -> list[dict]:
        return [t.spec() for t in self.tools]

    def has(self, name: str) -> bool:
        return name in self.by_name

    def needs_approval(self, name: str) -> bool:
        return self.has(name) and self.by_name[name].effect != "read"

    def call(self, name: str, args: dict) -> str:
        """Runs one tool and returns its result as text. Raises ToolError when the call cannot run."""
        try:
            if name not in self.by_name:
                raise ToolError(f"no tool named {name!r}; available: {', '.join(self.by_name)}")
            tool = self.by_name[name]
            validate_args(tool.input_schema, args)
            out = str(tool.fn(self.world, **args))
        except ToolError:
            self.log.append({"name": name, "args": args, "status": "error"})
            raise
        self.log.append({"name": name, "args": args, "status": "ok"})
        return out


# ---------- the first three tools (Module 2) ----------

def lookup_ticket(world: World, ticket_id: str) -> str:
    t = world.tickets.get(ticket_id)
    if not t:
        raise ToolError(f"no ticket {ticket_id}; ticket ids look like T-1042")
    return (f"{ticket_id} [{t['status']}] {t['subject']}\ncustomer: {t['customer']} <{t['email']}>\n"
            + "\n".join(f"- {m}" for m in t["messages"]))


def search_docs(world: World, query: str) -> str:
    words = [w for w in query.lower().split() if len(w) > 2]
    scored = sorted(((sum(w in text.lower() for w in words), name, text) for name, text in world.docs.items()), reverse=True)
    hits = [(n, t) for s, n, t in scored if s > 0][:2]
    return "\n".join(f"[{n}] {t}" for n, t in hits) or "no matching docs"


def send_reply(world: World, ticket_id: str, body: str) -> str:
    t = world.tickets.get(ticket_id)
    if not t:
        raise ToolError(f"no ticket {ticket_id}")
    world.outbox.append({"ticket_id": ticket_id, "to": t["email"], "body": body})
    return f"reply sent to {t['email']}"


def base_tools() -> list[Tool]:
    return [
        Tool("lookup_ticket",
             "Look up one support ticket by its id. Use it before answering anything about a ticket. "
             "Returns the status, subject, customer and the customer's messages.",
             {"type": "object", "properties": {"ticket_id": {"type": "string", "description": "Ticket id, for example T-1042"}},
              "required": ["ticket_id"], "additionalProperties": False},
             lookup_ticket),
        Tool("search_docs",
             "Search the team's internal docs (policies and how-tos) by keywords. Use it to find what the team "
             "promises customers before you draft a reply. Returns up to two matching docs.",
             {"type": "object", "properties": {"query": {"type": "string", "description": "A few keywords, for example 'refund duplicate charge'"}},
              "required": ["query"], "additionalProperties": False},
             search_docs),
        Tool("send_reply",
             "Send a reply email to the customer of a ticket. This leaves the building: a person must approve "
             "it first. Use it only after you have read the ticket and the relevant doc.",
             {"type": "object", "properties": {"ticket_id": {"type": "string", "description": "Ticket id"},
                                               "body": {"type": "string", "description": "The full reply text"}},
              "required": ["ticket_id", "body"], "additionalProperties": False},
             send_reply, effect="send"),
    ]


def toolbox(world: World | None = None) -> ToolBox:
    return ToolBox(base_tools(), world or World())
