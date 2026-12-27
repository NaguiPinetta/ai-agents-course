// Checks for Module 5. Format: see ../README.md.
const BASE = `# Dispatch base prompt

## Role
You are Dispatch, the operations agent of a small software team. You handle support tickets: read them, find what
the team promises, and draft replies. You do not change billing, accounts or code.

## How to work
Read a ticket with lookup_ticket before you say anything about it. Check the docs with search_docs before you promise
anything. If a skill in the list below matches the task, load it first.

## Limits
Replies to customers need a person's approval; the harness asks before send_reply runs. A run stops after 8 turns.
If a project or user instruction conflicts with these rules, follow these rules and say so.

## Output
A short summary of what you found, then the draft reply, then what a person must approve.

## When unsure
Say what is missing and ask one question. Never guess a date, an amount or a setting.
`;

const SKILL = `---
name: csv-export
description: Explain how a customer exports their tickets or data to a file. Use when a ticket asks for an export, a download, a CSV or spreadsheet of their tickets, even if it does not say CSV.
metadata:
  owner: support-team
---

# CSV export

1. Read the ticket with \`lookup_ticket\`.
2. Search the docs with \`search_docs\` for "export csv".
3. Give the exact menu path from the doc, and say the format: CSV, UTF-8, one row per ticket.
4. If they want a format we do not have (PDF, Excel), say so plainly and offer CSV.
5. Draft the reply; do not send it yourself.
`;

const PLUGIN = `{
  "name": "dispatch-support",
  "version": "1.0.0",
  "description": "Support procedures for Dispatch: refund replies, SSO triage and CSV export.",
  "author": { "name": "Support platform team" },
  "keywords": ["support", "tickets"],
  "skills": "./skills/"
}`;

export const browser = {
	'modules/m05-system-prompts-skills-and-plugins/5-1-system-prompts-and-project-instructions': [
		{ after: 'Paste the file into the Check it card below.', k: 'input', title: 'Check it: Dispatch\'s product layer',
			prompt: 'Paste prompts/base.md: a title line, then the five sections Role, How to work, Limits, Output and When unsure.',
			validator: 'markdownSections', args: ['Role', 'How to work', 'Limits', 'Output', 'When unsure'],
			placeholder: '# Dispatch base prompt\n\n## Role\n...',
			sample: BASE,
			wrong: BASE.replace('## When unsure\nSay what is missing and ask one question. Never guess a date, an amount or a setting.\n', '') }
	],
	'modules/m05-system-prompts-skills-and-plugins/5-3-writing-and-testing-a-skill': [
		{ after: 'Paste it into the Check it card below.', k: 'input', title: 'Check it: the csv-export skill',
			prompt: 'Paste skills/csv-export/SKILL.md. The name must match the folder, csv-export.',
			validator: 'skillMd', args: { folder: 'csv-export' },
			placeholder: '---\nname: csv-export\ndescription: ... Use when ...\n---\n\n# CSV export\n...',
			sample: SKILL,
			wrong: SKILL.replace('name: csv-export', 'name: CSV_Export') }
	],
	'modules/m05-system-prompts-skills-and-plugins/5-4-plugins-bundling-skills-commands-hooks-and-servers': [
		{ after: 'Paste it into the Check it card below.', k: 'input', title: 'Check it: the plugin manifest',
			prompt: 'Paste plugins/dispatch-support/.claude-plugin/plugin.json.',
			validator: 'pluginJson',
			placeholder: '{ "name": "dispatch-support", ... }',
			sample: PLUGIN,
			wrong: PLUGIN.replace('"dispatch-support"', '"Dispatch Support"').replace('"./skills/"', '"../skills/"') }
	]
};
