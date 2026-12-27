# Lesson 8.3 · Permissions and approvals

**Covers:** a permission policy as data: allow, ask and deny rules on tool and argument patterns, precedence (deny, then ask, then allow, then the default), a safe default, where the policy sits in the loop, how a deny differs from a person's no, and recording every decision with the rule that made it. **Does not cover:** what the person sees when asked ([Lesson 8.5](8-5-approvals-people-actually-read.md)), runs that wait for an answer or get stopped ([Lesson 8.4](8-4-steering-and-interrupts.md)), agent identity and delegated credentials ([Lesson 14.5](../m14-security-and-ethics/14-5-agent-identity-and-delegated-auth.md)), or writing permission rules for a coding agent you use, covered in the Working with AI agents course ([Lesson 6.1](https://github.com/NaguiPinetta/ai-agents-at-work-course/blob/main/course/modules/m06-permissions-and-sandboxing/6-1-permission-modes.md), [Lesson 6.3](https://github.com/NaguiPinetta/ai-agents-at-work-course/blob/main/course/modules/m06-permissions-and-sandboxing/6-3-allow-ask-and-deny-rules.md)).
**Builds on:** AI Engineering L24 (an approval gate in code before every side effect: show the real arguments, default to no, a denial is a normal result) and Lesson 2.2 (the gate inside the loop). Here the yes-or-no flag becomes a policy with three answers.

## 1 · The idea

**From a flag to a policy.** The loop of Lesson 2.2 asks a person before any tool whose effect is not "read". That one flag is too coarse in both directions. `send_reply` on a closed ticket should never happen, so asking is a waste of a person's time. `run_command` with `pytest` is harmless; with `git push` it should never run unasked. And a new tool called `delete_ticket` should be refused before anyone writes a rule for it. You need rules on the tool and on its arguments, and three answers: **allow** (run it), **ask** (a person decides) and **deny** (never run it).

**The policy file.** Keep the rules as data next to the code, so a reviewer can read them without reading Python. This is Dispatch's:

```json
{
 "default": "ask",
 "rules": [
  {"tool": "lookup_ticket", "action": "allow"},
  {"tool": "search_docs", "action": "allow"},
  {"tool": "read_file", "action": "allow"},
  {"tool": "read_file", "args": {"path": "secrets/*"}, "action": "deny"},
  {"tool": "send_reply", "action": "ask"},
  {"tool": "send_reply", "args": {"ticket_id": "T-1044"}, "action": "deny"},
  {"tool": "delete_*", "action": "deny"}
 ]
}
```

A rule matches a call when its `tool` glob matches the tool name and every pattern in its `args` matches the text of that argument. A rule that names an argument the call does not have does not match. The default is `ask` or `deny`, never `allow`: a tool nobody listed must not run unasked. Write a policy in the Check it card below.

**Precedence: deny, then ask, then allow.** Several rules can match one call: `send_reply` on T-1044 matches the ask rule and the deny rule. The answer must not depend on the order of the lines. Collect every rule that matches, then take the first deny; if there is none, the first ask; then the first allow; then the default:

```python
from fnmatch import fnmatchcase

def matches(rule, tool, args):
    if not fnmatchcase(tool, rule["tool"]):
        return False
    return all(k in args and fnmatchcase(str(args[k]), p) for k, p in rule.get("args", {}).items())

def decide(policy, tool, args):
    hits = [(i, r) for i, r in enumerate(policy["rules"]) if matches(r, tool, args)]
    for action in ("deny", "ask", "allow"):
        for i, r in hits:
            if r["action"] == action:
                return action, i
    return policy["default"], None
```

With deny first, adding a deny rule is always safe, and no allow rule added later can open what a deny closed. "First match wins" gives none of that: a broad allow added near the top quietly overrides a deny further down. On Dispatch's policy:

```
allow  rule 0: allow lookup_ticket
ask    rule 4: ask send_reply
deny   rule 5: deny send_reply {'ticket_id': 'T-1044'}
deny   rule 3: deny read_file {'path': 'secrets/*'}
ask    no rule matched close_ticket; default ask
```

**Patterns match text, not meaning.** `secrets/*` matches the string the model sent. `notes/../secrets/plan.md` does not match it, and neither does `Secrets/plan.md` on a case-insensitive disk. Two habits help. Match path arguments after the workspace of [Lesson 8.2](8-2-the-file-system-as-a-workspace.md) has resolved them, relative to its root. And treat deny patterns on free text (`git push*`) as tripwires, not walls: `git -C . push` walks past them. For commands, an allowlist (Lesson 3.7) and the sandbox (Lesson 8.1) do the real work.

**Where it sits in the loop.** The policy runs after the unknown-tool check and before anything else. A deny never reaches `approve()`: nobody should be asked about something that cannot happen. An ask calls `approve(name, args)`. An allow runs the tool. The two kinds of no reach the model differently. A deny is an error result that names the rule and says not to retry, because the model must change course. A person's no is a normal result, as in Lesson 2.2, because nothing failed; the model can offer a draft instead.

**Every decision in the trace.** Each tool step records the decision, the rule that made it, a reason a person can read, and whether a person was asked:

```json
{"turn": 2, "kind": "tool", "tool": "send_reply",
 "args": {"ticket_id": "T-1044", "body": "Hello, this ticket is closed. Please open a new one if you need more help."},
 "status": "denied", "decision": "deny", "rule": 5,
 "reason": "rule 5: deny send_reply {'ticket_id': 'T-1044'}", "approved": null}
```

That record answers "who allowed this?" months later, and it is the data that tunes the policy: an ask that people approve every time is a candidate for allow, and a deny the model keeps hitting means its instructions are wrong ([Lesson 8.5](8-5-approvals-people-actually-read.md)).

**The same idea in SDKs.** As of December 2026:

| Harness | Where approval rules live |
|---|---|
| Claude Agent SDK | `allowed_tools`, `disallowed_tools`, `permission_mode`, `can_use_tool`; order: hooks, deny rules, ask rules, permission mode, allow rules, then `can_use_tool`. A scoped deny such as `Bash(rm *)` holds in every mode, including `bypassPermissions`. `allowed_tools` auto-approves but does not restrict. |
| OpenAI Agents SDK | `needs_approval=True`, or an async predicate, per tool |
| Pydantic AI | `requires_approval=True`, or raise `ApprovalRequired` |
| LangChain | `HumanInTheLoopMiddleware(interrupt_on={...})` |
| Microsoft Agent Framework | `@tool(approval_mode="always_require")` |
| Mastra | `requireApproval` on a tool; it does not gate the direct tool execution route |

Most frameworks give you a per-tool flag or a callback; the policy file and its precedence are yours to write.

## 2 · Why it matters

- **Three answers fit real tools.** Allow keeps reads fast, deny removes the never-cases, and ask is left for the decisions a person should make.
- **Order-free rules are reviewable.** With deny first, a reviewer reads the deny rules and knows those calls cannot run, whatever else the file says.
- **A safe default covers new tools.** A tool added next month is asked about, or refused, until someone writes its rule.
- **Decisions are data.** A trace with the rule behind each call is an audit log and a tuning tool in one.

## 3 · In Dispatch

This lesson takes Dispatch to v6. You write `dispatch/policy.py` (load the JSON, match globs, decide with precedence) and `dispatch/loop_v4.py`, your loop with the policy in place of the old approval flag; with `dispatch/workspace.py` from Lesson 8.2, the jail holds the file tool. The check replays three cassettes: a reply on a closed ticket that the policy denies, a reply a person rejects (in the OpenAI format), and a run that reads a note, then tries `../../etc/passwd`, then a file in `secrets/`.

## 4 · Try it

The Code card and the Check it card in this lesson run in your browser; this part runs on your computer.

1. If you skipped Lesson 8.2, do its step 1 to bring this module's files into your copy.
2. Run the check before writing anything:

```bash
cd ~/dispatch
python3 -m check 8.3
```

3. Do TODO 1 to TODO 3 in `dispatch/policy.py`, then TODO 1 and TODO 2 in `dispatch/workspace.py` if they are not done. Run the check after each.
4. Copy your loop from `dispatch/loop.py` into `dispatch/loop_v4.py` and do TODO A to TODO D.
5. Print the decisions of the denied run:

```bash
python3 -c "
from dispatch.cassette import ReplayModel
from dispatch.files_tool import toolbox_v4
from dispatch.policy import load_policy
from dispatch.loop_v4 import run
m = ReplayModel('cassettes/8.3-denied.json')
r = run(m, m.task, toolbox_v4(), load_policy(), lambda n, a: True)
print([(s['tool'], s['decision'], s['rule']) for s in r.trace if s['kind'] == 'tool'], r.stop)"
```

**What you should see:** (1) The files are in place. (2) `0/10 checks pass`. (3) The four policy checks pass, then the two jail checks: `6/10`. (4) `10/10 checks pass`. (5) `[('lookup_ticket', 'allow', 0), ('send_reply', 'deny', 5)] done`: approve said yes to everything, and the reply still did not go out.

## 5 · Check yourself

1. A call matches an allow rule and a deny rule. What runs? **Nothing: deny wins, whatever the order of the rules.**
2. Why is the default never allow? **A tool nobody wrote a rule for must not run unasked.**
3. Does a denied call reach `approve()`? **No; nobody is asked about a call that cannot happen.**
4. Why is a deny an error result but a person's no a normal result? **A deny means the model must change course; a no means nothing failed and it can offer a draft.**
5. Why does `secrets/*` not stop `notes/../secrets/plan.md`? **Patterns match the text sent, so match paths after the workspace resolves them.**

## 6 · Use it at work

List every tool your agent at work has and give each one allow, ask or deny, with any argument patterns that change the answer. Mark which rules exist in code today and which only in someone's head. Write it in section 3 of the [permission policy](../../kit/permission-policy.md) and section 8 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open. If you have no agent yet, fill it for Dispatch.

<details>

<summary>Sources and further reading</summary>

- Anthropic, Claude Agent SDK Python reference and permissions: https://code.claude.com/docs/en/agent-sdk/python and https://code.claude.com/docs/en/agent-sdk/permissions (options, evaluation order, scoped deny rules, `allowed_tools`; checked 2026-12-14).
- OpenAI Agents SDK, Human-in-the-loop: https://openai.github.io/openai-agents-python/human_in_the_loop/ (`needs_approval`; checked 2026-12-14).
- Pydantic AI, Deferred tools: https://pydantic.dev/docs/ai/tools-toolsets/deferred-tools/ (`requires_approval`, `ApprovalRequired`; checked 2026-12-14).
- LangChain, Agents: https://docs.langchain.com/oss/python/langchain/agents (`HumanInTheLoopMiddleware`; checked 2026-12-14).
- Microsoft Agent Framework, Tool approval: https://learn.microsoft.com/en-us/agent-framework/agents/tools/tool-approval (`approval_mode`; checked 2026-12-14).
- Mastra, Human-in-the-loop: https://mastra.ai/docs/agents/human-in-the-loop (`requireApproval` and the direct execution route; checked 2026-12-14).
- roadmap.sh, AI Agents roadmap: node names "Permissions and approvals" and "Guardrails" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

In Module 2 your loop asked a person before any tool that wasn't a read. One flag. It's a good start, and it's wrong in both directions.

A reply on a closed ticket should never happen. Asking a person about it wastes their time, and one tired click sends it. Running the tests is harmless, but pushing to the main branch should never happen unasked. And a delete tool someone adds next month should be refused before anyone writes a rule for it.

So, three answers. Allow: run it. Ask: a person decides. Deny: it never runs.

[ pause ]

Keep the rules as data, in a file next to the code, so a reviewer can read them. Each rule has a tool pattern, an action, and optionally patterns on the arguments. Send reply, ask. Send reply on ticket 1044, deny. Anything starting with delete, deny. And a default for everything else: ask, or deny. Never allow.

Now, the important part. One call can match several rules. A reply on ticket 1044 matches the ask and the deny. The answer can't depend on which line comes first. So: collect every match, then deny wins, then ask, then allow, then the default. That gives you a property you can rely on. Adding a deny is always safe. No allow added later can reopen it.

[ pause ]

A warning about patterns. They match the text the model sent, not what it means. Notes slash dot dot slash secrets doesn't match "secrets star", and on some disks, capital S secrets doesn't either. Match paths after the workspace has resolved them. And treat patterns on free-form commands as tripwires, not walls.

Where does the policy sit? Right after the unknown-tool check. A deny never reaches the person. Why ask about something that can't happen? It goes back to the model as an error that names the rule and says don't retry. A person's no is different: nothing failed, so it's a normal result, and the model can offer a draft.

And every decision goes in the trace: the decision, the rule number, a reason in words, and whether a person was asked. Months later, that answers "who allowed this?". And it tells you how to tune the policy.

[ pause ]

Every major SDK has a version of this: a per-tool approval flag, or a callback, or an ordered list of rules. Read their order carefully. In one of them, listing a tool as allowed approves it automatically, but doesn't stop other tools.

In Dispatch you write the policy engine, plug it into your loop, and run three recorded cases: a reply the policy denies, a reply a person rejects, and a run that tries to read outside its workspace.

Next lesson: what a person can do while a run is going. Steer it, stop it, or pause it and come back.

</details>
