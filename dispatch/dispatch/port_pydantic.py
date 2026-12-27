"""Dispatch ported to Pydantic AI. YOU write this file (Lesson 11.7).

Same behaviour, new harness: the three tools, an approval before send_reply, and a turn limit. Nothing here calls
a model. A Pydantic AI `FunctionModel` replays a course cassette through Dispatch's own `ReplayModel`, so the
cassette's `expect` blocks still check what the harness sent back.

Needs:  pip install pydantic-ai-slim==2.81.0     (the check skips itself when it is not installed)

The shape (see tools/replay-probe/probe.py in the course repo for a smaller version):

    run_ported(cassette_path, approve, max_turns=8) -> (stop, answer, calls)
      stop    "done" or "max_turns"
      answer  the model's final text ("" when the run did not finish)
      calls   every tool call the model asked for, in order, as (name, args): ("lookup_ticket", {"ticket_id": ...})
              including a send_reply that a person refused.

  TODO 1: to_neutral(messages): turn Pydantic AI's messages into Dispatch's neutral conversation (dispatch/model.py):
          UserPromptPart -> {"role": "user", ...}; ModelResponse -> {"role": "assistant", "turn": Turn(...)};
          ToolReturnPart -> {"role": "tool", "call_id", "name", "content", "is_error": False};
          RetryPromptPart -> the same with is_error True.
  TODO 2: build the model: a FunctionModel whose function calls replay.complete(to_neutral(messages), box.specs())
          and returns a ModelResponse of TextPart and ToolCallPart (keep the cassette's call ids). Record each
          requested call in `calls` here, as (name, args): Pydantic AI may run the tools of one turn at the same
          time, so the order they finish in is not the order the model asked in.
  TODO 3: register lookup_ticket and search_docs with @agent.tool_plain and send_reply with requires_approval=True.
          Every tool runs through box.call(...), so Dispatch's own validation and log still apply.
  TODO 4: output_type=[str, DeferredToolRequests]. When the run ends with DeferredToolRequests, ask approve(name, args)
          for each approval and resume with DeferredToolResults; a no is ToolDenied("denied: ...").
  TODO 5: pass UsageLimits(request_limit=max_turns); when it raises UsageLimitExceeded, return stop "max_turns".

Check your work:  python -m check 11.7
"""
from __future__ import annotations

from pydantic_ai import Agent, DeferredToolRequests, DeferredToolResults, ToolDenied  # noqa: F401
from pydantic_ai.exceptions import UsageLimitExceeded  # noqa: F401
from pydantic_ai.messages import (ModelRequest, ModelResponse, RetryPromptPart, TextPart,  # noqa: F401
                                  ToolCallPart, ToolReturnPart, UserPromptPart)
from pydantic_ai.models.function import FunctionModel  # noqa: F401
from pydantic_ai.usage import UsageLimits  # noqa: F401

from dispatch.cassette import ReplayModel
from dispatch.model import ToolCall, Turn  # noqa: F401
from dispatch.tools import toolbox
from dispatch.world import World


def to_neutral(messages) -> list:
    """TODO 1."""
    return []


def run_ported(cassette_path, approve, max_turns: int = 8):
    replay = ReplayModel(cassette_path)
    box = toolbox(World())
    calls: list = []
    # TODO 2 to TODO 5
    return "max_turns", "", calls
