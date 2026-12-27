// Checks for Module 10. Format: see ../README.md.

// 10.6 · an Agent Card for Dispatch, in the camelCase wire form the A2A spec requires. See Lesson 10.6.
const CARD = JSON.stringify({
	name: 'Dispatch',
	description: 'Reads support tickets and the team docs, and drafts replies. A person approves every reply before it is sent.',
	supportedInterfaces: [
		{ url: 'https://dispatch.example.com/a2a/v1', protocolBinding: 'JSONRPC', protocolVersion: '1.0' }
	],
	version: '0.10.0',
	capabilities: { streaming: false, pushNotifications: false },
	defaultInputModes: ['text/plain'],
	defaultOutputModes: ['text/plain'],
	skills: [
		{ id: 'triage-ticket', name: 'Triage a ticket', description: 'Reads one ticket and the matching policy, then says what the customer needs and what the team promises.', tags: ['support', 'tickets', 'triage'], examples: ['Triage ticket T-1042.'] },
		{ id: 'draft-reply', name: 'Draft a reply', description: 'Drafts a reply to a ticket for a person to approve. Sends nothing by itself.', tags: ['support', 'drafting'] }
	]
}, null, 2);
// wrong: a skill without tags, an interface with a binding that does not exist, and no output modes
const CARD_WRONG = JSON.stringify({
	name: 'Dispatch',
	description: 'Reads support tickets and drafts replies.',
	supportedInterfaces: [{ url: 'https://dispatch.example.com/a2a/v1', protocolBinding: 'REST', protocolVersion: '1.0' }],
	version: '0.10.0',
	capabilities: {},
	defaultInputModes: ['text/plain'],
	skills: [{ id: 'draft-reply', name: 'Draft a reply', description: 'Drafts a reply to a ticket for a person to approve.' }]
}, null, 2);

export const browser = {
	'modules/m10-agent-architectures/10-6-the-agent2agent-protocol': [
		{ after: 'Write Dispatch\'s card in the Check it card below.', k: 'input', title: 'Check it: an Agent Card for Dispatch',
			prompt: 'Write the Agent Card Dispatch would serve at /.well-known/agent-card.json: one JSON interface with the JSONRPC binding, text in and out, and two skills (triage a ticket, draft a reply), each with id, name, description and tags. Use the camelCase wire names shown in the lesson.',
			validator: 'agentCard',
			placeholder: '{ "name": "Dispatch", "description": "...", "supportedInterfaces": [ ... ], "skills": [ ... ] }',
			sample: CARD,
			wrong: CARD_WRONG }
	]
};
