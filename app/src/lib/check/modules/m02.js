// Checks for Module 2. Format: see ../README.md.
const PARTS = ['System prompts', 'Tools', 'Skills', 'Sandboxing', 'File system', 'Memory and context',
	'Feedback loop and verification', 'Guardrails', 'Human-in-the-loop', 'Observability'];

const MAP = `# Harness map · Dispatch

## System prompts
Today: an empty string. Question: where will it live? Open (Module 5).

## Tools
Today: lookup_ticket and search_docs read; send_reply sends. Decided.

## Skills
Today: none. Question: which long instructions are needed only sometimes? Open (Module 5).

## Sandboxing
Today: none; tools touch an in-memory world only. Guess (?).

## File system
Today: none. Open (Modules 6, 8 and 9).

## Memory and context
Today: the whole conversation is re-sent every turn. Open (Module 6).

## Feedback loop and verification
Today: tool errors go back to the model as results. Guess (?).

## Guardrails
Today: none. Open (Module 14).

## Human-in-the-loop
Today: approve(name, args) before send_reply. Decided.

## Observability
Today: one trace step per model call and tool call. Decided.
`;

export const browser = {
	'modules/m02-the-agentic-loop-by-hand/2-6-the-harness-map': [
		{ after: 'Paste your map into the Check it card', k: 'input', title: 'Check it: your harness map',
			prompt: 'Paste your harness map: a title line, then one heading for each of the ten parts, using the exact part names.',
			validator: 'markdownSections', args: PARTS, placeholder: '# Harness map · <your agent>\n\n## System prompts\n...',
			sample: MAP,
			wrong: MAP.replace('## Feedback loop and verification', '## Verification').replace('## Human-in-the-loop', '## Approvals') }
	]
};
