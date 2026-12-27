// Checks for Module 0. Format: see ../README.md.
const inventory = `# Agent inventory · Dispatch

## Systems
- Dispatch: the model picks each step, acts through tools, sees results. Agent (decided).
- Meeting summariser: one call per meeting. Single call (decided).

## The agent I will follow
Dispatch. Goal: draft correct replies to support tickets. Done when a person approves the draft (guess ?).

## Harness
- Tool definitions: exist, dispatch/tools.py (decided).
- Traces: missing (open, me).

## Open questions
- Who approves replies at night? (open, team lead)
`;

export const browser = {
	'modules/m00-orientation/0-4-meet-the-case-dispatch-and-your-agent-at-work': [
		{
			after: '**Your agent at work.**',
			k: 'input',
			title: 'Check it: your agent inventory',
			prompt: 'Paste a short Markdown version of your agent inventory: a title, then the sections Systems, The agent I will follow, Harness and Open questions.',
			validator: 'markdownSections',
			args: ['Systems', 'The agent I will follow', 'Harness', 'Open questions'],
			placeholder: '# Agent inventory · <your agent>\n\n## Systems\n...',
			sample: inventory,
			wrong: inventory.replace(/## Open questions[\s\S]*$/, '').replace('## The agent I will follow', '## My agent')
		}
	]
};
