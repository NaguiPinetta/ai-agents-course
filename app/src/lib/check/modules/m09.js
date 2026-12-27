// Checks for Module 9. Format: see ../README.md.

// 9.6 · the long-run runbook for Dispatch's nightly ticket batch
const RUNBOOK = `# Long-run runbook · Dispatch nightly ticket batch

## Task list
One task per ticket in tasks.json (id, title, status, notes); statuses pending, in_progress, done, blocked.
Only the update_task tool changes a status. Our own code in that tool refuses pending to done, two tasks in
progress and a blocked task with no note, and a test shows each refusal. progress.log is append-only. Saves are atomic (temporary file, then rename).

## Checkpoint and resume
state.json holds the task list and the checkpoint together. It is saved after each model turn (before its calls
run) and after each step. send_reply is the only side effect: its call id is recorded in outbox.json straight after
it runs, and a call whose id is there is skipped on resume. A test kills the run after every tool call and counts
the replies. Guess (?): the window between the send and the outbox write is not closed; a person checks the sent
folder for a task that is in progress after a crash.

## Loop and stops
Not a Ralph loop: one run per night, one conversation per ticket. Limits: 8 turns per ticket, 40 tickets per run,
and a budget of 5 dollars (rates dated 2026-12-18), checked before each ticket.

## Triggers
A schedule at 02:00 UTC starts the run. A ticket.created webhook queues a ticket for the next night. The event has
an id, a kind and a ticket key; an event with no id is rejected. Event ids are remembered for 48 hours. The lock key
is the ticket id with a lease of 10 minutes. If the key is busy the event is requeued, not dropped.

## Background jobs
The nightly run is a job in a table (queued, running, cancelling, succeeded, failed, cancelled). The worker sends a
heartbeat after each ticket; a job with no update for 15 minutes is resumed from state.json. Cancel is checked
between tickets. A person is told when a job fails or a task is blocked.

## Review
Replies are drafts in a review queue. A person approves each one in the morning; only then does send_reply run.
Weakest answer so far: what a person sees for a ticket that was blocked twice. Open (Dana).
`;

export const browser = {
	'modules/m09-long-running-tasks/9-6-harnesses-for-long-running-agents': [
		{ after: "Write the runbook for Dispatch's nightly ticket batch in the Check it card below", k: 'input', title: 'Check it: the long-run runbook',
			prompt: 'Paste the long-run runbook for Dispatch\'s nightly ticket batch: a title line, then the sections Task list, Checkpoint and resume, Loop and stops, Triggers, Background jobs and Review.',
			validator: 'markdownSections', args: ['Task list', 'Checkpoint and resume', 'Loop and stops', 'Triggers', 'Background jobs', 'Review'],
			placeholder: '# Long-run runbook · Dispatch\n\n## Task list\n...',
			sample: RUNBOOK,
			wrong: RUNBOOK.replace(/## Checkpoint and resume[\s\S]*?(?=## Loop and stops)/, '') }
	]
};
