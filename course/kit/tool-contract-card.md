# Tool contract card

It answers: **for each tool the agent is offered, can the model choose it, fill it, survive its failures, and be
stopped before it does harm?** Module 3 builds it, one lesson at a time. Keep it next to the tool code in the agent's
repository (for example `docs/tool-contract.md`), and link it from section 3 of your
[harness document](harness-document.md) (Agent tools). It extends the AI Engineering kit's **tool and MCP register**:
the register lists each tool, its owner and its risk; this card adds what the model reads, what it gets back, how it
fails, and the guards that live in code.

Mark every answer **decided**, **guess (?)** or **open**, and put a name next to every open item.

## 1 · One row per tool (Lessons 3.1, 3.4, 3.6, 3.7)

| Tool name | Effect: read, write or send | Who runs it: your harness or the provider | Nearest tool it could be confused with, and the tie-breaker sentence | Approval in code? | Decided, guess or open |
|---|---|---|---|---|---|
| | | | | | |
| | | | | | |

## 2 · Definition (Lessons 3.1 and 3.2)

For each tool:

- [ ] The name is a verb and a noun in snake_case, honest about side effects, and valid for every provider you use.
- [ ] The description says what it does, when to use it and when not, what it returns, and its caveats.
- [ ] Every argument has an unambiguous name and a description with its format and an example.
- [ ] Every closed set of values is an `enum`; `additionalProperties` is `false`.
- [ ] No argument carries what the harness already knows (account, tenant, user): those come from the session.
- [ ] Required means "cannot run without it"; every optional argument's default is in its description.
- [ ] The strict version for each provider is generated from one source schema, not written by hand.
- [ ] Output: an MCP `outputSchema`, or a check in code on what the tool returns.

## 3 · Results and errors (Lesson 3.3)

| Tool | Largest result (characters or tokens) and why | Truncation hint says | Most common bad call | Its error message | Shown in a test? | Decided, guess or open |
|---|---|---|---|---|---|---|
| | | | | | | |

- [ ] Results use names a person would use, not internal ids.
- [ ] Errors say what was wrong, what a valid value looks like and what to do next; no tracebacks.
- [ ] "The world failed" (timeout, rate limit) reads differently from "your call was wrong".
- [ ] The loop limits retries after error results.

## 4 · Design (Lessons 3.4 and 3.5)

| Question | Answer | Decided, guess or open |
|---|---|---|
| Tools offered on the first turn (count) | | |
| A merge or split we would make, and why | | |
| Does any tool mix read and write effects? | | |
| Namespace scheme (prefix by service or resource), and how it was tested | | |
| Usage examples: which tools have them, and where they are validated | | |
| Providers we may move to; do we force tool use on any of them? | | |
| Parallel calls: which tools may run alongside others | | |

## 5 · Outside and general tools (Lessons 3.6 and 3.7)

| Tool | Server or client side | What enforces read-only or the allowed scope: credentials, code or only the prompt | Guard in the tool (host allowlist, read-only connection, command allowlist, path root, timeout) | Data that leaves our systems | Decided, guess or open |
|---|---|---|---|---|---|
| | | | | | |

The sandbox each tool runs in is section 8 of the harness document (Module 8).

## Done when

- [ ] Every tool the agent is offered has a row in section 1, and every write or send has "yes" under approval.
- [ ] Each tool passes the section 2 checklist, or the gap is written down as open with a name.
- [ ] Every tool that can return a lot has a limit and a hint in section 3, and at least one error is shown in a test.
- [ ] No tool in section 5 is read-only "only because the prompt says so".
