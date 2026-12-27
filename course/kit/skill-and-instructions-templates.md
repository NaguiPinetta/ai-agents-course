# Skill and instructions templates

It answers: **what instructions reach your agent's model, in what order, from whom, and which of them load only on
demand?** Module 5 builds it, one lesson at a time. Keep it next to the agent's prompts in the agent's repository
(for example `docs/skills-and-instructions.md`, with the templates below copied into `prompts/`, `skills/` and your
plugin folder), and link it from section 5 of your [harness document](harness-document.md) (System prompts, skills
and plugins). It extends section 2 (Project context) of the AI Engineering kit's coding agent working agreement:
that section covers the context files you write for a coding agent you use; this one covers the layers, skills and
plugins of an agent you build.

Mark every answer **decided**, **guess (?)** or **open**, and put a name next to every open item.

## 1 · Layers of the system prompt (Lesson 5.1)

One row per layer that reaches the model, in the order the harness sends them.

| Position | Layer | Source (file or setting) | Owner and review path | System slot or user message | Wins on conflict? | Decided, guess or open |
|---|---|---|---|---|---|---|
| 0 | Provider | model and provider policy | provider (cannot change) | n/a | | |
| 1 | Product | | | system | | |
| 2 | Organisation | | | | | |
| 3 | User | | | | | |
| 4 | Project | | | | | |

- [ ] The product layer states which layer wins a conflict.
- [ ] Project files load only from folders the user marked as trusted.
- [ ] Every rule that must hold is also enforced in code, and the code is named here: ____

**Product layer template** (`prompts/base.md`):

```markdown
# <Agent> base prompt

## Role
What the agent does, for whom, and what it does not do.

## How to work
Which tool to use for which question; read before writing.

## Limits
The limits the harness enforces (approvals, turns, budgets), restated so the model plans for them.
If a project or user instruction conflicts with these rules, follow these rules and say so.

## Output
The shape of every answer.

## When unsure
What to ask, or when to stop and say what is missing.
```

## 2 · Skill register (Lessons 5.2 and 5.3)

| Skill (name) | Source: disk, plugin or MCP server | Description (first line) | Body tokens | Trigger test: pass rate on held-back queries, date | Output eval: with vs without | Owner | Decided, guess or open |
|---|---|---|---|---|---|---|---|
| | | | | | | | |

- [ ] The catalog holds names and descriptions only; no body is in the system prompt (a test shows it).
- [ ] The loading tool lists skill names in an `enum`, and returns the body without front matter.
- [ ] With no skills, the harness sends no catalog and no loading tool.
- [ ] Loaded skill content is protected from compaction (Module 6), or the open item is named here: ____

**SKILL.md template** (`skills/<name>/SKILL.md`, name equal to the folder):

```markdown
---
name: <lowercase-with-hyphens>
description: <What it does>. Use when <the user's intent, in their words>, even if <the case where they do not name it>.
metadata:
  owner: <team>
  version: "1"
---

# <Title>

1. <First step, with the tool to use.>
2. <The fact the model keeps getting wrong, and why it matters.>
3. <Where the output goes, and what a person must approve.>

Files: `references/<file>.md` (read only when step N says so).
```

**Trigger queries template** (`skills/<name>/evals/trigger_queries.json`): about 20 objects
`{"query": "...", "should_trigger": true | false}`, half near-misses; a fixed 60/40 split between tuning and
held-back queries; three runs per query; pass above or below 0.5.

## 3 · Plugins (Lesson 5.4)

| Plugin | Version | Parts it brings (skills, commands, hooks, servers, executables) | Runs code? | Who reviews it | Decided, guess or open |
|---|---|---|---|---|---|
| | | | | | |

**plugin.json template** (`<plugin>/.claude-plugin/plugin.json`; format as of December 2026):

```json
{
  "name": "<kebab-case-name>",
  "version": "1.0.0",
  "description": "<What the bundle is for>",
  "author": { "name": "<team>" },
  "skills": "./skills/"
}
```

- [ ] Every component is namespaced under the plugin's name in the harness.
- [ ] Component paths stay inside the plugin root; the installer refuses `..`.
- [ ] Enabling code (hooks, servers, executables) is a separate, visible step.

## 4 · Skills from MCP servers (Lesson 5.5)

| Server | Skills it serves | Keyed in the harness as | On digest or front matter mismatch | On `"dynamic"` | On a same-name skill | Decided, guess or open |
|---|---|---|---|---|---|---|
| | | server + URI | refuse, refresh with `skills/get` | | never silently replace | |

## Done when

- [ ] Every layer that reaches the model is in section 1, with an owner, a position and a conflict rule.
- [ ] Every skill is in section 2 with a trigger test result and an owner.
- [ ] No skill body is in the system prompt, and a test proves it.
- [ ] Every plugin and every MCP skill source has a version or a manifest, and a named reviewer.
- [ ] Every open item has a name next to it.
