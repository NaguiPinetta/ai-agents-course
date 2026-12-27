# Lesson 9.4 · Scheduled and triggered runs

**Covers:** the three ways a run starts without a person (a schedule, a webhook, a queue event), the input contract of a triggered run, deduplicating events by id, a lock so two runs never work on the same thing, and the record a run leaves behind. **Does not cover:** a job a person starts and watches ([Lesson 9.5](9-5-background-agents.md)), approvals for what the run does ([Lesson 8.3](../m08-human-in-the-loop-and-sandboxing/8-3-permissions-and-approvals.md)), untrusted text inside an event ([Lesson 14.1](../m14-security-and-ethics/14-1-prompt-injection-and-jailbreaks-in-agents.md)), or scheduling a coding agent as a user, which the Working with AI agents course covers ([Lesson 13.5](https://github.com/NaguiPinetta/ai-agents-at-work-course/blob/main/course/modules/m13-parallel-and-background-work/13-5-loops-and-scheduled-tasks.md) and [Lesson 14.1](https://github.com/NaguiPinetta/ai-agents-at-work-course/blob/main/course/modules/m14-ci-cd-and-code-review/14-1-headless-and-non-interactive-mode.md)).
**Builds on:** AI Engineering L24 (a loop with limits, an approval gate and a trace). Until now a person started every run. Here a clock, an HTTP request or a message does, and nobody is watching.

## 1 · The idea

**Three ways to start.** A run with no person at the keyboard begins in one of three ways. A **schedule** starts it at a time: every weekday at 08:00, triage the tickets that came in overnight. A **webhook** is an HTTP request from another system: the ticket tool says "T-1045 was created". A **queue event** is a message on a queue that a worker picks up. All three have the same shape: something outside decides when, and hands the run a small piece of input.

**They all go wrong the same way.** Two sources show it, as of December 2026. Kubernetes' CronJob docs say a Job is created approximately once per scheduled time, that two Jobs might be created or none, and that the Jobs you define should therefore be idempotent. Its `concurrencyPolicy` is `Allow` by default (runs may overlap), or `Forbid` (no concurrent runs), or `Replace`. A run that misses its start deadline is skipped. GitHub's webhook docs tell a receiver to answer with a 2xx within 10 seconds, and their example returns 202 at once and processes the payload later; a slower answer counts as a failed delivery, and deliveries can be redelivered. So any trigger can start your run **twice**, **late**, or **while the last one is still going**, and your design has to say what happens then.

**The input contract.** A run started by a trigger gets an event. Decide its shape, and refuse anything that does not fit:

```json
{"id": "evt-91", "kind": "ticket.created", "key": "T-1045", "payload": {"customer": "Rivera Labs"}}
```

`id` is the sender's unique id for this event, and without it you cannot deduplicate, so a missing id is a rejection. `kind` is one of the kinds this agent handles. `key` names the thing the run works on (a ticket, a repository, a customer), and it is what the lock uses. `payload` is validated like a tool's arguments ([Lesson 3.2](../m03-agent-tools/3-2-input-and-output-schemas-and-strict-mode.md)). A tiny parser, run for real:

```python
def parse_event(raw):
    e = json.loads(raw)
    for field in ("id", "kind", "key"):
        if not isinstance(e.get(field), str) or not e[field]:
            raise ValueError(f"event needs a non-empty string {field!r}")
    if e["kind"] not in ("ticket.created", "ticket.reopened"):
        raise ValueError(f"unknown kind {e['kind']!r}")
    return {"id": e["id"], "kind": e["kind"], "key": e["key"], "payload": e.get("payload", {})}
```

```text
rejected: event needs a non-empty string 'id'
rejected: unknown kind 'ticket.deleted'
```

Treat the payload as untrusted. A ticket's text was typed by a customer. Pass the run identifiers and let it read the content through its own tools, where the policy of Module 8 applies. Do not paste the text into the task title, or into the system prompt.

**Two guards in front of every run.** The first guard is a **deduplicator**: a table of event ids already handled, each kept for a time (a TTL) longer than the sender keeps retrying, then forgotten so the table cannot grow for ever. The second is a **lock**: one run at a time per key. A lock needs a **lease**, an expiry time, because a run that crashes cannot release anything, and a lock held for ever stops the ticket from ever being handled again. Only the owner may release a lock, so a slow run whose lease ran out cannot free the lock a newer run holds.

The order of the steps is the design:

```python
def handle(event, dedup, lock, run, owner="w1"):
    if dedup.seen(event["id"]):
        return "duplicate"                     # handled already: drop it
    if not lock.acquire(event["key"], owner):
        return "busy"                          # someone is on this ticket: do not mark it; requeue it
    try:
        run(event["payload"])
    except Exception:
        lock.release(event["key"], owner)
        return "failed"                        # do not mark: a retry must be able to run
    dedup.mark(event["id"])                    # only now is the event "handled"
    lock.release(event["key"], owner)
    return "done"
```

Another run holds T-1045, then it finishes and the event is redelivered, then the sender sends it a third time:

```text
busy
done
duplicate
```

The event id is marked only after a successful run. Mark it earlier, and a "busy" or a failed run would swallow the event for good, so the retry gets dropped as a duplicate. A sender does not redeliver an event you already acknowledged: requeue a busy event yourself, or answer with a non-2xx status so the sender retries. The Code card builds this.

**What this does not cover.** An in-memory table only protects one process; several workers need a shared store with an atomic "set if absent". The lease must be longer than the run's time limit ([Lesson 2.5](../m02-the-agentic-loop-by-hand/2-5-limits-as-code-steps-tokens-money-and-time.md)), or two runs can overlap anyway. And dedup stops the same event from running twice; it does not stop the same effect, so a side-effecting tool still needs the outbox of [Lesson 9.2](9-2-checkpoints-and-resume.md).

**Schedules add their own questions.** What if the machine was down at 08:00: run the missed one, or skip it as Kubernetes does after a missed deadline? Write the answer down. State the time zone, and use UTC in the config. Decide that "nothing to do" is a normal result, not an error. If the previous scheduled run is still going when the next one is due, the lock decides: skip, wait, or replace.

**What a run reports back.** Nobody is watching, so the run writes down what happened. One small record per run:

```json
{"event_id": "evt-91", "run_id": "run-2026-12-18-0800", "status": "done", "stop": "done",
 "summary": "Replied to T-1045; refund promised within 5 business days", "turns": 6, "cost_usd": 0.31,
 "trace": "runs/run-2026-12-18-0800/trace.jsonl"}
```

Send failures and blocked tasks to a person, and let successes be a log line. Also watch for the run that never happened: a schedule that leaves no record by the time it should have is an alert of its own. A scheduled agent that quietly stops running looks exactly like a quiet day.

## 2 · Why it matters

- **At-least-once is the norm.** Senders retry, schedulers duplicate, queues redeliver. A run that cannot take the same event twice is a bug waiting for a busy day.
- **Overlap is how two agents fight.** Two runs on one ticket can send two different replies. A lock per key is cheaper than the apology.
- **The input is a trust boundary.** A trigger lets other systems, and through them other people, start your agent. What they send is data, never instructions.
- **The record is the interface.** With no screen to watch, the result record and the alert on its absence are how anyone knows the agent works.

## 3 · In Dispatch

Dispatch has no trigger yet, so this lesson changes no Dispatch file and has no local check; its Code card is the check. The pieces are the ones you already have: the `state.json` of Lesson 9.2 is a run's state, and `resume()` is how a worker that picks the same event up again continues instead of restarting. In the Try it you sketch the event contract and the record for Dispatch's ticket batch.

## 4 · Try it

The Code card in this lesson runs in your browser; this part runs on your computer and takes about 10 minutes.

1. In your Dispatch copy, write `docs/triggers.md` with three headings: Event, Guards, Record.
2. Under Event, write the JSON for a `ticket.created` event, and the three things `parse_event` refuses.
3. Under Guards, write the TTL for event ids (longer than the sender retries), the lease for the lock (longer than the run's deadline), and the answer to "what if the same key arrives while a run is going": drop, wait or queue.
4. Under Record, write the record above with Dispatch's own fields, and the one condition that makes a person get a message.

**What you should see:** (1) a file with three headings. (2) A JSON event with a sender id, a kind, a key and a small payload, and a refusal list that includes a missing id. (3) Two numbers with units, and one word for the busy case. (4) A record with a status and a stop reason, and a rule such as "any status other than done".

## 5 · Check yourself

1. Name two ways a scheduler or a webhook sender can start a run that you did not intend. **It can start it twice (a duplicate or retry), late, or while the previous run is still going.**
2. Why must an event with no id be rejected? **Without an id there is no way to recognise a duplicate.**
3. Why is the event id marked only after a successful run? **A busy or failed run marked early would make the redelivered event look like a duplicate and be dropped.**
4. Why does a lock need a lease, and who may release it? **A crashed run cannot release; the lease runs out so the key is not stuck. Only the current owner may release.**
5. What does a scheduled agent need so a silent failure is noticed? **A record per run, and an alert when the expected record does not appear.**

## 6 · Use it at work

For an agent you own or will own that a trigger can start, write its event contract, the TTL and lease with their units, the busy rule, and the record it leaves, and say who is told when. Record it in section 9 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open, and fill part 4 of the [long-run runbook](../../kit/long-run-runbook.md). If you have no agent yet, fill it for Dispatch triggered by a new ticket.

<details>

<summary>Sources and further reading</summary>

- Kubernetes, CronJob: https://kubernetes.io/docs/concepts/workloads/controllers/cron-jobs/ (approximately once per schedule, two or no Jobs possible, Jobs should be idempotent, `concurrencyPolicy` Allow, Forbid and Replace, skipped when a start deadline is missed; checked 2026-12-18).
- GitHub, Handling webhook deliveries: https://docs.github.com/en/webhooks/using-webhooks/handling-webhook-deliveries (respond 2xx within 10 seconds, return 202 and process later, deliveries can be redelivered; checked 2026-12-18).
- roadmap.sh, AI Agents roadmap: node names only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

So far a person started every run. Now a clock starts it, or a web request, or a message on a queue. Nobody is watching. What changes?

Three kinds of start. A schedule: every weekday at eight, triage the overnight tickets. A webhook: another system says "ticket 1045 was created". A queue event: a message a worker picks up. And all three go wrong in the same three ways. They can start your run twice. They can start it late. Or they can start it while the last one is still going.

[ pause ]

That's not my opinion. Kubernetes says its cron jobs are created approximately once per schedule, that two might be created or none, and that your jobs should be idempotent. GitHub tells webhook receivers to answer within ten seconds, so a receiver acknowledges fast and works later, and deliveries can be redelivered. So: assume the same event arrives more than once.

First, an input contract. An event has an id from the sender, a kind, a key naming the thing you work on, and a payload. No id? Reject it. You can't recognise a duplicate without one. Unknown kind? Reject it. And treat the payload as untrusted: a ticket's text was typed by a customer. Pass identifiers, and let the run read the content through its own tools, where your policy applies.

[ pause ]

Then two guards in front of every run. The deduplicator remembers event ids for a while, long enough to cover the sender's retries, then forgets. The lock allows one run per key. And the lock has a lease, an expiry, because a crashed run can't release anything. Only the owner can release it.

The order matters. Is it a duplicate? Drop it. Is the key locked? Say busy, and don't mark the event. Run it. If it fails, release the lock, and don't mark the event. Only after a success do you mark the id as handled. Mark it earlier, and the redelivery you're relying on gets thrown away as a duplicate.

[ pause ]

Last, what the run reports. Nobody's watching, so each run writes a record: the event id, the status, the stop reason, a one-line summary, the cost, and a link to the trace. Failures go to a person. And watch for the run that never happened. A schedule that quietly stops looks exactly like a quiet day.

In the Code card, you build the deduplicator and the lock, and the handler that puts them in order.

Next: background agents, where a person starts the job and walks away.

</details>
