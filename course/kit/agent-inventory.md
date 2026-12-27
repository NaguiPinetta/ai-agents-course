# Agent inventory

It answers: **which AI systems around you are really agents, what harness each one runs on, and which one will
you follow through this course?** Module 0 builds it, one lesson at a time. Keep it at the top of your
[harness document](harness-document.md) (section 0, Orientation), in the repository of the agent you choose. It
extends section 1 of the AI Engineering kit's agent spec ("Is it an agent?"): that section asks the question for
one system; this one asks it for every system you touch, then picks the one the rest of the course is about.

Mark every answer **decided**, **guess (?)** or **open**, and put a name next to every open item. Leave out
anything secret: no keys, no customer data, no internal URLs that should not leave your company.

## 1 · Systems (Lesson 0.1)

One row per AI system you use, own or are about to own: products, internal tools, scripts with a model call.

| System | Owner | Who picks the next step: code, model or person? | Acts on the world through tools? | Kind: single call, workflow, chat, agent | Decided, guess or open |
|---|---|---|---|---|---|
| | | | | | |
| | | | | | |

## 2 · Harness (Lesson 0.2)

For the agent you pick in section 3, which parts of the harness exist today?

| Part | Exists, missing or unknown | Where it lives (file, service, product setting) | Decided, guess or open |
|---|---|---|---|
| System prompt and project instructions | | | |
| Tool definitions | | | |
| The loop and its stop reasons | | | |
| Limits: turns, tokens, money, time | | | |
| Approval before actions that send, write or spend | | | |
| Context and memory handling | | | |
| Sandbox for code or commands | | | |
| Traces of each run | | | |
| Tests or evals that run before a change ships | | | |

## 3 · The agent I will follow (Lesson 0.4)

| Question | Answer | Decided, guess or open |
|---|---|---|
| Name, and who owns it | | |
| Goal, in one sentence | | |
| Done when (a condition a test could check) | | |
| Who uses it, and how often | | |
| What it may read | | |
| What it may change or send, and who approves | | |
| Model and provider today | | |
| Harness today: hand-written, an SDK, or a product | | |

If you have no agent at work yet, write "Dispatch" here and fill the rows from [Lesson 0.4](../modules/m00-orientation/0-4-meet-the-case-dispatch-and-your-agent-at-work.md).

## 4 · What I bring (Lesson 0.3)

| Skill | I can do the 10-minute test: yes, shaky or no | What I will refresh, and where |
|---|---|---|
| Backend development | | |
| Git and terminal | | |
| REST APIs | | |
| Prompt and context engineering | | |

## 5 · Recording and keys (Lesson 0.5)

| Question | Answer | Decided, guess or open |
|---|---|---|
| May I hold a provider API key for this agent? Who issues it? | | |
| Where may recorded model responses (cassettes, traces) be stored, and for how long? | | |
| Which data must never appear in a recording? | | |

## 6 · Open questions

| Question | Who can answer | By when |
|---|---|---|
| | | |

## Done when
- [ ] Section 1 has every AI system you touch, each with a kind and a reason.
- [ ] Section 3 names one agent (or Dispatch) with a goal and a "done when" a test could check.
- [ ] Section 2 marks every harness part as exists, missing or unknown, and says where each existing part lives.
- [ ] Every open item has a name next to it.
- [ ] Nothing secret is in the file.
