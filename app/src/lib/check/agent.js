// Browser-level checks for agent files: tool definitions, MCP manifests, skills, plugins, Agent Cards,
// permission policies, eval cases and traces. Pure functions: text in, { ok, messages } out.
// Facts behind every rule are in docs/facts/ (checked 2026-12-14); each rule names its source in a comment.
import Ajv2020 from 'ajv/dist/2020.js';
import Ajv7 from 'ajv';
import { parse as parseYaml } from 'yaml';
import serverSchema from './schemas/mcp-server.schema.json' with { type: 'json' };
import mcpbSchema from './schemas/mcpb-manifest-v0.3.schema.json' with { type: 'json' };

const result = (messages) => ({ ok: !messages.some((m) => m.level === 'error'), messages });
const err = (text) => ({ level: 'error', text });
const warn = (text) => ({ level: 'warn', text });
const good = (text) => ({ level: 'ok', text });
const wordCount = (s) => (String(s || '').match(/\S+/g) || []).length;

function json(text, msgs) {
	try { return JSON.parse(text); }
	catch (e) { msgs.push(err(`Not valid JSON: ${e.message.replace(/^JSON\.parse: /, '')}`)); return undefined; }
}

// Ajv draft 2020-12 (default dialect for MCP tool schemas since 2026-07-28) and draft-07 (registry and MCPB
// schemas). One Ajv instance cannot mix 2020-12 with older drafts, so there are two.
const ajv2020 = new Ajv2020({ strict: false, allErrors: true });
const ajv7 = new Ajv7({ strict: false, allErrors: true, validateFormats: false });
const validateServer = ajv7.compile(serverSchema);
const validateMcpb = ajv7.compile(mcpbSchema);
const ajvErrors = (errors, limit = 6) =>
	(errors || []).slice(0, limit).map((e) => err(`${e.instancePath || '(top level)'} ${e.message}${e.params?.additionalProperty ? `: ${e.params.additionalProperty}` : ''}${e.params?.missingProperty ? '' : ''}`));

// ---------- tool definitions ----------
// Shapes: Anthropic Messages { name, description, input_schema }, MCP { name, inputSchema, outputSchema?,
// annotations? }, OpenAI Responses { type: 'function', name, description, parameters, strict? }.
const NAME = { anthropic: /^[a-zA-Z0-9_-]{1,128}$/, mcp: /^[A-Za-z0-9_.-]{1,128}$/, openai: /^[a-zA-Z0-9_-]{1,128}$/ }; // OpenAI length limit not verified (docs/facts); 128 matches the other shapes
const ANNOTATIONS = ['title', 'readOnlyHint', 'destructiveHint', 'idempotentHint', 'openWorldHint'];
const UNSUPPORTED_STRICT = ['allOf', 'not', 'if', 'then', 'else', 'dependentRequired', 'dependentSchemas'];

function shapeOf(t) {
	if (t.type === 'function' || 'parameters' in t) return 'openai';
	if ('inputSchema' in t) return 'mcp';
	return 'anthropic';
}
function schemaOf(t, shape) { return shape === 'openai' ? t.parameters : shape === 'mcp' ? t.inputSchema : t.input_schema; }

function walkObjects(schema, path, fn) {
	if (!schema || typeof schema !== 'object') return;
	if (schema.type === 'object' || schema.properties) fn(schema, path);
	for (const [k, v] of Object.entries(schema.properties || {})) walkObjects(v, `${path}.${k}`, fn);
	if (schema.items) walkObjects(schema.items, `${path}[]`, fn);
	for (const key of ['anyOf', 'oneOf']) (schema[key] || []).forEach((s, i) => walkObjects(s, `${path}|${i}`, fn));
	for (const [k, v] of Object.entries(schema.$defs || {})) walkObjects(v, `#/$defs/${k}`, fn);
}

function strictProblems(schema, shape) {
	const out = [];
	if (schema.type !== 'object') out.push('the top level must be an object');
	walkObjects(schema, 'input', (o, path) => {
		if (o.additionalProperties !== false) out.push(`${path}: set "additionalProperties": false`);
		const props = Object.keys(o.properties || {});
		const req = new Set(o.required || []);
		const missing = props.filter((p) => !req.has(p));
		// OpenAI strict mode needs every field in "required"; Anthropic strict tools allow optional fields (docs/facts m01-extra).
		if (missing.length && shape === 'openai') out.push(`${path}: every field must be in "required" (optional fields allow null instead): ${missing.join(', ')}`);
	});
	const seen = new Set();
	(function scan(s) {
		if (!s || typeof s !== 'object') return;
		for (const k of Object.keys(s)) { if (UNSUPPORTED_STRICT.includes(k)) seen.add(k); scan(s[k]); }
	})(schema);
	if (seen.size) out.push(`strict mode does not support: ${[...seen].join(', ')}`);
	return out;
}

function oneTool(t, i, opts, msgs) {
	const at = opts.many ? `Tool ${i + 1}${t && t.name ? ` (${t.name})` : ''}: ` : '';
	if (!t || typeof t !== 'object' || Array.isArray(t)) { msgs.push(err(`${at}a tool definition is a JSON object.`)); return; }
	const shape = opts.shape || shapeOf(t);
	if (!t.name) msgs.push(err(`${at}"name" is required.`));
	else if (!NAME[shape].test(t.name)) msgs.push(err(`${at}"${t.name}" is not a valid ${shape} tool name (letters, digits, _ and -${shape === 'mcp' ? ' and .' : ''}, at most 128 characters).`));
	const d = t.description;
	if (!d) msgs.push(shape === 'mcp' ? warn(`${at}add a "description": it is optional in MCP, but it is how the model decides when to call the tool.`) : err(`${at}"description" is required: the model reads it to decide when to call the tool.`));
	else if (wordCount(d) < 12) msgs.push(warn(`${at}the description is very short (${wordCount(d)} words). Say what the tool does, when to use it (and when not), and what it returns.`));
	const schema = schemaOf(t, shape);
	const key = shape === 'openai' ? 'parameters' : shape === 'mcp' ? 'inputSchema' : 'input_schema';
	if (!schema) { msgs.push(err(`${at}"${key}" is required (a JSON Schema for the arguments).`)); return; }
	if (schema.type !== 'object') msgs.push(err(`${at}"${key}" must have "type": "object" at the top level.`));
	try { ajv2020.compile(schema); }
	catch (e) { msgs.push(err(`${at}"${key}" is not a valid JSON Schema: ${e.message}`)); return; }
	walkObjects(schema, key, (o, path) => {
		const props = o.properties || {};
		for (const r of o.required || []) if (!(r in props)) msgs.push(err(`${at}${path}: "${r}" is required but not defined in "properties".`));
		for (const [p, s] of Object.entries(props)) if (s && typeof s === 'object' && !s.description && !s.enum && !s.$ref) msgs.push(warn(`${at}${path}.${p} has no description. The model fills arguments better when each one says what it means and its format.`));
	});
	if (shape === 'mcp') {
		if (t.outputSchema) { try { ajv2020.compile(t.outputSchema); } catch (e) { msgs.push(err(`${at}"outputSchema" is not a valid JSON Schema: ${e.message}`)); } }
		for (const k of Object.keys(t.annotations || {})) if (!ANNOTATIONS.includes(k)) msgs.push(warn(`${at}unknown annotation "${k}" (known: ${ANNOTATIONS.join(', ')}).`));
	}
	const strict = opts.strict || (shape === 'openai' && t.strict === true) || (shape === 'anthropic' && t.strict === true);
	if (strict) for (const p of strictProblems(schema, shape)) msgs.push(err(`${at}strict: ${p}`));
	if (opts.expect?.required) {
		const req = new Set(schema.required || []);
		for (const r of opts.expect.required[t.name] || []) if (!req.has(r)) msgs.push(err(`${at}"${r}" should be a required argument.`));
	}
	if (opts.expect?.readOnly && shape === 'mcp') {
		const ro = opts.expect.readOnly[t.name];
		if (ro !== undefined && (t.annotations?.readOnlyHint === true) !== ro) msgs.push(err(`${at}${ro ? 'this tool only reads: set annotations.readOnlyHint to true' : 'this tool changes things: it must not claim readOnlyHint'}.`));
	}
}

/** One tool or an array of tools. opts: { shape?, strict?, expect: { names?, required?: {tool: [args]}, readOnly?: {tool: bool} } } */
export function toolDefinition(text, opts = {}) {
	const msgs = [];
	const v = json(text, msgs);
	if (v === undefined) return result(msgs);
	const tools = Array.isArray(v) ? v : Array.isArray(v?.tools) ? v.tools : [v];
	const many = tools.length > 1;
	tools.forEach((t, i) => oneTool(t, i, { ...opts, many }, msgs));
	const names = tools.map((t) => t?.name).filter(Boolean);
	const dup = names.filter((n, i) => names.indexOf(n) !== i);
	if (dup.length) msgs.push(err(`Tool names must be unique: ${[...new Set(dup)].join(', ')}.`));
	for (const n of opts.expect?.names || []) if (!names.includes(n)) msgs.push(err(`Expected a tool named "${n}".`));
	if (!msgs.some((m) => m.level === 'error')) msgs.push(good(`${tools.length} tool definition${many ? 's' : ''} valid${opts.strict ? ' in strict mode' : ''}.`));
	return result(msgs);
}

// ---------- MCP registry server.json (schema 2025-12-11, draft-07, vendored) ----------
export function serverJson(text, opts = {}) {
	const msgs = [];
	const v = json(text, msgs);
	if (v === undefined) return result(msgs);
	if (!validateServer(v)) msgs.push(...ajvErrors(validateServer.errors));
	if (v && typeof v === 'object') {
		if (v.name && !/^[a-zA-Z0-9.-]+\/[a-zA-Z0-9._-]+$/.test(v.name)) msgs.push(err('"name" must look like namespace/name, for example io.github.your-org/tickets.'));
		if (!v.packages?.length && !v.remotes?.length) msgs.push(warn('No "packages" and no "remotes": clients will not know how to run or reach this server.'));
		if (opts.expect?.remote && !v.remotes?.some((r) => r.type === 'streamable-http')) msgs.push(err('Expected a remote with "type": "streamable-http".'));
		if (v.remotes?.some((r) => r.type === 'sse')) msgs.push(warn('The HTTP+SSE transport is deprecated; offer streamable-http.'));
	}
	if (!msgs.some((m) => m.level === 'error')) msgs.push(good('server.json matches the registry schema (2025-12-11).'));
	return result(msgs);
}

// ---------- MCPB desktop bundle manifest.json (schema v0.3, draft-07, vendored) ----------
export function mcpbManifest(text) {
	const msgs = [];
	const v = json(text, msgs);
	if (v === undefined) return result(msgs);
	if (v && typeof v === 'object' && !('manifest_version' in v)) msgs.push(err('"manifest_version" is required (the current version is "0.3").'));
	if (!validateMcpb(v)) msgs.push(...ajvErrors(validateMcpb.errors));
	if (!msgs.some((m) => m.level === 'error')) msgs.push(good('manifest.json matches the MCPB v0.3 schema.'));
	return result(msgs);
}

// ---------- SKILL.md (agentskills.io specification) ----------
const SKILL_FIELDS = ['name', 'description', 'license', 'compatibility', 'metadata', 'allowed-tools'];
export function skillMd(text, opts = {}) {
	const msgs = [];
	const fm = String(text).match(/^---\r?\n([\s\S]*?)\r?\n---\r?\n?([\s\S]*)$/);
	if (!fm) return result([err('SKILL.md must start with YAML front matter between two "---" lines.')]);
	let meta;
	try { meta = parseYaml(fm[1]) || {}; } catch (e) { return result([err(`The front matter is not valid YAML: ${e.message.split('\n')[0]}`)]); }
	if (typeof meta !== 'object' || Array.isArray(meta)) return result([err('The front matter must be a set of key: value fields.')]);
	const name = meta.name;
	if (!name) msgs.push(err('"name" is required.'));
	else {
		const n = String(name);
		if (n.length > 64) msgs.push(err(`"name" is ${n.length} characters; the limit is 64.`));
		if (!/^[a-z0-9-]+$/.test(n)) msgs.push(err('"name" may use only lowercase letters, digits and hyphens.'));
		if (/^-|-$/.test(n) || n.includes('--')) msgs.push(err('"name" must not start or end with a hyphen, or contain "--".'));
		if (opts.folder && n !== opts.folder) msgs.push(err(`"name" must match the skill's folder name ("${opts.folder}").`));
	}
	const d = meta.description;
	if (!d) msgs.push(err('"description" is required: it is the only part the agent sees before it decides to load the skill.'));
	else {
		if (String(d).length > 1024) msgs.push(err(`"description" is ${String(d).length} characters; the limit is 1024.`));
		if (!/\b(use|when|whenever|if)\b/i.test(d)) msgs.push(warn('The description says what the skill is, but not when to use it. Add "Use when …" so the agent knows when to load it.'));
	}
	if (meta.compatibility && String(meta.compatibility).length > 500) msgs.push(err('"compatibility" is limited to 500 characters.'));
	if (meta.metadata && (typeof meta.metadata !== 'object' || Array.isArray(meta.metadata))) msgs.push(err('"metadata" must be a map of keys to values.'));
	for (const k of Object.keys(meta)) if (!SKILL_FIELDS.includes(k)) msgs.push(warn(`"${k}" is not a field in the Agent Skills specification; clients may ignore it.`));
	const body = fm[2].trim();
	if (!body) msgs.push(err('The body (after the front matter) is empty: write the instructions the agent follows.'));
	else if (wordCount(body) > 3800) msgs.push(warn(`The body is about ${Math.round(wordCount(body) * 1.3)} tokens; keep it under about 5000 and move detail into references/ files.`));
	for (const m of opts.expect?.mentions || []) if (!body.includes(m)) msgs.push(err(`The body should point to ${m}.`));
	if (!msgs.some((m) => m.level === 'error')) msgs.push(good('SKILL.md follows the Agent Skills specification.'));
	return result(msgs);
}

// ---------- Claude Code plugin manifest (.claude-plugin/plugin.json) ----------
export function pluginJson(text) {
	const msgs = [];
	const v = json(text, msgs);
	if (v === undefined) return result(msgs);
	if (!v || typeof v !== 'object' || Array.isArray(v)) return result([err('plugin.json is a JSON object.')]);
	if (!v.name) msgs.push(err('"name" is the one required key.'));
	else {
		if (!/^[a-z0-9]+(-[a-z0-9]+)*$/.test(v.name)) msgs.push(err('"name" should be kebab-case: lowercase words joined by hyphens, with no spaces, "@", ":" or slashes.'));
		if (/^(claude|anthropic)-/.test(v.name)) msgs.push(err('Names starting with "claude-" or "anthropic-" are reserved.'));
	}
	for (const k of ['commands', 'agents', 'skills', 'hooks', 'mcpServers', 'lspServers', 'outputStyles']) {
		const val = v[k];
		const paths = typeof val === 'string' ? [val] : Array.isArray(val) ? val.filter((x) => typeof x === 'string') : [];
		for (const p of paths) if (!p.startsWith('./') || p.includes('..')) msgs.push(err(`"${k}": path "${p}" must start with ./ and stay inside the plugin.`));
	}
	if (!msgs.some((m) => m.level === 'error')) msgs.push(good('plugin.json is valid.'));
	return result(msgs);
}

// ---------- A2A Agent Card (/.well-known/agent-card.json, A2A 1.0) ----------
// The spec's JSON wire form is camelCase; the proto spells the same fields in snake_case. Both are accepted.
const camel = (k) => k.replace(/_([a-z])/g, (_, c) => c.toUpperCase());
const camelKeys = (v) => (Array.isArray(v) ? v.map(camelKeys) : v && typeof v === 'object' ? Object.fromEntries(Object.entries(v).map(([k, x]) => [camel(k), camelKeys(x)])) : v);
const CARD_REQ = ['name', 'description', 'supportedInterfaces', 'version', 'capabilities', 'defaultInputModes', 'defaultOutputModes', 'skills'];
export function agentCard(text) {
	const msgs = [];
	const raw = json(text, msgs);
	if (raw === undefined) return result(msgs);
	if (!raw || typeof raw !== 'object' || Array.isArray(raw)) return result([err('An Agent Card is a JSON object.')]);
	const v = camelKeys(raw);
	for (const k of CARD_REQ) if (!(k in v)) msgs.push(err(`"${k}" is required.`));
	for (const [i, it] of (Array.isArray(v.supportedInterfaces) ? v.supportedInterfaces : []).entries()) {
		for (const k of ['url', 'protocolBinding', 'protocolVersion']) if (!it?.[k]) msgs.push(err(`supportedInterfaces[${i}] needs "${k}".`));
		if (it?.protocolBinding && !['JSONRPC', 'GRPC', 'HTTP+JSON'].includes(it.protocolBinding)) msgs.push(err(`supportedInterfaces[${i}]: protocolBinding is one of JSONRPC, GRPC, HTTP+JSON.`));
	}
	if ('skills' in v && (!Array.isArray(v.skills) || !v.skills.length)) msgs.push(err('"skills" lists at least one skill.'));
	for (const [i, s] of (Array.isArray(v.skills) ? v.skills : []).entries()) for (const k of ['id', 'name', 'description', 'tags']) if (!s?.[k]) msgs.push(err(`skills[${i}] needs "${k}".`));
	if (Object.keys(raw).some((k) => k.includes('_'))) msgs.push(warn('Snake_case names are the proto spelling. JSON on the wire uses camelCase (supportedInterfaces, defaultInputModes).'));
	if (!msgs.some((m) => m.level === 'error')) msgs.push(good('Agent Card has every required field.'));
	return result(msgs);
}

// ---------- Dispatch permission policy (course format, Module 8) ----------
// { "default": "ask" | "deny", "rules": [ { "tool": "name or prefix*", "action": "allow" | "ask" | "deny" } ] }
// Evaluation order taught in Lesson 8.3: deny rules first, then ask, then allow, then the default.
const glob = (pat, v) => new RegExp('^' + String(pat).replace(/[.+^${}()|[\]\\]/g, '\\$&').replace(/\*/g, '.*').replace(/\?/g, '.') + '$').test(String(v));
/** deny > ask > allow > default. A rule matches the tool name (glob) and, if it has "args", every listed argument (glob on its string value). */
export function decide(policy, tool, args = {}) {
	const match = (r) => glob(r.tool, tool) && Object.entries(r.args || {}).every(([k, pat]) => k in (args || {}) && glob(pat, args[k]));
	const hit = (a) => (policy.rules || []).some((r) => r.action === a && match(r));
	return hit('deny') ? 'deny' : hit('ask') ? 'ask' : hit('allow') ? 'allow' : policy.default;
}
export function permissionPolicy(text, opts = {}) {
	const msgs = [];
	let v;
	try { v = /^\s*[{[]/.test(text) ? JSON.parse(text) : parseYaml(text); } catch (e) { return result([err(`Could not read the policy: ${e.message.split('\n')[0]}`)]); }
	if (!v || typeof v !== 'object') return result([err('A policy has "default" and "rules".')]);
	if (!['ask', 'deny'].includes(v.default)) msgs.push(err('"default" must be "ask" or "deny": a tool nobody listed must never run unasked.'));
	if (!Array.isArray(v.rules)) msgs.push(err('"rules" is a list.'));
	for (const [i, r] of (v.rules || []).entries()) {
		if (!r?.tool) msgs.push(err(`rules[${i}] needs "tool".`));
		if (!['allow', 'ask', 'deny'].includes(r?.action)) msgs.push(err(`rules[${i}]: "action" is allow, ask or deny.`));
		if (r?.args !== undefined && (typeof r.args !== 'object' || Array.isArray(r.args) || r.args === null)) msgs.push(err(`rules[${i}]: "args" maps argument names to patterns.`));
	}
	if (!msgs.some((m) => m.level === 'error')) {
		// expect keys: "tool" or "tool {json args}", e.g. 'send_reply {"ticket_id":"T-1044"}'
		for (const [key, want] of Object.entries(opts.expect || {})) {
			const sp = key.indexOf(' ');
			const tool = sp < 0 ? key : key.slice(0, sp);
			const args = sp < 0 ? {} : JSON.parse(key.slice(sp + 1));
			const got = decide(v, tool, args);
			if (got !== want) msgs.push(err(`${key}: the policy says "${got}", it should be "${want}".`));
		}
	}
	if (!msgs.some((m) => m.level === 'error')) msgs.push(good('The policy is valid and decides every listed tool as expected.'));
	return result(msgs);
}

// ---------- eval cases (course format, Module 13) ----------
// - id: refund-denied
//   input: "Refund order A-1002"
//   expect: { tools: [lookup_order], not_tools: [issue_refund], stop: done, answer_contains: [...] }
const EXPECT_KEYS = ['tools', 'tools_in_order', 'not_tools', 'stop', 'answer_contains', 'max_turns', 'approvals'];
export function evalCases(text, opts = {}) {
	const msgs = [];
	let v;
	try { v = parseYaml(text); } catch (e) { return result([err(`Not valid YAML: ${e.message.split('\n')[0]}`)]); }
	if (!Array.isArray(v)) return result([err('The file is a YAML list of cases (each starts with "- id:").')]);
	const ids = new Set();
	v.forEach((c, i) => {
		const at = `Case ${i + 1}${c?.id ? ` (${c.id})` : ''}`;
		if (!c?.id) msgs.push(err(`${at}: needs an "id".`));
		else if (ids.has(c.id)) msgs.push(err(`${at}: the id is used twice.`));
		else ids.add(c.id);
		if (!c?.input && !c?.turns) msgs.push(err(`${at}: needs an "input" (or "turns" for a multi-turn case).`));
		if (!c?.expect || typeof c.expect !== 'object') { msgs.push(err(`${at}: needs "expect" with at least one condition a script can check.`)); return; }
		const keys = Object.keys(c.expect);
		for (const k of keys) if (!EXPECT_KEYS.includes(k)) msgs.push(warn(`${at}: "${k}" is not a condition the runner knows (${EXPECT_KEYS.join(', ')}).`));
		if (!keys.some((k) => EXPECT_KEYS.includes(k))) msgs.push(err(`${at}: "expect" has no checkable condition.`));
	});
	const stops = v.map((c) => c?.expect?.stop).filter(Boolean);
	if (opts.expect?.minCases && v.length < opts.expect.minCases) msgs.push(err(`Write at least ${opts.expect.minCases} cases.`));
	for (const s of opts.expect?.stops || []) if (!stops.includes(s)) msgs.push(err(`Add a case whose expected stop is "${s}".`));
	if (opts.expect?.denial && !v.some((c) => c?.expect?.not_tools?.length || c?.expect?.approvals === 'deny')) msgs.push(err('Add a case where an approval is denied and the side-effect tool must not run.'));
	if (!msgs.some((m) => m.level === 'error')) msgs.push(good(`${v.length} eval cases, each with a checkable condition.`));
	return result(msgs);
}

// ---------- trace JSONL (OpenTelemetry GenAI semantic conventions, status Development) ----------
// One span per line: { name, kind, trace_id, span_id, parent_span_id?, attributes: { ... } }
const OPS = ['chat', 'generate_content', 'text_completion', 'embeddings', 'execute_tool', 'invoke_agent', 'create_agent', 'invoke_workflow'];
export function traceJsonl(text, opts = {}) {
	const msgs = [];
	const spans = [];
	String(text).split('\n').forEach((line, i) => {
		if (!line.trim()) return;
		try { spans.push(JSON.parse(line)); } catch { msgs.push(err(`Line ${i + 1} is not valid JSON.`)); }
	});
	if (!spans.length && !msgs.length) msgs.push(err('No spans: write one JSON object per line.'));
	const ids = new Set(spans.map((s) => s.span_id));
	const traces = new Set(spans.map((s) => s.trace_id));
	if (traces.size > 1) msgs.push(err('All spans of one run share one trace_id.'));
	let roots = 0;
	spans.forEach((s, i) => {
		const at = `Span ${i + 1}${s.name ? ` "${s.name}"` : ''}`;
		const a = s.attributes || {};
		for (const k of ['name', 'trace_id', 'span_id']) if (!s[k]) msgs.push(err(`${at}: needs "${k}".`));
		if (!s.parent_span_id) roots++;
		else if (!ids.has(s.parent_span_id)) msgs.push(err(`${at}: parent_span_id points to no span in this trace.`));
		const op = a['gen_ai.operation.name'];
		if (!op) { msgs.push(err(`${at}: "gen_ai.operation.name" is required.`)); return; }
		if (!OPS.includes(op)) msgs.push(warn(`${at}: "${op}" is not a well-known gen_ai.operation.name.`));
		if (op === 'execute_tool') {
			if (!a['gen_ai.tool.name']) msgs.push(err(`${at}: tool spans need "gen_ai.tool.name".`));
			else if (s.name !== `execute_tool ${a['gen_ai.tool.name']}`) msgs.push(err(`${at}: a tool span is named "execute_tool {gen_ai.tool.name}".`));
		} else if (['chat', 'generate_content', 'text_completion', 'embeddings'].includes(op)) {
			if (!a['gen_ai.provider.name']) msgs.push(err(`${at}: model-call spans need "gen_ai.provider.name".`));
			const model = a['gen_ai.request.model'];
			if (s.name !== (model ? `${op} ${model}` : op)) msgs.push(err(`${at}: a model-call span is named "{gen_ai.operation.name} {gen_ai.request.model}".`));
			for (const k of ['gen_ai.usage.input_tokens', 'gen_ai.usage.output_tokens']) if (k in a && !Number.isInteger(a[k])) msgs.push(err(`${at}: "${k}" is a whole number.`));
		} else if (op === 'invoke_agent' && a['gen_ai.agent.name'] && s.name !== `invoke_agent ${a['gen_ai.agent.name']}`) msgs.push(err(`${at}: an agent span is named "invoke_agent {gen_ai.agent.name}".`));
		if (opts.noContent && Object.keys(a).some((k) => /^gen_ai\.(input|output)\.messages$|^gen_ai\.system_instructions$|^gen_ai\.tool\.call\.(arguments|result)$/.test(k))) msgs.push(err(`${at}: message content is recorded, but content capture should be off by default.`));
	});
	if (spans.length && roots !== 1) msgs.push(err(`A run has exactly one root span (found ${roots}).`));
	const opsSeen = spans.map((s) => s.attributes?.['gen_ai.operation.name']);
	for (const o of opts.expect?.ops || []) if (!opsSeen.includes(o)) msgs.push(err(`Expected at least one "${o}" span.`));
	if (!msgs.some((m) => m.level === 'error')) msgs.push(good(`${spans.length} spans in one tree, named and attributed by the GenAI conventions.`));
	return result(msgs);
}

export const AGENT_VALIDATORS = { toolDefinition, serverJson, mcpbManifest, skillMd, pluginJson, agentCard, permissionPolicy, evalCases, traceJsonl };
