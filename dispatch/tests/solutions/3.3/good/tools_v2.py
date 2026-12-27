"""Dispatch's tools, written for a model (Lesson 3.3 good solution)."""
from __future__ import annotations

import re

from .tools import Tool, ToolBox, ToolError, send_reply
from .world import World

MAX_RESULT_CHARS = 1200
ID = re.compile(r"^T-\d{4}$")
HOW_TO_RECOVER = ("Ticket ids look like T-1042: a capital T, a hyphen and four digits. Copy the id exactly from the "
                  "user's message. For policy or how-to questions that need no ticket, use search_docs instead.")


def lookup_ticket(world: World, ticket_id: str) -> str:
    if not ID.match(ticket_id):
        raise ToolError(f"{ticket_id!r} is not a ticket id. {HOW_TO_RECOVER}")
    t = world.tickets.get(ticket_id)
    if not t:
        raise ToolError(f"No ticket {ticket_id} exists. {HOW_TO_RECOVER}")
    lines = [f"{ticket_id} [{t['status']}] {t['subject']}", f"customer: {t['customer']} <{t['email']}>"]
    lines += [f"- {m}" for m in t["messages"]]
    lines += [f"note: {n}" for n in t.get("notes", [])]
    return "\n".join(lines)


def search_docs(world: World, query: str) -> str:
    words = [w for w in query.lower().split() if len(w) > 2]
    scored = sorted(((sum(w in text.lower() for w in words), name, text) for name, text in world.docs.items()), reverse=True)
    hits = [(n, t) for s, n, t in scored if s > 0][:2]
    if not hits:
        return "No matching docs. Try other keywords, for example one product word and one problem word."
    out = "\n".join(f"[{n}] {t}" for n, t in hits)
    if len(out) <= MAX_RESULT_CHARS:
        return out
    hint = (f"\n[truncated: showing {{shown}} of {len(out)} characters. Search again with narrower, more specific "
            "keywords to get the part you need.]")
    room = MAX_RESULT_CHARS - len(hint.format(shown=MAX_RESULT_CHARS))
    return out[:room] + hint.format(shown=room)


def update_ticket(world: World, ticket_id: str, status: str, note: str | None = None) -> str:
    t = world.tickets.get(ticket_id)
    if not t:
        raise ToolError(f"No ticket {ticket_id} exists. {HOW_TO_RECOVER}")
    old, t["status"] = t["status"], status
    if note:
        t.setdefault("notes", []).append(note)
    return f"{ticket_id} status changed from {old} to {status}" + (" with a note." if note else ".")


def tools() -> list[Tool]:
    return [
        Tool("lookup_ticket",
             "Read one support ticket by its id: its status, subject, customer, the customer's messages and any "
             "internal notes. Use it before you answer, reply to or update a ticket, so you work from what the "
             "customer actually wrote. Do not use it to find policies or how-tos; search_docs does that. "
             "Ticket ids look like T-1042.",
             {"type": "object", "properties": {
                 "ticket_id": {"type": "string", "description": "The ticket id exactly as written, for example T-1042"}},
              "required": ["ticket_id"], "additionalProperties": False},
             lookup_ticket),
        Tool("search_docs",
             "Search the team's internal docs (policies, setup guides and how-tos) by keywords and return up to two "
             "matching docs, each with its name in brackets. Use it to find what the team promises customers before "
             "you draft a reply. Long results are truncated: search again with narrower keywords for the rest.",
             {"type": "object", "properties": {
                 "query": {"type": "string", "description": "Two to five keywords, for example 'refund duplicate charge'"}},
              "required": ["query"], "additionalProperties": False},
             search_docs),
        Tool("send_reply",
             "Send a reply email to the customer of one ticket. This leaves the building, so a person must approve it "
             "first, and a denial means the reply was not sent. Use it only after you have read the ticket and the "
             "relevant doc. Write the full reply text; nobody edits it after you.",
             {"type": "object", "properties": {
                 "ticket_id": {"type": "string", "description": "The ticket id, for example T-1042"},
                 "body": {"type": "string", "description": "The full reply text, as the customer will read it"}},
              "required": ["ticket_id", "body"], "additionalProperties": False},
             send_reply, effect="send"),
        Tool("update_ticket",
             "Change the status of one ticket and optionally add an internal note that the customer never sees. Use "
             "pending when the team is waiting on someone, closed when the customer's problem is solved, and open to "
             "reopen. A person must approve every change. Read the ticket first with lookup_ticket.",
             {"type": "object", "properties": {
                 "ticket_id": {"type": "string", "description": "The ticket id, for example T-1042"},
                 "status": {"type": "string", "enum": ["open", "pending", "closed"], "description": "The new status"},
                 "note": {"type": "string", "description": "Optional internal note: one or two sentences on why"}},
              "required": ["ticket_id", "status"], "additionalProperties": False},
             update_ticket, effect="write"),
    ]


def toolbox(world: World | None = None) -> ToolBox:
    return ToolBox(tools(), world or World())
