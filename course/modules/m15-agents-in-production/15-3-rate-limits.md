# Lesson 15.3 · Rate limits

**Covers:** the limits a provider puts on requests and tokens per minute, how to work out which limit your agent hits first, a 429 and a 529 told apart, waiting exactly as long as `retry-after` says, backoff with jitter when it does not, a token bucket on your side, queueing runs, and a router that does model routing under a budget and retries in one place. **Does not cover:** which provider errors deserve a retry and why retries must not stack ([Lesson 7.1](../m07-loop-control/7-1-retries-and-error-recovery.md)), the economics of routing ([Lesson 15.1](15-1-cost-management-and-model-routing.md)), or background jobs and their status table ([Lesson 9.5](../m09-long-running-tasks/9-5-background-agents.md)).
**Builds on:** AI Engineering L32 (a gateway sits in front of the models and holds rate limits and routing) and L35 (queues and async pipelines). [Lesson 7.1](../m07-loop-control/7-1-retries-and-error-recovery.md) taught what to retry and how long to wait. Here you learn how much traffic you may send in the first place, and you write the router that does the waiting.

## 1 · The idea

**What a provider limits.** As of December 2026, Anthropic measures its Messages API limits in three numbers for each model class: requests per minute (RPM), input tokens per minute (ITPM) and output tokens per minute (OTPM). Limits are set by usage tier and apply to the whole organization. For Claude Sonnet 5.5 the documented numbers are:

| Tier | RPM | ITPM | OTPM |
|---|---|---|---|
| Start | 4,000 | 2,000,000 | 400,000 |
| Build | 10,000 | 5,000,000 | 1,000,000 |
| Scale | 13,000 | 10,000,000 | 2,000,000 |

Two details matter for agents. First, the API uses a token bucket: capacity is "continuously replenished up to your maximum limit", not reset on the minute. A limit of 60 requests per minute "might be enforced as 1 request per second", so a burst can be refused while the minute is nearly empty. Second, the input limit is cache-aware: `cache_read_input_tokens` do not count toward ITPM, while `input_tokens` and `cache_creation_input_tokens` do. They change: read your own numbers on the provider's page (these rows were checked on 2026-12-19).

**Which limit will your agent hit first?** Use the 12-turn run from Lesson 15.1: 131,400 input tokens, 150 output tokens a turn, 12 requests.

| Limit (Start tier) | Cost of one run | Runs per minute it allows |
|---|---|---|
| RPM 4,000 | 12 requests | 4,000 / 12 = 333 |
| OTPM 400,000 | 1,800 output tokens | 400,000 / 1,800 = 222 |
| ITPM 2,000,000, no cache | 131,400 input tokens | 2,000,000 / 131,400 = 15 |
| ITPM 2,000,000, conversation cached each turn (breakpoint moves forward) | 6,000 + 11 × 900 = 15,900 counted tokens | 2,000,000 / 15,900 = 125 |

Input binds by a wide margin. Caching the conversation each turn raises it eight times: 125 runs a minute instead of 15. (The cached figure assumes every call reads the cache and writes only its 900 new tokens. A miss counts in full, so measure the hit rate from the usage fields, as Lesson 6.3 shows.) A wide fan-out of parallel runs arrives in one second, and a per-second limit refuses that burst.

**Three failures that look alike.** All three come back as an error status, and each needs a different answer:

- A **429 `rate_limit_error` with a `retry-after` header** means you went over RPM, ITPM or OTPM, or grew too fast (as of December 2026 a **ramp limit**, `error.details.error_code: "ramp_limit_exceeded"`). Wait, then continue; grow traffic gradually.
- A **429 without `retry-after` and with `enforced_spend_limit_reached`** is the monthly spend cap. Retrying cannot help until access resumes, and the router must read the code, not just the status, to know. Stop with a clear reason and tell a person.
- A **529 `overloaded_error`** is the provider being busy for everyone. It is not about your limits. Back off, or fall back to the other model.

**Wait as long as the provider says.** `retry-after` is the provider telling you when capacity returns; Anthropic adds "Earlier retries might fail." Impatience makes it worse: OpenAI notes that failed requests can count toward your limit. When there is no header, wait longer after each failure and spread the waits out with jitter, as Lesson 7.1 explained. The router's wait is two lines:

```python
import random

def wait_for(retry_after, attempt, base=1.0, cap=30.0, rnd=random.random):
    """Seconds to wait after failed attempt number `attempt` (the first is 0)."""
    if retry_after is not None:
        return float(retry_after)               # the provider knows; do not guess
    return rnd() * min(cap, base * 2 ** attempt)    # full jitter

print([wait_for(None, a, rnd=lambda: 1.0) for a in range(7)])   # [1.0, 2.0, 4.0, 8.0, 16.0, 30.0, 30.0]
print(wait_for("7", 0))                                          # 7.0
```

Taking `rnd` and `sleep` as parameters lets a check remove the luck and the waiting. A `max_attempts` ends the loop with a clean stop reason, so a long outage cannot hold a run for ever. Cap a `retry-after` by the run's deadline ([Lesson 2.5](../m02-the-agentic-loop-by-hand/2-5-limits-as-code-steps-tokens-money-and-time.md)): if the wait does not fit in the time left, do not sleep; stop with a reason such as `provider_error`.

**A token bucket on your side.** A client-side **token bucket** spends before it sends: a counter that drips up at a fixed rate to a ceiling; a request takes tokens from it, and with too few the request waits. Set the drip to the limit per second (ITPM / 60) and the ceiling to the burst you can afford. Keep it below the limit, 80 percent for instance, because others in the organization share the pool. Use one bucket per limit, estimate input tokens before the call, then correct the bucket with the real `usage`. The Code card builds the bucket with an injected clock, so a test can move time by hand.

**Queue runs, not just calls.** Waiting call by call lets many runs start and then crawl. Put the queue in front of the **run**: limit the number of runs in flight, let interactive tasks go before batch work, and give each customer a fair share so one flood does not starve the rest. Tell the person what is happening instead of letting the request hang. Count queue time against the task's deadline ([Lesson 2.5](../m02-the-agentic-loop-by-hand/2-5-limits-as-code-steps-tokens-money-and-time.md)): a task that waited 90 seconds of a 60-second deadline is rejected, not started. Work nobody waits for goes to a batch endpoint, which has separate limits.

**One place for the waiting.** The router owns three jobs: pick a model, hold the budget, and retry. Put retries in this one layer: set the SDK's own retries to zero (Lesson 7.1), and let a job queue re-run only tasks whose stop reason a rerun can fix.

## 2 · Why it matters

- **The first outage is a rate limit.** It arrives the day traffic grows, and every worker gets a 429 together.
- **Retries that ignore `retry-after` are noise.** A fixed one-second retry sends ten failed requests while the limit recovers.
- **Limits are shared.** Eval, nightly batch and live agent draw from one pool; a bucket and a queue stop them starving each other.
- **A clean stop reason is a product feature.** "Provider busy, try again" is something a support lead can act on. A stack trace is not.

## 3 · In Dispatch

You write `dispatch/router.py`. A `Router(model_small, model_large, budget)` looks like a model to the loop: it has `complete(messages, tools, system)`, so your Lesson 2.2 loop runs it unchanged. Each call it picks the small model first and the large one after a tool error or `escalate_after` turns; it refuses to call when the task has spent its budget (a `Meter` from Lesson 1.2 per model); and it wraps the call in retries. It raises `Stop("budget")` or `Stop("provider_error")` (also at once, with no wait, for a 429 whose `getattr(err, "error_code", None)` is `enforced_spend_limit_reached`), and `Router.run(loop, ...)` turns that into an `Outcome` with a stop reason, the cost and a log of every attempt.

The local check `15.3` replays a small model in the Anthropic format and a large one in the OpenAI format. Provider errors are scripted: some in the cassette (a 429, then a 529), and some by a wrapper inside the check, because a cassette cannot carry a `retry-after` header or an error code; the check sets them on the error as attributes. The sleep is a list and the random number is a constant, so an outage takes no time.

## 4 · Try it

The Code card in this lesson runs in your browser; this part runs on your computer.

1. In your Dispatch folder (Lessons 1.2 and 2.2 must pass), run the check before writing anything:

```bash
python3 -m check 15.3
```

2. Open `dispatch/router.py` and work through TODO 1 to TODO 5, running the check after each. The hints name the TODO.
3. When it passes, run the router on a run of your own and print what it did:

```python
from dispatch import loop
from dispatch.cassette import ReplayModel
from dispatch.router import Router
from dispatch.tools import toolbox
from dispatch.world import World

small, large = ReplayModel("cassettes/15.3-small-bad.json"), ReplayModel("cassettes/15.3-large-finish.json")
router = Router(small, large, budget=0.05, sleep=lambda s: None)
out = router.run(loop, small.task, toolbox(World()), lambda n, a: True)
print(out.stop, round(out.spent, 6))
for e in out.log:
    print(e)
```

4. Change `budget=0.05` to `budget=0.00001` and run again. Then open `cassettes/15.3-small-flaky.json`, find its two scripted errors (calls 2 and 3), and say which wait each one produces when `random` returns 0.5.

**What you should see:** (1) `0/9 checks pass`, each with a why and a hint. (2) The count rises as you go; the last line reads `9/9 checks pass`. (3) `done 0.0066` and three log lines: one `small`, two `large`, each with `attempt` 1 and `status` `ok`. (4) With the tiny budget the run stops after one call with `budget`. The two errors give waits of 0.5 and 1.0 seconds.

## 5 · Check yourself

1. Which of RPM, ITPM and OTPM usually binds first for an agent, and what raises it cheaply? **ITPM, because every turn resends the conversation; prompt caching raises it, because cache reads do not count toward ITPM.**
2. A 429 has no `retry-after` and the code is `enforced_spend_limit_reached`. Should the router retry? **No. The cap does not clear within any retry window; stop with a clear reason and tell a person.**
3. When does the router use exponential backoff instead of the header? **Only when the error carries no `retry-after`; when it does, wait exactly that long.**
4. Why queue runs and not only calls? **A bucket on calls lets many runs start and then crawl; limiting runs in flight finishes some of them.**
5. Why take `sleep` and `random` as parameters? **So a test can run a whole outage instantly and without luck, and check the exact waits.**

## 6 · Use it at work

For one agent you own, write down the provider limits for the model it uses (RPM, ITPM, OTPM, with the date you read them), work out which one a run hits first, and name where the queue and the retry layer live. Record it in section 15 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open; the [production readiness checklist](../../kit/production-readiness-checklist.md) has a rate-limits section for it. If you have no agent yet, fill it for Dispatch.

<details>

<summary>Sources and further reading</summary>

- Anthropic, Rate limits: https://platform.claude.com/docs/en/api/rate-limits (RPM, ITPM and OTPM; tiers and the Sonnet 5.5 rows; token bucket; cache-aware ITPM; ramp limits; spend cap 429 without `retry-after`; checked 2026-12-19).
- Anthropic, Errors: https://platform.claude.com/docs/en/api/errors and OpenAI, Rate limits guide: https://developers.openai.com/api/docs/guides/rate-limits (checked 2026-12-18; see docs/facts/2026-12-14-m07-extra.md).
- AWS Builders' Library, Timeouts, retries and backoff with jitter: https://builder.aws.com/content/3EumjoZascWd1oZiEgL8ORlv3qE/timeouts-retries-and-backoff-with-jitter (checked 2026-12-18).
- roadmap.sh, AI Agents roadmap: node name "Rate limits" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

The first production outage you will have is a rate limit. It shows up the day traffic grows, and every worker gets the same error in the same second.

Providers limit three things per minute, for each model: requests, input tokens and output tokens. And they limit your whole organization, not one agent. So your eval run, your nightly batch and your live agent all draw from one pool.

Which limit do you hit first? Work it out for one run. A twelve-turn run is twelve requests, eighteen hundred output tokens, and a hundred and thirty-one thousand input tokens. On a starting tier, requests allow three hundred runs a minute. Output allows two hundred. Input, with no cache, allows fifteen. Input is the one that binds. And input limits are cache-aware: tokens read from the cache don't count. Cache the conversation each turn, and the same account runs eight times as many agents.

[ pause ]

Now, three errors that look alike. A 429 with a retry-after header: you went over, wait. A 429 with no retry-after and a spend-cap code: your monthly cap, and waiting won't help. Stop, and tell a person. And a 529: the provider is busy for everyone. Not your fault, not your limit. Back off, or fall back to another model.

When the response says retry-after, wait exactly that. The provider knows. When it doesn't, double the wait each time and add jitter: a random number times the cap, so a hundred workers don't come back together.

[ pause ]

Better still, don't hit the limit. A token bucket on your side: a counter that drips up at your limit per second, to a ceiling. Each request takes from it. Too few tokens, you wait. Keep it below the real limit, because others share the pool.

And queue runs, not just calls. A bucket on calls lets many runs start and then all crawl. Limit the runs in flight, put interactive before batch, share fairly between customers, and count the queue wait against the deadline.

In Dispatch you write a router. It starts with the small model, moves to the large one on a tool error or after three turns, stops when the task has spent its budget, and retries in exactly one place. The check runs a whole outage in no time at all, because sleep and random are parameters. Do the same for your own agent: write down your limits with the date you read them, and which one a run hits first.

Next: versioning your agent.

</details>
