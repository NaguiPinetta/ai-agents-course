"""Dispatch's tools, written for a model. YOU write this file (Lesson 3.3), using what Lessons 3.1 to 3.3 teach.

`tools.py` stays as it is: this file builds a new toolbox from the same classes (`Tool`, `ToolBox`, `ToolError`).
Your 2.2 loop runs it unchanged, because a ToolBox has the same methods whatever tools it holds.

Check your work:  python -m check 3.3
"""
from __future__ import annotations

from .tools import Tool, ToolBox, ToolError, base_tools, send_reply  # noqa: F401  (reuse these; do not edit tools.py)
from .world import World

MAX_RESULT_CHARS = 1200  # the longest text search_docs may return, hint included


# TODO 1: write lookup_ticket(world, ticket_id) again, with errors that help the model recover.
#         An unknown or malformed id raises ToolError with a message that says what ids look like
#         (for example T-1042) and that search_docs answers policy and how-to questions without a ticket.


# TODO 2: write search_docs(world, query) again, so a long result is cut at MAX_RESULT_CHARS characters
#         and ends with a hint that says it was truncated and how to get the rest (a narrower query).
#         A short result comes back unchanged, with no hint.


# TODO 3: write update_ticket(world, ticket_id, status, note=None). It sets the ticket's status, adds the note
#         (if any) to the ticket's "notes" list, and returns a line that names the ticket and its new status.


def toolbox(world: World | None = None) -> ToolBox:
    """The v1 toolbox: lookup_ticket, search_docs, send_reply and update_ticket."""
    # TODO 4: write a description for every tool that a model can act on: what it does, when to use it and when
    #         not, what it returns. At least 40 words each, and every argument described.
    # TODO 5: add update_ticket with an input schema: ticket_id (string, required), status (string, required,
    #         enum open, pending, closed), note (string, optional), additionalProperties false.
    #         It changes data, so give it effect="write": the loop then asks a person first.
    return ToolBox(base_tools(), world or World())
