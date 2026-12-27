# Architecture decision record

It answers: **which agent architecture does this agent use, why that one and not a simpler one, what does it cost
per run, how does each part fail, and how would we know?** Module 10 builds it, one lesson at a time. Keep one
copy per agent next to its code (for example `docs/architecture-decision-record.md`), and link it from section 10
of your [harness document](harness-document.md) (Agent architectures). It extends the AI Engineering kit's agent
spec (the single-agent design: tools, limits, approval gate) with the choice between one loop, a plan, a critic,
retrieval as a tool, several agents and remote agents. Change it when the architecture changes, and add a dated
line to the log at the end.

Vendor and protocol facts are as of December 2026. Mark every answer **decided**, **guess (?)** or **open**, and
put a name next to every open item.

## 0 · The shape, and the simplest thing that could work

Start from Lesson 2.3 and write down why each simpler shape was not enough.

| Shape | Tried or ruled out, and why | Decided, guess or open |
|---|---|---|
| One model call with good context | | |
| A workflow: chain, router, parallel checks (Lessons 2.3, 2.4) | | |
| One loop with tools (Lesson 2.2) | | |
| A plan, then execution (section 2) | | |
| Several agents (sections 5 and 6) | | |

## 1 · Reasoning in the loop (Lesson 10.1)

| Question | Answer | Decided, guess or open |
|---|---|---|
| Does a person read the model's reasoning (trace, approval screen, review)? | | |
| Do we ask for one visible sentence before each tool call? Its cost in tokens per run | | |
| Does anything depend on hidden reasoning being present? (It should not.) | | |
| If a text format is used: who writes observations, and what does the parser reject? | | |

- [ ] The record of what ran is the harness's log, not the model's text.

## 2 · Plan and executor (Lesson 10.2)

| Question | Answer | Decided, guess or open |
|---|---|---|
| Does the task have a plan that can be written before the first tool result? | | |
| Plan format (ids, tools, needs) and where it is stored | | |
| Which steps need no model, a cheap model, the strongest model? | | |
| Plan checks run before step 1 (ids, needs, cycles, tools, limits, sends last) | | |
| Re-plan rule: when, how many times, what is kept | | |

- [ ] An invalid plan runs nothing.
- [ ] Every plan step still goes through the permission policy and approval.

## 3 · Critique and checks (Lesson 10.3)

| Output a person reads | Rule it must follow | Checked by code, a rubric critic or a person | Round limit | Decided, guess or open |
|---|---|---|---|---|
| | | | | |

- [ ] The loop stops when the external check passes or the rounds run out, never because a critic approves.
- [ ] The critic is not called when the check already passes.

## 4 · Retrieval as a tool (Lesson 10.4)

| Question | Answer | Decided, guess or open |
|---|---|---|
| Single-shot, always one retrieval first, or the model decides? | | |
| Sufficiency rule (how many documents, above what score) and what happens when it is not met | | |
| Round limit and the no-progress rule | | |
| Citation rule: every cited id was retrieved; quotes appear in the text | | |
| Share of questions that needed more than one round (measured, date) | | |

## 5 · More than one agent: why (Lesson 10.5)

| Question | Answer | Decided, guess or open |
|---|---|---|
| What can one agent not do here (context size, tools it must not hold together, parallel work)? | | |
| Orchestrator and workers, or a handoff? Who owns the reply to the user? | | |
| Expected tokens per run against the single-agent run (measured, with the date) | | |
| What would make us go back to one agent? | | |

## 6 · More than one agent: the rules per agent (Lesson 10.5)

| Agent | Model | Tools it may use | What it sees (only the sub-task? a summary?) | Token share | Approval for | Decided, guess or open |
|---|---|---|---|---|---|---|
| Orchestrator | | | | | | |
| | | | | | | |

- [ ] A worker starts with fresh messages; the orchestrator writes every needed fact into the sub-task.
- [ ] One token budget for the whole run, split, with a share kept for the orchestrator's last call.
- [ ] One trace span per agent run (name, parent, calls, tokens, stop reason).
- [ ] A tool that sends is held by exactly one worker, and asks a person.

## 7 · Agents owned by someone else (Lesson 10.6)

| Remote agent | Card URL | Skill we call | Timeout and call limit | If a task stays `WORKING` or asks for input | Who approves a call that can act | Decided, guess or open |
|---|---|---|---|---|---|---|
| | | | | | | |

- [ ] Remote output is treated as untrusted text.
- [ ] Our own Agent Card, if we publish one, lists only skills we are ready to support, and no skill that sends.

## Decision and log

```text
Decision: <the architecture, in one sentence>
Because: <the simplest shape that failed, and the evidence>
Costs: <tokens and calls per run, with the date it was measured>
Risks: <the failure modes from sections 2 to 7, and what catches each>
Revisit when: <the measurement that would change this>

2026-__-__  <name>  <what changed and why>
```

## Done when

- [ ] Section 0 says why each simpler shape was not enough, with evidence, not taste.
- [ ] Every section that applies is filled; every one that does not says "not used" and why.
- [ ] The cost per run has a number and a date.
- [ ] Every rule in sections 2 to 7 is held in code, not only in a prompt.
- [ ] Every open item has a name next to it.
