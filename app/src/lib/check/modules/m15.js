// Checks for Module 15 and the capstone. Format: see ../../../../../docs/style-guide.md (Checks).

// 15.6 · a deployment plan for Dispatch
const PLAN = `# Deployment plan · Dispatch support agent

## Where it runs
Background worker behind a queue; the API writes a job row and returns an id. Longest run 90 s, longest approval wait 4 h, so a run saves a checkpoint and stops holding anything while it waits. Decided.

## Secrets
Model key and one credential per tool in the secret manager, injected at start; nothing secret in prompts or traces. Rotation owner: Sam. Guess (?).

## Sandbox
Only generated-code tools use one: a fresh container per run, no network except the docs host, 60 s and 512 MB limits. Decided.

## Scaling
Scale on queue depth and oldest-job age, maximum 20 workers: the provider's input limit allows about 125 cached runs a minute. Decided.

## Health checks
Liveness and readiness (queue and database only). A synthetic task every 5 minutes through the real path, tagged canary, reporting version and cost. Open, Lee.

## Rollback
The previous manifest stays stored for two weeks; flip the live version in config when max_turns stops pass 5 percent for 30 minutes. Decided.
`;

// Capstone · the sixteen sections of the harness document
const SECTIONS = [
	'0 · Orientation', '1 · LLM basics', '2 · The agentic loop', '3 · Agent tools', '4 · MCP in depth', '5 · System prompts',
	'6 · Context and memory', '7 · Loop control', '8 · Human in the loop', '9 · Long-running tasks', '10 · Agent architectures',
	'11 · Choosing a harness', '12 · Observability', '13 · Evaluation and testing', '14 · Security and ethics', '15 · Agents in production'
];
const DOC = `# Harness document · Dispatch support agent

${SECTIONS.map((s) => `## ${s}\n\n| Question | Answer | Decided, guess or open |\n|---|---|---|\n| Is this section filled from its kit tool? | Yes, see the tool linked in the kit | decided |\n`).join('\n')}`;

export const browser = {
	'modules/m15-agents-in-production/15-6-deployment-options': [
		{ after: 'Paste your plan into the Check it card below.', k: 'input', title: 'Check it: a deployment plan',
			prompt: 'Paste your deployment plan: a title line, then the six headings Where it runs, Secrets, Sandbox, Scaling, Health checks and Rollback.',
			validator: 'markdownSections', args: ['Where it runs', 'Secrets', 'Sandbox', 'Scaling', 'Health checks', 'Rollback'],
			placeholder: '# Deployment plan · <your agent>\n\n## Where it runs\n...',
			sample: PLAN,
			wrong: PLAN.replace('## Secrets', '## Keys').replace(/## Rollback[\s\S]*$/, '') }
	],
	'capstone/README': [
		{ after: 'Paste your harness document into the Check it card below.', k: 'input', title: 'Check it: the harness document',
			prompt: 'Paste your harness document: a title line, then one heading for each of the sixteen sections, 0 to 15, with the number first.',
			validator: 'markdownSections', args: SECTIONS,
			placeholder: '# Harness document · <your agent>\n\n## 0 · Orientation\n...',
			sample: DOC,
			wrong: DOC.replace('## 7 · Loop control', '## Loop control').replace(/## 15 · Agents in production[\s\S]*$/, '') }
	]
};
