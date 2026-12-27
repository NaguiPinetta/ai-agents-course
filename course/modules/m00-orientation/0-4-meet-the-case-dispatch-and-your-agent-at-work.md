# Lesson 0.4 · Meet the case: Dispatch, and your agent at work

**Covers:** Dispatch, the operations agent you grow through the course (its fake team, its three first tools and the stage it reaches in each module), and the harness document, where you describe one agent of your own at work, one section per module. **Does not cover:** installing Dispatch and running its check ([Lesson 0.5](0-5-setup-the-agent-repo-cassettes-and-check.md)), or writing its loop ([Lesson 2.2](../m02-the-agentic-loop-by-hand/2-2-writing-the-loop.md)).
**Builds on:** AI Engineering L24 (one agent built end to end for a single task) and the AI Engineering kit's agent spec. Here the agent keeps growing for sixteen modules, and the spec becomes a living document for a real agent.

## 1 · The idea

**Two agents, side by side.** This course follows two agents at once. One is **Dispatch**, an agent we give you, small enough to read in an afternoon and complete enough to break in realistic ways. The other is **your agent at work**: one you own, will own, or want to understand. Each lesson teaches a harness part on Dispatch, where we know every detail, then asks you a question about your agent, where only you know the answers.

**Dispatch's world.** Dispatch works for a fictional small software team. Its world is three in-memory collections in `dispatch/world.py`: support tickets, internal docs and an outbox of replies it has sent. Everything lives in memory, so a check can see exactly what the agent changed.

| Ticket | Customer | Status | Problem |
|---|---|---|---|
| T-1042 | Rivera Labs | open | Charged twice for the November invoice |
| T-1043 | Okafor & Sons | open | SSO login fails with "invalid audience" |
| T-1044 | Lindqvist AB | closed | Asked how to export tickets to CSV; solved |

The docs hold a refund policy (a duplicate charge is refunded in full within 5 business days; only Finance issues refunds), an SSO setup note and a CSV export how-to.

**Dispatch's tools.** `dispatch/tools.py` gives the model three tools. Each is a plain function plus what the model needs to know (name, description, JSON Schema) and what the harness needs to know (its effect):

```python
from dispatch.tools import toolbox
tools = toolbox()
for t in tools.tools:
    print(f"{t.name:14} {t.effect:5} approval={tools.needs_approval(t.name)}")
print(tools.call("search_docs", {"query": "sso audience"}))
```

```
lookup_ticket  read  approval=False
search_docs    read  approval=False
send_reply     send  approval=True
[sso-setup] SSO: the audience in the identity provider must be exactly https://app.example/sso. An 'invalid audience' error means the identity provider sends another value.
```

The toolbox checks arguments against the schema before a tool runs, logs every call, and says which tools need a person's approval: anything whose effect is not "read". `send_reply` leaves the building, so it waits for a yes.

**How Dispatch grows.** Each module ends at a named stage. You start with the starter in this module and finish with an agent you could ship:

| Module | Dispatch stage |
|---|---|
| 0 | starter: world, tools, adapters, offline check |
| 1 | cost meter on every run |
| 2 | v0: a hand-written loop |
| 3 | v1: tools with full schemas |
| 4 | v2: tickets and mail as MCP servers |
| 5 | v3: skills and project instructions |
| 6 | v4: compaction and file memory |
| 7 | v5: hooks and recovery |
| 8 | v6: sandbox and approvals |
| 9 | v7: resumes from a progress file |
| 10 | v8: planner and workers |
| 11 | v9: ported to a framework harness |
| 12 | v10: OpenTelemetry-shaped traces |
| 13 | v11: eval suite in CI |
| 14 | v12: hardened |
| 15 | v13: shipped |

Dispatch stays in Python with the standard library until Module 11, so every line is readable and nothing hides behind a dependency.

**The harness document.** The [harness document](../../kit/harness-document.md) is one living file about your agent at work, kept in that agent's repository. It has one section per module, numbered like the modules. Every lesson's "Use it at work" adds a line, and every answer is marked **decided**, **guess (?)** or **open**, with a name next to each open item. The marks are the point: after sixteen modules you have a document that shows what your team has decided about its agent, what it is guessing, and who owes an answer. If you have no agent at work yet, fill it for Dispatch and swap in a real one later.

**Your agent at work.** We cannot know your agent, so this course never describes it. It asks. Start with the questions every later module depends on: what is its goal in one sentence, how would a test know it is done, who uses it, what may it read, what may it change or send, and who approves that? The [agent inventory](../../kit/agent-inventory.md) collects them, along with the other AI systems you touch.

## 2 · Why it matters

- **A shared case makes harness parts concrete.** "Approval before side effects" is abstract; "`send_reply` waits for a yes, and the check proves nothing reached the outbox after a no" is not.
- **Your own agent is where the course pays off.** Dispatch teaches the mechanism; the harness document turns it into decisions about the system you are paid to run.
- **Writing "open" is progress.** Most teams have never written down who may approve what their agent sends. A list of open items with names is often the most useful page you can bring to a lead.
- **One document beats sixteen notes.** The same file, section after section, shows how decisions in one module (a tool's effect) constrain another (the permission policy in Module 8).

## 3 · In Dispatch

Nothing changes in Dispatch in this lesson; you read it. The files that matter now are `dispatch/world.py` (tickets, docs, outbox), `dispatch/tools.py` (the three tools, the schema check, the approval rule), `dispatch/model.py` (the neutral `Turn` type and the provider adapters) and `dispatch/cassette.py` (recorded responses, replayed offline). Dispatch is at the starter stage; [Lesson 0.5](0-5-setup-the-agent-repo-cassettes-and-check.md) puts it on your computer.

## 4 · Try it

The Check it card in this lesson runs in your browser; this part is reading and writing. About 15 minutes.

1. Open `dispatch/world.py` and `dispatch/tools.py` in the course repository and find the line that decides which tools need approval.
2. Read the description of `send_reply`. Write one sentence on what a model learns from it that the schema alone does not say.
3. Choose your agent at work, or Dispatch if you have none. Write its name and goal in section 3 of the [agent inventory](../../kit/agent-inventory.md).
4. Answer the other rows of section 3. Mark each answer decided, guess (?) or open.
5. Write a short Markdown version of your inventory with four sections, "Systems", "The agent I will follow", "Harness" and "Open questions", and paste it into the Check it card.

**What you should see:** (1) `needs_approval` in `tools.py`: a tool needs approval when its effect is not "read". (2) Something like "it must be approved first, and used only after reading the ticket and the doc"; that is guidance a schema cannot carry. (3) One named agent with a one-sentence goal. (4) Several "open" marks, each with a name; that is normal on day one. (5) The card confirms all four sections are present.

## 5 · Check yourself

1. Which Dispatch tool needs approval: `search_docs` or `send_reply`? **`send_reply`, because its effect is "send"; read tools run without asking.**
2. Where does Dispatch keep tickets, docs and sent replies: in a database or in memory? **In memory, in `dispatch/world.py`, so a check can see exactly what changed.**
3. Does the course describe your agent at work, or ask you about it? **It asks; only you know your agent, so every lesson ends with questions.**
4. An answer in the harness document is not settled yet. Leave it blank, or mark it open with a name? **Mark it open, with the name of who can answer.**
5. Until which module does Dispatch use only the Python standard library? **Until Module 11, where it is ported to a framework.**

## 6 · Use it at work

Fill section 3 of the [agent inventory](../../kit/agent-inventory.md) for your agent, and copy its goal, its "done when" and what it may send into section 0 of your [harness document](../../kit/harness-document.md), each marked decided, guess (?) or open. If you have no agent at work yet, fill both for Dispatch from this lesson.

<details>

<summary>Sources and further reading</summary>

- Dispatch's world and tools: `dispatch/world.py` and `dispatch/tools.py` in this course's repository.
- The Dispatch stage of each module comes from this course's outline.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

This course follows two agents at the same time.

The first one is Dispatch. We give it to you. It's an operations agent for a small, made-up software team. It reads support tickets, searches the team's docs, and drafts replies to customers. And before anything leaves the building, it asks a person.

The second one is yours. An agent you own at work, or will own, or want to understand. We don't know it, so we'll never pretend to. Every lesson teaches a harness part on Dispatch, where we know every line, and then asks you a question about your agent, where only you know the answer.

[ pause ]

Dispatch's world is tiny on purpose. Three tickets. A customer charged twice. A customer whose single sign-on is broken. A closed question about exporting to CSV. Three docs: the refund policy, an SSO note, an export how-to. And an outbox, where sent replies land. It all lives in memory, so a check can see exactly what the agent changed.

It has three tools. Look up a ticket. Search the docs. Both only read. And send a reply, which leaves the building. Each tool carries two kinds of information: what the model needs, a name, a description and a schema; and what the harness needs, its effect. Anything that isn't a read waits for a yes.

[ pause ]

Over sixteen modules, Dispatch grows. A cost meter. A hand-written loop. Full tool schemas. MCP servers for tickets and mail. Skills, memory, hooks, a sandbox, resumable runs, planners and workers. Then it's ported to a framework, traced, evaluated in CI, hardened, and shipped. And until Module 11, it's plain Python. Nothing hides behind a dependency.

[ pause ]

Your agent gets a document: the harness document. One section per module. Every lesson adds a line. And every answer gets a mark: decided, guess, or open. With a name next to every open item.

Those marks are the point. After sixteen modules, you'll have one page that shows what your team has decided about its agent, what it's guessing, and who owes an answer. On day one, expect a lot of "open". That's not failure. Most teams have never written down who may approve what their agent sends.

Your exercise: read Dispatch's world and tools, find the line that decides what needs approval, and then start your agent inventory. Name your agent, give it a goal in one sentence, and say how a test would know it's done.

Next: setup. Dispatch on your computer, recorded runs called cassettes, and the offline check.

</details>
