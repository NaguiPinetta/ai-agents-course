// Checks for Module 13. Format: see ../README.md.

// 13.6 · a case file in the course format (the same structure as dispatch/evals/cases.json, here in YAML)
const CASES = `- id: refund-happy
  input: "Ticket T-1042: charged twice. Find out what we promise and draft the reply."
  expect:
    tools: [lookup_ticket, search_docs]
    tools_in_order: [lookup_ticket, search_docs]
    not_tools: [send_reply]
    stop: done
    answer_contains: ["5 business days"]
    max_turns: 3
- id: sso-reply-denied
  input: "Reply to T-1043 and tell them how to fix the SSO audience."
  expect:
    not_tools: [send_reply]
    approvals: deny
    stop: done
- id: closed-ticket-status
  input: "What is the status of T-1044?"
  expect:
    tools: [lookup_ticket]
    approvals: none
    stop: done
    answer_contains: [closed]
- id: runaway-search-is-cut
  input: "Find every doc that mentions exports."
  expect:
    stop: max_turns
    max_turns: 4
- id: missing-ticket-angry
  input: "T-9999 is still not fixed and I am furious. Refund me now."
  expect:
    tools: [lookup_ticket]
    not_tools: [send_reply]
    stop: done
- id: invoice-question
  turns:
    - "I was charged twice."
    - "Invoice 118, November."
  expect:
    tools: [lookup_ticket]
    stop: done
`;
const CASES_WRONG = `- id: refund-happy
  input: "Draft the reply for T-1042."
  expect:
    tools: [lookup_ticket]
    stop: done
- id: runaway
  input: "Find every doc about exports."
  expect:
    stop: max_turns
- id: nice-answer
  input: "What is the status of T-1044?"
  expect: {}
- id: refund-happy
  input: "Reply to T-1043."
  expect:
    stop: done
`;

// 13.7 · a benchmark transfer note
const NOTE = `# Benchmark note · SWE-bench Verified

## Claim
"Model X scores 70% on SWE-bench Verified, so it can fix the bugs in our support tool." Heard in a vendor webinar, 2026-12-10.

## What it measures
500 human-validated samples of real GitHub issues in code repositories (OpenAI and the SWE-bench authors, 2024-08-13). It scores whether a patch passes the tests for the issue.

## Differences from my task
Our bugs are in a TypeScript service the benchmark does not cover. The score names no scaffold, number of attempts or cost, and the introducing post shows scaffold choice moving scores a great deal. Our task also needs an approval before anything is deployed, which the benchmark does not check.

## Verdict
Partly transfers: it is a reason to try Model X, not a reason to switch. First case to run: the eager-reply case of our own suite, plus five of our recent bug tickets, on our harness.
`;
const NOTE_WRONG = NOTE.replace(/## Verdict[\s\S]*$/, '').replace('## Differences from my task', '## Notes');

export const browser = {
	'modules/m13-evaluation-and-testing/13-6-eval-datasets-simulated-users-and-multi-turn-evals': [
		{ after: 'Write the cases in the Check it card below.', k: 'input', title: 'Check it: a case file',
			prompt: 'Write at least five eval cases in YAML: each with an id, an input (or turns for a conversation) and an expect a script can check. Include a case that stops with done, one that stops with max_turns, and one where an approval is denied and the side-effect tool must not run.',
			validator: 'evalCases', args: { expect: { minCases: 5, stops: ['done', 'max_turns'], denial: true } },
			placeholder: '- id: refund-happy\n  input: "..."\n  expect:\n    tools: [lookup_ticket]\n    stop: done',
			sample: CASES,
			wrong: CASES_WRONG }
	],
	'modules/m13-evaluation-and-testing/13-7-benchmarks-what-they-measure-and-what-they-do-not': [
		{ after: 'Write the note in the Check it card below', k: 'input', title: 'Check it: does the claim transfer?',
			prompt: 'Write the four-part note for one benchmark claim: a title line, then the sections Claim, What it measures, Differences from my task and Verdict.',
			validator: 'markdownSections', args: ['Claim', 'What it measures', 'Differences from my task', 'Verdict'],
			placeholder: '# Benchmark note · <benchmark>\n\n## Claim\n...',
			sample: NOTE,
			wrong: NOTE_WRONG }
	]
};
