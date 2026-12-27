# Lesson 5.2 · Skills: SKILL.md and progressive disclosure

**Covers:** the Agent Skills format seen from the harness: how a harness discovers skill folders, parses `SKILL.md`, puts only names and descriptions in front of the model, loads a body when the model asks for it, and leaves supporting files on disk until a body points to them. **Does not cover:** writing a description that triggers and testing it ([Lesson 5.3](5-3-writing-and-testing-a-skill.md)), shipping skills inside a plugin ([Lesson 5.4](5-4-plugins-bundling-skills-commands-hooks-and-servers.md)), skills served by an MCP server ([Lesson 5.5](5-5-skills-over-mcp.md)), or keeping loaded skills alive through compaction ([Lesson 6.2](../m06-context-and-memory/6-2-context-rot-and-compaction.md)).
**Builds on:** AI Engineering L77 (on-demand instructions, from the user's seat) and L65 (a budget per context source). There you used skills; here you build the loader.

## 1 · The idea

**A skill is a folder.** As of December 2026, the Agent Skills specification (agentskills.io) defines a skill as a folder holding a `SKILL.md` file, plus optional `scripts/`, `references/` and `assets/` folders. `SKILL.md` is YAML front matter followed by Markdown. This is one of Dispatch's two skills, `skills/sso-triage/SKILL.md`:

```markdown
---
name: sso-triage
description: Triage a single sign-on (SSO) login failure and draft the fix for the customer's admin. Use when a ticket says people cannot log in through their identity provider, or quotes an SSO error such as invalid audience.
metadata:
  owner: support-team
  version: "1"
---

# SSO triage

1. Read the ticket with `lookup_ticket` and copy the exact error text.
2. Search the docs for the error (`search_docs` with "sso" and the error words).
3. For "invalid audience": ... set the audience to exactly https://app.example/sso.
...
```

Two fields are required. `name` is 1 to 64 characters of lowercase letters, digits and hyphens, with no leading, trailing or double hyphen, and it must match the folder's name. `description` is 1 to 1,024 characters and says what the skill does and when to use it. The optional fields are `license`, `compatibility`, `metadata` (a map of strings) and `allowed-tools`, which the specification marks experimental.

**Three tiers.** The format exists so that an agent can carry many skills without paying for them. The specification and its guide for client builders describe three tiers:

| Tier | What the model sees | When | Rough cost |
|---|---|---|---|
| 1 · Catalog | each skill's name and description | every call, from the start | about 50 to 100 tokens per skill |
| 2 · Instructions | the `SKILL.md` body | when the skill is activated | under 5,000 tokens recommended |
| 3 · Resources | files in `references/`, `scripts/`, `assets/` | when the body points to them | whatever the file costs |

Twenty skills with 3,000-token bodies would add 60,000 tokens to every call if pasted into the system prompt. As a catalog they cost about 2,000, and a run pays for a body only when it uses one. This is progressive disclosure: show the least that lets the model decide, and load the rest on request.

**Tier 1: the catalog.** Your harness reads every skill's front matter at start-up and writes a catalog after the product prompt of [Lesson 5.1](5-1-system-prompts-and-project-instructions.md). This is what Dispatch sends:

```text
You are Dispatch, the operations agent of a small software team.

Skills you can load:
Skills hold instructions for specific kinds of task. When a task matches a skill's description, call load_skill with its name before you start, then follow what it says.

- refund-replies: Draft a reply to a customer who asks for money back, ...
- sso-triage: Triage a single sign-on (SSO) login failure and ...
```

The format of the list is yours: the guide accepts XML, JSON or bullets, and the catalog can sit in the system prompt or in the description of the loading tool. Two rules hold either way. A skill the user disabled, or may not use, is left out of the catalog entirely, so the model never tries to load it. And with no skills, there is no catalog and no tool: an empty list confuses the model.

**Tier 2: a tool that returns the body.** The model activates a skill by asking for it. If your agent can read files, it can read `SKILL.md` with its file tool. Dispatch has no file tool, so it gets a dedicated one:

```json
{"type": "tool_use", "id": "toolu_s1", "name": "load_skill", "input": {"name": "sso-triage"}}
```

The tool's schema lists the skill names in an `enum`, which the guide recommends so the model cannot ask for a skill that does not exist. The result is the body, without the front matter the model has already seen, wrapped so the harness can find it later:

```text
<skill_content name="sso-triage">
# SSO triage
1. Read the ticket with `lookup_ticket` and copy the exact error text.
...
</skill_content>
```

A dedicated tool also gives you a place to log every activation, ask for approval if a skill needs it, and skip a skill that is already loaded. Users can activate skills too: a harness can intercept `/sso-triage` in a message and inject the body itself, without the model choosing.

**Tier 3: files on demand.** The `refund-replies` body says "Write the reply with the template in `references/reply-template.md`". `load_skill` names the files the skill holds and reads none of them. The model asks for one only when the steps say so. The specification advises keeping `SKILL.md` under 500 lines and file references one level deep, so a body never sends the model through a chain of files.

**Discovery and trust.** Where to look is the harness's choice. Most local agents scan a project scope and a user scope, each in their own folder and in the shared `.agents/skills/` convention. When two skills share a name, the guide's convention is that the project skill wins, with a warning in the log. A project skill comes from the repository, so the same rule as project instructions applies: load it only from a folder the user trusts. The guide also suggests lenient parsing: skip a skill with no description, since the model could never know when to use it, but only warn on cosmetic problems. Dispatch is stricter and also skips a name that does not match its folder.

## 2 · Why it matters

- **Skills scale where prompts cannot.** Each new procedure in the system prompt taxes every call. A skill costs one line until it is used.
- **The description is the whole interface.** The model chooses from names and descriptions alone. A weak description is a skill that never loads ([Lesson 5.3](5-3-writing-and-testing-a-skill.md)).
- **Activation is an event you can see.** A `load_skill` call in the trace tells you which procedure a run followed, which you cannot tell from a prompt that holds everything.
- **One format, many harnesses.** A skill written to the specification also loads in other agents that support it, so procedures move with the team, not the tool.

## 3 · In Dispatch

You write `dispatch/skills.py`. `parse_frontmatter` is given. You write `load_skills(folder)`, which reads every `skills/*/SKILL.md`; `system_prompt(base, skills)`, which appends the catalog; and `skill_tool(skills)`, which returns a `Tool` named `load_skill` (from `dispatch/tools.py`, unchanged) whose function returns the body. Dispatch ships two skills in its `skills/` folder: `refund-replies`, with one reference file, and `sso-triage`.

The local check replays two cassettes through the course's reference loop: one where the model loads `sso-triage` and then follows it (Anthropic format), and one in the OpenAI format where it first asks for a skill that does not exist. The check also asserts that no body reaches the system prompt. Dispatch reaches v3: skills and project instructions.

## 4 · Try it

The Code card in this lesson runs in your browser; this part runs on your computer.

1. Run the check before writing anything:

```bash
cd ~/dispatch
python3 -m check 5.2
```

2. Read `skills/sso-triage/SKILL.md` and `skills/refund-replies/SKILL.md`, then open `dispatch/skills.py` and work through TODO 1 to TODO 4. Run the check after each TODO.
3. Print the system prompt your code builds, and count its words:

```bash
python3 -c "from dispatch.skills import *; print(system_prompt('You are Dispatch.', load_skills()))" | wc -w
```

4. Open `cassettes/5.2-skill.json`. Find the step that expects the result of `toolu_s1`, and the line of the body it looks for.

**What you should see:** (1) `0/9 checks pass`. (2) TODO 1 makes the first checks pass, TODO 3 two more, and the last line reads `9/9 checks pass`. (3) About 115 words: the catalog, not the bodies. (4) The second step expects "Nothing on our side needs to change", a line that exists only in the `sso-triage` body. Your tool delivered it.

## 5 · Check yourself

1. Which two front matter fields are required, and which one must match the folder? **`name` and `description`; `name` must match the folder's name.**
2. What does the model see of a skill before it loads it? **Only its name and description, in the catalog.**
3. Why list the skill names in an `enum` on `load_skill`? **So the model cannot ask for a skill that does not exist.**
4. A skill body mentions `references/template.md`. When is that file read? **Only when the model asks for it while following the body; activation lists it but does not read it.**
5. A project skill and a user skill share a name. Which loads by convention? **The project skill, with a warning in the log.**

## 6 · Use it at work

Find the longest instruction your agent at work carries on every call but needs only for some tasks. Write it as a skill folder, and note the tokens it saves per call. Record it in section 5 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open, and add the skill to the register in the [skill and instructions templates](../../kit/skill-and-instructions-templates.md). If you have no agent yet, fill it for Dispatch. How a user creates skills in Claude Code and Codex is in the Working with AI agents course, [Lesson 8.2 · Creating a skill](https://github.com/NaguiPinetta/ai-agents-at-work-course/blob/main/course/modules/m08-skills-and-reusable-prompts/8-2-creating-a-skill.md).

<details>

<summary>Sources and further reading</summary>

- Agent Skills specification: https://agentskills.io/specification (folder layout, required and optional fields, name and description rules, three tiers, 500-line advice; checked 2026-12-14).
- Agent Skills, How to add skills support to your agent: https://agentskills.io/client-implementation/adding-skills-support (catalog, placement, filtering, activation tool with an enum, wrapping, discovery scopes, collisions, trust, lenient parsing; checked 2026-12-18).
- roadmap.sh, AI Agents roadmap: node names "Skills (SKILL.md)" and "Progressive disclosure" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

Every procedure you add to a system prompt is paid for on every call. Refund replies, SSO triage, release steps. Twenty of those, a few thousand tokens each, and your agent carries a small book it mostly doesn't need. Skills fix that, and this lesson builds the part of the harness that makes them work.

A skill is a folder. Inside, a file called SKILL dot M D: a few lines of front matter, then Markdown. Two fields are required. A name, lowercase with hyphens, matching the folder. And a description: what the skill does, and when to use it.

[ pause ]

The trick is three tiers. Tier one, the catalog: every skill's name and description, in the system prompt, from the start. Maybe a hundred tokens a skill. Tier two, the body: the rest of the file, loaded only when the model decides it needs it. Tier three, files: a template, a script, a reference, read only when the body points to them.

Twenty skills as full text, sixty thousand tokens a call. As a catalog, about two thousand. That's progressive disclosure: show just enough to decide, load the rest on request.

[ pause ]

So how does the model ask? If your agent can read files, it can read the skill file itself. Dispatch can't, so it gets a tool: load skill, with one argument, the name. And the schema lists the valid names in an enum, so the model can't ask for a skill that doesn't exist. The tool returns the body, wrapped in a tag, so the harness can find it later. It names the skill's files, but reads none of them.

A dedicated tool buys you more than access. Every activation is now a line in the trace. You can see which procedure a run actually followed. You can ask for approval, or skip a skill that's already loaded.

Where do skills come from? Usually two places: the project and the user. When names collide, the project wins, with a warning. And a project skill comes from a repository, so treat it like project instructions: only from folders the user trusts.

[ pause ]

In Dispatch, you write skills dot py. Load the skills, write the catalog, build the tool. The check replays two runs: one where the model loads SSO triage and follows it, one where it first asks for a skill that doesn't exist. And it checks the one thing that matters most: no body in the system prompt.

Next: how to write a description that actually makes the right skill load, and how to test it.

</details>
