# Harness decision record

It answers: **which harness does this agent run on, part by part, why, and could we replay our own tests through
it and leave it if we had to?** Module 11 builds it, one lesson at a time. Keep one copy per agent next to its code
(for example `docs/harness-decision-record.md`), and link it from section 11 of your
[harness document](harness-document.md) (Choosing a harness). It extends the AI Engineering kit's decision
checklist for a hand-written loop versus an agent SDK (Lesson 73): that checklist asks the questions once; this
record keeps the answers, the evidence and a date. A hand-written loop needs a record too: it names what you chose
not to adopt.

Vendor facts are as of December 2026. Mark every answer **decided**, **guess (?)** or **open**, and put a name next
to every open item. Write "not verified" where you could not check a fact on the framework's own pages; never fill
a cell from memory.

## The ready file (Lesson 11.1)

Copy this into the agent's repository and fill it in. The Check it card in Lesson 11.1 checks that the title and
the five headings are present.

````markdown
# Harness decision record · <agent name>

## Decision
Harness: <hand-written loop | framework name and version>. Date: <yyyy-mm-dd>. Owner: <name>.
Why: <two lines>.

## Criteria
- Control: <what you can see and change> (decided, guess or open)
- Lock-in: <what it costs to leave> (decided, guess or open)
- Model portability: <models it works with today; what breaks if you switch> (decided, guess or open)
- What it gives: <only what you would otherwise build> (decided, guess or open)
- What it hides: see below

## Port test
Cassettes used: <ids>. Fake-model route: <how, with a link>. Trajectory the same: <yes | no | not tried>.
Approvals the same: <...>. Stop reason and answer the same: <...>. Differences found: <...>.

## What it hides
<defaults you read: loop limit and what it counts; tracing on or off, and where it goes; whether inputs and
outputs are recorded; sandbox default; which routes an approval does not cover>

## Exit plan
<what you would change, in what order, and the signal that would tell you to>
````

## The ten parts (Lessons 11.2 to 11.6)

One row per harness part from Lesson 2.6's map, for the harness you chose and for the strongest alternative.

| Part | Built in, configurable or yours | What it gives, with its name in the framework | Source and date | Decided, guess or open |
|---|---|---|---|---|
| Loop (and its limit, with unit) | | | | |
| Tools (and MCP) | | | | |
| Approvals | | | | |
| Hooks and middleware | | | | |
| Memory and sessions | | | | |
| Multi-agent | | | | |
| Tracing (default, and where it goes) | | | | |
| Sandboxing | | | | |
| Model choice | | | | |
| Deployment | | | | |

## The port test (Lesson 11.7)

| Check | Hand-written loop | Candidate harness | Same? |
|---|---|---|---|
| Tool calls in order, with arguments (`2.2-happy`) | | | |
| Tool calls in order, with arguments (`2.2-denied`) | | | |
| Who is asked, and what a no stops | | | |
| Stop reason at the turn limit (and what the limit counts) | | | |
| Final answer | | | |

- [ ] The comparison is a script that runs offline, not a reading of two traces.
- [ ] Every difference is listed in the record with a reason.

## Done when

- [ ] The decision names the parts the harness covers, not only a product.
- [ ] Every default limit is written with its unit and where you read it.
- [ ] The port test was run, or the record says why it could not be (and what that costs).
- [ ] The tracing default and what it records are written down.
- [ ] The exit plan names a signal and an owner.
- [ ] Every open item has a name next to it.
