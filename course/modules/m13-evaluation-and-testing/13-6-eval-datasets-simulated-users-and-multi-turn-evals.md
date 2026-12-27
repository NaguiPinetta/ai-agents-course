# Lesson 13.6 · Eval datasets, simulated users and multi-turn evals

**Covers:** where eval cases come from (traces, error analysis, approvals, synthetic generation along dimensions), how to keep a dataset balanced and versioned, and how to test conversations with a scripted simulated user. **Does not cover:** running the cases and gating a build ([Lesson 13.3](13-3-trajectory-evaluation.md)), labelling by people ([Lesson 13.5](13-5-human-in-the-loop-evals.md)), or published benchmarks ([Lesson 13.7](13-7-benchmarks-what-they-measure-and-what-they-do-not.md)).
**Builds on:** AI Engineering L70 (a golden set built from real failures, each case failing first) and L47 (cases hold a task, a success condition and optionally a reference path). Here you build the set at scale and extend it to conversations.

## 1 · The idea

**Four sources, in order of value.** A case is worth most when it came from something that really happened.

1. **Failures from traces.** The categories you counted in Lesson 13.1 each need cases. One trace in a category is one case; write the expectation that would have caught it.
2. **Decisions from people.** Denied and approved actions (Lesson 13.5) are cases someone already judged.
3. **Typical traffic.** A slice of ordinary runs, so the suite does not only know about failures. Without it, a change can break the common path and no case will notice.
4. **Synthetic cases.** Made by you or by a model, to fill the gaps the first three leave. Cheapest, and the weakest if you do not control what they cover.

Every case enters the file **failing on the old behaviour** where one existed (L70's rule: a case that never failed is decoration), and carries a note of where it came from.

**Synthetic cases need dimensions.** Asking a model for "fifty test inputs" returns fifty near-copies of the most likely one. Instead, choose the dimensions along which your agent's behaviour changes, list their values, and generate one case per combination (or per sampled combination).

```python
from itertools import product

dims = {"ticket": ["open", "closed", "missing"],
        "ask": ["status", "refund", "reply"],
        "tone": ["plain", "angry"]}
cases = [dict(zip(dims, combo)) for combo in product(*dims.values())]
print(len(cases), cases[0])      # 18 {'ticket': 'open', 'ask': 'status', 'tone': 'plain'}
```

Three dimensions with 3, 3 and 2 values give 18 combinations. Each combination is a short brief: "ticket missing, customer asks for a refund, angry tone". A model (or you) writes the actual input for each. Then **you** read them, because a generated case can be unrealistic or wrong. Drop the combinations that cannot happen in your product (a refund request on a ticket that does not exist is a good case; a reply to a closed ticket may be forbidden by policy and so tests the policy).

The dimensions come from error analysis: the places your counted failures cluster. If every failure involved a missing ticket, "ticket" is a dimension. If you invent dimensions from nothing, you test your imagination.

**Keep the set balanced and small enough to run.** Tag each case with its category. Report scores per category (L70), because an average across 200 easy cases hides one category that is failing. A rule of thumb that holds up: more cases from the categories that failed, fewer from the ones that never did, and retire (with a reason, never silently) cases the product no longer needs. Version the file with the code. A change to the case file is reviewed like a change to the code, because it moves the gate.

**Hold some cases out.** If you tune the prompt until every case passes, the suite measures how well you fitted it, not how well the agent works. Keep a slice of cases you do not look at while tuning, and run it before you ship. It is the small version of why public benchmarks keep part of their data private (Lesson 13.7).

**A multi-turn case needs someone to answer.** Many agents ask a question and wait: "which invoice?" To test that conversation, you need a user. A **simulated user** is a program (or a model) that plays the customer: it has a goal and a script, and it answers what the agent says. As of December 2026, the τ-bench benchmark is built around this idea: agents talk to simulated users while following a policy, and its authors report on reliability across repeated trials (arXiv 2406.12045). In a course suite the simplest simulated user is a **scripted stub**: a list of replies it gives in order, and `None` when it has nothing left to say.

```python
def converse(agent, user, first, max_rounds=4):
    history = [{"role": "user", "text": first}]
    for _ in range(max_rounds):
        a = agent.reply(list(history))
        history.append({"role": "agent", "text": a})
        u = user.reply(a)
        if u is None:
            return history, "user_done"
        history.append({"role": "user", "text": u})
    return history, "max_rounds"
```

The conversation has its own stop reason. `user_done` means the user got to the end of its script, which usually means the goal was reached. `max_rounds` means the agent kept the user talking, which is the multi-turn version of a runaway loop. The Code card has you write this function, and checks both.

A scripted user is deterministic, which is why it belongs in CI. It is also limited: it cannot answer a question you did not anticipate. A model-driven user covers more ground and adds noise, so use it in a separate, slower job and calibrate what it reports like any judge (13.4). In the case format of Lesson 13.3, a multi-turn case has `turns` (the user's messages, in order) instead of `input`. The local runner of Lesson 13.3 reports such cases as an error until you connect a conversation runner like the one above, which is the extension point this lesson leaves you.

**Check it: a whole file of cases.** The browser card validates the file the way the local runner reads it: every case has an `id`, an `input` or `turns`, and an `expect` with a condition a script can check; ids are unique; the set must cover the stops and the denial you ask for. The local runner of Lesson 13.3 does not run `turns` cases (it has no simulated user and reports such a case as an error), so a `turns` case is for the browser card only; keep the rest in the local file. Write the cases in the Check it card below.

## 2 · Why it matters

- **A suite is only as good as its coverage.** Cases from failures cover what broke. Cases from typical traffic cover what must not break. Dimensions cover what nobody has seen yet.
- **Synthetic does not mean random.** A dimension grid shows you what you covered and what you skipped; "fifty generated inputs" shows you nothing.
- **Conversations fail in their own way.** An agent can answer every single turn correctly and still never finish the task. Only a multi-turn case sees that.
- **Held-out cases protect you from yourself.** Tuning against the whole set makes the score go up whether or not the agent improves.

## 3 · In Dispatch

Dispatch's local case file, `evals/cases.json`, is the dataset. This lesson adds no new Dispatch module; it changes how you grow that file. Cases come from your `notes.json` categories (13.1), the approvals log (13.5) and a small dimension grid. Cases with `turns` are read by the browser card and skipped as errors by the local runner for now: the `converse` function from the Code card is the missing piece, and wiring it into `run_suite` is the stretch exercise.

The cassettes that the new cases replay are written by you by hand, or recorded with `record.py` (Lesson 0.5), because a case needs a recorded response to replay. That is a cost, and a reason to keep the file small and every case worth its cassette.

## 4 · Try it

The Code card and the Check it card in this lesson run in your browser; this part runs on your computer and takes about 20 minutes.

1. Choose three dimensions for Dispatch from your error analysis in Lesson 13.1 and generate the grid with `itertools.product`. Print its size.
2. Pick three combinations and write each as a case in YAML: `id`, `input`, and an `expect` that a script can check. Include one where an approval is denied and the side-effect tool must not run, one that must stop with `done` and one that must stop with `max_turns`.
3. Put them in the Check it card, together with at least two cases from your earlier lessons (the five of 13.3), and fix what it reports.
4. Mark one case in three as held out (a `tag: holdout` field is enough) and write one sentence on when you will run them.

**What you should see:** (1) A number such as `18`. (2) Three YAML cases. (3) The card reports a list of problems until every case has an id, an input and a checkable `expect`; when it passes it says how many cases it found. (4) A tagged case and a sentence like "before each release, never while tuning".

## 5 · Check yourself

1. Which source of cases is worth most, and why? **Failures from real traces: they happened, so they are the likeliest to happen again.**
2. Why generate by dimensions and not ask for "fifty test inputs"? **A model returns near-copies of the likeliest input; dimensions force coverage and show what you skipped.**
3. Where do the dimensions come from? **From error analysis: the places where your counted failures cluster.**
4. What does the stop `max_rounds` mean in a simulated conversation? **The agent kept the user talking until the round limit: the multi-turn version of a runaway loop.**
5. Why keep some cases held out? **If you tune until every case passes, the score measures your fitting; held-out cases show whether the agent really improved.**

## 6 · Use it at work

Write down the three dimensions along which your agent's behaviour changes, the sources your next 20 cases will come from, and which ones you will hold out. Record them in section 13 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open, and use part 5 of the [eval suite starter](../../kit/eval-suite-starter.md). If you have no agent yet, fill it for Dispatch.

<details>

<summary>Sources and further reading</summary>

- AI Engineering L70 (a golden set from real failures; a case must fail first) and L47 (cases for agents).
- Yao, Shinn, Razavi, Narasimhan, "τ-bench: A Benchmark for Tool-Agent-User Interaction in Real-World Domains": https://arxiv.org/abs/2406.12045 (simulated users and policies; pass^k; checked 2026-12-19).
- Hamel Husain and Shreya Shankar, "AI Evals: Everything You Need to Know": https://hamel.dev/blog/posts/evals-faq/ (synthetic traces when no data exists; checked 2026-12-19).

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

Where do eval cases come from? Four places. In order of value.

First, failures from real traces. Each category you counted in error analysis needs cases. Second, decisions from people: every denied or approved action is a case someone already judged. Third, typical traffic, a slice of ordinary runs, so the suite also knows what must not break. Fourth, synthetic cases, to fill the gaps.

Synthetic is the weakest source, if you are careless. Ask a model for fifty test inputs and you get fifty near-copies of the most likely one. So use dimensions. Pick the things your agent's behavior changes with. The ticket: open, closed, missing. The ask: status, refund, reply. The tone: plain or angry. Three dimensions give eighteen combinations. Each is a short brief. A model or you writes the actual input. Then you read them. Drop the impossible ones.

[ pause ]

Where do the dimensions come from? From your error analysis. If every failure involved a missing ticket, ticket is a dimension. Invent them from nothing, and you test your imagination.

Keep the set balanced. Tag each case with its category and report per category, because an average hides the one that is failing. Retire cases with a reason. Version the file with the code. And hold some cases out. If you tune until everything passes, the score measures your fitting. Keep a slice you don't look at, and run it before you ship.

[ pause ]

Now conversations. An agent asks, which invoice? To test that, you need a user. A simulated user plays the customer: it has a goal, and it answers. The simplest is a scripted stub, a list of replies in order, and nothing left to say at the end.

The conversation gets its own stop reasons. User done: the script ran out, which usually means the goal was reached. Max rounds: the agent kept the user talking. That is the multi-turn version of a runaway loop.

A scripted user is deterministic, so it fits continuous integration. It cannot answer a question you did not expect. A model-driven user covers more, adds noise, and needs calibrating, like any judge. Run it in a slower job.

In Dispatch you write the conversation function, and a Check it card validates a whole file of cases. Next: public benchmarks, and what their numbers do and do not tell you.

</details>
