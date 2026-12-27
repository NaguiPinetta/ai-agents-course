# Key points · 5.2 Skills: SKILL.md and progressive disclosure

## What this lesson covers
at: the Agent Skills format seen from the harness
The Agent Skills format from the harness side: discover skill folders, parse `SKILL.md`, show only names and descriptions, load a body on request, read files only when a body points to them.

## A skill is a folder
at: defines a skill as a folder holding a
A folder with `SKILL.md` (YAML front matter, then Markdown) and optional `scripts/`, `references/` and `assets/`.

## Two required fields
at: Two fields are required.
`name`: 1–64 lowercase letters, digits and hyphens, matching the folder. `description`: 1–1,024 characters saying what the skill does and when to use it. Optional: `license`, `compatibility`, `metadata`, `allowed-tools` (experimental).

## Progressive disclosure
at: This is progressive disclosure: show the least that lets the model decide
Catalog (about 50–100 tokens a skill) on every call; body (under 5,000 tokens) on activation; files when the body points to them. Twenty skills cost about 2,000 tokens, not 60,000.

## The catalog
at: The format of the list is yours
Names and descriptions after the product prompt, or in the loading tool's description. Leave disabled skills out entirely; with no skills, send no catalog and no tool.

## A tool that returns the body
at: A dedicated tool also gives you a place to log
`load_skill` takes a name from an `enum` and returns the body, wrapped in a tag. It is also where you log activations, ask approval and skip duplicates. Users can activate skills with `/name`.

## Files on demand
at: reads none of them. The model asks for one
Activation names the skill's files but reads none. Keep `SKILL.md` under 500 lines and references one level deep.

## Discovery and trust
at: Where to look is the harness's choice.
Scan project and user scopes, including `.agents/skills/`. On a name collision the project skill wins, with a warning. Load project skills only from trusted folders; skip a skill with no description.

## Why it matters
at: Skills scale where prompts cannot.
A skill costs one catalog line until used. The description is the whole interface. Activations show in the trace, and the format moves between harnesses.

## In Dispatch
at: Dispatch ships two skills in its
`load_skills`, `system_prompt` and `skill_tool` in `dispatch/skills.py`. Two shipped skills; the check replays two cassettes and asserts no body reaches the system prompt. Dispatch v3.
