# Lesson 15.2 · Latency

**Covers:** where the time goes in an agent run (model first token, output tokens, tools, one turn after another), the critical path of a run, running tool calls in parallel, streaming so a person sees progress, fewer turns, smaller models for sub-steps, and why tails matter more in a loop. **Does not cover:** how a model server produces its first token ([Lesson 15.5](15-5-inference-engineering.md)), cost levers ([Lesson 15.1](15-1-cost-management-and-model-routing.md)), the metrics dashboard ([Lesson 12.2](../m12-observability/12-2-metrics-that-matter-for-agents.md)), or how streamed events are parsed ([Lesson 1.3](../m01-llm-basics-from-the-loops-seat/1-3-reasoning-models-and-streamed-responses-in-a-loop.md)).
**Builds on:** AI Engineering L28 (latency and cost optimisation: streaming, caching, smaller models) and L80 (time to first token, tokens per second, percentiles, prefill and decode). Here the latency is not one call but a chain of calls with tools between them, so the question is which link of the chain to shorten.

## 1 · The idea

**Time in a loop is a sum, mostly of model turns.** One model turn takes about `time to first token + output tokens ÷ tokens per second`. L80 explained both terms. A tool takes whatever the tool takes. The loop then does it again, because turn *k + 1* cannot start until turn *k*'s tools are done. Take invented but typical numbers: first token after 0.8 seconds, output at 80 tokens per second, 150 output tokens a turn. A turn is `0.8 + 150 / 80 = 2.675` seconds, and 70 percent of it is the model writing. Dispatch's tools are quick: `lookup_ticket` 0.4 s, `search_docs` 0.9 s.

Here is a six-turn task that reads, searches and drafts (the last turn has no tools):

```
5 turns x (2.675 model + 0.4 lookup + 0.9 search)  +  2.675 final turn  =  22.55 s
```

The model is 16 of those seconds, the tools 6.5. Making `search_docs` twice as fast saves 2.25 seconds. Cutting a turn saves almost four.

**The critical path.** Spans in a trace can overlap, so adding every span's duration over-counts. The **critical path** is the chain of spans that decided when the run ended: the last span to finish, the one it had to wait for, and so on back to the start. Anything off that path can change without changing the wall-clock time. Here is a different, smaller example, with two model calls and round numbers chosen to show overlap (not the 2.675 s turn above), where two tools run at the same time:

```
model 1        0.0 ->  4.0
lookup_ticket  4.0 ->  5.0
search_docs    4.0 ->  9.0     <- ends last
model 2        9.0 -> 12.0
```

`lookup_ticket` was never waited for, so speeding it up does nothing. The path is `model 1 → search_docs → model 2`. When something runs between two spans and nothing is on the path (a person approving, a queue), that time is a **gap**. The Code card builds `critical_path()` from a list of spans: the path, the busy time on it, the wall-clock time, and the gap. Your Module 12 tracing already produces such a list.

**Parallel tool calls.** Both major APIs let the model ask for several tools in one turn ([Lesson 3.5](../m03-agent-tools/3-5-function-calling-across-providers-and-parallel-tool-calls.md)), and the loop in Lesson 2.2 answers them one by one. When the calls are independent reads, run them together and keep the results in call order:

```python
import time
from concurrent.futures import ThreadPoolExecutor

def run_calls(calls, tools):
    """Run the tool calls of one turn at the same time; results come back in the order of the calls."""
    def one(c):
        return tools[c["name"]](**c["args"])
    with ThreadPoolExecutor(max_workers=len(calls)) as pool:
        return list(pool.map(one, calls))

def lookup_ticket(ticket_id): time.sleep(0.4); return "open"
def search_docs(query): time.sleep(0.9); return "5 business days"

start = time.monotonic()
run_calls([{"name": "lookup_ticket", "args": {"ticket_id": "T-1042"}},
           {"name": "search_docs", "args": {"query": "refund"}}],
          {"lookup_ticket": lookup_ticket, "search_docs": search_docs})
print(round(time.monotonic() - start, 1))   # 0.9, not 1.3
```

A turn now costs its slowest tool, not the sum. In the six-turn example that is `5 × (2.675 + 0.9) + 2.675 = 20.55` seconds. Three rules keep it safe. Run only independent calls, and keep reads and writes apart: two writes to the same ticket stay in order. Ask for approval before you start anything that needs it (Module 8), not inside the pool. And wide fan-out meets rate limits sooner ([Lesson 15.3](15-3-rate-limits.md)).

**Fewer turns beat faster turns.** Every turn pays the first-token wait and a full run of output. If the model reads the ticket, then searches the docs, then reads the customer's history, one turn after another, that is three turns that could be one. Fixes live in the prompt and the tools: tell the model to request every independent read in its first turn; let a tool return what the next step always needs (a ticket lookup that includes the last three messages); do in the harness, before the loop, what a tool call would do. With four turns instead of six and parallel tools, the example drops to `3 × 3.575 + 2.675 = 13.4` seconds. Check with your evals that the agent still finishes.

**Smaller models for sub-steps.** A small model has a shorter wait for the first token and writes faster. Say 0.4 s and 200 tokens per second, with 100 output tokens: `0.4 + 100 / 200 = 0.9` seconds a turn, against 2.675. If the three read turns of the four-turn run go to the small model, the run is `3 × (0.9 + 0.9) + 2.675 = 8.1` seconds. This is the same router as in Lesson 15.1, chosen for time instead of money. As of December 2026, some providers also sell a faster output speed on the same model at a higher price; Anthropic's fast mode gives "up to 2.5x" output speed, and prices Opus 5.5 at $8 input and $40 output per million tokens, against $4 and $20 (pricing page, checked 2026-12-19). That trades cost for time on purpose, and only critical-path turns need it.

**Output tokens are the time.** In the turn above, 1.875 of 2.675 seconds are output. Anything that makes the model write less speeds the run: results it need not repeat, a final answer with no preamble, a lower reasoning effort on easy turns. Reasoning tokens are decoded one by one like any others, and 600 extra reasoning tokens add `600 / 80 = 7.5` seconds to that turn. Try a lower effort level first ([Lesson 1.3](../m01-llm-basics-from-the-loops-seat/1-3-reasoning-models-and-streamed-responses-in-a-loop.md)).

**Streaming is for the person, not the clock.** Streaming does not shorten the run; it changes what the person sees. Without it, nothing appears until the run is over. With it, the first words appear 0.8 seconds into the final turn, and the rest appears as it is written. In the four-turn example the first visible words arrive at `3 × 3.575 + 0.8 = 11.5` seconds, not 13.4. Showing progress from tool-call events helps more, because the person sees the agent working. Your code must also handle an error that arrives after a 200 status ([Lesson 7.1](../m07-loop-control/7-1-retries-and-error-recovery.md)).

**Tails matter more in a loop.** One call in twenty may be slow. A run of twelve calls hits at least one slow call `1 − 0.95¹² = 46` percent of the time. Report percentiles for **runs** (p50, p95) as well as for calls, and put a deadline on the run ([Lesson 2.5](../m02-the-agentic-loop-by-hand/2-5-limits-as-code-steps-tokens-money-and-time.md)). A slow run retried from the start is paid twice; cut and handed back with what it has, once.

## 2 · Why it matters

- **A person waits through every turn.** An agent that answers in 90 seconds is used differently from one that answers in 15.
- **You can only fix what is on the path.** Without a critical path you speed up the tool that was never waited for.
- **Latency and cost trade against each other.** Parallel calls, fewer turns and smaller models help both; fast mode and bigger models help one and hurt the other. Writing the choice down keeps it from being made by accident.
- **Tails decide the experience.** An agent feels slow because of its slowest run, not its average.

## 3 · In Dispatch

Dispatch v13 adds no new code in this lesson; the Code card holds the exercise. Dispatch has the parts you need: the cassettes carry a `latency_s` per response (Lesson 2.5 used them to test deadlines), and Module 12's traces give every model call and tool call a start and an end. You use both to find the critical path of a recorded run, and to decide which of the five fixes above to try on your own agent first.

## 4 · Try it

The Code card in this lesson runs in your browser; this part runs on your computer.

1. From your Dispatch folder, save the script below as `where_time_goes.py` and run it. It replays the `2.5-slow` cassette with a fake clock, adds the tool times in `TOOL_SECONDS` (replace them with what you measure) and prints every span.

```python
from check.exercises.m02 import FakeClock, SlowModel
from dispatch.cassette import ReplayModel
from dispatch.loop import run
from dispatch.tools import toolbox
from dispatch.world import World

clock, spans = FakeClock(0.0), []
TOOL_SECONDS = {"lookup_ticket": 0.4, "search_docs": 0.9, "send_reply": 0.5}

class TimedModel(SlowModel):
    def complete(self, messages, tools=None, system="", **kw):
        start = clock.now
        turn = super().complete(messages, tools, system, **kw)
        n = sum(s["name"].startswith("model") for s in spans) + 1
        spans.append({"name": f"model {n}", "start": start, "end": clock.now})
        return turn

class TimedTools:
    def __init__(self, inner): self.inner = inner
    def __getattr__(self, name): return getattr(self.inner, name)
    def call(self, name, args):
        start = clock.now
        out = self.inner.call(name, args)
        clock.now += TOOL_SECONDS[name]
        spans.append({"name": name, "start": start, "end": clock.now})
        return out

model = ReplayModel("cassettes/2.5-slow.json")
run(TimedModel(model, clock), model.task, TimedTools(toolbox(World())), lambda n, a: True)
for s in spans:
    print(f"{s['name']:14} {s['start']:6.1f} -> {s['end']:6.1f}  ({s['end'] - s['start']:.1f}s)")
total = spans[-1]["end"]
model_s = sum(s["end"] - s["start"] for s in spans if s["name"].startswith("model"))
print(f"wall {total:.1f}s, model {model_s:.1f}s ({100 * model_s / total:.0f}%)")
```

2. Change the two `search_docs` entries so they overlap with `lookup_ticket` in your head: which span would move the wall time if you halved it? Write down the span.
3. For one real run of your own agent (or this one), list the five fixes in this lesson (parallel tools, fewer turns, smaller model for a step, less output, streaming) and mark which is worth trying first, and why.

**What you should see:** (1) Seven lines, ending with `wall 87.2s, model 85.0s (97%)`: the tools hardly matter, and `model 3` (30 s) is the longest span. (2) The answer is a model turn, not a tool. (3) A ranked list with a reason for the first item.

## 5 · Check yourself

1. Two tools run in parallel, one takes 1 s and the other 5 s. How much does the turn's tool time add to the run? **5 seconds, the slowest tool. The 1-second tool is off the critical path.**
2. A turn writes 150 tokens at 80 tokens per second after a 0.8 s wait. How long is the turn? **0.8 + 150 / 80 = 2.675 seconds.**
3. Does streaming make a run finish sooner? **No. It makes the person see the first words sooner. The run takes the same time.**
4. Why is a run of 12 calls slower than its average call suggests? **Each call has a chance of landing in the slow tail, so a run of 12 meets at least one slow call far more often than a single call does (46 percent if each has a 5 percent chance).**
5. Why not run two `send_reply` calls in parallel? **They have side effects; their order matters, and each needs its own approval. Parallelise independent reads only.**

## 6 · Use it at work

Take one slow path through an agent you own. Get a trace of one real run, mark the critical path and the gaps, and name the single change that would shorten it most. Record the time budget (a percentile for a run, not an average) and the change in section 15 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open. The [production readiness checklist](../../kit/production-readiness-checklist.md) has a latency row for it. If you have no agent yet, fill it for Dispatch.

<details>

<summary>Sources and further reading</summary>

- Anthropic, Pricing, fast mode section: https://platform.claude.com/docs/en/about-claude/pricing ("up to 2.5x higher output tokens per second at premium pricing"; Opus 5.5 fast mode $8 input and $40 output per million tokens; checked 2026-12-19).
- Anthropic, Optimizing for cost and intelligence (linked from the pricing page: try a lower effort level or a lower-cost model): https://platform.claude.com/docs/en/about-claude/models/optimizing-for-cost-and-intelligence (the recommendation is quoted from the pricing page, checked 2026-12-19).
- Streaming and tool-call events: docs/facts/2026-12-14-m01-extra.md. Provider errors in a stream: docs/facts/2026-12-14-m07-extra.md.
- roadmap.sh, AI Agents roadmap: node name "Latency" only.

All numbers other than the ones cited above are invented for the example. All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

Where does the time go in an agent run? Let's count, with invented but typical numbers.

One model turn takes the wait for the first token, plus the output tokens divided by the speed. Say eight tenths of a second, plus a hundred and fifty tokens at eighty a second. That's two point six seven five seconds. Seventy percent of that is the model writing.

Add tools: a lookup takes four tenths of a second, a search nine tenths. A six-turn task comes to about twenty-two and a half seconds. Sixteen of those seconds are the model. Six and a half are tools.

[ pause ]

So don't speed up what you can see. Find the critical path. It's the chain of spans that decided when the run ended: the last span to finish, then the one it waited for, and so on back. Two tools run together, one takes one second, one takes five. Only the five-second tool is on the path. Making the other one faster changes nothing.

Now the fixes. One: run independent tool calls together. A turn costs its slowest tool, not the sum. Only reads, though. Two sends to the same ticket stay in order, and each gets its own approval.

Two: fewer turns. Every turn pays the wait and the writing. Ask the model to request everything it needs in its first turn. Let a tool return what the next step always needs. Four turns instead of six, with parallel tools: thirteen point four seconds.

Three: a smaller model for easy steps. A shorter wait, a faster writer. Nine tenths of a second a turn, instead of two point six.

[ pause ]

Four: write less. Output tokens are the time. Reasoning tokens too. Six hundred extra reasoning tokens add seven and a half seconds to one turn.

Five: stream. Streaming doesn't make the run shorter. It makes the person see the first words earlier, and see progress while tools run.

One last thing. Tails. If one call in twenty is slow, a run of twelve calls meets a slow one almost half the time. Measure percentiles for runs, and put a deadline on the run.

In the Code card, you'll write the critical path from a list of spans. Then, in your own agent, pick the one change on that path that saves the most, try it, and measure the run again before you try a second one.

Next: rate limits.

</details>
