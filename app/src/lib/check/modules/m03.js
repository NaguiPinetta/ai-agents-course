// Checks for Module 3. Format: see ../README.md.
const J = (v) => JSON.stringify(v, null, 2);

// 3.1: a new tool in the Anthropic shape
const FIND = {
	name: 'find_tickets',
	description: 'Find support tickets for one customer by the company name, newest first. Use it when the user names a customer but gives no ticket id; when you already have an id, use lookup_ticket instead. Returns up to ten lines, each with a ticket id, its status and its subject.',
	input_schema: {
		type: 'object',
		properties: {
			customer: { type: 'string', description: 'The company name as the customer writes it, for example Rivera Labs' },
			status: { type: 'string', enum: ['open', 'pending', 'closed'], description: 'Only tickets with this status; leave it out for all' }
		},
		required: ['customer'],
		additionalProperties: false
	}
};

// 3.2: update_ticket for OpenAI strict mode (optional note becomes a required, nullable field)
const UPDATE_STRICT = {
	type: 'function',
	name: 'update_ticket',
	strict: true,
	description: 'Change the status of one ticket and optionally add an internal note the customer never sees. Use pending when the team waits on someone, closed when the problem is solved. A person approves every change.',
	parameters: {
		type: 'object',
		properties: {
			ticket_id: { type: 'string', description: 'The ticket id, for example T-1042' },
			status: { type: 'string', enum: ['open', 'pending', 'closed'], description: 'The new status' },
			note: { type: ['string', 'null'], description: 'One or two sentences on why, or null' }
		},
		required: ['ticket_id', 'status', 'note'],
		additionalProperties: false
	}
};

// 3.2: an MCP tool with an output schema
const STATUS_MCP = {
	name: 'get_ticket_status',
	title: 'Ticket status',
	description: 'Return the status of one ticket and when it last changed, as structured data. Use it when you only need the status, not the messages; use lookup_ticket for the full ticket.',
	inputSchema: {
		type: 'object',
		properties: { ticket_id: { type: 'string', description: 'The ticket id, for example T-1042' } },
		required: ['ticket_id'],
		additionalProperties: false
	},
	outputSchema: {
		type: 'object',
		properties: {
			ticket_id: { type: 'string' },
			status: { type: 'string', enum: ['open', 'pending', 'closed'] },
			changed_at: { type: 'string', description: 'ISO 8601 time of the last status change' }
		},
		required: ['ticket_id', 'status', 'changed_at'],
		additionalProperties: false
	},
	annotations: { readOnlyHint: true }
};

// 3.5: lookup_ticket in the OpenAI Responses shape
const LOOKUP_OPENAI = {
	type: 'function',
	name: 'lookup_ticket',
	strict: true,
	description: 'Read one support ticket by its id: status, subject, customer, messages and internal notes. Use it before you answer, reply to or update a ticket. Ticket ids look like T-1042.',
	parameters: {
		type: 'object',
		properties: { ticket_id: { type: 'string', description: 'The ticket id exactly as written, for example T-1042' } },
		required: ['ticket_id'],
		additionalProperties: false
	}
};

// 3.6: three tools for one agent, as an MCP server would list them
const RESEARCH = [
	{
		name: 'web_search',
		description: 'Search the public web and return up to five results, each with a title, URL and a short extract. Use it for facts that change, such as a vendor status page; never send customer names or ticket text in the query.',
		inputSchema: { type: 'object', properties: { query: { type: 'string', description: 'A few keywords, no customer data' } }, required: ['query'], additionalProperties: false },
		annotations: { readOnlyHint: true, openWorldHint: true }
	},
	{
		name: 'query_tickets_db',
		description: 'Run one read-only SQL SELECT on the tickets database (tables tickets and messages) and return at most 50 rows as CSV. Use it for counts and lists across many tickets; use lookup_ticket for one ticket.',
		inputSchema: { type: 'object', properties: { sql: { type: 'string', description: 'One SELECT statement; no semicolons' } }, required: ['sql'], additionalProperties: false },
		annotations: { readOnlyHint: true, openWorldHint: false }
	},
	{
		name: 'create_refund_request',
		description: 'Open a refund request for Finance on one ticket. It does not move money: Finance reviews every request. Use it only after the policy in search_docs says the case qualifies. A person approves each call.',
		inputSchema: {
			type: 'object',
			properties: {
				ticket_id: { type: 'string', description: 'The ticket id, for example T-1042' },
				amount_cents: { type: 'integer', description: 'The amount in cents, from the invoice' }
			},
			required: ['ticket_id', 'amount_cents'],
			additionalProperties: false
		},
		annotations: { readOnlyHint: false, destructiveHint: false, idempotentHint: false, openWorldHint: false }
	}
];

const variant = (o, f) => { const c = JSON.parse(JSON.stringify(o)); f(c); return J(c); };

export const browser = {
	'modules/m03-agent-tools/3-1-tool-definition-names-and-descriptions-written-for-a-model': [
		{ after: '**The finished definition.**', k: 'input', title: 'Check it: a tool written for a model',
			prompt: 'Write find_tickets in the Anthropic shape: it finds tickets by customer name, with an optional status filter. Describe what it does, when to use it and when not, and what it returns.',
			validator: 'toolDefinition', args: { shape: 'anthropic', expect: { names: ['find_tickets'], required: { find_tickets: ['customer'] } } },
			placeholder: '{ "name": "find_tickets", "description": "...", "input_schema": { ... } }',
			sample: J(FIND),
			wrong: variant(FIND, (t) => { t.input_schema.required = ['customer_name']; }) }
	],
	'modules/m03-agent-tools/3-2-input-and-output-schemas-and-strict-mode': [
		{ after: '**Strict mode, briefly.**', k: 'input', title: 'Check it: update_ticket in OpenAI strict mode',
			prompt: 'Write update_ticket for the OpenAI Responses API with "strict": true: ticket_id and status (open, pending or closed) are required; note is optional.',
			validator: 'toolDefinition', args: { strict: true, expect: { names: ['update_ticket'], required: { update_ticket: ['ticket_id', 'status'] } } },
			placeholder: '{ "type": "function", "name": "update_ticket", "strict": true, ... }',
			sample: J(UPDATE_STRICT),
			wrong: variant(UPDATE_STRICT, (t) => { t.parameters.required = ['ticket_id', 'status']; t.parameters.properties.note.type = 'string'; }) },
		{ after: '**Output schemas.**', k: 'input', title: 'Check it: an MCP tool with an output schema',
			prompt: 'Write get_ticket_status as an MCP tool: an inputSchema with ticket_id, an outputSchema for ticket_id, status and changed_at, and the annotation that says it only reads.',
			validator: 'toolDefinition', args: { shape: 'mcp', expect: { names: ['get_ticket_status'], readOnly: { get_ticket_status: true } } },
			placeholder: '{ "name": "get_ticket_status", "inputSchema": { ... }, "outputSchema": { ... } }',
			sample: J(STATUS_MCP),
			wrong: variant(STATUS_MCP, (t) => { delete t.annotations; }) }
	],
	'modules/m03-agent-tools/3-5-function-calling-across-providers-and-parallel-tool-calls': [
		{ after: '**One tool, three shapes.**', k: 'input', title: 'Check it: lookup_ticket for the OpenAI Responses API',
			prompt: 'Take Dispatch\'s lookup_ticket (Anthropic shape) and write it for the OpenAI Responses API, in strict mode.',
			validator: 'toolDefinition', args: { strict: true, expect: { names: ['lookup_ticket'], required: { lookup_ticket: ['ticket_id'] } } },
			placeholder: '{ "type": "function", "name": "lookup_ticket", ... }',
			sample: J(LOOKUP_OPENAI),
			wrong: variant(LOOKUP_OPENAI, (t) => { t.input_schema = t.parameters; delete t.parameters; }) }
	],
	'modules/m03-agent-tools/3-6-tools-i-web-search-api-requests-and-database-queries': [
		{ after: '**Read-only by default.**', k: 'input', title: 'Check it: say which tools only read',
			prompt: 'List web_search, query_tickets_db and create_refund_request as MCP tools (a JSON array). Mark the two that only read with readOnlyHint, and make sure the one that writes does not claim it.',
			validator: 'toolDefinition', args: { shape: 'mcp', expect: { names: ['web_search', 'query_tickets_db', 'create_refund_request'], readOnly: { web_search: true, query_tickets_db: true, create_refund_request: false } } },
			placeholder: '[ { "name": "web_search", "inputSchema": { ... }, "annotations": { ... } }, ... ]',
			sample: J(RESEARCH),
			wrong: variant(RESEARCH, (ts) => { ts[2].annotations.readOnlyHint = true; }) }
	]
};
