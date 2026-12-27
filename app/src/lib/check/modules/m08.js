// Checks for Module 8. Format: see ../README.md.

// 8.1 · a sandbox profile for Dispatch's future run_tests tool
const PROFILE = `# Sandbox profile · run_tests

## Boundary
A container per run, started fresh from a pinned image. Code from tickets is less trusted, so a microVM is the
next step if we ever run customers' code.

## User and limits
Runs as an unprivileged user (uid 1000), all capabilities dropped, no new privileges. 1 CPU, 1 GB memory,
128 processes, 10 minutes wall clock; the whole process group is killed at the deadline.

## File system
ws/repo mounted read-only, ws/out writable, /tmp as a tmpfs. Nothing else from the host is visible.

## Network
None (--network none). Dependencies are installed into the image at build time, not at run time.

## If it fails
If the container cannot start, run_tests does not run and returns an error result that says the sandbox is
unavailable. There is no fallback to the host.
`;

// 8.3 · Dispatch's policy, tool rules only (the browser card decides on tool names; argument rules are
// checked locally with python -m check 8.3)
const POLICY = JSON.stringify({
	default: 'deny',
	rules: [
		{ tool: 'lookup_ticket', action: 'allow' },
		{ tool: 'search_docs', action: 'allow' },
		{ tool: 'read_file', action: 'allow' },
		{ tool: 'send_reply', action: 'ask' },
		{ tool: 'send_*', action: 'ask' },
		{ tool: 'delete_*', action: 'deny' }
	]
}, null, 2);
const POLICY_WRONG = JSON.stringify({
	default: 'ask',
	rules: [
		{ tool: 'lookup_ticket', action: 'allow' },
		{ tool: 'search_docs', action: 'allow' },
		{ tool: 'read_file', action: 'allow' },
		{ tool: 'send_reply', action: 'ask' },
		{ tool: 'delete_*', action: 'deny' }
	]
}, null, 2);

export const browser = {
	'modules/m08-human-in-the-loop-and-sandboxing/8-1-sandboxing-process-container-vm-and-network': [
		{ after: 'Paste it into the Check it card below.', k: 'input', title: 'Check it: a sandbox profile',
			prompt: 'Paste the sandbox profile for Dispatch\'s run_tests tool: a title line, then the sections Boundary, User and limits, File system, Network and If it fails.',
			validator: 'markdownSections', args: ['Boundary', 'User and limits', 'File system', 'Network', 'If it fails'],
			placeholder: '# Sandbox profile · run_tests\n\n## Boundary\n...',
			sample: PROFILE,
			wrong: PROFILE.replace(/## If it fails[\s\S]*$/, '') }
	],
	'modules/m08-human-in-the-loop-and-sandboxing/8-3-permissions-and-approvals': [
		{ after: 'Write a policy in the Check it card below.', k: 'input', title: 'Check it: Dispatch\'s permission policy',
			prompt: 'Write a policy (JSON) with tool rules only: lookup_ticket, search_docs and read_file run without asking; send_reply and any other send_ tool ask a person; any delete_ tool is denied; and a tool nobody listed, such as close_ticket, is denied.',
			validator: 'permissionPolicy',
			args: { expect: { lookup_ticket: 'allow', search_docs: 'allow', read_file: 'allow', send_reply: 'ask', send_invoice: 'ask', delete_ticket: 'deny', close_ticket: 'deny' } },
			placeholder: '{ "default": "...", "rules": [ { "tool": "lookup_ticket", "action": "allow" } ] }',
			sample: POLICY,
			wrong: POLICY_WRONG }
	]
};
