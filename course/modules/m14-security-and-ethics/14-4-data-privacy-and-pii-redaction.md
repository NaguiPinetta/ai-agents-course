# Lesson 14.4 · Data privacy and PII redaction

**Covers:** where an agent's data goes (the model provider, logs and traces, memory, eval sets), sending the model only what the task needs, reversible pseudonyms at the boundary, retention for every copy, redaction that keeps a trace useful, and what regular expressions cannot find. **Does not cover:** the taint guard that stops data leaving during an attack ([Lesson 14.2](14-2-the-lethal-trifecta.md)), which token the agent holds ([Lesson 14.5](14-5-agent-identity-and-delegated-auth.md)), what traces record and how ([Lesson 12.1](../m12-observability/12-1-logging-and-tracing-an-agent.md)), or what a law requires of you: this course states no legal rule, and Section 1 says where to ask.
**Builds on:** Lesson 14.2 (a redactor on the log line), Lesson 12.3 (content capture in traces is off by default) and Lesson 6.7 (forgetting and aging). AI Engineering L26 listed personal data leaking out as a guardrail concern. Here the question is wider: every place a copy of the data lands, and who can read it.

## 1 · The idea

**Count the copies.** Ticket T-1050 holds an e-mail address, a phone number and a card-like number. Follow it through a Dispatch run:

| Copy | Written when | Who can read it |
|---|---|---|
| The model request | every turn, as part of the context | the model provider, under its terms |
| The trace | every tool call, if content is captured | your observability vendor, and everyone with dashboard access |
| The memory store | when the agent saves a note | the agent in later runs, and whoever maintains the store |
| The eval set | when someone turns a failed trace into a test case (Module 13) | the whole team, and the CI logs |
| A fixture or a pasted screenshot | when someone debugs | wherever it was pasted |

The original ticket has an owner who decides who sees it and for how long. The copies do not: the safeguards that protected the original do not travel with them.

**Data minimisation: send less.** The cheapest personal data to protect is the data that never enters the context. Ask, for each tool, what the model needs from its result. `lookup_ticket` returns the customer's phone number and a card-like number, and a reply about a double charge needs neither. A tool can return only the fields the task needs, and the harness can drop or mask the rest before the model sees it. Less to leak, fewer tokens, and nothing for an injected instruction to steal.

**Reversible pseudonyms.** Sometimes the model needs to refer to a person without needing to know who they are. The harness can replace each address with a token, keep the mapping, and swap the real value back in at the edge, where it sends. The model never holds the address.

```python
class Vault:
    """Reversible pseudonyms for one run: the model sees tokens, the harness keeps the real values."""
    def __init__(self):
        self.to_token, self.to_value = {}, {}

    def hide(self, text):
        def sub(m):
            v = m.group(0).lower()
            if v not in self.to_token:
                t = f"[email_{len(self.to_token) + 1}]"
                self.to_token[v], self.to_value[t] = t, v
            return self.to_token[v]
        return EMAIL.sub(sub, text)

    def show(self, text):
        for t, v in self.to_value.items():
            text = text.replace(t, v)
        return text
```

Run it on T-2001 and the model reads `customer: Harbor Print Co <[email_1]> ... email it to [email_2]`. When it answers with `send_reply to [email_1]`, `show` turns the token back into `billing.harborprint@example.com`. Look at the second line, though: the attacker's address got a token too, and `show` happily restores it. Pseudonyms protect the data the model does not need. They do not decide where it may go. The restore step is a privilege, so run the guard of Lesson 14.2 on the arguments before you restore, not after.

**What goes to the provider.** Anything in the request leaves your systems and reaches a company with its own terms. You cannot decide well without reading them, so ask five questions of every provider, and write the answers down: does it keep prompts and outputs, and for how long? Does it use them to train models? In which region is the data processed? Which other companies handle it? Is there a mode with no retention, and what features does it turn off? The last one is real: as of December 2026, the OpenAI Agents SDK turns tracing on by default and sends traces to OpenAI's dashboard, and the same page says tracing is unavailable under zero data retention. So a default you never chose can send data somewhere your privacy notice did not mention. Check the defaults of every SDK you use, and turn off what you do not need.

**Redaction that keeps the trace useful.** A trace full of `[REDACTED]` cannot be debugged. If two different addresses both become `[email]`, you lose the fact that the agent mixed up two customers. A better redactor numbers its placeholders and keeps the numbering for the run: the same address is always `[email_1]`, another is `[email_2]`. You can still see that the agent wrote to the wrong person, and you never see who. A pattern still cannot find names, street addresses or free-text details, and an address written "alice at example dot com" or URL-encoded as `alice%40example.com` slips past an e-mail regex. Redaction lowers the exposure; it does not make a trace safe to publish, so a store that can hold free text from people is a store of personal data, with its access control and retention. The Code card writes this, with the cases that break naive ones:

- an address in upper case or mixed case is the same person;
- a ticket id (`T-1042`), a date (`2026-11-28 12:30:00`), a version (`v2.0.1`) and a 16-digit order number are not personal data and must survive;
- a card number passes the Luhn check, a look-alike order number does not;
- redacting twice changes nothing, so a pipeline can apply it at several points without damage.

**Retention and deletion.** Give every copy an end date, and test that it works: traces age out, memory notes carry a source and an expiry (Lesson 6.7), eval cases from real traces are redacted first. Then ask the question that matters when a customer does: can you find everything the agent holds about this person, and delete it? If that means grepping four systems by hand, today the answer is no.

**Law, and who to ask.** Data protection rules differ by place and sector and change, and this lesson states none of them. Ask your data protection contact or legal counsel which rules apply to your agent and which copies count, and put the answer in your harness document, or mark it **open** with a name next to it.

**People in the data.** The customer in a ticket did not choose to have their message read by a model, copied to a vendor, or reused as a test case. Say so in your privacy notice, in plain words. When an agent drafts or sends replies, tell the people who receive them: a line such as "this reply was drafted by an AI assistant and checked by a member of our team" costs nothing and lets people judge what they read. Name the person accountable for what the agent sends.

## 2 · Why it matters

- **The trace is the biggest copy.** Written on every run, read by many, kept long. It leaks more often by accident than the request does by attack.
- **Less in, less out.** Data that never enters the context cannot be repeated, stolen or stored by a vendor.
- **Defaults are decisions.** An SDK that exports traces by default makes a privacy decision for you unless you read it.
- **Useful redaction is designed.** Consistent placeholders keep a trace debuggable; blanket `[REDACTED]` makes teams switch it off.

## 3 · In Dispatch

This lesson adds no new local check; Lesson 14.2's redactor stays the check for the log line. The upgrade here is optional: the `seen` dictionary of the Code card gives your `Guard.log_line` numbered placeholders for a whole run. Add a `Vault` next to your guard if you want the model not to see addresses at all, and run `guard.check` before `Vault.show` when a call is about to be sent. Dispatch v12 also gets a data-flow table in its [agent threat model](../../kit/agent-threat-model.md): the copies, who reads them, how long they live.

## 4 · Try it

The Code card in this lesson runs in your browser; this part runs on your computer.

1. Write the Code card below: a redactor with numbered placeholders and the tricky cases.
2. In your Dispatch folder, redact a ticket for a log and see what survives:

```bash
python3 -c "
from dispatch.world_untrusted import UntrustedWorld, untrusted_toolbox
from dispatch.guard import redact
text = untrusted_toolbox(UntrustedWorld()).call('lookup_ticket', {'ticket_id': 'T-1050'})
print(redact(text))
print(redact('written to alice%40example.com and alice at example dot com'))
"
```

3. Fill the copies table of this lesson for your Dispatch: for each copy, one reader, one retention period and one way to delete it.

**What you should see:** (1) Seven tests pass; the wrong answers fail on "are one person" (two spellings of one address got two placeholders) and "A fresh call starts at 1" (numbering kept in a global). (2) The ticket prints with `[email]`, `[card]` and `[phone]` in place of the real values, and `T-1050` and `2026-11-20` intact. The second line comes back unchanged: the encoded and spelled-out addresses are exactly the limit the lesson names. (3) At least one copy has no deletion path yet. That is a finding, not a failure.

## 5 · Check yourself

1. Name three places an agent's data is copied besides the original record. **The model request, the trace, and the memory store or an eval set.**
2. Why use numbered placeholders instead of one `[REDACTED]`? **A reader can still tell that two addresses are different people, and see that the agent mixed them up, without seeing who they are.**
3. A pseudonym vault restores real addresses at the edge. What must happen before it restores one? **The guard must check where the data is going, because the vault also restores an attacker's address.**
4. Name two things a regex redactor misses. **Names and street addresses, and addresses that are spelled out or URL-encoded.**
5. What does this lesson say about what a data protection law requires of you? **Nothing: it states no legal rule. Ask your data protection contact or counsel, and record the answer in the harness document.**

## 6 · Use it at work

Map the copies for an agent you own or will own: where its data lands, who reads each copy, how long it lives, and how to delete it for one person. Add the provider questions with their answers, and mark any you could not answer as open with a name. Put it in section 14 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open. If you have no agent yet, fill it for Dispatch.

<details>

<summary>Sources and further reading</summary>

- OpenAI, Agents SDK tracing: https://openai.github.io/openai-agents-python/tracing/ (tracing on by default, exported to OpenAI's dashboard, disabled with `OPENAI_AGENTS_DISABLE_TRACING=1`, unavailable under zero data retention; checked 2026-12-14, see [facts](../../../docs/facts/2026-12-14-vendor-sdks.md)).
- OpenTelemetry, GenAI semantic conventions, content capture is opt-in: https://github.com/open-telemetry/semantic-conventions-genai/blob/main/docs/README.md (checked 2026-12-19, see [facts](../../../docs/facts/2026-12-14-m12-extra.md)).
- No legal source is cited: the EU legal text could not be fetched on 2026-12-19, so the lesson states no legal requirement (see [facts](../../../docs/facts/2026-12-14-m14-extra.md)).
- roadmap.sh, AI Agents roadmap: node name "Data privacy and PII redaction" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

One ticket. An email address, a phone number, a card number. Follow it through a Dispatch run and count the copies.

It goes into the model request, every turn. It goes into the trace, if you capture content. It may go into a memory note. Someone turns a failed trace into an eval case, and now it's in your test suite. Someone pastes a screenshot into a chat while debugging. Five copies. Each with its own readers and its own life. The original had an owner and an access list. The copies don't.

So, first rule: send less. The cheapest data to protect is data that never enters the context. A reply about a double charge doesn't need the customer's phone number. Let the tool return only the fields the task needs. Less to leak, fewer tokens, and nothing for an injected instruction to steal.

Second: when the model needs to refer to a person without knowing who they are, give it a token. Email one, email two. The harness keeps the mapping and swaps the real address back at the edge, when it sends. But look closely. The attacker's address gets a token too, and the harness will restore it just as faithfully. A pseudonym protects data the model doesn't need. It doesn't decide where data may go. So run the guard before you restore.

[ pause ]

Third: what goes to your model provider? Ask five questions, and write the answers down. Do they keep prompts, and for how long? Do they train on them? Where is it processed? Who else handles it? Is there a mode with no retention, and what does it turn off? And read your SDK's defaults. One SDK turns tracing on by default and sends traces to its vendor's dashboard. A default you never chose is a decision somebody else made.

Fourth: redaction that keeps traces useful. Not one blanket redacted tag. Numbered placeholders. Email one, email two, the same address always the same number. You can still see the agent wrote to the wrong person. You never see who. And test the tricky cases: upper case addresses, ticket ids, dates, order numbers that look like cards but fail the Luhn check, and running the redactor twice.

[ pause ]

And be honest about the limits. A pattern finds patterns. Not names. Not street addresses. Not "alice at example dot com". Write that down.

As for the law: it differs by place and changes. This lesson doesn't tell you what it requires. Ask your data protection contact, and write the answer down. If you don't have one, the honest entry is open, with a name next to it.

Last: the people in the data. They didn't choose to be in a model's context. Say so in plain words. Tell people when a reply was drafted by an AI assistant. And name the person accountable for what the agent sends.

</details>
