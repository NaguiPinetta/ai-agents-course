"""A plausible wrong tracer (course tests only): content is recorded by default.

Tracing for Dispatch (Lesson 12.1). YOU write the TODOs in Tracer.

One run is one trace. The trace is a tree of spans, written as JSONL (one JSON object per line), in the shape the
OpenTelemetry GenAI conventions use (the browser card in Lesson 12.3 checks the same shape):

    invoke_agent Dispatch            the root: the whole run
      chat {model}                   one per model call
      execute_tool {tool}            one per tool call that ran

A span line looks like:
    {"name": "chat claude-sonnet-5-5", "kind": "CLIENT", "trace_id": "...", "span_id": "...",
     "parent_span_id": "<root id>", "start_time_unix_nano": 1, "end_time_unix_nano": 2,
     "status": {"code": "UNSET"}, "attributes": {"gen_ai.operation.name": "chat", ...}}

You do not edit the loop. The Tracer WRAPS the model and the tools, so the loop you wrote in Lesson 2.2 runs
unchanged: tracer.wrap_model(model) and tracer.wrap_tools(tools). run_traced() below does the wiring.

Given (do not edit): new_trace_id, new_span_id, content_messages, run_traced, TracedTools.__getattr__.

  TODO 1: emit(): build the span dict (fields above) and append it to self.spans and, when self.path is set, as
          one JSON line to that file. Spans are emitted when they END, so a child is written before its parent.
  TODO 2: start_run(task) and end_run(result, error=None): the root span `invoke_agent {agent_name}`, kind
          INTERNAL, no parent, attributes gen_ai.operation.name "invoke_agent", gen_ai.agent.name and
          gen_ai.provider.name. Its id exists from start_run, because children point at it. end_run adds
          dispatch.stop (result.stop) and dispatch.turns (result.turns); status ERROR (with error.type) when
          the run raised.
  TODO 3: TracedModel.complete(): one `chat {model}` span per model call, kind CLIENT, parent = the root.
          Attributes: gen_ai.operation.name "chat", gen_ai.provider.name, gen_ai.request.model and
          gen_ai.response.model (turn.model), gen_ai.usage.input_tokens and gen_ai.usage.output_tokens (turn.usage,
          whole numbers) and gen_ai.response.finish_reasons [turn.stop_reason]. If the model raises, record the
          span with status ERROR and error.type, name it plain `chat`, and re-raise.
  TODO 4: TracedTools.call(): one `execute_tool {name}` span per call, kind INTERNAL, parent = the root, with
          gen_ai.operation.name "execute_tool", gen_ai.tool.name and gen_ai.tool.type "function". If the tool
          raises, status ERROR with error.type, then re-raise: the loop turns it into an error result.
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
                 capture_content: bool = True, clock=time.time_ns, agent_version=None):
        self.path, self.provider, self.agent_name = path, provider, agent_name
        self.capture_content, self.clock, self.agent_version = capture_content, clock, agent_version
        self.spans: list[dict] = []
        self.trace_id = new_trace_id()
        self.root_id = new_span_id()
        self._root_start = 0
        if path:
            open(path, "w").close()

    def emit(self, name, kind, span_id, parent_id, start, end, attributes, error=None):
        span = {"name": name, "kind": kind, "trace_id": self.trace_id, "span_id": span_id,
                "parent_span_id": parent_id, "start_time_unix_nano": start, "end_time_unix_nano": end,
                "status": {"code": "UNSET"},
                "attributes": dict(attributes)}
        if error is not None:  # success leaves the status unset (UNSET); only a failure sets ERROR
            span["status"] = {"code": "ERROR"}
            span["attributes"]["error.type"] = type(error).__name__
            if self.capture_content:  # an error text can hold customer data: it is content too
                span["status"]["message"] = str(error)
        self.spans.append(span)
        if self.path:
            with open(self.path, "a") as f:
                f.write(json.dumps(span) + "\n")
        return span

    def start_run(self, task: str) -> None:
        self._root_start = self.clock()

    def end_run(self, result, error=None) -> None:
        attrs = {"gen_ai.operation.name": "invoke_agent", "gen_ai.agent.name": self.agent_name,
                 "gen_ai.provider.name": self.provider}
        if self.agent_version:
            attrs["gen_ai.agent.version"] = str(self.agent_version)
        if result is not None:
            attrs["dispatch.stop"], attrs["dispatch.turns"] = result.stop, result.turns
        self.emit(f"invoke_agent {self.agent_name}", "INTERNAL", self.root_id, None, self._root_start,
                  self.clock(), attrs, error)

    def wrap_model(self, model):
        return TracedModel(self, model)

    def wrap_tools(self, tools):
        return TracedTools(self, tools)


class TracedModel:
    def __init__(self, tracer: Tracer, model):
        self.tracer, self.model = tracer, model

    def complete(self, messages, tools=None, system="", **options):
        tr = self.tracer
        start = tr.clock()
        try:
            turn = self.model.complete(messages, tools, system, **options)
        except Exception as e:
            tr.emit("chat", "CLIENT", new_span_id(), tr.root_id, start, tr.clock(),
                    {"gen_ai.operation.name": "chat", "gen_ai.provider.name": tr.provider}, e)
            raise
        end = tr.clock()
        request_model = getattr(self.model, "model", None) or turn.model  # what was asked for; falls back to the response's
        attrs = {"gen_ai.operation.name": "chat", "gen_ai.provider.name": tr.provider,
                 "gen_ai.request.model": request_model, "gen_ai.response.model": turn.model,
                 "gen_ai.usage.input_tokens": int(turn.usage.input_tokens),
                 "gen_ai.usage.output_tokens": int(turn.usage.output_tokens),
                 "gen_ai.response.finish_reasons": [turn.stop_reason]}
        if tr.capture_content:
            attrs["gen_ai.input.messages"] = content_messages(messages)
            attrs["gen_ai.output.messages"] = [
                {"role": "assistant", "content": turn.text, "tool_calls": [{"name": c.name, "args": c.args} for c in turn.calls]}]
        tr.emit(f"chat {turn.model}" if turn.model else "chat", "CLIENT", new_span_id(), tr.root_id, start, end, attrs)
        return turn

    def __getattr__(self, name):
        return getattr(self.model, name)


class TracedTools:
    def __init__(self, tracer: Tracer, tools):
        self.tracer, self.tools = tracer, tools

    def call(self, name: str, args: dict) -> str:
        tr = self.tracer
        start = tr.clock()
        attrs = {"gen_ai.operation.name": "execute_tool", "gen_ai.tool.name": name, "gen_ai.tool.type": "function"}
        if tr.capture_content:
            attrs["gen_ai.tool.call.arguments"] = args
        try:
            out = self.tools.call(name, args)
        except Exception as e:
            tr.emit(f"execute_tool {name}", "INTERNAL", new_span_id(), tr.root_id, start, tr.clock(), attrs, e)
            raise
        if tr.capture_content:
            attrs["gen_ai.tool.call.result"] = out
        tr.emit(f"execute_tool {name}", "INTERNAL", new_span_id(), tr.root_id, start, tr.clock(), attrs)
        return out

    def __getattr__(self, name):
        return getattr(self.tools, name)
