"""Tracing for Dispatch (Lesson 12.1). YOU write the TODOs in Tracer.

One run is one trace. The trace is a tree of spans, written as JSONL (one JSON object per line), in the shape the
OpenTelemetry GenAI conventions use (the browser card in Lesson 12.3 checks the same shape):

    invoke_agent Dispatch            the root: the whole run
      chat {model}                   one per model call
      execute_tool {tool}            one per tool call that ran

A span line looks like:
    {"name": "chat claude-sonnet-5-5", "kind": "CLIENT", "trace_id": "...", "span_id": "...",
     "parent_span_id": "<root id>", "start_time_unix_nano": 1, "end_time_unix_nano": 2,
     "status": {"code": "UNSET"}, "attributes": {"gen_ai.operation.name": "chat", ...}}

Status: a span that worked leaves its status UNSET (OpenTelemetry says success MUST NOT be set to OK by
instrumentation libraries); only a failure writes {"code": "ERROR"}, with error.type.

You do not edit the loop. The Tracer WRAPS the model and the tools, so the loop you wrote in Lesson 2.2 runs
unchanged: tracer.wrap_model(model) and tracer.wrap_tools(tools). run_traced() below does the wiring.

Given (do not edit): new_trace_id, new_span_id, content_messages, run_traced, Tracer.__init__.

  TODO 1: emit(): build the span dict (fields above) and append it to self.spans and, when self.path is set, as
          one JSON line to that file. Spans are emitted when they END, so a child is written before its parent.
  TODO 2: start_run(task) and end_run(result, error=None): the root span `invoke_agent {agent_name}`, kind
          INTERNAL, no parent, attributes gen_ai.operation.name "invoke_agent", gen_ai.agent.name and
          gen_ai.provider.name. Its id exists from start_run, because children point at it. end_run adds
          dispatch.stop (result.stop) and dispatch.turns (result.turns); status ERROR (with error.type) when
          the run raised. When agent_version is set, the root also gets gen_ai.agent.version.
  TODO 3: TracedModel.complete(): one `chat {model}` span per model call, kind CLIENT, parent = the root.
          Attributes: gen_ai.operation.name "chat", gen_ai.provider.name, gen_ai.request.model (getattr(model, "model", None), else turn.model) and
          gen_ai.response.model (turn.model), gen_ai.usage.input_tokens and gen_ai.usage.output_tokens (turn.usage,
          whole numbers) and gen_ai.response.finish_reasons [turn.stop_reason]. If the model raises, record the
          span with status ERROR and error.type, name it plain `chat`, and re-raise.
  TODO 4: TracedTools.call(): one `execute_tool {name}` span per call, kind INTERNAL, parent = the root, with
          gen_ai.operation.name "execute_tool", gen_ai.tool.name and gen_ai.tool.type "function". If the tool
          raises, status ERROR with error.type (the error text only when capture_content: it can hold customer data), then re-raise: the loop turns it into an error result.
  TODO 5: timing: start_time_unix_nano before the call, end_time_unix_nano after it, both from self.clock().
  TODO 6: content is OFF by default. Only when self.capture_content is True: chat spans get
          gen_ai.input.messages (content_messages(messages)) and gen_ai.output.messages (the turn's text and calls);
          tool spans get gen_ai.tool.call.arguments (the args dict) and gen_ai.tool.call.result (the text). Store
          them as structured values, not JSON strings: the conventions say not to serialize them to strings.

Check your work:  python -m check 12.1
"""
from __future__ import annotations

import json
import secrets
import time

# ---------- given: do not edit ----------


def new_trace_id() -> str:
    return secrets.token_hex(16)


def new_span_id() -> str:
    return secrets.token_hex(8)


def content_messages(messages: list) -> list:
    """The conversation as plain data, for the opt-in content attributes."""
    out = []
    for m in messages:
        if m["role"] == "assistant":
            t = m["turn"]
            out.append({"role": "assistant", "content": t.text, "tool_calls": [{"name": c.name, "args": c.args} for c in t.calls]})
        elif m["role"] == "tool":
            out.append({"role": "tool", "name": m["name"], "content": m["content"]})
        else:
            out.append({"role": m["role"], "content": m["content"]})
    return out


def run_traced(tracer: "Tracer", run, model, task: str, tools, approve, **kw):
    """Runs the loop `run` (your loop.run) with the model and tools wrapped, inside one root span."""
    tracer.start_run(task)
    try:
        result = run(tracer.wrap_model(model), task, tracer.wrap_tools(tools), approve, **kw)
    except BaseException as e:
        tracer.end_run(None, error=e)
        raise
    tracer.end_run(result)
    return result


# ---------- yours ----------


class Tracer:
    def __init__(self, path=None, *, provider: str = "anthropic", agent_name: str = "Dispatch",
                 capture_content: bool = False, clock=time.time_ns, agent_version=None):
        self.path, self.provider, self.agent_name = path, provider, agent_name
        self.capture_content, self.clock, self.agent_version = capture_content, clock, agent_version
        self.spans: list[dict] = []
        self.trace_id = new_trace_id()
        self.root_id = new_span_id()     # the root span's id exists from the start: children point at it
        self._root_start = 0
        if path:
            open(path, "w").close()      # a fresh file for each run

    def emit(self, name, kind, span_id, parent_id, start, end, attributes, error=None):
        # TODO 1: build the span dict, append it to self.spans and (when self.path is set) to the file as one JSON line.
        return None

    def start_run(self, task: str) -> None:
        # TODO 2: remember when the run started.
        pass

    def end_run(self, result, error=None) -> None:
        # TODO 2: emit the root span `invoke_agent {self.agent_name}` (no parent, id self.root_id; add gen_ai.agent.version when self.agent_version is set).
        pass

    def wrap_model(self, model):
        return TracedModel(self, model)

    def wrap_tools(self, tools):
        return TracedTools(self, tools)


class TracedModel:
    def __init__(self, tracer: Tracer, model):
        self.tracer, self.model = tracer, model

    def complete(self, messages, tools=None, system="", **options):
        # TODO 3, 5, 6: time the call, then emit one `chat {model}` span (see the list at the top of the file).
        return self.model.complete(messages, tools, system, **options)

    def __getattr__(self, name):
        return getattr(self.model, name)


class TracedTools:
    def __init__(self, tracer: Tracer, tools):
        self.tracer, self.tools = tracer, tools

    def call(self, name: str, args: dict) -> str:
        # TODO 4, 5, 6: time the call, then emit one `execute_tool {name}` span. A tool that raises: status ERROR, then re-raise.
        return self.tools.call(name, args)

    def __getattr__(self, name):
        return getattr(self.tools, name)
