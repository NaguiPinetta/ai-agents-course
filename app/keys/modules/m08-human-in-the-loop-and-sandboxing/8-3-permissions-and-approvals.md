# Key points · 8.3 Permissions and approvals

## What this lesson covers
at: a permission policy as data: allow, ask and deny rules
Allow, ask and deny rules on tool and argument patterns, precedence, a safe default, where the policy sits in the loop, and every decision in the trace.

## Three answers, not one flag
at: That one flag is too coarse in both directions.
**Allow** runs the call, **ask** lets a person decide, **deny** never runs it. Rules look at the tool and at its arguments.

## The policy file
at: Keep the rules as data next to the code
A JSON file a reviewer can read: a default and a list of rules, each with a tool glob, optional argument globs and an action.

## Matching and the default
at: A rule matches a call when its
Every argument pattern must match the text of that argument; a missing argument means no match. The default is ask or deny, never allow.

## Precedence
at: The answer must not depend on the order of the lines.
Collect every matching rule, then the first deny wins, else the first ask, else the first allow, else the default.

## Why deny goes first
at: adding a deny rule is always safe
No allow added later can reopen a deny. With "first match wins", a broad allow near the top quietly overrides a deny below it.

## Patterns match text
at: matches the string the model sent
Paths with `..` or another case slip past text patterns: match paths after the workspace resolves them. Command patterns are tripwires; allowlists and sandboxes do the work.

## Where it sits in the loop
at: The policy runs after the unknown-tool check
A deny never reaches `approve()` and comes back as an error naming the rule. A person's no is a normal result, as in Lesson 2.2.

## Decisions in the trace
at: answers "who allowed this?" months later
Record decision, rule, reason and whether a person was asked. Asks that are always approved and denies the model keeps hitting tell you what to tune.

## Why it matters
at: Allow keeps reads fast, deny removes the never-cases
Three answers fit real tools, order-free rules are reviewable, a safe default covers new tools, and decisions become data.

## In Dispatch
at: This lesson takes Dispatch to v6.
You write `policy.py` and `loop_v4.py`; with `workspace.py`, the check replays a denied reply, a rejected reply and a path escape.
