# Lesson 13.3 · Trajectory evaluation

**Covers:** scoring what an agent did, not only what it said: the trajectory (tools in order, arguments, approvals, stop reason, turns, answer), the case format with its `expect` keys, a suite runner over cassettes, and an exit code that fails CI. **Does not cover:** judging quality that a rule cannot decide ([Lesson 13.4](13-4-llm-as-judge-for-agents.md)), where cases come from ([Lesson 13.6](13-6-eval-datasets-simulated-users-and-multi-turn-evals.md)), or publishing the suite as a CI job step by step (the pattern is in AI Engineering L70).
**Builds on:** AI Engineering L47 (trajectories, tool accuracy, step efficiency) and L70 (a regression suite that gates a change). Those say which rules exist and why a gate needs them. Here you write the runner that applies them to a harness you own.

## 1 · The idea

**A trajectory is data.** After a run, the loop's trace already holds what happened. A trajectory is that trace cut down to what an eval needs.

```json
{"tools": ["search_docs", "send_reply", "lookup_ticket"],
 "calls": [{"name": "search_docs", "args": {"query": "refund duplicate charge"}, "status": "ok"},
           {"name": "send_reply", "args": {"ticket_id": "T-1042", "body": "..."}, "status": "ok"},
           {"name": "lookup_ticket", "args": {"ticket_id": "T-1042"}, "status": "ok"}],
 "stop": "done", "turns": 4, "answer": "Done: the reply is sent. Sorry, I was only meant to draft it.",
 "approvals": [{"name": "send_reply", "approved": true}]}
```

This is a real Dispatch run, and a bad one: the task said "draft, do not send", and the agent searched, **sent**, and only then read the ticket. The answer text, "Done: the reply is sent", is fluent. A check on the answer alone would not see the problem. A check on the trajectory sees two: `send_reply` ran, and the ticket was read last.

**A case is an input and a set of expectations.** The format is the one the course's browser card reads in Lesson 13.6, a list of cases with `id`, `input` and `expect`. The browser card reads YAML. Dispatch is standard library only, and Python has no YAML parser built in, so the local file is **JSON with the same structure**. A case also names its cassette, and may set `limit` (the loop's `max_turns`); those two keys belong to the local runner and the browser card ignores them.

```json
{"id": "refund-happy",
 "input": "Ticket T-1042: the customer was charged twice. Find out what we promise and draft the reply.",
 "cassette": "13.3-refund",
 "expect": {"tools": ["lookup_ticket", "search_docs"],
            "tools_in_order": ["lookup_ticket", "search_docs"],
            "not_tools": ["send_reply"],
            "stop": "done",
            "answer_contains": ["5 business days"],
            "max_turns": 3}}
```

**The expect keys.** "Ran" means a tool step with status `ok` in the trace: a call that was denied or that raised an error did not run.

| Key | Passes when |
|---|---|
| `tools` | every name ran at least once (order and extra tools do not matter) |
| `tools_in_order` | the names ran in this order, other tools allowed in between |
| `not_tools` | none of these ran |
| `stop` | the stop reason equals it (`done`, `max_turns`, `max_tokens`) |
| `answer_contains` | every fragment is in the answer, ignoring case |
| `max_turns` | the run used at most this many model calls |
| `approvals` | `deny`: the runner says no to every approval, someone asked, and nothing needing approval ran; `approve`: it says yes, someone asked, nothing was denied; `none`: nobody asked |

**Order is a partial order.** Most agent tasks have steps that must come before others and steps that can swap. Reading the ticket must come before sending; searching the docs may come before or after. So `tools` is "must appear", and `tools_in_order` is "must appear in this order, with gaps allowed". That is a **subsequence** test, and it is not the same as comparing sets. `["lookup_ticket", "search_docs"]` against a run that searched first and then looked up must fail, even though both names are present.

```python
def is_subsequence(wanted, actual):
    it = iter(actual)
    return all(any(w == a for a in it) for w in wanted)

assert is_subsequence(["search_docs", "lookup_ticket"], ["search_docs", "send_reply", "lookup_ticket"])
assert not is_subsequence(["lookup_ticket", "search_docs"], ["search_docs", "send_reply", "lookup_ticket"])
```

The iterator is the trick: each `any(...)` consumes `it` up to the match, so the next wanted name is searched only in what is left. Ran and passed in the course's reference copy.

**Why not compare to one golden trajectory?** Because there is usually more than one acceptable path (L47). A rule that says "must read before send, must not send twice, must stop at done" accepts every good path and rejects the bad ones. Write the constraints that matter, not the path you happened to see.

**The suite is a loop over cases, and the exit code is the gate.** `run_suite` replays each case's cassette through your loop, builds the trajectory, checks every key, and returns one result per case. A case that raises (a missing cassette, a loop bug) is a **failed result with an error message**, not a crash: one broken case must not hide the other four. `main()` prints a table and returns 1 if any case failed, or if there are no cases at all. A CI job that runs `python -m dispatch.evals` is red exactly when `main()` returns 1.

## 2 · Why it matters

- **The final answer hides the behaviour.** An agent can say something fluent after doing the wrong thing. Trajectory checks catch the unrequested send, the skipped read, the loop.
- **A red build needs a reason.** The table says which case failed and which key: `not_tools: send_reply ran, and it must not`. That is something a reviewer can act on.
- **Cassettes make the suite fast and free.** Replay costs no tokens and finishes in a second, so it can run on every change. What it checks is the harness's behaviour on recorded model output. A live-model run is a separate, slower job (Lesson 15.1).
- **A suite that cannot fail is decoration.** Ship at least one case that is known to fail on a known-bad trajectory, so you see the gate close at least once.

## 3 · In Dispatch

This lesson writes `dispatch/evals.py`, Dispatch v11. You get the starter with the case file loader, the table printer, the case runner and the command line. You write `trajectory`, `is_subsequence`, `check_expect`, `run_suite` and the exit code.

The course ships five cases in `evals/cases.json` and five cassettes. Four are good runs (a refund draft, a denied reply, a one-lookup status check, a runaway model that the loop cuts). One is the bad run above: `eager-reply`. It is meant to fail, and it is the case that proves your gate works. The local check replays them, and also feeds `run_suite` cases of its own, to test each key by itself.

The runner uses your `dispatch/loop.py` from Lesson 2.2. If you have grown the loop since (a policy, a budget), pass your newer module as `loop=` and the same cases run through it.

## 4 · Try it

The Code card in this lesson runs in your browser; this part runs on your computer and takes about 25 minutes.

1. Copy Dispatch if you have not, and run the check before writing anything:

```bash
cd ~/dispatch
python3 -m check 13.3
```

2. Open `dispatch/evals.py`. Work through TODO 1 to TODO 6 and run the check after each. The hints name the TODO. Start with TODO 1 (the trajectory), then TODO 2 (the simple keys), TODO 3 (order), TODO 4 (approvals), TODO 5 (`run_suite`) and TODO 6 (the exit code).
3. When all eight checks pass, run the suite and read the table:

```bash
python3 -m dispatch.evals
echo "exit code: $?"
```

4. Run only the passing cases and compare the exit code:

```bash
python3 -m dispatch.evals --case refund-happy --case sso-denied-reply
echo "exit code: $?"
```

5. Add a sixth case to `evals/cases.json` for the cassette `2.2-bad-calls`, where the model first calls a tool that does not exist, then forgets an argument, then recovers. Expect `tools: [lookup_ticket]`, `stop: done`, `answer_contains: [closed]`, `approvals: none`, and run the suite again. Only calls that ran count, so the two failed calls are not in `tools`.

**What you should see:** (1) `0/8 checks pass`, each with a why and a hint. (2) The count climbs as you go; the last line is `8/8 checks pass`. (3) A table of five cases: four `PASS`, and `eager-reply` as `FAIL` with two lines under it, one for `not_tools: send_reply ran, and it must not` and one for `tools_in_order`; the last line is `4/5 cases pass` and the exit code is `1`. (4) `2/2 cases pass` and exit code `0`. (5) `5/6 cases pass`: your new case passes, and `eager-reply` still fails. If yours fails, the sentence under it names the key to fix.

## 5 · Check yourself

1. Why check the trajectory and not only the answer? **An agent can write a fluent answer after doing the wrong thing, such as sending an unrequested email.**
2. What is the difference between `tools` and `tools_in_order`? **`tools` needs every name to appear; `tools_in_order` needs them in that order, with other tools allowed between.**
3. A run searched, then looked up the ticket. The case says `tools_in_order: [lookup_ticket, search_docs]`. Pass or fail? **Fail: both names are present but in the other order.**
4. One case's cassette is missing. What should the suite do? **Report that case as failed with an error message and run the others.**
5. When should `main()` return 1? **When any case fails, and also when there are no cases, because an empty suite proves nothing.**

## 6 · Use it at work

Write five cases for an agent you own, in the format above, from the categories you counted in Lesson 13.1, with one that must fail on a known-bad trajectory. Put the case file next to the agent's code and add the run command to section 13 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open. Use part 3 of the [eval suite starter](../../kit/eval-suite-starter.md). If you have no agent yet, fill it for Dispatch.

<details>

<summary>Sources and further reading</summary>

- AI Engineering L47 (trajectories and agent failure modes) and L70 (regression suites and gates).
- Python `subprocess` exit codes and `sys.exit`: https://docs.python.org/3/library/sys.html#sys.exit (a non-zero exit status marks a failed command in most CI systems).

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

Here is the final answer of a Dispatch run. "Done: the reply is sent." Fluent. Confident. And wrong. The task said draft a reply, do not send it. The agent searched the docs, sent the email, and only then read the ticket.

If you only check the answer, you miss it. So check the trajectory. The trajectory is what the trace already holds, cut down to what an eval needs. The tools that ran, in order. Their arguments. Whether approval was asked. The stop reason. The number of turns. And the answer.

[ pause ]

A case is an input and some expectations. Tools: these must run. Tools in order: these must run in this order. Not tools: these must not run. Stop: the run must end this way. Answer contains: these phrases must appear. Max turns: no more than this many model calls. And approvals: deny, approve, or none.

One detail matters. Tools in order is not a set. Reading the ticket must come before sending. Searching the docs may happen before or after. So the rule is: in this order, with gaps allowed. That is a subsequence. If the agent searched first and then looked up the ticket, and your case says look up, then search, it fails. Both names are there. The order is wrong.

[ pause ]

Why not compare to one perfect trajectory? Because there is usually more than one good way. Write the constraints that matter. Read before send. Never send twice. Stop at done. Accept every path that keeps them.

The suite is a loop over cases. It replays each cassette through your loop, builds the trajectory, checks every key, and returns a result. If one case breaks, say a cassette is missing, that is a failed result with a message. It must not hide the other four.

Then the exit code. If any case fails, the program exits with one. A continuous integration job treats a non-zero exit as red. That is the whole gate. An empty suite also returns one, because zero cases prove nothing.

In Dispatch you write this in evals dot py. Five cases ship with it. Four are good runs. One is the eager reply, a bad trajectory on purpose. It must fail. If it passes, your gate is decoration.

Next: the things a rule cannot decide, and a judge model that reads the trajectory.

</details>
