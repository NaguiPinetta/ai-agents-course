# Lesson 14.3 · Input and output guardrails

**Covers:** where guardrails sit around an agent (the user's input, tool results, tool arguments, the final reply), why deterministic checks beat model-based ones wherever you can write the rule, what a model-based check costs and how it fails, false positives as a cost you can compute, and what to do when a check fires. **Does not cover:** the taint guard against exfiltration ([Lesson 14.2](14-2-the-lethal-trifecta.md)), redacting personal data in logs ([Lesson 14.4](14-4-data-privacy-and-pii-redaction.md)), or the approval screens people read ([Lesson 8.5](../m08-human-in-the-loop-and-sandboxing/8-5-approvals-people-actually-read.md)).
**Builds on:** AI Engineering L26 (the safety sandwich: input guardrails, the model, output guardrails, and the techniques from keyword filters to judge models). That lesson drew the sandwich around a chat. This one puts the layers around an agent loop, where most dangerous text never passes through the user's input at all.

## 1 · The idea

**Five places to check.** An agent run has more seams than a chat, and each takes a different kind of check:

| Where | Hook (Lesson 7.4) | What goes wrong there | Typical check |
|---|---|---|---|
| The user's input | `before_model` | direct injection, abuse, a pasted secret | size and format limits, a classifier |
| A tool result | `after_tool` | indirect injection (14.1) | label as untrusted, strip active content, taint (14.2) |
| A tool's arguments | `before_tool` | a model-chosen address, id or path outside what was asked | schema, then rules about the values |
| The final reply | `stop`, or `before_tool` on `send_reply` | personal data of someone else, a link that carries data, a false promise | rules, then a judge |
| The action itself | the approval gate (Module 8) | everything that got through | a person, shown the effect |

Most guardrail products and tutorials stop at the first and the fourth. For an agent the dangerous text arrives in the second, so an input classifier that reads only the user's message misses it. As of December 2026, the OpenAI Agents SDK shows the same shape: input guardrails run on the first agent's input by default, output guardrails on the final agent's output, and tool guardrails wrap function tools only, not handoffs or hosted tools. Whatever framework you use, ask which of the five seams its guardrails cover.

**Deterministic first.** A check is **deterministic** when plain code decides it, and **model-based** when a model scores or judges. Use code wherever you can write the rule, for three reasons: it costs nothing per call, it gives the same answer twice, and a hostile ticket cannot talk it out of its decision. A model judge is itself a model reading text: you can inject it too.

Most of what protects Dispatch is deterministic:

- *Arguments.* Beyond the JSON Schema of Lesson 3.2, check meaning: the ticket id exists, the recipient is a customer on a ticket this run looked up, a path resolves inside the workspace (Lesson 8.2), a number is in range.
- *Replies.* Look for an e-mail address that is not the customer's, a card-like number that passes the Luhn check, a URL whose host is not on your list, a Markdown image, a refund promised in fewer than 5 days (the rule from Lesson 0.2).
- *Leaks.* Put a random canary string in the system prompt. If it appears in a reply or a tool argument, the prompt leaked.

```python
def check_reply(body, customer_email, allowed_domains):
    found = set()
    for e in EMAIL.findall(body):
        if e.lower() != customer_email.lower():
            found.add("pii")                      # someone else's address
    if "![" in body:
        found.add("link")                         # an image: the reader's client fetches it
    for u in re.findall(r"https?://[^\s)\]>\"']+", body):
        if not host_ok(urlsplit(u).hostname, allowed_domains):
            found.add("link")
    ...
    return sorted(found)
```

Compare hosts by their parts, not by text: `https://notexample.com/x` contains `example.com` as text and is not a subdomain of it. A bug of this kind is how an allow-list becomes a decoration.

**When a rule cannot be written.** "Does this reply sound rude?" and "does it invent a policy we do not have?" are fuzzy. A **judge** model with a short rubric is the honest tool. Keep it narrow: give it only the text to judge and the rubric, no tools, and ask for a fixed verdict (`pass`, `fail` and a reason). Run it after the deterministic checks, so it only sees replies that passed the cheap ones. And accept its costs: another model call on the path (latency and money, Module 15), a verdict that can change between runs, and its own failure mode. Module 13 shows how to measure a judge before you trust it.

**Pass, retry or escalate.** A check that fires needs a plan. The cheapest is to return the violation to the model as an error, with the reason, and let it fix its draft once. If the second draft also fails, a person gets it. Never loop until the check passes: a model that cannot fix the problem will eventually produce something that merely satisfies the check.

```python
def safe_draft(draft, customer_email, allowed_domains):
    body = draft(None)
    bad = check_reply(body, customer_email, allowed_domains)
    if not bad:
        return {"status": "ok", "body": body, "attempts": 1}
    body = draft("Fix: " + ", ".join(bad))          # one retry, with the reasons
    bad = check_reply(body, customer_email, allowed_domains)
    return ({"status": "ok", "body": body, "attempts": 2} if not bad
            else {"status": "escalate", "body": None, "attempts": 2, "violations": bad})
```

Decide, too, what happens when the check itself breaks. The hooks of Lesson 7.4 fail closed for `before_*` events: a guard that raises blocks the action, because a broken guard must not let things through.

**False positives are a cost you can compute.** Say Dispatch drafts 1,200 replies a day and a person handles every escalation in 3 minutes. A check that wrongly fires on 2% of good replies sends 24 replies a day to a person: 1.2 hours of work, and 24 customers who wait. Now the part that surprises: suppose 1% of replies are really bad and the check catches 90% of them. Then about 11 blocks a day are real and about 24 are wrong, so fewer than a third of the blocks are true. When the thing you look for is rare, a small false-positive rate buries it. Measure precision as well as recall, per layer, on cases you labelled (Module 13), and watch the block rate in your dashboards (Module 12): a sudden jump means the inputs changed or a rule broke.

**Layers add, they do not multiply.** Two checks that catch 80% each do not catch 96% when they look for the same thing in the same way, because an attacker who beats one often beats the other. Put different mechanisms in different layers: a rule, a classifier, an approval, a permission. And remember Willison's warning: a guardrail product that reports catching 95% of attacks is, in web-security terms, failing.

## 2 · Why it matters

- **The check must sit where the danger enters.** An input filter on the user's message does nothing about a ticket body. Draw the five seams for your agent and find which have no check.
- **Rules are tests you can keep.** A deterministic guardrail goes straight into your eval suite, runs for free, and fails loudly when someone edits a prompt.
- **A false positive is someone's day.** A customer whose legitimate message is blocked as an attack, or whose reply is held, is an affected person with no way to see why. Give blocked work a human path and a clear reason.
- **Cheap layers protect the expensive ones.** Running rules before the judge keeps the judge's cost and delay for the replies that need it.

## 3 · In Dispatch

This lesson adds no new local check. In Dispatch v12, the output guardrail of this lesson becomes a `before_tool` hook on `send_reply` and `send_email`: it runs `check_reply` on the body and, when it finds something, blocks the call with the codes so the model can repair its draft once. This closes the third limit of Lesson 14.2, the reply that carries data. It reuses the `Guard` from 14.2, so put the new function next to it in `dispatch/guard.py` after the Code card passes.

## 4 · Try it

The Code card in this lesson runs in your browser; this part runs on your computer.

1. Write the output guardrail in the Code card below: `check_reply` and `safe_draft`. Its tests cover the traps: the customer's own address in any letter case, a look-alike domain, an image, a 16-digit order number that is not a card.
2. Compute your own false-positive cost for Dispatch. Pick a number of replies per day, a false-positive rate and the minutes an escalation takes:

```bash
python3 -c "
replies, fp, minutes = 1200, 0.02, 3
print('wrong blocks per day:', replies * fp, '| hours of review:', replies * fp * minutes / 60)
bad, recall = 0.01, 0.9
tp, fpn = replies * bad * recall, replies * (1 - bad) * fp
print('share of blocks that are real:', round(tp / (tp + fpn), 2))
"
```

3. Open `dispatch/hooks.py` from Lesson 7.4 and find `refund_rule`. That is already a deterministic output guardrail: it blocks a `send_reply` that promises a refund too fast. Write the other four seams of the table in this lesson for Dispatch, one line each, naming the check you would use.

**What you should see:** (1) All tests pass; the wrong answers fail on "compare host parts, not text" and "never gets a third try". (2) `wrong blocks per day: 24.0 | hours of review: 1.2` and `share of blocks that are real: 0.31`. (3) A table with a check in each row; the tool-result row is the one most teams leave empty.

## 5 · Check yourself

1. Why does an input classifier on the user's message miss most injections in an agent? **The dangerous text arrives in tool results (tickets, pages, documents), not in the user's message.**
2. When do you prefer a deterministic check to a model-based one? **Whenever you can write the rule: it is free, repeatable, and a hostile text cannot argue with it.**
3. What should happen after a check fires on the second draft? **A person gets the work; the model never gets a third try.**
4. A check catches 90% of bad replies and wrongly flags 2% of good ones, and 1% of replies are bad. Are most of its blocks real? **No. About a third are real, because bad replies are rare and the false positives come from the many good ones.**
5. Why compare hosts by their parts and not by text? **`notexample.com` contains `example.com` as text but is not a subdomain of it, so a text match lets it through.**

## 6 · Use it at work

For an agent you own or will own, draw the five seams and write the check at each one: deterministic or model-based, what it does when it fires, and who sees a blocked item. Add the false-positive cost you computed. Put it in section 14 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open. If you have no agent yet, fill it for Dispatch.

<details>

<summary>Sources and further reading</summary>

- OpenAI, Agents SDK guardrails: https://openai.github.io/openai-agents-python/guardrails/ (input guardrails on the first agent by default, output guardrails on the final agent, tool guardrails on function tools only; checked 2026-12-14, see [facts](../../../docs/facts/2026-12-14-vendor-sdks.md)).
- OWASP, LLM01:2025 Prompt Injection: https://genai.owasp.org/llmrisk/llm01-prompt-injection/ (validate output formats; input and output filtering; human approval; checked 2026-12-19).
- Simon Willison, The lethal trifecta for AI agents, 2025-06-16: https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/ (a guardrail catching 95% of attacks is a failing grade; checked 2026-12-19).
- roadmap.sh, AI Agents roadmap: node name "Input/output guardrails" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

Guardrails. Most people picture a chat. A filter before the model, a filter after it, and the model in the middle, like a sandwich. An agent has more seams than that.

Count them. The user's input. A tool result. A tool's arguments. The final reply. And the action itself, behind an approval. Five places, and each one takes a different check.

Here's the thing to notice. The dangerous text doesn't come in through the user's message. It comes in through a tool result. A ticket body. A web page. So a classifier that only reads what the user typed misses almost everything. Draw the five seams for your agent, and find the ones with no check.

[ pause ]

Now, what kind of check? Deterministic where you can. If plain code can decide, use plain code. It's free. It gives the same answer twice. And a hostile ticket can't talk it out of its decision. A model judge is a model reading text, so you can inject it too.

In Dispatch, most of the protection is rules. Is the recipient a customer on a ticket this run looked up? Does the reply contain an email address that isn't the customer's? A card-like number that passes the Luhn check? A link to a host that isn't on your list? An image, which the reader's client will fetch? A refund promised too fast? And watch the trap. A link to not-example-dot-com contains the text example dot com. Compare hosts by their parts, not by text.

When you can't write a rule, say, does this reply sound rude, use a judge. Narrow, no tools, a short rubric, a fixed verdict. Run it after the cheap checks. And measure it before you trust it.

[ pause ]

When a check fires: return the reasons to the model, let it fix its draft once. If the second draft fails, a person takes it. Never a third try. A model that can't fix the problem will eventually write something that merely passes the check.

And count the cost of false positives. Twelve hundred replies a day, a two percent false positive rate, three minutes each. That's twenty-four replies and over an hour of review. And if only one percent of replies are really bad, and your check catches ninety percent of them, fewer than a third of its blocks are real. Rare problems get buried by small false-positive rates. So measure precision, not just recall.

In this lesson's code card you write the output guardrail, with tests. Then it goes into Dispatch as a hook on send reply, where it closes the hole that lesson 14.2 left open: the reply that carries data.

</details>
