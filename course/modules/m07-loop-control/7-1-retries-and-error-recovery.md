# Lesson 7.1 · Retries and error recovery

**Covers:** the three kinds of failure in an agent run and the layer that handles each, which provider errors are worth a retry and which are not, the headers that tell you when to come back, exponential backoff with jitter you can test, why the loop retries a model call and never a turn, and the cases where retrying makes things worse. **Does not cover:** writing tool errors the model can act on ([Lesson 3.3](../m03-agent-tools/3-3-tool-results-and-errors-that-help-the-model-recover.md)), turn, token, money and time limits ([Lesson 2.5](../m02-the-agentic-loop-by-hand/2-5-limits-as-code-steps-tokens-money-and-time.md)), circuit breakers ([Lesson 7.5](7-5-control-flow-budgets-circuit-breakers-and-doom-loops.md)), or resuming a run that crashed ([Lesson 9.2](../m09-long-running-tasks/9-2-checkpoints-and-resume.md)).
**Builds on:** AI Engineering L24 (errors go back to the model as results, and the step limit stops a loop that would retry forever). Here you add the failures the model never sees: the provider itself saying no.

## 1 · The idea

**Three kinds of failure.** An agent run can fail in three places, and each needs a different owner:

| Failure | Example | Who handles it | How |
|---|---|---|---|
| Provider error | 529 overloaded, 429 rate limited, 500, a timeout, a dropped connection | the harness, around the model call | wait and call again; the model never sees it |
| Tool error | `lookup_ticket` gets an unknown id; a service behind a tool is down | the model, through a result | an error result written for the model ([Lesson 3.3](../m03-agent-tools/3-3-tool-results-and-errors-that-help-the-model-recover.md)) |
| Model mistake | the wrong tool, a promise the policy forbids, a claim that is not true | the harness, after the fact | a check that catches it and says so ([Lesson 7.2](7-2-feedback-loops-and-verification.md)), a hook ([Lesson 7.4](7-4-hooks.md)), a limit |

Mixing them up is the common bug: a model mistake retried like a network blip gives the same wrong answer again.

**What a provider error looks like.** As of December 2026, Anthropic returns errors as JSON with an error `type`, a `message` and a `request_id`. A 529 is `overloaded_error`, which its docs say "can occur when the API experiences high traffic across all users":

```json
{"type": "error",
 "error": {"type": "overloaded_error", "message": "Overloaded"},
 "request_id": "req_011CSHoEeqs5C35K2UUqR7Fy"}
```

The status code and the headers matter more than the text. Two headers tell you what to do next. `retry-after` gives the seconds to wait; Anthropic's page warns that "Earlier retries might fail." Anthropic responses can also carry `x-should-retry` (`true` or `false`); when it is false, do not retry. OpenAI's guide says to follow `Retry-After` on a 429 or 503 when it is present.

**Which errors are worth a retry.** A retry helps only when the same request could succeed a moment later:

| Status | Meaning | Retry? |
|---|---|---|
| 408, 409, timeouts, dropped connections | the request did not finish, or hit a passing conflict | yes |
| 429 rate limit | too many requests or tokens per minute | yes, after `retry-after` |
| 500, 503, 529 | the provider failed or is overloaded | yes, with backoff |
| 400, 401, 403, 404, 413 | the request itself is wrong, or you may not make it | no: fix the request |
| 429 spend cap or empty balance | you are out of money, not out of speed | no |

The last row is the trap. As of December 2026, Anthropic's monthly spend cap returns a 429 with no `retry-after` and the code `enforced_spend_limit_reached`, and "keeps failing until access resumes". OpenAI's error guide says "Retrying billing, spend, or quota errors won't restore API access." Classify by status and code, not by status alone.

**Backoff with jitter.** Wait longer after each failure, double each time, up to a cap. Then randomise the wait, so that a hundred workers that failed at the same second do not all come back at the same second. OpenAI's rate limit guide gives the same advice: "add a small random delay (jitter) so workers don't all retry at once". Take the randomness as a parameter, so a test can remove it:

```python
import random

def backoff(attempt, base=1.0, cap=30.0, jitter=lambda c: random.uniform(0, c), retry_after=None):
    """Seconds to wait before retry number attempt + 1 (attempt starts at 0)."""
    if retry_after is not None:
        return float(retry_after)               # the provider knows when capacity is back
    return jitter(min(cap, base * 2 ** attempt))

print([backoff(a, jitter=lambda c: c) for a in range(7)])
# [1.0, 2.0, 4.0, 8.0, 16.0, 30.0, 30.0]
```

With the default jitter the same seven waits come out as, for example, `[0.32, 0.3, 2.6, 0.58, 8.57, 10.97, 1.74]`. That looks wrong and is right: picking anywhere between zero and the cap ("full jitter") spreads the retries widely. The Code card builds this function.

**Retry the call, never the turn.** Here is the retry loop around one model call, with `sleep` passed in like the clock in [Lesson 2.5](../m02-the-agentic-loop-by-hand/2-5-limits-as-code-steps-tokens-money-and-time.md):

```python
def call_with_retries(call, sleep, max_retries=3, **backoff_options):
    attempt = 0
    while True:
        try:
            return call()
        except ProviderError as e:
            if not e.retryable or attempt >= max_retries:
                raise                                   # give up: the loop stops with provider_error
            sleep(backoff(attempt, retry_after=e.retry_after, **backoff_options))
            attempt += 1
```

A model call is safe to repeat: you send the same conversation, and nothing in the world changed. A turn is not. If the error lands on the third call of a run, the tools of turns one and two have already run. Retrying "the turn" or, worse, the whole run, runs `send_reply` again. AWS's guide on retries puts it plainly: "APIs with side effects aren't safe to retry unless they provide idempotency." **Idempotent** means doing it twice has the same effect as doing it once. Reads are; sending an email is not, unless the tool takes an idempotency key and the other side remembers it.

**When not to retry.** Retries are not free. Each one costs time against your deadline, and, as of December 2026, OpenAI notes that "Each unsuccessful request can count toward your per-minute limit." Watch three cases:

- **Retries stacked in layers.** As of December 2026, both the Anthropic and the OpenAI Python SDKs already retry twice by default (statuses 408, 409, 429 and 5xx). Add three retries of your own, and a job queue that runs a failed task up to three times, and one outage becomes 3 × 4 × 3 = 36 requests. Pick one layer for retries, and set the others' `max_retries` to 0.
- **No time left.** If the backoff would pass the run's deadline, stop now with a stop reason.
- **Errors in a stream.** An error can arrive after a 200, halfway through a streamed reply. Anthropic says its "SDK doesn't retry an error in a stream." The user may have seen half an answer; the harness decides whether to start again.

**Two stop reasons that are not errors.** [Lesson 2.2](../m02-the-agentic-loop-by-hand/2-2-writing-the-loop.md) left two Anthropic stop reasons for this module. `pause_turn` means a server-tool loop hit its iteration limit; the documented fix is to send the assistant content back to continue. That is continuing, not retrying. `refusal` means the model declined. Sending the same request again in the hope of a different answer is not recovery: stop, and report it.

## 2 · Why it matters

- **Overload is normal.** A loop with no retries turns a two-second blip into a failed ticket.
- **A careless retry is a duplicate side effect.** Retrying above the model call re-runs tools, and a customer gets the same email twice.
- **Retries can make an outage worse.** Fixed waits and no jitter send every client back at the same moment, against a provider that is already struggling.
- **Untested retries do not work.** With `sleep` and `jitter` injected, a test runs a whole outage in milliseconds and checks the exact schedule.

## 3 · In Dispatch

Module 7 has one new loop, `dispatch/loop_v3.py`, written over three lessons, and one local check, `python -m check 7.5`. This lesson writes the retry part: `call_model()`, which wraps `model.complete()`. The model raises `ModelError` with a `status` and a `retryable` flag, as `dispatch/model.py` defines. The loop takes `sleep`, `jitter`, `max_retries`, `base_delay` and `max_delay`, and stops with a new reason, `provider_error`, when it gives up.

The cassette format already scripts provider errors: an `errors` map from call number to status. Three cassettes use it. `7.5-overloaded` fails with a 529 and then a 429 after the first turn, then succeeds. `7.5-outage` keeps failing. `7.5-bad-request` returns a 400, which must not be retried.

## 4 · Try it

The Code card in this lesson runs in your browser; this part runs on your computer.

1. Open `dispatch/loop_v3.py`. Paste the body of `run()` from your `dispatch/loop.py` into `_loop()`.
2. Do TODO R1 and R2 in `call_model()`, then call `call_model()` from `_loop()`.
3. Run the module's check:

```bash
cd ~/dispatch
python3 -m check 7.5
```

4. Open `cassettes/7.5-overloaded.json` and find the `errors` map at the bottom.

**What you should see:** (1) nothing to run yet. (2) No output. (3) `6/13 checks pass`: the four retry checks, "Denials and cut-off replies still work as in 2.2" and the false-alarm check. The hook and doom-loop checks wait for Lessons 7.4 and 7.5. (4) Call 2 is a 529 and call 3 a 429. Your loop slept 1 and then 2 seconds (the check removes jitter and records the waits), and `lookup_ticket` ran once, not twice.

## 5 · Check yourself

1. A provider returns 529 overloaded. Who should see it: the model or the harness? **The harness: it waits and calls again; the model never sees it.**
2. A 429 says the monthly spend cap is reached. Retry? **No. It fails until the cap resets; classify it by its code, not only its status.**
3. Why add jitter to exponential backoff? **So many clients that failed together do not all retry at the same moment.**
4. Why retry the model call and not the whole turn? **The turn's tools may have side effects; repeating the call repeats nothing in the world.**
5. The SDK retries twice, and you add three retries of your own. What is the risk? **Stacked retries multiply requests during an outage; keep retries in one layer.**

## 6 · Use it at work

For your agent at work, find every layer that retries a model call: the SDK, your code, the job queue. Write down each one's count and wait, which statuses it retries, and whether a retry can re-run a tool. Record it in section 7 of your [harness document](../../kit/harness-document.md), using the retry table of the [hook and recovery map](../../kit/hook-and-recovery-map.md), marked decided, guess (?) or open. If you have no agent yet, do it for Dispatch.

<details>

<summary>Sources and further reading</summary>

- Anthropic, API errors: https://platform.claude.com/docs/en/api/errors (error types, the error body, `x-should-retry`, SDK retry defaults, errors in a stream; checked 2026-12-18).
- Anthropic, Rate limits: https://platform.claude.com/docs/en/api/rate-limits (`retry-after`, rate limit headers, spend cap and ramp limit 429s; checked 2026-12-18).
- Anthropic, Handling stop reasons: https://platform.claude.com/docs/en/build-with-claude/handling-stop-reasons (`pause_turn`, `refusal`; checked 2026-12-14).
- OpenAI, Error codes: https://developers.openai.com/api/docs/guides/error-codes and Rate limits: https://developers.openai.com/api/docs/guides/rate-limits (429, 503, quota errors, headers, jitter; checked 2026-12-18).
- OpenAI Python SDK README: https://github.com/openai/openai-python (default retries; checked 2026-12-18).
- AWS Builders' Library, Timeouts, retries and backoff with jitter: https://builder.aws.com/content/3EumjoZascWd1oZiEgL8ORlv3qE/timeouts-retries-and-backoff-with-jitter (checked 2026-12-18).
- roadmap.sh, AI Agents roadmap: node name "Retries and error recovery" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

Your loop will meet three kinds of failure, and the first job is to tell them apart.

The provider can fail. Overloaded, rate limited, a server error, a timeout. That's the harness's problem. The model never needs to know.

A tool can fail. A ticket id that doesn't exist, a service that's down. That goes back to the model as a result, so it can try something else.

And the model can be wrong. The wrong tool, a promise the policy forbids. Retrying won't fix that. You need a check that catches it.

[ pause ]

Let's take the first kind. A provider error has a status code, and the code tells you whether to try again. Timeouts, rate limits, five hundreds, the overloaded error: yes, those can succeed a moment later. A bad request, a missing permission, a request that's too large: no. The same request will fail the same way.

And there's one trap. A four twenty-nine can also mean you're out of money: a spend cap, an empty balance. Same status, different code, and retrying won't help until someone pays. So classify by status and by code.

Two headers help. Retry after tells you how many seconds to wait. And one provider sends a header that says, plainly, should you retry: true or false. Follow them.

[ pause ]

When there's no header, back off. Wait one second, then two, then four, up to a cap. And add jitter: pick a random wait between zero and that number. Why? Because if a hundred workers failed at the same second, without jitter they all come back at the same second, and knock the provider over again.

Take the randomness and the sleep as parameters. Then a test can remove the randomness and record the waits, and a whole outage runs in a few milliseconds.

[ pause ]

Now the most important rule. Retry the model call. Never the turn. A model call is safe to repeat: same conversation, nothing in the world changed. But the turn before it may have sent an email. Retry above the call, and the customer gets it twice.

And know when to stop. If the SDK already retries twice, and you add three, and your job queue retries the task three times, one outage becomes dozens of requests. Pick one layer. If the next wait would miss your deadline, stop with a reason instead.

In Dispatch, you write this retry in loop v3. The check replays an overloaded provider, a long outage, and a bad request, and records every wait.

Next: checking the model's work, and feeding what you find back into the loop.

</details>
