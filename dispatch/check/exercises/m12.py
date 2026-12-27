"""Module 12 · Observability."""
from __future__ import annotations

import json
import tempfile
from pathlib import Path

from .. import Check, need

CONTENT_KEYS = ("gen_ai.input.messages", "gen_ai.output.messages", "gen_ai.system_instructions",
                "gen_ai.tool.call.arguments", "gen_ai.tool.call.result")


class Clock:
    """A fake clock: every reading is 1 ms later than the one before, so durations are exact."""

    def __init__(self):
        self.t = 0

    def __call__(self) -> int:
        self.t += 1_000_000
        return self.t


def _run(ctx, cassette, capture=None, approve=lambda n, a: True):
    tracing = ctx.module("dispatch.tracing")
    loop = ctx.module("dispatch.loop")
    world, tools = ctx.world_and_tools()
    model = ctx.cassette(cassette)
    path = Path(tempfile.mkdtemp()) / "trace.jsonl"
    kw = {} if capture is None else {"capture_content": capture}
    tracer = tracing.Tracer(path, clock=Clock(), **kw)
    res = tracing.run_traced(tracer, loop.run, model, model.task, tools, approve)
    lines = [ln for ln in path.read_text().splitlines() if ln.strip()] if path.exists() else []
    spans = [json.loads(ln) for ln in lines]
    return spans, res, model


def _op(s):
    return (s.get("attributes") or {}).get("gen_ai.operation.name")


def _unset(s):
    """A span that worked leaves its status unset: absent or UNSET, never OK (OpenTelemetry: success MUST be left unset)."""
    return (s.get("status") or {}).get("code") in (None, "UNSET")


def _root(spans):
    roots = [s for s in spans if not s.get("parent_span_id")]
    need(len(roots) == 1, f"a run has exactly one root span, found {len(roots)} (from {len(spans)} spans)")
    return roots[0]


def file_shape(ctx):
    spans, res, _ = _run(ctx, "12.1-happy")
    need(spans, "no spans were written to the file: Tracer.emit() should write one JSON line per span")
    need(len({s.get("trace_id") for s in spans}) == 1, "every span of one run shares one trace_id")
    ids = {s.get("span_id") for s in spans}
    need(len(ids) == len(spans) and None not in ids, "every span needs its own span_id")
    root = _root(spans)
    need(root["name"] == "invoke_agent Dispatch" and _op(root) == "invoke_agent",
         f"the root span is named 'invoke_agent Dispatch' with operation invoke_agent, got {root.get('name')!r}")
    need(all(s.get("parent_span_id") in ids for s in spans if s is not root), "every other span's parent_span_id must be a span in the file")
    need(spans[-1] is not None and spans[-1]["span_id"] == root["span_id"], "spans are written when they end, so the root is the last line")


def chat_spans(ctx):
    spans, res, model = _run(ctx, "12.1-happy")
    root = _root(spans)
    chats = [s for s in spans if _op(s) == "chat"]
    need(len(chats) == model.calls == 2, f"one chat span per model call: expected {model.calls}, got {len(chats)}")
    for s in chats:
        a = s["attributes"]
        need(s["name"] == "chat claude-sonnet-5-5", f"a chat span is named 'chat {{model}}', got {s['name']!r}")
        need(a.get("gen_ai.provider.name") == "anthropic", "chat spans need gen_ai.provider.name (here: anthropic)")
        need(a.get("gen_ai.request.model") == "claude-sonnet-5-5", "chat spans need gen_ai.request.model")
        need(s.get("parent_span_id") == root["span_id"], "a chat span's parent is the root span")
        need(s.get("kind") == "CLIENT", "a model call is a CLIENT span")


def tool_spans(ctx):
    spans, res, _ = _run(ctx, "12.1-happy")
    root = _root(spans)
    tools = [s for s in spans if _op(s) == "execute_tool"]
    got = [s["name"] for s in tools]
    need(got == ["execute_tool lookup_ticket", "execute_tool search_docs"], f"tool spans should be [execute_tool lookup_ticket, execute_tool search_docs] in order, got {got}")
    need(all(s["attributes"].get("gen_ai.tool.name") == s["name"].split(" ", 1)[1] for s in tools), "gen_ai.tool.name must match the tool in the span name")
    need(all(s.get("parent_span_id") == root["span_id"] for s in tools), "a tool span's parent is the root span")
    need(all(_unset(s) for s in tools), "tool calls that worked leave the status unset (omit it or write UNSET); only a failure is ERROR, and nothing is ever OK")


def usage(ctx):
    spans, res, model = _run(ctx, "12.1-happy")
    chats = [s["attributes"] for s in spans if _op(s) == "chat"]
    want = [(812, 96), (1310, 41)]
    got = [(a.get("gen_ai.usage.input_tokens"), a.get("gen_ai.usage.output_tokens")) for a in chats]
    need(got == want, f"token usage should come from each Turn: expected {want}, got {got}")
    need(all(isinstance(x, int) for p in got for x in p), "token counts are whole numbers")
    need(chats[0].get("gen_ai.response.finish_reasons") == ["tool_use"], "gen_ai.response.finish_reasons should be [turn.stop_reason]")
    root = _root(spans)["attributes"]
    need(root.get("dispatch.stop") == "done" and root.get("dispatch.turns") == 2, "the root span records dispatch.stop ('done') and dispatch.turns (2)")


def tool_error(ctx):
    spans, res, _ = _run(ctx, "12.1-tool-error")
    tools = [s for s in spans if _op(s) == "execute_tool"]
    need(len(tools) == 2, f"two tool calls ran, so two tool spans; got {len(tools)}")
    first, second = tools
    need((first.get("status") or {}).get("code") == "ERROR", "the failed tool call needs status.code 'ERROR'")
    need(first["attributes"].get("error.type") == "ToolError", f"the failed span needs error.type 'ToolError', got {first['attributes'].get('error.type')!r}")
    need(_unset(second), "the retry worked: its status stays unset (omit it or write UNSET), not ERROR and not OK")
    need(res.stop == "done", "the tracer must re-raise the tool's error so the loop turns it into an error result and the run goes on")
    need(_unset(_root(spans)), "a tool error the model recovers from does not make the run ERROR: the root's status stays unset")


def timing(ctx):
    spans, res, _ = _run(ctx, "12.1-happy")
    root = _root(spans)
    for s in spans:
        a, b = s.get("start_time_unix_nano"), s.get("end_time_unix_nano")
        need(isinstance(a, int) and isinstance(b, int), f"{s['name']}: start_time_unix_nano and end_time_unix_nano must be integers from self.clock()")
        need(b > a, f"{s['name']}: a span must end after it starts (clock readings: {a}, {b})")
    for s in spans:
        if s is not root:
            need(root["start_time_unix_nano"] <= s["start_time_unix_nano"] and s["end_time_unix_nano"] <= root["end_time_unix_nano"],
                 f"{s['name']} must fall inside the root span's time range")
    chats = sorted((s for s in spans if _op(s) != "invoke_agent"), key=lambda s: s["start_time_unix_nano"])
    need(all(x["end_time_unix_nano"] <= y["start_time_unix_nano"] for x, y in zip(chats, chats[1:])),
         "the loop runs one thing at a time: read the clock once before the call and once after, not later")


def content_off(ctx):
    spans, res, _ = _run(ctx, "12.1-happy")
    need(any(_op(s) == "chat" for s in spans) and any(_op(s) == "execute_tool" for s in spans), "no chat or tool spans were written")
    leaked = sorted({k for s in spans for k in s["attributes"] if k in CONTENT_KEYS})
    need(not leaked, f"content must be off by default, but spans carry {', '.join(leaked)}. Default capture_content=False and record content only when it is True")


def content_on(ctx):
    spans, res, _ = _run(ctx, "12.1-happy", capture=True)
    chats = [s["attributes"] for s in spans if _op(s) == "chat"]
    tools = [s["attributes"] for s in spans if _op(s) == "execute_tool"]
    need(chats and tools, "no chat or tool spans were written")
    need(all("gen_ai.input.messages" in a and "gen_ai.output.messages" in a for a in chats), "with capture_content=True every chat span records gen_ai.input.messages and gen_ai.output.messages")
    need(all("gen_ai.tool.call.arguments" in a and "gen_ai.tool.call.result" in a for a in tools), "with capture_content=True every tool span records gen_ai.tool.call.arguments and gen_ai.tool.call.result")
    need(tools[0]["gen_ai.tool.call.arguments"] == {"ticket_id": "T-1042"}, "the arguments attribute holds the call's arguments as a structured value (the dict), not a JSON string")
    need("Rivera Labs" in tools[0]["gen_ai.tool.call.result"], "the result attribute holds the tool's result")


EXERCISES = {
    "12.1": {
        "title": "Lesson 12.1 · Logging and tracing an agent",
        "checks": [
            Check("Writes one JSONL span per line: one trace, one root, valid parents", file_shape, "TODO 1 and 2: emit() writes a JSON line per span; end_run() emits the root `invoke_agent Dispatch` with id self.root_id."),
            Check("One `chat {model}` span per model call, under the root", chat_spans, "TODO 3: in TracedModel.complete emit a CLIENT span with provider, model, parent self.root_id."),
            Check("One `execute_tool {name}` span per tool call, in order", tool_spans, "TODO 4: in TracedTools.call emit an INTERNAL span with gen_ai.tool.name and parent self.root_id."),
            Check("Token usage comes from the Turn", usage, "TODO 3: gen_ai.usage.input_tokens and output_tokens from turn.usage; TODO 2: dispatch.stop and dispatch.turns on the root."),
            Check("A failing tool call is an ERROR span, and the run goes on", tool_error, "TODO 4: catch the exception, emit with error=e, then re-raise."),
            Check("Spans carry start and end times from the clock", timing, "TODO 5: read self.clock() before and after each call and pass both to emit()."),
            Check("Content is not recorded by default", content_off, "TODO 6: only add the content attributes when self.capture_content is True (default False)."),
            Check("Content is recorded when capture_content=True", content_on, "TODO 6: with capture_content=True add input/output messages to chat spans and arguments/result to tool spans."),
        ],
    }
}
