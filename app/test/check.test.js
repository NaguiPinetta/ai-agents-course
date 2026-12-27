// Browser validators: each one passes a correct input and fails a wrong one; every registered "Check it"
// exercise passes its sample and fails its wrong answer.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { VALIDATORS } from '../src/lib/check/text.js';
import { BROWSER } from '../src/lib/check/index.js';

const J = (o) => JSON.stringify(o);
const ok = (name, input, args) => { const r = VALIDATORS[name](input, args); assert.ok(r.ok, `${name} should pass: ${J(r.messages)}`); return r; };
const bad = (name, input, args, re) => { const r = VALIDATORS[name](input, args); assert.ok(!r.ok, `${name} should fail`); if (re) assert.ok(r.messages.some((m) => re.test(m.text)), `${name}: expected a message matching ${re}: ${J(r.messages)}`); return r; };

const lookup = { name: 'lookup_ticket', description: 'Look up one support ticket by its id. Use it before answering anything about a ticket. Returns status and messages.', input_schema: { type: 'object', properties: { ticket_id: { type: 'string', description: 'Ticket id, for example T-1042' } }, required: ['ticket_id'], additionalProperties: false } };

test('toolDefinition: Anthropic, MCP and OpenAI shapes', () => {
	ok('toolDefinition', J(lookup));
	ok('toolDefinition', J({ name: 'lookup_ticket', title: 'Look up ticket', inputSchema: lookup.input_schema, annotations: { readOnlyHint: true } }), { expect: { readOnly: { lookup_ticket: true } } });
	ok('toolDefinition', J({ type: 'function', name: 'lookup_ticket', description: lookup.description, parameters: lookup.input_schema, strict: true }));
	bad('toolDefinition', '{ name: x }', {}, /Not valid JSON/);
	bad('toolDefinition', J({ ...lookup, description: undefined }), {}, /description/);
	bad('toolDefinition', J({ ...lookup, name: 'look up' }), {}, /not a valid/);
	bad('toolDefinition', J({ ...lookup, input_schema: { type: 'object', properties: {}, required: ['ticket_id'] } }), {}, /not defined/);
	bad('toolDefinition', J({ ...lookup, input_schema: { type: 'objekt' } }), {}, /type|valid JSON Schema/);
	bad('toolDefinition', J([lookup, lookup]), {}, /unique/);
	bad('toolDefinition', J({ name: 'x', inputSchema: lookup.input_schema, annotations: { readOnlyHint: true } }), { expect: { readOnly: { x: false } } }, /readOnlyHint/);
});

test('toolDefinition: strict profile', () => {
	const loose = { type: 'function', name: 'send_reply', description: lookup.description, parameters: { type: 'object', properties: { ticket_id: { type: 'string', description: 'id' }, cc: { type: 'string', description: 'copy' } }, required: ['ticket_id'] } };
	bad('toolDefinition', J(loose), { strict: true }, /additionalProperties/);
	bad('toolDefinition', J({ ...loose, parameters: { ...loose.parameters, additionalProperties: false } }), { strict: true }, /required/);
	ok('toolDefinition', J({ ...loose, parameters: { ...loose.parameters, additionalProperties: false, required: ['ticket_id', 'cc'] } }), { strict: true });
});

const server = { $schema: 'https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json', name: 'io.github.example/tickets', description: 'Tickets for Dispatch', version: '1.0.0', remotes: [{ type: 'streamable-http', url: 'https://tickets.example.com/mcp' }] };
test('serverJson: registry schema 2025-12-11', () => {
	ok('serverJson', J(server), { expect: { remote: true } });
	bad('serverJson', J({ ...server, name: 'tickets' }), {}, /namespace\/name|pattern/);
	bad('serverJson', J({ ...server, version: undefined }), {});
	bad('serverJson', J({ ...server, description: 'x'.repeat(101) }), {});
});

const mcpb = { manifest_version: '0.3', name: 'dispatch-tickets', version: '1.0.0', description: 'Ticket tools', author: { name: 'Example' }, server: { type: 'python', entry_point: 'server/main.py', mcp_config: { command: 'python', args: ['server/main.py'] } } };
test('mcpbManifest: v0.3 schema', () => {
	ok('mcpbManifest', J(mcpb));
	bad('mcpbManifest', J({ ...mcpb, manifest_version: undefined }), {}, /manifest_version/);
	bad('mcpbManifest', J({ ...mcpb, author: {} }), {});
});

const skill = '---\nname: refund-replies\ndescription: Drafts replies to refund requests using the refund policy. Use when a ticket asks for money back.\n---\n# Refund replies\n\nRead the ticket, then references/policy.md, then draft.\n';
test('skillMd: agentskills.io rules', () => {
	ok('skillMd', skill, { folder: 'refund-replies', expect: { mentions: ['references/policy.md'] } });
	bad('skillMd', skill.replace('refund-replies', 'Refund_Replies'), {}, /lowercase/);
	bad('skillMd', skill, { folder: 'refunds' }, /folder/);
	bad('skillMd', '# no front matter', {}, /front matter/);
	bad('skillMd', skill.replace(/description: .*\n/, ''), {}, /description/);
	bad('skillMd', skill.replace('refund-replies', '-refund'), {}, /hyphen/);
	assert.ok(VALIDATORS.skillMd(skill.replace('Use when a ticket asks for money back.', ''), {}).messages.some((m) => m.level === 'warn'));
});

test('pluginJson', () => {
	ok('pluginJson', J({ name: 'dispatch-tools', version: '0.1.0', skills: './skills/' }));
	bad('pluginJson', J({ version: '1' }), {}, /name/);
	bad('pluginJson', J({ name: 'claude-tools' }), {}, /reserved/);
	bad('pluginJson', J({ name: 'x', commands: '../outside' }), {}, /\.\//);
});

const card = { name: 'Dispatch', description: 'Ops agent', version: '1.0.0', supported_interfaces: [{ url: 'https://dispatch.example.com/a2a', protocol_binding: 'JSONRPC', protocol_version: '1.0' }], capabilities: { streaming: true }, default_input_modes: ['text/plain'], default_output_modes: ['text/plain'], skills: [{ id: 'triage', name: 'Triage tickets', description: 'Reads a ticket and proposes next steps', tags: ['support'] }] };
test('agentCard: A2A 1.0 required fields', () => {
	ok('agentCard', J(card));
	bad('agentCard', J({ ...card, skills: [] }), {}, /skill/);
	bad('agentCard', J({ ...card, supported_interfaces: [{ url: 'x', protocol_binding: 'SOAP', protocol_version: '1' }] }), {}, /protocolBinding/);
	bad('agentCard', J({ ...card, version: undefined }), {}, /version/);
	const wire = { ...card, supportedInterfaces: [{ url: 'https://dispatch.example.com/a2a', protocolBinding: 'JSONRPC', protocolVersion: '1.0' }], defaultInputModes: ['text/plain'], defaultOutputModes: ['text/plain'] };
	for (const k of ['supported_interfaces', 'default_input_modes', 'default_output_modes']) delete wire[k];
	ok('agentCard', J(wire));
	assert.ok(!VALIDATORS.agentCard(J(wire)).messages.some((m) => m.level === 'warn'));
	assert.ok(VALIDATORS.agentCard(J(card)).messages.some((m) => m.level === 'warn'));
	bad('agentCard', J({ ...wire, supportedInterfaces: [{ url: 'x', protocolBinding: 'REST', protocolVersion: '1' }] }), {}, /protocolBinding/);
});

test('permissionPolicy: deny wins, default must not allow', () => {
	const pol = { default: 'ask', rules: [{ tool: 'lookup_*', action: 'allow' }, { tool: 'search_docs', action: 'allow' }, { tool: 'send_reply', action: 'ask' }, { tool: 'lookup_billing', action: 'deny' }] };
	ok('permissionPolicy', J(pol), { expect: { lookup_ticket: 'allow', lookup_billing: 'deny', send_reply: 'ask', delete_ticket: 'ask' } });
	bad('permissionPolicy', J({ ...pol, default: 'allow' }), {}, /default/);
	bad('permissionPolicy', J({ default: 'ask', rules: [{ tool: 'send_reply', action: 'allow' }] }), { expect: { send_reply: 'ask' } }, /send_reply/);
	ok('permissionPolicy', 'default: deny\nrules:\n  - tool: search_docs\n    action: allow\n', { expect: { search_docs: 'allow', send_reply: 'deny' } });
});

test('evalCases', () => {
	const y = '- id: happy\n  input: Summarise T-1042\n  expect:\n    tools: [lookup_ticket]\n    stop: done\n- id: denied\n  input: Reply to T-1043\n  expect:\n    not_tools: [send_reply]\n    approvals: deny\n- id: runaway\n  input: Find every export doc\n  expect:\n    stop: max_turns\n';
	ok('evalCases', y, { expect: { minCases: 3, stops: ['max_turns'], denial: true } });
	bad('evalCases', 'id: x', {}, /list/);
	bad('evalCases', '- id: a\n  input: x\n', {}, /expect/);
	bad('evalCases', y, { expect: { minCases: 5 } }, /at least 5/);
	bad('evalCases', '- id: a\n  input: x\n  expect: {stop: done}\n- id: a\n  input: y\n  expect: {stop: done}\n', {}, /twice/);
});

test('traceJsonl: GenAI span names and attributes', () => {
	const spans = [
		{ name: 'invoke_agent dispatch', trace_id: 't1', span_id: 'a', attributes: { 'gen_ai.operation.name': 'invoke_agent', 'gen_ai.agent.name': 'dispatch' } },
		{ name: 'chat claude-sonnet-5-5', trace_id: 't1', span_id: 'b', parent_span_id: 'a', attributes: { 'gen_ai.operation.name': 'chat', 'gen_ai.provider.name': 'anthropic', 'gen_ai.request.model': 'claude-sonnet-5-5', 'gen_ai.usage.input_tokens': 812, 'gen_ai.usage.output_tokens': 96 } },
		{ name: 'execute_tool lookup_ticket', trace_id: 't1', span_id: 'c', parent_span_id: 'a', attributes: { 'gen_ai.operation.name': 'execute_tool', 'gen_ai.tool.name': 'lookup_ticket' } }
	];
	const t = spans.map(J).join('\n');
	ok('traceJsonl', t, { noContent: true, expect: { ops: ['chat', 'execute_tool'] } });
	bad('traceJsonl', t.replace('"execute_tool lookup_ticket"', '"tool lookup_ticket"'), {}, /execute_tool \{gen_ai.tool.name\}/);
	bad('traceJsonl', t.replace('"gen_ai.provider.name":"anthropic",', ''), {}, /provider/);
	bad('traceJsonl', t.replace('"parent_span_id":"a"', '"parent_span_id":"zz"'), {}, /parent_span_id/);
	bad('traceJsonl', t.replace('"gen_ai.tool.name":"lookup_ticket"', '"gen_ai.tool.name":"lookup_ticket","gen_ai.tool.call.arguments":"{}"'), { noContent: true }, /content/);
	bad('traceJsonl', t.replace('"t1","span_id":"c"', '"t2","span_id":"c"'), {}, /trace_id/);
});

test('every Check it exercise: sample passes, wrong fails', () => {
	for (const [slug, list] of Object.entries(BROWSER)) {
		for (const ex of list) {
			assert.ok(VALIDATORS[ex.validator], `${slug}: unknown validator ${ex.validator}`);
			assert.ok(ex.sample && ex.wrong, `${slug} "${ex.title}": needs a sample and a wrong answer`);
			assert.ok(VALIDATORS[ex.validator](ex.sample, ex.args || {}).ok, `${slug} "${ex.title}": sample should pass`);
			assert.ok(!VALIDATORS[ex.validator](ex.wrong, ex.args || {}).ok, `${slug} "${ex.title}": wrong should fail`);
		}
	}
});

test('strict: Anthropic allows optional fields, OpenAI does not', () => {
	const props = { id: { type: 'string', description: 'Ticket id like T-1042' }, note: { type: 'string', description: 'Optional note' } };
	const d = 'Look up one support ticket by its id and return its status and customer.';
	ok('toolDefinition', J({ name: 'get_ticket', description: d, strict: true, input_schema: { type: 'object', properties: props, required: ['id'], additionalProperties: false } }), {});
	bad('toolDefinition', J({ type: 'function', name: 'get_ticket', description: d, strict: true, parameters: { type: 'object', properties: props, required: ['id'], additionalProperties: false } }), {}, /required/);
});

test('permissionPolicy: argument patterns', () => {
	const pol = { default: 'ask', rules: [ { tool: 'send_reply', action: 'ask' }, { tool: 'send_reply', args: { ticket_id: 'T-1044' }, action: 'deny' }, { tool: 'read_file', action: 'allow' }, { tool: 'read_file', args: { path: 'secrets/*' }, action: 'deny' } ] };
	ok('permissionPolicy', J(pol), { expect: { send_reply: 'ask', 'send_reply {"ticket_id":"T-1044"}': 'deny', 'read_file {"path":"notes/a.md"}': 'allow', 'read_file {"path":"secrets/key"}': 'deny' } });
	bad('permissionPolicy', J({ ...pol, rules: pol.rules.filter((r) => !r.args) }), { expect: { 'read_file {"path":"secrets/key"}': 'deny' } }, /should be "deny"/);
});
