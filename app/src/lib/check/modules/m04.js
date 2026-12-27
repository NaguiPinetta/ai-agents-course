// Checks for Module 4. Format: see ../README.md.
const J = (v) => JSON.stringify(v, null, 2);

// 4.2 · two MCP tool definitions with honest annotations
const lookup = {
	name: 'lookup_ticket', title: 'Look up a ticket',
	description: 'Look up one support ticket by its id. Use it before answering anything about a ticket. Returns the status, subject, customer and messages.',
	inputSchema: { type: 'object', additionalProperties: false, required: ['ticket_id'],
		properties: { ticket_id: { type: 'string', description: 'Ticket id, for example T-1042' } } },
	annotations: { readOnlyHint: true, openWorldHint: false }
};
const close = {
	name: 'close_ticket', title: 'Close a ticket',
	description: 'Close one support ticket once the customer confirmed the fix. Closing twice is harmless. Returns the new status.',
	inputSchema: { type: 'object', additionalProperties: false, required: ['ticket_id', 'reason'],
		properties: { ticket_id: { type: 'string', description: 'Ticket id, for example T-1044' },
			reason: { type: 'string', description: 'One sentence the team will see in the ticket history' } } },
	annotations: { readOnlyHint: false, destructiveHint: false, idempotentHint: true, openWorldHint: false }
};
const toolsSample = J([lookup, close]);
const toolsWrong = J([lookup, { ...close, annotations: { readOnlyHint: true, idempotentHint: true } }]);

// 4.4 · registry server.json (schema 2025-12-11): a PyPI package for stdio and a remote for Streamable HTTP
const server = {
	$schema: 'https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json',
	name: 'io.github.your-org/dispatch-tickets',
	title: 'Dispatch tickets',
	description: 'Read-only access to support tickets and the team docs.',
	repository: { url: 'https://github.com/your-org/dispatch-tickets', source: 'github' },
	version: '0.4.0',
	packages: [{ registryType: 'pypi', identifier: 'dispatch-tickets', version: '0.4.0', transport: { type: 'stdio' } }],
	remotes: [{ type: 'streamable-http', url: 'https://tickets.example.com/mcp' }]
};
const serverSample = J(server);
const serverWrong = J({ ...server, name: 'dispatch-tickets', description: 'Dispatch tickets: a read-only MCP server that gives an agent the support tickets and the internal docs of the team.' });

// 4.4 · MCPB manifest (v0.3) for the stdio server
const manifest = {
	manifest_version: '0.3',
	name: 'dispatch-tickets',
	display_name: 'Dispatch tickets',
	version: '0.4.0',
	description: 'Read-only access to support tickets and the team docs.',
	author: { name: 'Your Team' },
	server: {
		type: 'python',
		entry_point: 'dispatch/mcp_server.py',
		mcp_config: { command: 'python3', args: ['-m', 'dispatch.mcp_server'], env: { PYTHONPATH: '${__dirname}' } }
	},
	tools: [{ name: 'lookup_ticket', description: 'Look up one support ticket by its id.' },
		{ name: 'search_docs', description: 'Search the team docs by keywords.' }],
	compatibility: { platforms: ['darwin', 'linux', 'win32'], runtimes: { python: '>=3.12' } }
};
const manifestSample = J(manifest);
const manifestWrong = J({ ...manifest, server: { type: 'python', mcp_config: { command: 'python3', args: ['dispatch/mcp_server.py'] } } });

export const browser = {
	'modules/m04-mcp-in-depth/4-2-server-primitives-client-features-and-multi-round-trip-requests': [
		{ after: '**Tools, with hints.**', k: 'input', title: 'Check it: two MCP tools with honest annotations',
			prompt: 'Write the MCP tool definitions (an array) for lookup_ticket (reads one ticket) and close_ticket (closes a ticket; takes ticket_id and a reason). Give each the annotations that tell the truth about it.',
			validator: 'toolDefinition',
			args: { shape: 'mcp', expect: { names: ['lookup_ticket', 'close_ticket'], required: { close_ticket: ['ticket_id', 'reason'] }, readOnly: { lookup_ticket: true, close_ticket: false } } },
			placeholder: '[\n  { "name": "lookup_ticket", "description": "...", "inputSchema": { ... }, "annotations": { ... } },\n  ...\n]',
			sample: toolsSample, wrong: toolsWrong }
	],
	'modules/m04-mcp-in-depth/4-4-creating-mcp-servers-local-desktop-bundles-and-remote-servers': [
		{ after: '**Local: a desktop bundle.**', k: 'input', title: 'Check it: an MCPB manifest',
			prompt: 'Write the manifest.json (MCPB v0.3) that bundles your Dispatch ticket server: a python server started with python3 -m dispatch.mcp_server, and the two tools it offers.',
			validator: 'mcpbManifest', args: {},
			placeholder: '{ "manifest_version": "0.3", "name": "dispatch-tickets", ... }',
			sample: manifestSample, wrong: manifestWrong },
		{ after: '**Remote: a server.json for the registry.**', k: 'input', title: 'Check it: a server.json',
			prompt: 'Write the server.json that lists your ticket server in an MCP registry: a PyPI package run over stdio, and a remote reached over Streamable HTTP.',
			validator: 'serverJson', args: { expect: { remote: true } },
			placeholder: '{ "$schema": "https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json", "name": "io.github.<you>/...", ... }',
			sample: serverSample, wrong: serverWrong }
	]
};
