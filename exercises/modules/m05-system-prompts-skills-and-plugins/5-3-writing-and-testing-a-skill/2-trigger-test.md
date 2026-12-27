---
title: "Code: a trigger test"
after: "**A trigger test.**"
timeout: 8
---
Write `trigger_report(skill, queries, run, runs=3, threshold=0.5)`. `queries` is a list of
`{"query": str, "should_trigger": bool}`. `run(query)` runs your agent once, from a fresh start, and returns the list
of skill names it loaded (in a real harness: the `load_skill` calls in the trace). Call `run` exactly `runs` times per
query. The trigger rate is the fraction of runs that loaded `skill` (another skill does not count). A should-trigger
query passes if its rate is above `threshold`; a should-not query passes if its rate is below it. Return
`{"results": [{"query", "should_trigger", "rate", "passed"}, ...], "pass_rate": passed / total}`.

```python starter
def trigger_report(skill, queries, run, runs=3, threshold=0.5):
    results = []
    for q in queries:
        loaded = run(q["query"])
        results.append({"query": q["query"], "should_trigger": q["should_trigger"], "rate": 1.0 if loaded else 0.0, "passed": bool(loaded)})
    return {"results": results, "pass_rate": 0.0}
```

```python tests
class StubAgent:
    """A stub model behind a harness: for each query, a script of what each run loads, in order."""
    def __init__(self, script):
        self.script, self.calls = {k: list(v) for k, v in script.items()}, {}
    def __call__(self, query):
        self.calls[query] = self.calls.get(query, 0) + 1
        seq = self.script[query]
        if not seq:
            raise Fail(f"run() was called more often than runs for {query!r}")
        return seq.pop(0)

Q = [
    {"query": "we got billed twice for november", "should_trigger": True},
    {"query": "refund please, charged 2x", "should_trigger": True},
    {"query": "our invoice shows the wrong address", "should_trigger": False},
    {"query": "nobody can log in, invalid audience", "should_trigger": False},
]
SCRIPT = {
    "we got billed twice for november": [["refund-replies"], ["refund-replies"], []],          # 2/3: pass
    "refund please, charged 2x": [[], [], ["refund-replies"]],                                 # 1/3: fail
    "our invoice shows the wrong address": [["refund-replies"], [], []],                       # 1/3: pass
    "nobody can log in, invalid audience": [["sso-triage"], ["sso-triage"], ["sso-triage"]],   # 0/3 for refund: pass
}

def report(script=SCRIPT, queries=Q, runs=3, threshold=0.5):
    agent = StubAgent(script)
    try:
        r = get("trigger_report")("refund-replies", queries, agent, runs, threshold)
    except Fail:
        raise
    except Exception as e:
        raise Fail(f"trigger_report() raised {type(e).__name__}: {e}")
    return r, agent

def row(r, q):
    return next(x for x in r["results"] if x["query"] == q)

def test_runs_each_query():
    """run() is called exactly `runs` times per query"""
    r, agent = report()
    expect(agent.calls, {q["query"]: 3 for q in Q}, "Call run(query) exactly runs times for every query: one result is not a rate.")

def test_rate():
    """The rate counts runs that loaded this skill"""
    r, _ = report()
    expect(round(row(r, "we got billed twice for november")["rate"], 3), 0.667)
    expect(row(r, "nobody can log in, invalid audience")["rate"], 0.0, "Only runs that loaded this skill count; sso-triage loading is not a trigger for refund-replies.")

def test_pass_rules():
    """Positives pass above the threshold, negatives below it"""
    r, _ = report()
    got = [row(r, q["query"])["passed"] for q in Q]
    expect(got, [True, False, True, True], "A should-trigger query passes when rate > threshold; a should-not query when rate < threshold.")

def test_pass_rate():
    """pass_rate is the share of queries that passed"""
    r, _ = report()
    expect(r["pass_rate"], 0.75)

def test_threshold_is_strict():
    """A rate exactly at the threshold does not pass"""
    s = {"half": [["refund-replies"], [], ["refund-replies"], []]}
    r, _ = report(s, [{"query": "half", "should_trigger": True}], runs=4)
    expect(r["results"][0]["passed"], False, "A rate of exactly 0.5 is not above the threshold of 0.5.")
```

```python solution
def trigger_report(skill, queries, run, runs=3, threshold=0.5):
    results = []
    for q in queries:
        hits = sum(skill in run(q["query"]) for _ in range(runs))
        rate = hits / runs
        passed = rate > threshold if q["should_trigger"] else rate < threshold
        results.append({"query": q["query"], "should_trigger": q["should_trigger"], "rate": rate, "passed": passed})
    return {"results": results, "pass_rate": sum(r["passed"] for r in results) / len(results) if results else 0.0}
```

```python wrong
# expect: sso-triage loading is not a trigger
def trigger_report(skill, queries, run, runs=3, threshold=0.5):
    results = []
    for q in queries:
        hits = sum(bool(run(q["query"])) for _ in range(runs))
        rate = hits / runs
        passed = rate > threshold if q["should_trigger"] else rate < threshold
        results.append({"query": q["query"], "should_trigger": q["should_trigger"], "rate": rate, "passed": passed})
    return {"results": results, "pass_rate": sum(r["passed"] for r in results) / len(results)}
```

```python wrong
# expect: exactly runs times for every query
def trigger_report(skill, queries, run, runs=3, threshold=0.5):
    results = []
    for q in queries:
        rate = 1.0 if skill in run(q["query"]) else 0.0
        passed = rate > threshold if q["should_trigger"] else rate < threshold
        results.append({"query": q["query"], "should_trigger": q["should_trigger"], "rate": rate, "passed": passed})
    return {"results": results, "pass_rate": sum(r["passed"] for r in results) / len(results)}
```
