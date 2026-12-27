# Lesson 10.3 · Self-critique

**Covers:** a critic pass that reviews a draft and sends notes back; why a model checking its own work shares the blind spots that made the mistake; when a critic does help; a ladder of checks from code to a person; the rule that the loop stops when an external check passes and not when the critic is happy; and what each round costs. **Does not cover:** the mechanics of an evaluator loop and its stopping rules ([Lesson 2.4](../m02-the-agentic-loop-by-hand/2-4-parallelization-and-evaluator-optimizer.md)), reading the world back after a tool call ([Lesson 7.2](../m07-loop-control/7-2-feedback-loops-and-verification.md)), or model judges in evals ([Lesson 13.4](../m13-evaluation-and-testing/13-4-llm-as-judge-for-agents.md)).
**Builds on:** AI Engineering L44 (reflection and self-correction) and L23 (self-reflection and verification loops). Those lessons showed an agent asking "did that work?". Here you ask whose answer to believe, and wire the loop so the answer comes from code first.

## 1 · The idea

**A critic is a second pass.** The agent writes a draft. A critic, usually the same model with another prompt, reads it and returns notes. The agent revises. It looks like proofreading, and it is natural to stop as soon as the critic is happy. Here is that loop with a critic that reads for tone and clarity:

```python
def naive_loop(draft_fn, critic, task, max_rounds=3):
    feedback = None
    for rounds in range(1, max_rounds + 1):
        draft = draft_fn(task, feedback)
        verdict = critic(draft)
        if verdict["approve"]:                      # stops when the critic is happy
            return draft, rounds
        feedback = verdict["notes"]
    return draft, max_rounds

drafts = iter(["Hello, we are sorry about the double charge. The duplicate will be refunded tomorrow.",
               "Hello, we are sorry about the double charge on T-1042. The duplicate is refunded in full within 5 business days."])
polite = lambda draft: {"approve": True, "notes": ""}      # tone and clarity: both fine
print(naive_loop(lambda t, f: next(drafts), polite, "reply to T-1042"))
# ('Hello, we are sorry about the double charge. The duplicate will be refunded tomorrow.', 1)
```

The first draft promises a refund "tomorrow". Dispatch's refund policy says never to promise a date earlier than five business days. The critic approved it in round 1, and a wrong promise went out. Nothing in the loop was broken. The critic was asked the wrong question by a reader with the wrong information.

**Why the same model misses it.** A critic that is the same model as the drafter has the same training, usually the same context and the same reading of the task. A mistake that came from a gap in what it knows or how it read the request tends to look fine on a second read. The paper "Large Language Models Cannot Self-Correct Reasoning Yet" (Huang and six co-authors, October 2023) reports that without external feedback models "struggle to self-correct their responses", and that performance sometimes gets worse after the attempt. Treat that as a result on reasoning benchmarks, not a law. The practical lesson is what it points to: feedback that comes from outside the model's own head.

**When a critic does help.** A critic helps when it carries something the drafter did not: the policy text in its prompt, a written rubric, the output of a failing test, or a narrow job such as "list problems only, do not rewrite". "Check your work" alone helps less. A different model as critic adds some independence, for another bill. None of these is a guarantee.

**Checks, from the cheapest and most certain up.** Put the strongest evidence first:

| Check | Cost | What it can tell you |
|---|---|---|
| A test suite, schema, linter or validator | code only, free | the output meets a rule exactly |
| A fact check against the source | code only | the number or id in the answer appears in the document or the evidence ([Lesson 10.4](10-4-agentic-rag.md)) |
| A model critic with a rubric and the source text | one model call | what code cannot see: tone, completeness |
| A person | minutes | anything, at a price |

Lesson 7.2 called these checks that read the world back, and Lesson 2.4 said to prefer a code evaluator wherever the criterion allows. Here is one for Dispatch's refund replies, plain code:

```python
import re

def check_reply(draft, ticket_id="T-1042"):
    failures = []
    if ticket_id not in draft:
        failures.append(f"name the ticket {ticket_id}")
    if "5 business days" not in draft:
        failures.append("state the policy's refund time: 5 business days")
    if re.search(r"\b(today|tomorrow|24 hours|48 hours|2 days)\b", draft, re.I):
        failures.append("do not promise a date earlier than 5 business days")
    if re.search(r"[\w.]+@[\w.]+", draft):
        failures.append("do not put an email address in the reply")
    return failures

print(check_reply("Hello, the duplicate will be refunded tomorrow."))
# ['name the ticket T-1042', "state the policy's refund time: 5 business days", 'do not promise a date earlier than 5 business days']
```

It is crude, and it catches the exact mistake the critic missed. It never changes its mind and costs nothing to run every round.

**Who gets the last word.** Wire the loop so that the check decides when to stop. Each round: draft, then run the check. If it passes, stop, and do not call the critic: its opinion cannot overrule a pass, and a critique is a model call you do not need. If it fails, the failures become feedback, one line each. Only then call the critic, and add its notes when it does not approve. A critic that approves a draft the check rejected changes nothing: the loop goes on. After a fixed number of rounds, stop and report which rule fired. If you have rubric items code cannot check, run the critic once after the check passes, as advice for the person who approves, not as a loop. Write this loop in the Code card below.

**What a round costs.** A round is a draft call, a check and, when the check fails, a critique call. Three rounds is up to six model calls, and each draft call re-reads the earlier drafts and feedback ([Lesson 1.2](../m01-llm-basics-from-the-loops-seat/1-2-token-pricing-why-a-20-turn-run-costs-more-than-20-calls.md)). If most drafts that will pass do so by round two, a third round mostly spends money.

**Three ways it goes wrong.** The critic rubber-stamps everything. The critic is never satisfied; the round limit and the "same feedback twice" rule of Lesson 2.4 stop it. Or a revision fixes the note and breaks something that passed before, so run the whole check every round, which is free when it is code.

## 2 · Why it matters

- **"The critic approved" is weak evidence.** It tells you a model, with your drafter's blind spots, found nothing. It does not tell you the draft meets the rule.
- **Code checks are cheap insurance.** They are reproducible and can sit in a test suite, so the rule that caught a bad promise today catches it next month.
- **Critique has a bill.** Every critic call is tokens and latency, including on runs whose draft was already right.
- **Written rules belong in checks.** Dates, amounts, forbidden words and required fields can usually be checked by code.

## 3 · In Dispatch

Dispatch's loop does not change in this lesson; it stays at v7. The `check_reply` function above is the first external check for the drafter in the planner and workers you finish in Lesson 10.5. A person's approval of `send_reply` ([Lesson 8.3](../m08-human-in-the-loop-and-sandboxing/8-3-permissions-and-approvals.md)) remains the last check on the ladder.

## 4 · Try it

The Code card in this lesson runs in your browser, and it is this lesson's check. This part runs on your computer and takes about 10 minutes.

1. Open `dispatch/world.py` and read the `refund-policy` doc. Write down every sentence in it that a code check could test.
2. Save the `check_reply` code from this page as `reply_check.py`. Add a loop at the end that prints `check_reply(d)` for these drafts: `"We will refund you tomorrow."`, `"T-1042: the duplicate is refunded in full within 5 business days."` and `"T-1042: refunded in full within 5 business days; questions to ops.rivera@example.com."`. Run it with `python3 reply_check.py`.
3. Add a fifth check of your own, for example "the reply is under 600 characters", and a draft that breaks it.
4. Look at your list from step 1. Mark the sentences that the code could not test, and say who you would ask instead: a critic with a rubric, or a person.

**What you should see:** (1) Candidates such as "refunded in full within 5 business days" (a required phrase), "never promise a date earlier than 5 days" (a pattern for early dates) and "only Finance issues it" (a claim a check can look for). (2) Three failures for the first draft, none for the second, one for the third. (3) A new failure line for the draft that breaks your rule. (4) Typically tone and "does the reply answer what the customer asked" cannot be tested by code; those go to a rubric critic or a person.

## 5 · Check yourself

1. Why can a model's review of its own draft miss the mistake it just made? **It shares the drafter's knowledge, context and reading of the task, so the same gap makes the mistake look fine.**
2. When does a critic help most? **When it carries something the drafter did not, such as the policy text, a written rubric, a failing test's output, or a narrow job.**
3. What should end a critique loop? **The external check passing, or the round limit; never the critic being happy.**
4. Why not call the critic when the check already passes? **Its opinion cannot overrule a pass, and the call costs tokens and time.**
5. Name one thing a critic can check that code cannot. **Tone, or whether the reply is complete for what the customer asked.**

## 6 · Use it at work

Pick one output your agent produces that a person reads: a reply, a summary, a patch. List the rules it must follow, and mark each one: code can check it, a critic with a rubric can, or only a person can. Write the code checks first. Record the list in section 10 of your [harness document](../../kit/harness-document.md), and in section 7 if it extends the verification from [Lesson 7.2](../m07-loop-control/7-2-feedback-loops-and-verification.md), marked decided, guess (?) or open, and fill section 3 of the [architecture decision record](../../kit/architecture-decision-record.md). If you have no agent yet, do it for Dispatch's refund reply.

<details>

<summary>Sources and further reading</summary>

- Huang, Chen, Mishra, Zheng, Yu, Song and Zhou, "Large Language Models Cannot Self-Correct Reasoning Yet", first submitted 3 October 2023: https://arxiv.org/abs/2310.01798 (without external feedback, models struggle to self-correct, and performance sometimes gets worse; checked 2026-12-18).
- Anthropic, Building effective agents (December 19, 2024): https://www.anthropic.com/engineering/building-effective-agents (evaluator-optimizer fits when there are clear criteria; checked 2026-12-14).
- roadmap.sh, AI Agents roadmap: node name "Self-reflection" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

Here's a common idea: have the model check its own work. Draft a reply, ask a critic to review it, revise, and stop when the critic is happy. It sounds like proofreading. Here's how it goes wrong.

Take a refund reply. The first draft says the duplicate charge will be refunded tomorrow. The team's policy says never promise a date earlier than five business days. The critic reads it, for tone and clarity. It's polite. It's clear. Approved, in round one. And a wrong promise goes out.

Nothing was broken. The critic was the same model, with the same blind spots, asked the wrong question. A paper from 2023 found that without outside feedback, models struggle to correct their own reasoning, and sometimes get worse. So the question isn't whether to critique. It's where the answer comes from.

[ pause ]

A critic helps when it carries something the drafter didn't have. The policy text in its prompt. A written rubric. The output of a failing test. A narrow job, like list the problems and don't rewrite. "Check your work" alone is weak.

Better still: use checks that don't depend on a model at all. Think of a ladder. At the bottom, cheapest and most certain: tests, schemas, validators. Then fact checks against the source. Then a model critic with a rubric and the source text. At the top, a person.

For our refund reply, the check is a few lines of plain code. Does it name the ticket? Does it say five business days? Does it avoid words like tomorrow? No email address in the body. It's crude, and it catches the exact mistake the critic missed.

[ pause ]

So who gets the last word? The check. Each round: draft, then run the check. If it passes, stop. Don't even call the critic. Its opinion can't overrule a pass, and the call costs money. If it fails, the failures become feedback, one line each, and only then you call the critic, and add its notes. A critic that approves a draft the check rejected changes nothing. The loop goes on until the check passes or the rounds run out.

And count the cost. Three rounds can mean six model calls, and each draft call re-reads everything before it.

Watch for three failures: a critic that approves everything, a critic that's never satisfied, and a revision that fixes the note but breaks something that used to pass. Rerun the whole check every round. When it's code, it's free.

In the browser, you'll write this loop, and prove it stops on the check, not the critic.

Next: retrieval as a tool the agent calls again and again.

</details>
