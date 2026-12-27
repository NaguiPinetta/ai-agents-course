---
title: "Code: agent metrics from spans"
after: "**Percentiles by nearest rank.**"
timeout: 8
---
Write `percentile(values, p)` and `summarize(spans, rates)`.

`percentile` uses the **nearest-rank** method: sort the values, take rank `ceil(p / 100 * n)` (at least 1), and
return the value at that rank (counted from 1). An empty list gives `None`.

`summarize` gets span dicts from many runs (grouped by `trace_id`) and `rates`, the price in dollars per million
tokens: `{"input": 2.0, "output": 10.0}`. A run's root span has no `parent_span_id`; it carries
`attributes["dispatch.stop"]` and `attributes["dispatch.turns"]`. Return a dict with:

- `runs`: number of runs.
- `completion_rate`: share of runs whose `dispatch.stop` is `"done"`.
- `turns_per_run`: mean of `dispatch.turns`.
- `tokens_per_run`: mean of input plus output tokens, summed over the run's `chat` spans (`gen_ai.operation.name`).
- `cost_per_run`: mean dollars per run from those tokens and `rates`.
- `tool_error_rate`: `execute_tool` spans with `status.code` `"ERROR"`, divided by all `execute_tool` spans.
- `approval_rate`: among tool spans with attribute `dispatch.approval`, the share equal to `"granted"` (the other value is `"denied"`); `None` when no span has it.
- `p50_ms` and `p95_ms`: nearest-rank percentiles of the root spans' durations, in milliseconds.
- `stop_mix`: a dict from each `dispatch.stop` value to its count.

Round the rates and means to 4 decimals. Only count `chat` spans for tokens: the root also may report usage.

```python starter
def percentile(values, p):
    return None

def summarize(spans, rates):
    return {}
```

```python tests
MS = 1_000_000
N = [0]

def span(trace, parent, op, start, end, attrs=None, error=False):
    N[0] += 1
    a = {"gen_ai.operation.name": op}
    a.update(attrs or {})
    return {"trace_id": trace, "span_id": f"s{N[0]}", "parent_span_id": parent, "name": op,
            "start_time_unix_nano": start * MS, "end_time_unix_nano": end * MS,
            "status": {"code": "ERROR" if error else "UNSET"}, "attributes": a}

def run_spans(trace, ms, stop, turns, chats, tools=()):
    """chats: [(in, out)]; tools: [(error, approval or None)]"""
    root = span(trace, None, "invoke_agent", 0, ms, {"dispatch.stop": stop, "dispatch.turns": turns})
    out = [root]
    for i, o in chats:
        out.append(span(trace, root["span_id"], "chat", 1, 2, {"gen_ai.usage.input_tokens": i, "gen_ai.usage.output_tokens": o}))
    for err, appr in tools:
        out.append(span(trace, root["span_id"], "execute_tool", 2, 3, {"dispatch.approval": appr} if appr else {}, error=err))
    return out

RATES = {"input": 2.0, "output": 10.0}
SPANS = (run_spans("t1", 1000, "done", 2, [(1000, 100), (1500, 50)], [(False, None), (False, "granted")])
         + run_spans("t2", 3000, "max_turns", 4, [(2000, 200)] * 4, [(True, None), (True, None), (False, "denied")])
         + run_spans("t3", 2000, "done", 2, [(1000, 100), (1000, 100)], [(False, None)])
         + run_spans("t4", 9000, "done", 3, [(500, 60)] * 3, []))

def summary():
    try:
        return get("summarize")(SPANS, RATES)
    except Fail:
        raise
    except Exception as e:
        raise Fail(f"summarize() raised {type(e).__name__}: {e}")

def test_percentile():
    """Nearest rank: rank = ceil(p/100 * n)"""
    p = get("percentile")
    expect(p([10, 20, 30, 40], 50), 20, "50th percentile of 4 values: rank ceil(0.5 * 4) = 2, so the 2nd smallest.")
    expect(p([40, 10, 30, 20], 95), 40)
    expect(p([5], 50), 5)
    expect(p([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 90), 9)
    expect(p([], 50), None)

def test_counts():
    """Runs, completion, turns, stop mix"""
    s = summary()
    expect(s.get("runs"), 4)
    expect(s.get("completion_rate"), 0.75)
    expect(s.get("turns_per_run"), 2.75)
    expect(s.get("stop_mix"), {"done": 3, "max_turns": 1})

def test_tokens_and_cost():
    """Tokens and cost per run come from chat spans only"""
    s = summary()
    # run tokens: t1 2650, t2 8800, t3 2200, t4 1680 -> mean 3832.5
    expect(s.get("tokens_per_run"), 3832.5, "Sum gen_ai.usage.input_tokens + output_tokens over the chat spans of each run, then average the runs.")
    # cost: t1 .002*1+... computed per run, then the mean
    expect(s.get("cost_per_run"), 0.0103, "cost = input_tokens * rate_in / 1e6 + output_tokens * rate_out / 1e6, per run; then the mean.")

def test_rates():
    """Tool error rate and approval rate"""
    s = summary()
    expect(s.get("tool_error_rate"), 0.3333, "2 failed tool spans out of 6.")
    expect(s.get("approval_rate"), 0.5, "Only spans that carry dispatch.approval count: one granted, one denied.")

def test_latency():
    """Latency percentiles of the root spans, in milliseconds"""
    s = summary()
    expect(s.get("p50_ms"), 2000, "Root durations are 1000, 3000, 2000 and 9000 ms: rank ceil(0.5 * 4) = 2 is 2000.")
    expect(s.get("p95_ms"), 9000)
```

```python solution
import math

def percentile(values, p):
    if not values:
        return None
    xs = sorted(values)
    rank = max(1, math.ceil(p / 100 * len(xs)))
    return xs[rank - 1]

def summarize(spans, rates):
    roots = [s for s in spans if not s.get("parent_span_id")]
    ops = lambda s: s["attributes"].get("gen_ai.operation.name")
    tokens, cost = [], []
    for r in roots:
        chats = [s["attributes"] for s in spans if s["trace_id"] == r["trace_id"] and ops(s) == "chat"]
        i = sum(a.get("gen_ai.usage.input_tokens", 0) for a in chats)
        o = sum(a.get("gen_ai.usage.output_tokens", 0) for a in chats)
        tokens.append(i + o)
        cost.append(i * rates["input"] / 1e6 + o * rates["output"] / 1e6)
    tools = [s for s in spans if ops(s) == "execute_tool"]
    asked = [s["attributes"]["dispatch.approval"] for s in tools if "dispatch.approval" in s["attributes"]]
    mix = {}
    for r in roots:
        k = r["attributes"]["dispatch.stop"]
        mix[k] = mix.get(k, 0) + 1
    n = len(roots)
    ms = [(r["end_time_unix_nano"] - r["start_time_unix_nano"]) // 1_000_000 for r in roots]
    return {
        "runs": n,
        "completion_rate": round(mix.get("done", 0) / n, 4),
        "turns_per_run": round(sum(r["attributes"]["dispatch.turns"] for r in roots) / n, 4),
        "tokens_per_run": round(sum(tokens) / n, 4),
        "cost_per_run": round(sum(cost) / n, 4),
        "tool_error_rate": round(sum(s["status"]["code"] == "ERROR" for s in tools) / len(tools), 4) if tools else 0.0,
        "approval_rate": round(asked.count("granted") / len(asked), 4) if asked else None,
        "p50_ms": percentile(ms, 50),
        "p95_ms": percentile(ms, 95),
        "stop_mix": mix,
    }
```

```python wrong
# expect: Root durations are 1000, 3000, 2000 and 9000 ms: rank ceil(0.5 * 4) = 2 is 2000.
import math

def percentile(values, p):
    if not values:
        return None
    xs = sorted(values)
    return xs[int(p / 100 * len(xs))]

def summarize(spans, rates):
    roots = [s for s in spans if not s.get("parent_span_id")]
    ops = lambda s: s["attributes"].get("gen_ai.operation.name")
    tokens, cost = [], []
    for r in roots:
        chats = [s["attributes"] for s in spans if s["trace_id"] == r["trace_id"] and ops(s) == "chat"]
        i = sum(a.get("gen_ai.usage.input_tokens", 0) for a in chats)
        o = sum(a.get("gen_ai.usage.output_tokens", 0) for a in chats)
        tokens.append(i + o)
        cost.append(i * rates["input"] / 1e6 + o * rates["output"] / 1e6)
    tools = [s for s in spans if ops(s) == "execute_tool"]
    asked = [s["attributes"]["dispatch.approval"] for s in tools if "dispatch.approval" in s["attributes"]]
    mix = {}
    for r in roots:
        k = r["attributes"]["dispatch.stop"]
        mix[k] = mix.get(k, 0) + 1
    n = len(roots)
    ms = [(r["end_time_unix_nano"] - r["start_time_unix_nano"]) // 1_000_000 for r in roots]
    return {
        "runs": n,
        "completion_rate": round(mix.get("done", 0) / n, 4),
        "turns_per_run": round(sum(r["attributes"]["dispatch.turns"] for r in roots) / n, 4),
        "tokens_per_run": round(sum(tokens) / n, 4),
        "cost_per_run": round(sum(cost) / n, 4),
        "tool_error_rate": round(sum(s["status"]["code"] == "ERROR" for s in tools) / len(tools), 4) if tools else 0.0,
        "approval_rate": round(asked.count("granted") / len(asked), 4) if asked else None,
        "p50_ms": percentile(ms, 50),
        "p95_ms": percentile(ms, 95),
        "stop_mix": mix,
    }
```
