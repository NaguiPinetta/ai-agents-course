// Checks for Module 11. Format: see ../README.md.

// 11.1 · a harness decision record for Dispatch
const RECORD = `# Harness decision record · Dispatch

## Decision
Harness: hand-written loop (loop.py, v0 plus later modules). Covers: loop, tools, approvals, hooks, tracing.
Why: it must run offline from cassettes, and the team wants every stop decision in its own code. Owner: Sam.

## Criteria
- Control: every prompt, request and stop reason is ours (decided).
- Lock-in: none; a port to another harness is Lesson 11.7 (decided).
- Model portability: two adapters, Anthropic and OpenAI; a third is one file (decided).
- What it gives: nothing we did not write; we pay with maintenance (guess (?)).

## Port test
Cassettes: 2.2-happy, 2.2-denied. The loop is the reference. Trajectory the same: not tried for a framework yet (open, Sam).

## What it hides
Nothing hidden in the loop. Open: which defaults a framework would add (turn limit unit, tracing, approval routes).

## Exit plan
If a second agent needs sessions and handoffs we would not write ourselves, re-run the port test on one framework.
`;

// 11.4 · a ten-part sheet for one framework
const PARTS = ['Loop', 'Tools', 'Approvals', 'Hooks and middleware', 'Memory and sessions', 'Multi-agent', 'Tracing', 'Sandboxing', 'Model choice', 'Deployment'];
const SHEET = `# Harness sheet · Google ADK · Dispatch support agent

## Loop
Built in. Agent loop; RunConfig.max_llm_calls default 500 (model calls). Decided.

## Tools
Configurable. Function tools and MCP. Decided.

## Approvals
Configurable. FunctionTool(require_confirmation=...). Guess (?).

## Hooks and middleware
Configurable. Six callbacks: before and after agent, model and tool. Decided.

## Memory and sessions
Built in. Session with state; Memory as a cross-session store. Decided.

## Multi-agent
Built in. Sequential, Parallel and Loop agents; Workflow graphs. Guess (?).

## Tracing
Built in. OpenTelemetry spans invoke_agent, execute_tool. Decided.

## Sandboxing
Open: not in our fact sheet; look it up on the framework's pages (Sam).

## Model choice
Configurable. Several providers listed; ours is open (Sam).

## Deployment
Configurable. adk deploy cloud_run or gke. Guess (?).
`;

export const browser = {
	'modules/m11-choosing-a-harness/11-1-manual-or-framework-the-decision': [
		{ after: 'Paste it into the Check it card below.', k: 'input', title: 'Check it: a harness decision record',
			prompt: 'Paste your harness decision record: a title line, then the sections Decision, Criteria, Port test, What it hides and Exit plan.',
			validator: 'markdownSections', args: ['Decision', 'Criteria', 'Port test', 'What it hides', 'Exit plan'],
			placeholder: '# Harness decision record · <your agent>\n\n## Decision\n...',
			sample: RECORD,
			wrong: RECORD.replace(/## Exit plan[\s\S]*$/, '').replace('## Port test', '## Tests') }
	],
	'modules/m11-choosing-a-harness/11-4-google-adk-and-microsoft-agent-framework': [
		{ after: 'Paste it into the Check it card below.', k: 'input', title: 'Check it: a ten-part harness sheet',
			prompt: 'Paste your sheet for one framework: a title line, then one heading for each of the ten parts, using the exact part names.',
			validator: 'markdownSections', args: PARTS, placeholder: '# Harness sheet · <framework> · <your agent>\n\n## Loop\n...',
			sample: SHEET,
			wrong: SHEET.replace('## Hooks and middleware', '## Hooks').replace('## Sandboxing', '## Security') }
	]
};
