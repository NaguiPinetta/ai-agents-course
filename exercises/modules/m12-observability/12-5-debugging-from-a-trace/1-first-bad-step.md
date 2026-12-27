---
title: "Code: find the first bad step"
after: "**Four shapes of a bad step.**"
timeout: 8
---
Write `first_bad_step(spans)`. `spans` are the span dicts of ONE run. Go through them in order of
`start_time_unix_nano` and return `(span_id, category)` for the first span that matches a rule, or `(None, None)`
for a clean run. The rules, in this order of priority for one span:

- `"tool_error"`: an `execute_tool` span whose `status.code` is `"ERROR"`.
- `"cut_off"`: a `chat` span whose `gen_ai.response.finish_reasons` contains `"max_tokens"`.
- `"context_blowup"`: a `chat` span whose `gen_ai.usage.input_tokens` is more than 3 times the input tokens of the
  `chat` span before it.
- `"repeated_call"`: an `execute_tool` span with the same `gen_ai.tool.name` and the same
  `gen_ai.tool.call.arguments` as the `execute_tool` span right before it (the previous tool span, whichever chat
  spans lie between). Report the second one.

Tool arguments are only there when the run captured content. A tool span without the arguments attribute never
counts as a repeat.

```python starter
def first_bad_step(spans):
    return (None, None)
```

```python tests
MS = 1_000_000
N = [0]

def tool(name, args=None, start=0, error=False):
    N[0] += 1
    a = {"gen_ai.operation.name": "execute_tool", "gen_ai.tool.name": name}
    if args is not None:
        a["gen_ai.tool.call.arguments"] = args
    return {"span_id": f"s{N[0]}", "name": f"execute_tool {name}", "start_time_unix_nano": start * MS,
            "status": {"code": "ERROR" if error else "UNSET"}, "attributes": a}

def chat(tokens_in, start=0, finish="tool_use"):
    N[0] += 1
    return {"span_id": f"s{N[0]}", "name": "chat m", "start_time_unix_nano": start * MS, "status": {"code": "UNSET"},
            "attributes": {"gen_ai.operation.name": "chat", "gen_ai.usage.input_tokens": tokens_in,
                           "gen_ai.usage.output_tokens": 50, "gen_ai.response.finish_reasons": [finish]}}

def find(spans):
    try:
        return get("first_bad_step")(spans)
    except Fail:
        raise
    except Exception as e:
        raise Fail(f"first_bad_step() raised {type(e).__name__}: {e}")

def test_clean():
    """A healthy run has no bad step"""
    spans = [chat(800, 1), tool("lookup_ticket", {"ticket_id": "T-1"}, 2), chat(1200, 3, "end_turn")]
    expect(find(spans), (None, None))

def test_tool_error():
    """A failing tool span is the first bad step"""
    spans = [chat(800, 1), tool("lookup_ticket", {"ticket_id": "T-9"}, 2, error=True), chat(900, 3)]
    expect(find(spans), (spans[1]["span_id"], "tool_error"))

def test_order_by_time():
    """Spans may arrive in any order: the earliest bad one wins"""
    late = tool("send_reply", {}, 9, error=True)
    early = chat(900, 3, "max_tokens")
    spans = [late, chat(800, 1), early]
    expect(find(spans), (early["span_id"], "cut_off"), "Sort by start_time_unix_nano before you look for the first bad span.")

def test_blowup():
    """Input tokens that jump past 3 times the previous call"""
    spans = [chat(1000, 1), tool("search_docs", {"query": "x"}, 2), chat(2900, 3), tool("search_docs", {"query": "y"}, 4), chat(9000, 5)]
    expect(find(spans), (spans[4]["span_id"], "context_blowup"), "2900 is under 3 x 1000; 9000 is over 3 x 2900.")

def test_repeat():
    """The same tool with the same arguments twice in a row"""
    a = {"query": "sso"}
    spans = [chat(800, 1), tool("search_docs", a, 2), chat(900, 3), tool("search_docs", dict(a), 4), chat(1000, 5), tool("search_docs", {"query": "sso login"}, 6)]
    expect(find(spans), (spans[3]["span_id"], "repeated_call"), "Compare each tool span with the previous TOOL span, skipping chat spans.")

def test_repeat_needs_arguments():
    """Without captured arguments a repeat cannot be told from a retry"""
    spans = [chat(800, 1), tool("search_docs", None, 2), chat(900, 3), tool("search_docs", None, 4)]
    expect(find(spans), (None, None))
```

```python solution
def first_bad_step(spans):
    prev_chat, prev_tool = None, None
    for s in sorted(spans, key=lambda s: s["start_time_unix_nano"]):
        a = s["attributes"]
        op = a.get("gen_ai.operation.name")
        if op == "execute_tool":
            if s["status"]["code"] == "ERROR":
                return s["span_id"], "tool_error"
            args = a.get("gen_ai.tool.call.arguments")
            if (args is not None and prev_tool is not None and a["gen_ai.tool.name"] == prev_tool[0] and args == prev_tool[1]):
                return s["span_id"], "repeated_call"
            prev_tool = (a["gen_ai.tool.name"], args)
        elif op == "chat":
            if "max_tokens" in a.get("gen_ai.response.finish_reasons", []):
                return s["span_id"], "cut_off"
            n = a.get("gen_ai.usage.input_tokens", 0)
            if prev_chat is not None and n > 3 * prev_chat:
                return s["span_id"], "context_blowup"
            prev_chat = n
    return None, None
```

```python wrong
# expect: Sort by start_time_unix_nano before you look for the first bad span.
def first_bad_step(spans):
    prev_chat, prev_tool = None, None
    for s in spans:
        a = s["attributes"]
        op = a.get("gen_ai.operation.name")
        if op == "execute_tool":
            if s["status"]["code"] == "ERROR":
                return s["span_id"], "tool_error"
            args = a.get("gen_ai.tool.call.arguments")
            if (args is not None and prev_tool is not None and a["gen_ai.tool.name"] == prev_tool[0] and args == prev_tool[1]):
                return s["span_id"], "repeated_call"
            prev_tool = (a["gen_ai.tool.name"], args)
        elif op == "chat":
            if "max_tokens" in a.get("gen_ai.response.finish_reasons", []):
                return s["span_id"], "cut_off"
            n = a.get("gen_ai.usage.input_tokens", 0)
            if prev_chat is not None and n > 3 * prev_chat:
                return s["span_id"], "context_blowup"
            prev_chat = n
    return None, None
```
