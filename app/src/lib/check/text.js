// Browser-level checks, collected for the "Check it" card. Agent-file validators live in agent.js.
// Every validator returns { ok, messages: [{ level: 'error' | 'warn' | 'ok', text }] }.
import { parseDocument } from 'yaml';
import { AGENT_VALIDATORS } from './agent.js';

const result = (messages) => ({ ok: !messages.some((m) => m.level === 'error'), messages });
const err = (text) => ({ level: 'error', text });
const warn = (text) => ({ level: 'warn', text });
const good = (text) => ({ level: 'ok', text });

export function yaml(text) {
	const doc = parseDocument(text, { prettyErrors: true });
	const m = [];
	for (const e of doc.errors) m.push(err(`Line ${e.linePos?.[0]?.line ?? '?'}: ${e.message.split('\n')[0]}`));
	for (const w of doc.warnings) m.push(warn(`Line ${w.linePos?.[0]?.line ?? '?'}: ${w.message.split('\n')[0]}`));
	if (/^\t/m.test(text)) m.push(err('YAML does not allow tabs for indentation; use spaces.'));
	const r = result(m);
	r.data = m.some((x) => x.level === 'error') ? null : doc.toJS();
	if (r.ok) r.messages.unshift(good('Valid YAML.'));
	return r;
}



export function markdownSections(text, required = []) {
	const heads = [...text.matchAll(/^#{1,6}\s+(.+?)\s*#*\s*$/gm)].map((x) => x[1].toLowerCase());
	const m = [];
	if (!/^#\s+\S/m.test(text)) m.push(err('Start with a title line: "# Name".'));
	for (const r of required) m.push(heads.some((h) => h.startsWith(r.toLowerCase())) ? good(`Has "${r}".`) : err(`Missing a "${r}" section.`));
	return result(m);
}

export const VALIDATORS = { ...AGENT_VALIDATORS, yaml, markdownSections };
