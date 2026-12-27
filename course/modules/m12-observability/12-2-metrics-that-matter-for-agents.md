# Lesson 12.2 · Metrics that matter for agents

**Covers:** the seven numbers that describe an agent in production (completion rate, turns per run, tokens and cost per run, tool error rate, approval rate, latency percentiles and the stop-reason mix), how to compute each from spans, why a mean hides the runs that hurt, and the nearest-rank percentile. **Does not cover:** deciding whether a run was *correct* ([Module 13](../m13-evaluation-and-testing/README.md)), the span shape itself ([Lesson 12.1](12-1-logging-and-tracing-an-agent.md)), prices and cost forecasting ([Lesson 1.2](../m01-llm-basics-from-the-loops-seat/1-2-token-pricing-why-a-20-turn-run-costs-more-than-20-calls.md) and [Lesson 15.1](../m15-agents-in-production/15-1-cost-management-and-model-routing.md)), latency work ([Lesson 15.2](../m15-agents-in-production/15-2-latency.md)), or dashboards in a specific tool ([Lesson 12.4](12-4-tools-langsmith-langfuse-deepeval-and-arize-phoenix.md)).
**Builds on:** AI Engineering L27 (latency, token and cost metrics) and L52 (the AI vital signs). Those lessons named the signals for a model call. An agent run is many calls, so the unit of every number here is the **run**.

## 1 · The idea

**The unit is the run.** A model call has a latency and a token count. An agent run has a *list* of calls, and what you care about is the whole: how long did the task take, how much did it cost, did it finish? So every metric below starts from the root span of a run and the spans under it, grouped by `trace_id`. Nothing needs a new log line.

**Seven numbers.** Each one answers a question a lead asks.

| Metric | The question | Where it comes from |
|---|---|---|
| Completion rate | How often does a run end on its own? | root `dispatch.stop == "done"` |
| Turns per run | How many model calls does a task take? | root `dispatch.turns`, or count `chat` spans |
| Tokens and cost per run | What does one task cost? | sum of `gen_ai.usage.*` on `chat` spans, times your rates |
| Tool error rate | How often do tool calls fail? | `execute_tool` spans with status ERROR, divided by all tool spans |
| Approval rate | How often does a person say yes? | an attribute on the tool span that asked |
| Latency p50 and p95 | How long, typically and in the bad tail? | root span end minus start |
| Stop-reason mix | Why do runs end? | root `dispatch.stop`, counted |

**Completion is not success.** "Done" means the loop ended because the model answered without asking for a tool. The answer can still be wrong. Success needs a judgement about the outcome: a person's rating, a check against the ticket's final state, or an eval (Module 13). Report completion rate under that name, and keep "task success" for a number that something actually judged. The gap between the two is the reason Module 13 exists.

**Tokens once, and cost from rates.** Count tokens on `chat` spans only, as Lesson 12.1 said. Cost is `input_tokens * input_rate / 1e6 + output_tokens * output_rate / 1e6`, per run. Keep the rates in a config file with the date you read them. A price in code with no date is a guess.

```python
RATES = {"input": 2.0, "output": 10.0}   # EXAMPLE dollars per million tokens, not a real price

def run_cost(chat_spans, rates):
    i = sum(s["attributes"]["gen_ai.usage.input_tokens"] for s in chat_spans)
    o = sum(s["attributes"]["gen_ai.usage.output_tokens"] for s in chat_spans)
    return i * rates["input"] / 1e6 + o * rates["output"] / 1e6
```

**Approval rate needs a span for the ask.** Dispatch's tracer from Lesson 12.1 records tool calls that ran. A denied call never ran, so it has no tool span. To count approvals you record the answer yourself, for example as the attribute `dispatch.approval` (`granted` or `denied`) on the span of an approved call and on a small span for a denied one. A rate that falls means people trust the agent more, or less; a rate near 100% for a tool that always asks may mean nobody reads what they approve. [Lesson 8.5](../m08-human-in-the-loop-and-sandboxing/8-5-approvals-people-actually-read.md) covers that second case.

**Percentiles by nearest rank.** A mean latency hides the tail: nine runs of 2 seconds and one of 60 average 7.8 seconds, which describes none of them. Use percentiles. The **nearest-rank** method is the simplest correct one: sort the values, take rank `ceil(p / 100 * n)` (at least 1), and return the value at that rank, counting from 1. It always returns a value that really occurred.

```python
import math

def percentile(values, p):
    if not values:
        return None
    xs = sorted(values)
    rank = max(1, math.ceil(p / 100 * len(xs)))
    return xs[rank - 1]

ms = [1800, 2100, 2000, 1900, 2200, 2000, 2100, 1900, 2000, 60000]
print(percentile(ms, 50), percentile(ms, 95), sum(ms) / len(ms))
# 2000 60000 7800.0
```

With ten runs, p95 is rank 10, the slowest run. With fewer than 20 runs, p95 is just the maximum, so do not alert on it until you have volume. Other tools use other methods (interpolating ones give values that never occurred), so when you compare a dashboard to your own number, check which method it uses.

**The stop-reason mix is the most telling table.** `done` 91%, `max_turns` 6%, `budget` 2%, `max_tokens` 1% is a healthy picture. When `max_turns` doubles after a prompt change, you see it a week before a customer writes in. Every stop reason from Lesson 2.2 and Lesson 2.5 is already a value on the root span.

## 2 · Why it matters

- **Per run, not per call.** An agent that makes twice the calls per task costs twice as much even if every call got cheaper. Numbers per call hide that; numbers per run show it.
- **Rates beat counts.** "37 tool errors" means nothing without "out of 4,000 calls". Dividing by the right denominator turns a scary number into a normal one, or the reverse.
- **The tail is where the damage is.** One run at 60 seconds is a person waiting, a timeout upstream and a retry that doubles the cost. The p95 and the stop-reason mix point at those runs; the mean does not.
- **Thresholds need owners.** A metric nobody is paged for is a chart. Writing "p95 over 20 s for an hour: Sam" in the trace schema is what makes it a control.

## 3 · In Dispatch

This lesson adds no file to Dispatch. It works on the spans that `dispatch/tracing.py` writes: any trace file from Lesson 12.1 is input to the Code card's `summarize()`. Dispatch's stop reasons (`done`, `max_turns`, `max_tokens`, and `budget` or `time` from the limits of Lesson 2.5) are the values counted in the mix. Approval is the one metric the v10 tracer does not record yet: adding `dispatch.approval` is an exercise for your own copy, and the Code card's data shows the shape. Hint: wrap `approve` inside your own `run_traced` and emit a small `dispatch.approval` span for each answer, so the approval rate can be filled in without editing the loop.

## 4 · Try it

The Code card in this lesson runs in your browser. This part runs on your computer and needs the `trace.jsonl` you wrote in Lesson 12.1.

1. Generate three traces by running the two cassettes, writing each to its own file, for example `a.jsonl`, `b.jsonl` and `c.jsonl` (run `12.1-happy` twice and `12.1-tool-error` once, each with `Tracer("x.jsonl")`).
2. Load them into one list of dicts and compute the completion rate, the mean tokens per run and the tool error rate by hand, with a few lines of Python:

```python
import json, pathlib
spans = [json.loads(l) for f in ("a.jsonl", "b.jsonl", "c.jsonl") for l in pathlib.Path(f).read_text().splitlines()]
tools = [s for s in spans if s["attributes"]["gen_ai.operation.name"] == "execute_tool"]
errors = [s for s in tools if s["status"]["code"] == "ERROR"]
print(len(tools), len(errors))
```

3. Write the three numbers and the date in section 3 of the [trace schema](../../kit/trace-schema.md). Mark which ones you could not compute from the spans alone.

**What you should see:** (1) three files; the third has one ERROR span. (2) Six tool spans in all (two in each of the three runs) and one error, so the line prints `6 1`. (3) A completion rate of 1.0 (all three runs end `done`), and the note that this is completion and not success. Approval rate is blank: no span carries `dispatch.approval`.

## 5 · Check yourself

1. Why is the unit of every metric the run and not the model call? **An agent task is many calls, so cost, time and completion only make sense for the whole run.**
2. Nine runs take 2 seconds and one takes 60. What does the mean hide? **The tail: the mean is about 7.8 seconds and describes no real run; p95 shows the slow run.**
3. By nearest rank, which element of a sorted list of 20 values is p95? **The 19th (rank ceil(0.95 * 20) = 19).**
4. Why is the completion rate not the task success rate? **A run can end on its own with a wrong answer; success needs something that judges the outcome.**
5. Why does a denied tool call not appear in the tool error rate? **It never ran, so it has no tool span; it counts in the approval rate.**

## 6 · Use it at work

Pick an agent you own or will own and write down, for each of the seven metrics, where its number would come from and who looks at it. Mark each decided, guess (?) or open, and note which one nobody could compute today. Put the table in section 3 of the [trace schema](../../kit/trace-schema.md) and a line in section 12 of your [harness document](../../kit/harness-document.md). If you have no agent yet, fill it for Dispatch.

<details>

<summary>Sources and further reading</summary>

- OpenTelemetry, GenAI semantic conventions, root page, "How to aggregate token usage": https://github.com/open-telemetry/semantic-conventions-genai/blob/main/docs/README.md (filter by operation name; do not sum token usage over every span; token metrics are not affected by trace sampling; checked 2026-12-19).
- Nearest-rank percentile: a standard definition, written here from scratch.
- Course facts: `docs/facts/2026-12-14-m12-extra.md`.
- roadmap.sh, AI Agents roadmap: node name "Observability" only.

All text and examples in this lesson are original. The rates in the code are examples chosen for round numbers, not real prices.

</details>

<details>

<summary>Video script</summary>

One model call has a latency and a token count. An agent run is a pile of calls, and that changes which numbers matter. The unit is the run.

Start from the root span of each run, and everything under it. Seven numbers cover most of what a lead asks.

[ pause ]

Completion rate: how often does a run end on its own. Turns per run: how many model calls one task takes. Tokens and cost per run. Tool error rate: failed tool calls over all tool calls. Approval rate: how often a person says yes. Latency, at the median and in the tail. And the mix of stop reasons.

A word of warning on the first one. Completion is not success. Completed means the model stopped asking for tools. It doesn't mean the answer was right. Success needs something that judges the outcome, and that's what the evaluation module is for. Call the number what it is.

[ pause ]

Cost is just arithmetic on the model spans. Input tokens times the input rate, plus output tokens times the output rate. Put the rates in a config file, with the date you read them.

Now latency. Nine runs take two seconds and one takes a minute. The mean says almost eight seconds, which describes none of them. Use percentiles. The simplest honest method is nearest rank. Sort the values. Take the rank, p over a hundred times n, rounded up. Return the value at that rank. It always gives you a number that really happened. With ten runs, the ninety-fifth percentile is just your slowest run, so wait for volume before you alert on it.

[ pause ]

The stop reason mix is the table I'd look at first. Done, max turns, budget, max tokens. If max turns doubles after a prompt change, you'll see it long before a customer complains.

Approval rate needs a little care: a denied call never ran, so it has no tool span. You record the person's answer yourself.

One more habit: always give a rate, never a bare count. Thirty-seven tool errors means nothing until you know it's out of four thousand calls. And give every number an owner. A metric nobody is paged for is just a chart.

In the exercise you write the percentile and a function that turns a list of spans into all of these numbers. Next: the naming rules that make those spans readable by any tool.

</details>
