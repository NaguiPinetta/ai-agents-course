# Lesson 2.4 · Parallelization and evaluator-optimizer

**Covers:** the two remaining workflow patterns: parallel calls in their two shapes, sectioning and voting, with the aggregator that combines them; and the evaluator-optimizer loop, where one call drafts and another judges, with a stopping rule. **Does not cover:** orchestrator and workers, where a model decides the subtasks at run time ([Lesson 10.5](../m10-agent-architectures/10-5-multi-agent-orchestrator-and-workers-and-handoffs.md)), parallel tool calls inside one agent turn ([Lesson 3.5](../m03-agent-tools/3-5-function-calling-across-providers-and-parallel-tool-calls.md)), or model judges in evals ([Lesson 13.4](../m13-evaluation-and-testing/13-4-llm-as-judge-for-agents.md)).
**Builds on:** AI Engineering L24 (one agent, with limits) and [Lesson 2.3](2-3-workflows-vs-agents-prompt-chaining-and-routing.md) (workflows, chains and routers). Here you add calls that run side by side and loops that stop on purpose.

## 1 · The idea

**Parallelization: same time, separate calls.** Four checks on one draft reply, run first one after another, then side by side. Each fake call sleeps half a second, like a short model call:

```python
import time
from concurrent.futures import ThreadPoolExecutor

def slow_model(prompt):
    time.sleep(0.5)                       # stands in for one model call
    return "fail: promises a date" if prompt.startswith("CHECK policy") else "pass"

CHECKS = ["tone", "policy", "length", "personal data"]
draft = "T-1042: refunded by tomorrow."

start = time.monotonic()
replies = [slow_model(f"CHECK {c}: {draft}") for c in CHECKS]
print(f"one after another: {time.monotonic() - start:.1f} s")   # 2.0 s

start = time.monotonic()
with ThreadPoolExecutor(max_workers=4) as pool:
    replies = list(pool.map(lambda c: slow_model(f"CHECK {c}: {draft}"), CHECKS))
print(f"in parallel:       {time.monotonic() - start:.1f} s")   # 0.5 s
```

Wall time drops from the sum of the calls to the slowest one. Cost does not drop at all: four calls are four calls. With async clients, `asyncio.gather` does the same job as the thread pool.

Anthropic's "Building effective agents" (December 2024) names two shapes of this pattern:

- **Sectioning.** Split a task into independent parts and run them at once. Each call gets one job and a short prompt. The post's examples include one call that answers a user while another screens the request, and separate eval calls that each judge one aspect.
- **Voting.** Run the same task several times and combine the answers. The post's examples include several prompts that each review code for vulnerabilities, and several judges with a vote threshold.

**When parallel pays.** The parts must really be independent: if check B needs check A's answer, it is a chain, not a fan-out. Parallel calls also arrive at the provider together, so a wide fan-out meets rate limits sooner ([Lesson 15.3](../m15-agents-in-production/15-3-rate-limits.md)). And one slow or failed call holds up the whole step, so decide up front what happens when one part times out: wait, retry it, or decide without it.

**The aggregator is the design.** The calls are the easy part. What you do with their answers is where the decisions live. For sectioned checks the usual rule is "all must pass", and you keep every failure with its reason, because a person or the next step needs to know what failed, not just that something did. For votes, the threshold is a dial. A low threshold ("flag it if two of five say risky") catches more real problems and raises more false alarms. A high one does the opposite. Pick it from the cost of each mistake, then write it down with its reason. Voting only helps when the calls can disagree: the same prompt at a temperature of zero tends to return the same answer five times, so vary the prompt or the sampling.

**Evaluator-optimizer.** One call drafts; another judges the draft and says what is wrong; the drafter tries again with that feedback. The post says it fits when there are clear evaluation criteria and when feedback demonstrably improves the result. Here is the loop with a code evaluator:

```python
def refine(generate, evaluate, task, max_rounds=3):
    feedback = None
    for rounds in range(1, max_rounds + 1):
        draft = generate(task, feedback)
        verdict = evaluate(draft)               # {"pass": bool, "feedback": str}
        if verdict["pass"]:
            return ("pass", draft, rounds)
        feedback = verdict["feedback"]          # the next draft sees what was wrong
    return ("max_rounds", draft, max_rounds)

def evaluate(draft):                            # a code evaluator: the policy's number must be there
    if "5 business days" not in draft:
        return {"pass": False, "feedback": "State the refund time from the policy: 5 business days."}
    return {"pass": True, "feedback": ""}

drafts = iter(["We will refund you soon.", "We will refund you within 5 business days."])
print(refine(lambda task, fb: next(drafts), evaluate, "reply to T-1042"))
# ('pass', 'We will refund you within 5 business days.', 2)
```

Prefer code evaluators wherever the criterion allows: a schema, a test suite, a linter, a required phrase. They are cheap, fast and never change their mind. Use a model as judge only for what code cannot check, such as tone or completeness, and give it a written rubric. A model judging its own draft with no rubric tends to approve it.

**The stopping rule.** An evaluator loop with no stopping rule is a runaway agent with extra steps. Stop on the first of these: the evaluator passes the draft; a fixed number of rounds has failed; the feedback did not change since last round, which means the drafter is not making progress; or the run's budget is spent ([Lesson 2.5](2-5-limits-as-code-steps-tokens-money-and-time.md)). Return which rule fired, so the caller can tell "good enough" from "gave up". The Code card adds the no-progress rule to the loop above.

**Not orchestrator-workers.** These patterns all fix the parts in code before the run: which checks, how many votes, which evaluator. When a model looks at the input and decides the subtasks itself, then hands them to workers, it is the orchestrator-workers pattern. That is an agent architecture, covered in [Lesson 10.5](../m10-agent-architectures/10-5-multi-agent-orchestrator-and-workers-and-handoffs.md).

<!-- diagram: a fan-out of four checks into an aggregator, next to a two-box generate and evaluate cycle with its four exits labelled -->

## 2 · Why it matters

- **Latency is often the complaint.** Sectioning is the cheapest way to cut a slow workflow's wall time without changing models: the step takes as long as its slowest call.
- **Parallel is not cheaper.** Teams sometimes expect a fan-out to save money. It saves time; it costs the sum of every call, and voting multiplies it.
- **Evaluator loops need exits.** Without a round limit and a no-progress rule, a strict evaluator and a stubborn drafter can spend your budget arguing.

## 3 · In Dispatch

Dispatch's loop does not change in this lesson; it stays at v0. You design a check that later modules can use. Before Dispatch's draft reply reaches a person for approval, which checks could run in parallel on it (policy facts, tone, personal data), and which of them could be code rather than a model? Keep the answer: the approval page in [Lesson 8.5](../m08-human-in-the-loop-and-sandboxing/8-5-approvals-people-actually-read.md) is a good place to show what these checks found.

## 4 · Try it

The Code cards in this lesson run in your browser, and they are this lesson's check. This part runs on your computer and takes about 10 minutes.

1. Save the parallel example from this page as `fanout.py` and run it:

```bash
python3 fanout.py
```

2. Change `max_workers=4` to `max_workers=2` and run it again.
3. Open `dispatch/world.py` and read `refund-policy`. Write two checks for a refund draft that code can do, and one that needs a model.

**What you should see:** (1) About 2.0 seconds one after another and 0.5 seconds in parallel. (2) About 1.0 second: two workers run the four calls in two waves, which is what a provider's rate limit does to a wide fan-out. (3) For example, code checks "the draft says 5 business days" and "the draft does not promise an earlier date"; a model judges whether the reply sounds sorry for the double charge.

## 5 · Check yourself

1. What is the difference between sectioning and voting? **Sectioning runs different parts of a task at once; voting runs the same task several times and combines the answers.**
2. Does running four model calls in parallel make the step cheaper? **No. It cuts wall time to the slowest call; cost is still the sum of all four.**
3. What does lowering a vote threshold change? **It catches more real problems and raises more false alarms.**
4. Name the stopping rules an evaluator loop needs. **The evaluator passes, a round limit, no progress since the last round, and the run's budget.**
5. How is orchestrator-workers different from sectioning? **In orchestrator-workers a model decides the subtasks at run time; in sectioning your code fixes them in advance.**

## 6 · Use it at work

Find one step in your agent at work, or a workflow your team runs, where independent checks run one after another, or where a draft is checked only once. Write down which checks could run in parallel and what would stop a retry loop. Add it to section 2 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open. If you have no agent yet, do it for Dispatch's draft replies.

<details>

<summary>Sources and further reading</summary>

- Anthropic, Building effective agents (December 19, 2024): https://www.anthropic.com/engineering/building-effective-agents (parallelization with sectioning and voting, orchestrator-workers, evaluator-optimizer and when it fits; checked 2026-12-14).
- Python documentation, `concurrent.futures`: https://docs.python.org/3/library/concurrent.futures.html (thread pools for parallel calls).
- roadmap.sh, AI Agents roadmap: node names "Parallelization" and "Evaluator-optimizer" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

Two more workflow patterns, and both are about doing more than one call well.

First, parallel calls. Say a draft reply needs four checks: tone, policy, length and personal data. Run them one after another and each takes half a second: two seconds in all. Run them side by side and the whole step takes half a second, as long as the slowest call. That's the win. But notice what didn't change. Four calls still cost four calls. Parallel saves time, not money.

Anthropic's "Building effective agents" names two shapes. Sectioning: split the work into independent parts and run them at once. Each call gets one job and a short prompt. And voting: run the same task several times and combine the answers, say five reviewers looking for security problems in the same code.

[ pause ]

The calls are the easy part. The aggregator is the design. For sectioned checks, the usual rule is all must pass, and you keep every failure with its reason, because someone needs to know what failed. For votes, the threshold is a dial. Flag it if two of five say risky, and you catch more real problems, with more false alarms. Raise it and you get the opposite. Pick it from what each mistake costs, and write the reason down.

Two warnings. The parts must really be independent. If one check needs another's answer, that's a chain. And a wide fan-out hits rate limits sooner, so decide what happens when one call is slow or fails.

[ pause ]

The second pattern is evaluator-optimizer. One call drafts. Another judges the draft and says what's wrong. The drafter tries again, with that feedback. It works when the criteria are clear and feedback really improves the result.

Use code as the judge wherever you can: a schema, a test, a required phrase. It's cheap, fast, and it never changes its mind. Save the model judge for things like tone, and give it a written rubric.

And every evaluator loop needs a stopping rule. Stop when the draft passes. Stop after a fixed number of rounds. Stop when the feedback is the same as last time, because that means no progress. And stop when the budget's gone. Then say which rule fired, so the caller can tell good enough from gave up.

One thing these patterns are not: orchestrator and workers. Here your code fixes the parts before the run. When a model decides the subtasks itself, that's an agent architecture, and it's in Module 10.

In the browser, you'll write a fan-out with an aggregator for both shapes, and an evaluator loop that knows when to quit.

Next: limits as code. Turns, tokens, money and time.

</details>
