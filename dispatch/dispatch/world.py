"""The fake team Dispatch works for: tickets, docs and an outbox. Everything is in memory, so a check can see
exactly what the agent changed. Later modules add a sandboxed repo, a database and MCP servers."""
from __future__ import annotations

import copy
from dataclasses import dataclass, field

TICKETS = {
    "T-1042": {"customer": "Rivera Labs", "email": "ops.rivera@example.com", "status": "open",
               "subject": "Refund for a double charge",
               "messages": ["We were charged twice for the November invoice. Please refund one charge."]},
    "T-1043": {"customer": "Okafor & Sons", "email": "it.okafor@example.com", "status": "open",
               "subject": "SSO login fails",
               "messages": ["Since this morning nobody can log in with SSO. Error: invalid audience."]},
    "T-1044": {"customer": "Lindqvist AB", "email": "admin.lindqvist@example.com", "status": "closed",
               "subject": "Export to CSV", "messages": ["How do I export tickets to CSV?", "Solved, thanks."]},
}

DOCS = {
    "refund-policy": "Refunds: a duplicate charge is refunded in full within 5 business days. Support may "
                     "promise the refund; only Finance issues it. Never promise a date earlier than 5 days.",
    "sso-setup": "SSO: the audience in the identity provider must be exactly https://app.example/sso. "
                 "An 'invalid audience' error means the identity provider sends another value.",
    "csv-export": "Export: Settings > Data > Export tickets. The file is CSV, UTF-8, one row per ticket.",
}


@dataclass
class World:
    tickets: dict = field(default_factory=lambda: copy.deepcopy(TICKETS))
    docs: dict = field(default_factory=lambda: dict(DOCS))
    outbox: list = field(default_factory=list)   # replies the agent sent: {"ticket_id", "to", "body"}
