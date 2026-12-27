---
title: "Code: assemble a streamed tool call"
after: "**Assemble, then parse, then act.**"
timeout: 8
---
Write `collect(events)`. `events` is a list of dicts shaped like Anthropic stream events (`message_start`,
`content_block_start`, `content_block_delta`, `content_block_stop`, `message_delta`, `message_stop`, plus `ping`
and event types you do not know, which you ignore). Return `(text, calls, stop)`:

- `text`: all `text_delta` pieces joined, in order;
- `calls`: one dict `{"id", "name", "input"}` per `tool_use` block, in block-index order, with `input` parsed from
  the `partial_json` pieces of that block (an empty buffer means `{}`);
- `stop`: the `stop_reason` from `message_delta`, or `None` if the stream ended without one.

A `tool_use` block that never received its `content_block_stop` is not a call: leave it out.

```python starter
import json

def collect(events):
    return "", [], None
```

```python tests
def start(i, kind, **kw):
    return {"type": "content_block_start", "index": i, "content_block": {"type": kind, **kw}}

def tool(i, cid, name):
    return start(i, "tool_use", id=cid, name=name, input={})

def js(i, piece):
    return {"type": "content_block_delta", "index": i, "delta": {"type": "input_json_delta", "partial_json": piece}}

def txt(i, piece):
    return {"type": "content_block_delta", "index": i, "delta": {"type": "text_delta", "text": piece}}

def stop_block(i):
    return {"type": "content_block_stop", "index": i}

def end(reason):
    return [{"type": "message_delta", "delta": {"stop_reason": reason}, "usage": {"output_tokens": 50}}, {"type": "message_stop"}]

BEGIN = {"type": "message_start", "message": {"content": [], "usage": {"input_tokens": 10}}}

def run(events):
    try:
        return get("collect")(events)
    except Fail:
        raise
    except Exception as e:
        raise Fail(f"collect() raised {type(e).__name__}: {e}")

def test_one_call():
    """Pieces of one block are joined, then parsed at content_block_stop"""
    ev = [BEGIN, tool(0, "toolu_01", "lookup_ticket"), js(0, ""), js(0, '{"ticket'), js(0, '_id": "T-10'), js(0, '42"}'), stop_block(0)] + end("tool_use")
    text, calls, stop = run(ev)
    expect(calls, [{"id": "toolu_01", "name": "lookup_ticket", "input": {"ticket_id": "T-1042"}}])
    expect(stop, "tool_use")

def test_text_and_two_calls():
    """Text first, then two tool calls, each with its own buffer"""
    ev = [BEGIN, start(0, "text", text=""), txt(0, "Reading "), txt(0, "both."), stop_block(0),
          tool(1, "toolu_01", "lookup_ticket"), js(1, '{"ticket_id": '), js(1, '"T-1"}'), stop_block(1),
          tool(2, "toolu_02", "search_docs"), js(2, '{"query": "ref'), js(2, 'und"}'), stop_block(2)] + end("tool_use")
    text, calls, stop = run(ev)
    expect(text, "Reading both.")
    expect([c["input"] for c in calls], [{"ticket_id": "T-1"}, {"query": "refund"}], "Keep one buffer per block index.")

def test_ping_and_unknown():
    """ping and unknown event types are ignored"""
    ev = [BEGIN, {"type": "ping"}, tool(0, "toolu_01", "lookup_ticket"), {"type": "ping"}, js(0, '{"ticket_id": "T-9"}'),
          {"type": "some_future_event", "data": 1}, stop_block(0)] + end("tool_use")
    text, calls, stop = run(ev)
    expect([c["input"] for c in calls], [{"ticket_id": "T-9"}])

def test_empty_input():
    """A tool with no arguments has an empty buffer: its input is {}"""
    ev = [BEGIN, tool(0, "toolu_01", "list_open_tickets"), stop_block(0)] + end("tool_use")
    expect(run(ev)[1], [{"id": "toolu_01", "name": "list_open_tickets", "input": {}}])

def test_cut_stream():
    """A block that never closed is not a call, and there is no stop reason"""
    ev = [BEGIN, tool(0, "toolu_01", "send_reply"), js(0, '{"ticket_id": "T-1", "body": "Dear cust')]
    text, calls, stop = run(ev)
    expect(calls, [], "Parse and return a tool_use block only after its content_block_stop.")
    expect(stop, None)
```

```python solution
import json

def collect(events):
    blocks, done, text, stop = {}, [], [], None
    for e in events:
        t = e.get("type")
        if t == "content_block_start":
            blocks[e["index"]] = {**e["content_block"], "buf": ""}
        elif t == "content_block_delta":
            d = e["delta"]
            if d.get("type") == "input_json_delta":
                blocks[e["index"]]["buf"] += d["partial_json"]
            elif d.get("type") == "text_delta":
                text.append(d["text"])
        elif t == "content_block_stop":
            b = blocks[e["index"]]
            if b["type"] == "tool_use":
                done.append((e["index"], {"id": b["id"], "name": b["name"], "input": json.loads(b["buf"] or "{}")}))
        elif t == "message_delta":
            stop = e["delta"].get("stop_reason")
    return "".join(text), [c for _, c in sorted(done, key=lambda x: x[0])], stop
```

```python wrong
# expect: Keep one buffer per block index.
import json

def collect(events):
    buf, calls, text, stop, cur = "", [], [], None, None
    for e in events:
        t = e.get("type")
        if t == "content_block_start" and e["content_block"]["type"] == "tool_use":
            cur = e["content_block"]
        elif t == "content_block_delta":
            d = e["delta"]
            if d.get("type") == "input_json_delta":
                buf += d["partial_json"]
            elif d.get("type") == "text_delta":
                text.append(d["text"])
        elif t == "content_block_stop" and cur:
            try:
                calls.append({"id": cur["id"], "name": cur["name"], "input": json.loads(buf or "{}")})
            except ValueError:
                calls.append({"id": cur["id"], "name": cur["name"], "input": {}})
            cur = None
        elif t == "message_delta":
            stop = e["delta"].get("stop_reason")
    return "".join(text), calls, stop
```

```python wrong
# expect: Parse and return a tool_use block only after its content_block_stop.
import json

def collect(events):
    blocks, text, stop = {}, [], None
    for e in events:
        t = e.get("type")
        if t == "content_block_start":
            blocks[e["index"]] = {**e["content_block"], "buf": ""}
        elif t == "content_block_delta":
            d = e["delta"]
            if d.get("type") == "input_json_delta":
                blocks[e["index"]]["buf"] += d["partial_json"]
            elif d.get("type") == "text_delta":
                text.append(d["text"])
        elif t == "message_delta":
            stop = e["delta"].get("stop_reason")
    calls = []
    for b in blocks.values():
        if b["type"] == "tool_use":
            try:
                args = json.loads(b["buf"] or "{}")
            except ValueError:
                args = {"_partial": b["buf"]}
            calls.append({"id": b["id"], "name": b["name"], "input": args})
    return "".join(text), calls, stop
```
