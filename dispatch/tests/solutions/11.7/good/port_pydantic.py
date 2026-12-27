"""Dispatch ported to Pydantic AI (Lesson 11.7 reference solution)."""
from __future__ import annotations

from pydantic_ai import Agent, DeferredToolRequests, DeferredToolResults, ToolDenied
from pydantic_ai.exceptions import UsageLimitExceeded
from pydantic_ai.messages import (ModelRequest, ModelResponse, RetryPromptPart, TextPart, ToolCallPart,
                                  ToolReturnPart, UserPromptPart)
from pydantic_ai.models.function import FunctionModel
from pydantic_ai.usage import UsageLimits

from dispatch.cassette import ReplayModel
from dispatch.model import ToolCall, Turn
from dispatch.tools import toolbox
from dispatch.world import World


def to_neutral(messages) -> list:
    out = []
    for m in messages:
        if isinstance(m, ModelRequest):
            for p in m.parts:
                if isinstance(p, UserPromptPart):
                    out.append({"role": "user", "content": p.content if isinstance(p.content, str) else str(p.content)})
                elif isinstance(p, ToolReturnPart):
                    out.append({"role": "tool", "call_id": p.tool_call_id, "name": p.tool_name,
                                "content": str(p.content), "is_error": False})
                elif isinstance(p, RetryPromptPart):
                    out.append({"role": "tool", "call_id": p.tool_call_id, "name": p.tool_name or "",
                                "content": p.model_response(), "is_error": True})
        elif isinstance(m, ModelResponse):
            text = " ".join(p.content for p in m.parts if isinstance(p, TextPart))
            calls = [ToolCall(p.tool_call_id, p.tool_name, p.args_as_dict()) for p in m.parts if isinstance(p, ToolCallPart)]
            out.append({"role": "assistant", "turn": Turn(text, calls, "tool_use" if calls else "end_turn")})
    return out


def run_ported(cassette_path, approve, max_turns: int = 8):
    replay = ReplayModel(cassette_path)
    box = toolbox(World())
    calls: list = []

    def respond(messages, info):
        turn = replay.complete(to_neutral(messages), box.specs())
        calls.extend((c.name, c.args) for c in turn.calls)  # in the order the model asked, whatever order tools finish in
        parts = ([TextPart(turn.text)] if turn.text else [])
        parts += [ToolCallPart(c.name, c.args, tool_call_id=c.id) for c in turn.calls]
        return ModelResponse(parts=parts)

    agent = Agent(FunctionModel(respond), output_type=[str, DeferredToolRequests])

    @agent.tool_plain
    def lookup_ticket(ticket_id: str) -> str:
        """Look up one support ticket by its id."""
        return box.call("lookup_ticket", {"ticket_id": ticket_id})

    @agent.tool_plain
    def search_docs(query: str) -> str:
        """Search the team's internal docs by keywords."""
        return box.call("search_docs", {"query": query})

    @agent.tool_plain(requires_approval=True)
    def send_reply(ticket_id: str, body: str) -> str:
        """Send a reply email to the customer of a ticket."""
        return box.call("send_reply", {"ticket_id": ticket_id, "body": body})

    limits = UsageLimits(request_limit=max_turns)
    try:
        result = agent.run_sync(replay.task, usage_limits=limits)
        while isinstance(result.output, DeferredToolRequests):
            answers = DeferredToolResults()
            for call in result.output.approvals:
                args = call.args_as_dict()
                ok = approve(call.tool_name, args)
                answers.approvals[call.tool_call_id] = True if ok else ToolDenied("denied: a person did not approve this action")
            result = agent.run_sync(message_history=result.all_messages(), deferred_tool_results=answers, usage_limits=limits)
    except UsageLimitExceeded:
        return "max_turns", "", calls
    return "done", result.output, calls
