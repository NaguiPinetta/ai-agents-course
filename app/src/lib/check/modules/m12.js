// Checks for Module 12. Format: see ../README.md.

// 12.3 · a trace in the GenAI conventions, content off
const T = 'a1b2c3d4e5f60718293a4b5c6d7e8f90';
const span = (o) => JSON.stringify({ trace_id: T, kind: 'INTERNAL', ...o });
const TRACE = [
	span({ name: 'chat claude-sonnet-5-5', kind: 'CLIENT', span_id: '1111111111111111', parent_span_id: '0000000000000001',
		attributes: { 'gen_ai.operation.name': 'chat', 'gen_ai.provider.name': 'anthropic', 'gen_ai.request.model': 'claude-sonnet-5-5',
			'gen_ai.usage.input_tokens': 812, 'gen_ai.usage.output_tokens': 96 } }),
	span({ name: 'execute_tool lookup_ticket', span_id: '2222222222222222', parent_span_id: '0000000000000001',
		attributes: { 'gen_ai.operation.name': 'execute_tool', 'gen_ai.tool.name': 'lookup_ticket' } }),
	span({ name: 'invoke_agent Dispatch', span_id: '0000000000000001',
		attributes: { 'gen_ai.operation.name': 'invoke_agent', 'gen_ai.agent.name': 'Dispatch', 'gen_ai.provider.name': 'anthropic' } })
].join('\n');

// the same run, but a model span records the prompt and the tool span has the wrong name
const WRONG = TRACE
	.replace('"gen_ai.usage.output_tokens":96}', '"gen_ai.usage.output_tokens":96,"gen_ai.input.messages":[{"role":"user","content":"Refund T-1042?"}]}')
	.replace('"name":"execute_tool lookup_ticket"', '"name":"lookup_ticket"');

// 12.4 · a tool choice for a team
const CHOICE = `# Observability choice · Dispatch support team

## Need
Trace every run, keep prompts inside our network, and let a lead replay a failed run. Roughly 2,000 runs a day (guess ?).

## Options
- Langfuse, self-hosted: open-source core, takes OTLP; needs Postgres, ClickHouse, Redis and blob storage (checked 2026-12-14).
- Arize Phoenix, self-hosted: free to self-host, Elastic License 2.0, so we may not offer it as a hosted service (checked 2026-12-14).
- LangSmith: hosted tracing and evals; self-hosting is an Enterprise add-on (checked 2026-12-14).

## Decision
Start with Phoenix on one machine for the pilot. Spans come from our own tracer in the GenAI shape, so a switch is a new OTLP endpoint (decided).

## Risks
- Content capture stays off outside the pilot (decided).
- The licence limits us if we ever resell it (open, legal).

## Review date
2027-03-01, or when daily runs pass 10,000 (decided).
`;

export const browser = {
	'modules/m12-observability/12-3-opentelemetry-genai-conventions': [
		{ after: '**The span names.**', k: 'input', title: 'Check it: a trace with content off',
			prompt: 'Write a short trace as JSONL, one span per line: one invoke_agent root, a chat span and an execute_tool span, both children of the root, with no message content recorded.',
			validator: 'traceJsonl', args: { noContent: true, expect: { ops: ['invoke_agent', 'chat', 'execute_tool'] } },
			placeholder: '{"name": "invoke_agent Dispatch", "trace_id": "...", "span_id": "...", "attributes": {...}}',
			sample: TRACE, wrong: WRONG }
	],
	'modules/m12-observability/12-4-tools-langsmith-langfuse-deepeval-and-arize-phoenix': [
		{ after: '**Pick by what you must keep.**', k: 'input', title: 'Check it: your tool choice',
			prompt: 'Record the choice for your team: a title line, then the sections Need, Options, Decision, Risks and Review date.',
			validator: 'markdownSections', args: ['Need', 'Options', 'Decision', 'Risks', 'Review date'],
			placeholder: '# Observability choice · <your team>\n\n## Need\n...',
			sample: CHOICE, wrong: CHOICE.replace('## Risks', '## Notes').replace('## Review date', '## Later') }
	]
};
