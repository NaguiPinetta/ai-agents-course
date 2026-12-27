# Lesson 7.5 · Control flow: budgets, circuit breakers and doom loops

**Covers:** the budgets a loop needs beyond turns, tokens, money and time (retries, calls per tool, check rounds), circuit breakers that stop many runs from hammering a dependency that is down, doom loops (a run that keeps acting without progress) and how to detect them from the call history, and where each control sits in the loop. **Does not cover:** the four per-run limits themselves ([Lesson 2.5](../m02-the-agentic-loop-by-hand/2-5-limits-as-code-steps-tokens-money-and-time.md)), retries and backoff ([Lesson 7.1](7-1-retries-and-error-recovery.md)), or loops that are meant to run for hours ([Module 9](../m09-long-running-tasks/README.md)).
**Builds on:** AI Engineering L24 (a step limit and a cost limit, with the stop reason recorded) and L29 (tests for failure paths, not only the happy path). Here you add controls that notice a run going wrong long before its limits do.

## 1 · The idea

**Limits catch the end, not the cause.** The four limits of [Lesson 2.5](../m02-the-agentic-loop-by-hand/2-5-limits-as-code-steps-tokens-money-and-time.md) are the floor: whatever happens, the run stops. But a run that searches the same words eight times, then stops on `max_turns`, has wasted eight turns and tells you nothing about why. The controls in this lesson notice the pattern early and name it.

**More budgets, smaller units.** Each new mechanism in this module can run away on its own, so each gets its own budget:

| Budget | Protects against | Typical stop |
|---|---|---|
| Retries per call, and per run | an outage turning one run into dozens of requests (7.1) | `provider_error` |
| Calls per tool per run | thirty searches when three would do | an error result first, then a stop |
| Verification rounds | a done gate that never passes (7.2) | `unverified` |
| Identical calls in a row | a doom loop | `doom_loop` |

As of December 2026, LangChain ships `ModelCallLimitMiddleware` and `ToolCallLimitMiddleware`; the second can, by default, "Block exceeded tool calls with error messages" instead of ending the run. That is a sound first step for a per-tool budget: tell the model, then stop if it keeps going.

**A circuit breaker protects the dependency, not the run.** Retries are per call. When a search service is down, every run retries, waits and fails on its own, and fifty runs keep a struggling service busy. A **circuit breaker** watches failures across calls and runs. Martin Fowler's 2014 description has three states: closed (calls pass, failures are counted), open (calls fail at once, without reaching the dependency) and half-open (after a cooldown, one trial call goes through; success closes the breaker, failure opens it again).

```python
class CircuitBreaker:
    """closed: calls pass, failures counted. open: calls refused until cooldown_s passes.
    half_open: one trial call; success closes, failure opens again."""
    def __init__(self, threshold=3, cooldown_s=30.0, clock=None):
        self.threshold, self.cooldown_s, self.clock = threshold, cooldown_s, clock
        self.state, self.failures, self.opened_at = "closed", 0, 0.0

    def allow(self):
        if self.state == "open" and self.clock() - self.opened_at >= self.cooldown_s:
            self.state = "half_open"
        return self.state != "open"

    def record(self, ok):
        if ok:
            self.state, self.failures = "closed", 0
            return
        self.failures += 1
        if self.state == "half_open" or self.failures >= self.threshold:
            self.state, self.opened_at = "open", self.clock()
```

With a threshold of 3, a cooldown of 30 seconds and a fake clock, a run of failures prints this (the notes on the right are added):

```text
t= 0s allowed=True  state=closed
t= 1s allowed=True  state=closed
t= 2s allowed=True  state=open        third failure: open
t= 5s allowed=False state=open        refused at once, no request sent
t=40s allowed=True  state=open        cooldown over: one trial, it fails, open again
t=41s allowed=False state=open
t=80s allowed=True  state=closed      the next trial works
```

The clock is injected, as in Lesson 2.5, so a test can move it. The Code card builds this class.

**What an open breaker means to an agent.** For a tool, the breaker turns a slow failure into a fast, useful result: "search_docs is unavailable for the next 30 seconds; answer from what you have, or tell the user". The model can work around it, and no run waits through three backoffs. For the model provider, an open breaker is the moment to switch to a fallback model, or to stop new runs with a clear reason instead of letting each one discover the outage. Keep one breaker per dependency, shared by all runs in the process; a breaker inside one run only sees one run's failures.

**A doom loop is a run with no progress.** The model calls the same tool with the same arguments, gets the same result, and calls again. Or it alternates between two calls. Or it fixes the same error the same way every turn. Nothing crashes, every call is valid, and the run burns turns until a limit ends it. In Dispatch's cassette `7.5-repeat` the model reads the ticket, then asks for `search_docs("export tickets csv")` forever.

**Detecting it from the call history.** Compare calls by name and arguments, never by call id: a provider gives every repeated call a fresh id. Then count how often this call appears in the recent history:

```python
import json

def signature(name, args):
    return name + json.dumps(args, sort_keys=True)       # never the call id: it changes every time

def doom_reason(history, name, args, repeats=3, window=6):
    """history: earlier calls as (name, args). A reason to stop before running this call, or None."""
    recent = [signature(*c) for c in history[-(window - 1):]] + [signature(name, args)]
    n = recent.count(signature(name, args))
    if n >= repeats:
        return f"{name} with the same arguments {n} times in the last {len(recent)} calls"
    return None
```

The window catches alternation too: search, lookup, search, lookup, search is three identical searches in five calls. Dispatch's version is simpler (the same call three times in a row), and the Code card builds the windowed one. Two cautions. Identical calls are not always a loop: polling a job's status is supposed to repeat, so exempt tools whose result is expected to change. And a model can loop with slightly different arguments ("export csv", "csv export"); comparing results as well as calls catches that, at the cost of more false alarms.

**Stop, or nudge first.** When the detector fires, Dispatch stops with `doom_loop` before running the call, so the third identical search never happens. A gentler harness sends one message first ("you have called search_docs with these arguments 3 times; the result will not change; answer or try something else") and stops only if the model repeats again. The nudge sometimes saves the run; it costs one more turn when it does not.

**Where each control sits.** With the budget of Lesson 2.5 added, the order is: before the model call, the deadline and any breaker; around it, the retries; after it, usage, the cut-off check and "done"; for each call, the doom-loop check, then `before_tool` hooks, then approval, then the tool and `after_tool`; at the end, the `stop` hook. `loop_v3.py` holds the parts this module built; the budget from `loop_v1.py` slots into the same places. Every control that ends the run returns its own stop reason.

## 2 · Why it matters

- **A named stop is a fixable bug.** "Stopped: doom_loop on search_docs" points to a tool description or a missing tool. "Stopped: max_turns" points nowhere.
- **Outages spread through retries.** A breaker stops your agents from making a provider's or a service's bad minute worse.
- **Doom loops are expensive and quiet.** Each turn re-sends the whole conversation, so the turns wasted at the end of a loop are the most expensive of the run.

## 3 · In Dispatch

You finish `dispatch/loop_v3.py` with TODO D: a history of the calls that ran, and a stop with `doom_loop` before the call that would repeat for the third time in a row. `doom_repeats=0` turns it off. With retries, hooks and the doom-loop stop, Dispatch reaches v5: hooks and recovery.

The local check `7.5` now runs all thirteen checks. The doom-loop check replays `7.5-repeat` and expects the run to stop on the fourth model call, with the search run twice, not three times. The false-alarm check replays `2.2-happy` and `2.2-bad-calls`, where calls differ, and expects `done`.

## 4 · Try it

The Code cards in this lesson run in your browser; this part runs on your computer.

1. Open `dispatch/loop_v3.py` and do TODO D.
2. Run the module's check:

```bash
cd ~/dispatch
python3 -m check 7.5
```

3. Replay `7.5-repeat` with the detector off and a turn limit of 8, and count the tool calls:

```bash
python3 -c "
from dispatch.cassette import ReplayModel
from dispatch.tools import toolbox
from dispatch.world import World
from dispatch.loop_v3 import run
w = World(); t = toolbox(w); m = ReplayModel('cassettes/7.5-repeat.json')
r = run(m, m.task, t, lambda n, a: True, doom_repeats=0)
print(r.stop, len(t.log), 'tool calls')"
```

4. Run the same command with `doom_repeats=3`, and print `r.trace[-1]` instead of the count.

**What you should see:** (1) No output. (2) `13/13 checks pass`. If the doom-loop check says the model was called more than 4 times, check that you compare name and arguments, not call ids. (3) `max_turns 8 tool calls`: eight turns, seven of them the same search. (4) A step with `"tool": "search_docs"` and the repeated arguments, on turn 4.

## 5 · Check yourself

1. Why is `max_turns` not enough to deal with a doom loop? **It ends the run late and gives no reason; a detector stops early and names the repeated call.**
2. What does a circuit breaker protect that a retry does not? **The dependency, across many calls and runs.**
3. What happens in the half-open state? **One trial call goes through: success closes the breaker, failure opens it again.**
4. Why compare tool calls by name and arguments, not by id? **Repeated calls get fresh ids, so ids never match.**
5. Name a tool whose identical repeated calls are not a doom loop. **A status poll, whose result is expected to change.**

## 6 · Use it at work

For your agent at work, pick its most-called tool and its slowest dependency. Write the per-tool call budget, the doom-loop rule (repeats, window, exempt tools) and the breaker settings (threshold, cooldown, what the model is told when it is open). Record them in section 7 of your [harness document](../../kit/harness-document.md), in the control-flow table of the [hook and recovery map](../../kit/hook-and-recovery-map.md), marked decided, guess (?) or open. If you have no agent yet, do it for Dispatch's `search_docs`.

<details>

<summary>Sources and further reading</summary>

- Martin Fowler, CircuitBreaker (2014-03-06): https://martinfowler.com/bliki/CircuitBreaker.html (closed, open and half-open; checked 2026-12-18).
- LangChain, Built-in middleware: https://docs.langchain.com/oss/python/langchain/middleware/built-in (`ModelCallLimitMiddleware`, `ToolCallLimitMiddleware` and its exit behaviours; checked 2026-12-18).
- AWS Builders' Library, Timeouts, retries and backoff with jitter: https://builder.aws.com/content/3EumjoZascWd1oZiEgL8ORlv3qE/timeouts-retries-and-backoff-with-jitter (retries amplify load; checked 2026-12-18).
- roadmap.sh, AI Agents roadmap: node name "Retries and error recovery" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

Your loop already has four limits: turns, tokens, money and time. Whatever happens, the run ends. But think about how it ends. A run that searches the same words eight times and then hits the turn limit has wasted eight turns, and the stop reason, max turns, tells you nothing about why.

This lesson adds controls that notice a run going wrong early, and say what went wrong.

[ pause ]

First, smaller budgets. Every mechanism in this module can run away on its own. Retries: cap them per call and per run. Tools: cap the calls per tool, and tell the model when it hits the cap before you stop it. Checks: cap the rounds of a done gate. Each gets its own number and its own stop reason.

[ pause ]

Second, the circuit breaker. Retries work one call at a time. When a service is down, fifty runs each retry, each wait, each fail, and together they keep a struggling service on its knees.

A breaker watches failures across all of them. Closed: calls go through, failures are counted. After three failures, it opens: calls fail at once, without touching the service. After a cooldown, it goes half-open and lets one trial call through. If that works, it closes. If not, it opens again.

For an agent, an open breaker on a tool becomes a fast, useful result: search is unavailable for thirty seconds, answer with what you have. On the model provider, it's the moment to switch to a fallback model. Keep one breaker per dependency, shared by every run.

[ pause ]

Third, the doom loop. The model calls the same tool with the same arguments, gets the same answer, and calls again. Or it bounces between two calls. Nothing crashes. Every call is valid. The run just never moves forward, and each turn costs more than the last.

To catch it, look at the call history. Compare calls by name and arguments, never by call id, because every repeated call gets a fresh id. If the same call shows up three times in the last few calls, stop, or send one nudge first: this result will not change, answer or try something else.

Watch out for false alarms. A tool that polls a job's status is supposed to repeat.

In Dispatch, you finish loop v3 with a doom loop stop. The check replays a model that searches forever, and expects the run to end on the fourth call, with the reason doom loop.

That completes Dispatch version five: hooks and recovery. Next module: people in the loop, and the sandbox around it.

</details>
