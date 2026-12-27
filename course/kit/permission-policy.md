# Permission policy

It answers: **what can each tool of this agent reach, which calls run, which wait for a person, which never run,
and can a person stop the run and understand what they approve?** Module 8 builds it, one lesson at a time. Keep
one copy per agent next to its code (for example `docs/permission-policy.md`, with the policy file itself in the
repository), and link it from section 8 of your [harness document](harness-document.md) (Human in the loop and
sandboxing). It extends sections 2 (Tools) and 4 (Approval gate) of the AI Engineering kit's agent spec: the spec
says which tools need a person; this page adds the sandbox around them, the workspace, a policy with three
answers, interrupts and the approval screens.

Vendor facts are as of December 2026. Mark every answer **decided**, **guess (?)** or **open**, and put a name next
to every open item.

## 1 · Sandbox profile per tool (Lesson 8.1)

| Tool | Boundary (process, container, VM) | User and limits | Mounted, read-only or writable | Network (none or allow-list) | If the sandbox cannot start | Decided, guess or open |
|---|---|---|---|---|---|---|
| | | | | | | |

- [ ] No tool inherits the harness's environment variables or tokens.
- [ ] Egress, where needed, goes through a proxy that allows exact host names and blocks bare IP addresses.
- [ ] The rule "no sandbox, no run" is written down and tested.

## 2 · Workspace (Lesson 8.2)

| Question | Answer | Decided, guess or open |
|---|---|---|
| Where a run's workspace is made, and when it is deleted | | |
| Inputs folder (read-only) | | |
| Scratch folder (thrown away) | | |
| Output folder (a person reviews it) | | |
| Snapshot method (copy, commit, clone) and when it is taken | | |

- [ ] Every file tool goes through one jail object; none opens a path on its own.
- [ ] The jail resolves first, then compares path parts (not strings), and is tested with `..`, an absolute path,
  a symbolic link and a look-alike folder.
- [ ] Writes are allowed only in the scratch and output folders.

## 3 · The policy (Lesson 8.3)

Precedence: deny, then ask, then allow, then the default. The default is `ask` or `deny`, never `allow`.

```json
{
 "default": "ask",
 "rules": [
  {"tool": "<read tool>", "action": "allow"},
  {"tool": "<sending tool>", "action": "ask"},
  {"tool": "<sending tool>", "args": {"<argument>": "<pattern>"}, "action": "deny"},
  {"tool": "delete_*", "action": "deny"}
 ]
}
```

| Tool | Action | Argument patterns that change it | Why | In code today? | Decided, guess or open |
|---|---|---|---|---|---|
| | | | | | |

- [ ] A deny never reaches the person and comes back to the model as an error that names the rule.
- [ ] Path arguments are matched after the workspace resolves them.
- [ ] Every trace step records decision, rule, reason and whether a person was asked.

## 4 · Steering and interrupts (Lesson 8.4)

| Question | Answer | Decided, guess or open |
|---|---|---|
| Controls offered: steer, cancel, pause and resume | | |
| Where control messages come from (chat, review page, CLI) | | |
| Safe points the loop checks | | |
| Where a paused or waiting run's state is saved | | |
| Tools that need an idempotency key on resume | | |

## 5 · Approval screens (Lesson 8.5)

| Tool that asks | What the screen shows first | Facts looked up by the harness | Can it be undone? | Batched? | Approval rate and time to answer | Decided, guess or open |
|---|---|---|---|---|---|---|
| | | | | | | |

- [ ] Screens show the effect and the whole payload; raw arguments are one click away.
- [ ] Writes are shown as diffs with their size.
- [ ] A batch approval runs only calls whose fingerprint was shown.
- [ ] Lethal trifecta check: if one run can hold private data, untrusted content and a way to send data out, that
  way out always asks.

## Done when

- [ ] Every tool that runs code or commands has a row in section 1.
- [ ] The policy file exists, is in the repository, and its default is ask or deny.
- [ ] A test shows a deny winning over an ask and an allow for the same call.
- [ ] The most frequent approval has a screen that shows its effect, and its approval rate has been read.
- [ ] Every open item has a name next to it.
