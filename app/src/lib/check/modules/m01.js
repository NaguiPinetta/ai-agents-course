// Checks for Module 1. Format: see ../README.md.
const sample = JSON.stringify({
	type: 'function', name: 'set_priority', strict: true,
	description: 'Set the priority of one support ticket. Use it after reading the ticket, once you know its impact on the customer. Returns the new priority.',
	parameters: {
		type: 'object', additionalProperties: false, required: ['ticket_id', 'priority', 'reason'],
		properties: {
			ticket_id: { type: 'string', description: 'Ticket id, for example T-1042' },
			priority: { type: 'string', enum: ['low', 'normal', 'high', 'urgent'], description: 'The new priority' },
			reason: { type: ['string', 'null'], description: 'One sentence on why, or null if it is obvious' }
		}
	}
}, null, 2);

const wrong = JSON.stringify({
	type: 'function', name: 'set_priority', strict: true,
	description: 'Set the priority of one support ticket. Use it after reading the ticket, once you know its impact on the customer. Returns the new priority.',
	parameters: {
		type: 'object', required: ['ticket_id', 'priority'],
		properties: {
			ticket_id: { type: 'string', description: 'Ticket id, for example T-1042' },
			priority: { type: 'string', enum: ['low', 'normal', 'high', 'urgent'], description: 'The new priority' },
			reason: { type: 'string', description: 'Optional: one sentence on why' }
		}
	}
}, null, 2);

export const browser = {
	'modules/m01-llm-basics-from-the-loops-seat/1-4-structured-outputs-and-output-limits': [
		{ after: '**Strict tools.**', k: 'input', title: 'Check it: a strict tool',
			prompt: 'Write the set_priority tool for OpenAI strict mode (Responses API shape). It takes ticket_id, priority (low, normal, high or urgent) and an optional one-sentence reason.',
			validator: 'toolDefinition',
			args: { strict: true, expect: { names: ['set_priority'], required: { set_priority: ['ticket_id', 'priority', 'reason'] } } },
			placeholder: '{ "type": "function", "name": "set_priority", "strict": true, ... }',
			sample, wrong }
	]
};
