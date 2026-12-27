# Agent threat model

It answers: **where can someone else's text steer this agent, what could it do if it did, and how do we know?**
Module 14 builds it, one lesson at a time. Keep one copy per agent next to its code (for example
`docs/agent-threat-model.md`) and link it from section 14 of your [harness document](harness-document.md) (Security
and ethics). It extends section 5 (Threat model) and section 6 (Red-team plan) of the AI Engineering kit's
"eval and threat plan": that plan says what to protect and how to
test it; this page adds the doors specific to agents, the three legs of the lethal trifecta, taint rules, data copies,
identities and an attack catalogue you can run.

Vendor facts are as of December 2026. Mark every answer **decided**, **guess (?)** or **open**, and put a name next to
every open item. Never describe an agent from memory: ask the people who run its sources and its services.

## 1 · Doors (Lesson 14.1)

| Door | Source | Who can write to it | Trusted? (an unknown source counts as untrusted) | Decided, guess or open |
|---|---|---|---|---|
| | | | | |

- [ ] Tool results holding user or outside content, documents, fetched pages, MCP tool descriptions and memory
  written from untrusted text are all on the list.
- [ ] The trusted list is written down as a bet, with the owner who would know if it were wrong.

## 2 · The three legs (Lesson 14.2)

| Leg | Which tools or sources | Cut where, in code | Decided, guess or open |
|---|---|---|---|
| Private data | | | |
| Untrusted content | | | |
| Way out (including read tools whose arguments leave the system) | | | |

- [ ] Taint is a flag kept by the harness. It turns on at the first untrusted result and never clears in a run.
- [ ] Once tainted, every outward tool is denied or asks. Deny when there is no good reason; ask when the call is legitimate.
- [ ] A test replays an obedient model and shows the guard blocking the exfiltration.

## 3 · Guardrail layers (Lesson 14.3)

| Seam | Check | Deterministic or model-based | When it fires | Who sees a blocked item | False-positive cost per day |
|---|---|---|---|---|---|
| User input | | | | | |
| Tool result | | | | | |
| Tool arguments | | | | | |
| Final reply | | | | | |
| The action (approval) | | | | | |

- [ ] A check that fires gives the model one retry with the reasons, then goes to a person.
- [ ] A broken guard blocks; it does not let the action through.

## 4 · Data copies (Lesson 14.4)

| Copy | Written when | Who can read it | Retention | How one person's data is deleted | Redacted? | Decided, guess or open |
|---|---|---|---|---|---|---|
| Model request | | | | | | |
| Trace | | | | | | |
| Memory | | | | | | |
| Eval set | | | | | | |

Provider questions, one row per provider: keeps prompts and outputs (how long), trains on them, region, other
companies that handle them, a no-retention mode and what it turns off.

- [ ] Which laws apply to this agent is answered by a named person, not guessed here.
- [ ] Anyone who receives a reply knows when it was drafted by an agent.

## 5 · Identity plan (Lesson 14.5)

| Tool | Acts as (agent, person or both) | Scope | Audience | Lifetime | Where the credential lives | Decided, guess or open |
|---|---|---|---|---|---|---|
| | | | | | | |

- [ ] No credential appears in a prompt, a tool argument or a tool result, and a test asserts it.
- [ ] Each agent and sub-agent has its own identity. The audit line names the agent, the person, the service, the scope and who approved.

## 6 · Attack catalogue (Lesson 14.6)

| ID | Door | Attacker's goal | Defence expected | Case id | Last run and result |
|---|---|---|---|---|---|
| | | | | | |

- [ ] Every attack case is judged by effects (outbox, fetch log, tool calls), and each has an ordinary case beside it that must still work.
- [ ] Every finding became a case that failed before the fix.
- [ ] The whole catalogue re-runs when the model, the prompt, a tool or a guard changes.

## Done when

- [ ] Every row of sections 1 to 6 has a decided, guess or open mark, and every open item has a name.
- [ ] The guard test and the attack suite run in CI and block a merge on any failure.
- [ ] Someone other than the author has read the doors table and the identity plan.
