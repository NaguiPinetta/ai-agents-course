# Lesson 9.1 · Task lists and progress files

**Covers:** why a run longer than one context window needs its plan and its history outside the window, a task list in JSON with four statuses, a progress log the agent writes and re-reads, the rule that the model asks for a change and the harness decides, and atomic writes. **Does not cover:** surviving a crash in the middle of a step ([Lesson 9.2](9-2-checkpoints-and-resume.md)), runs that start every iteration with a fresh context ([Lesson 9.3](9-3-ralph-loops.md)), moving big tool results into files ([Lesson 6.4](../m06-context-and-memory/6-4-tool-output-offloading-and-the-file-system-as-context.md)), or keeping a context document as a user of a coding agent, which the Working with AI agents course covers ([Lesson 4.5](https://github.com/NaguiPinetta/ai-agents-at-work-course/blob/main/course/modules/m04-sessions-context-and-cost/4-5-keep-a-context-document-current.md)).
**Builds on:** AI Engineering L21 (break a goal into tasks, track dependencies, re-plan when a step fails). There the plan lived in the conversation. Here it lives on disk, because the conversation will not last as long as the job.

## 1 · The idea

**The plan outlives the window.** Give Dispatch forty open tickets and the instruction "reply to each one". Somewhere around ticket twelve the conversation is compacted ([Lesson 6.2](../m06-context-and-memory/6-2-context-rot-and-compaction.md)), and a summary now stands where the plan was. The summary may say "done: 12", or "done: about a dozen". Nothing in it can be checked. A run that is longer than one window needs a record of where it is that does not depend on what the model remembers.

**A task list.** The record is a file the harness owns: one JSON object per task, four fields.

```json
[
 {"id": "t1", "title": "Reply to T-1042 (double charge)", "status": "done",
  "notes": "refund promised within 5 business days"},
 {"id": "t2", "title": "Reply to T-1043 (SSO login)", "status": "in_progress", "notes": ""}
]
```

`status` is one of four values. `pending`: not started. `in_progress`: being worked on now. `done`: finished, and the note says what was done. `blocked`: cannot go on, and the note says why. The list is the answer to "what is left?" at any moment, for the model, for the harness and for a person.

As of December 2026, Anthropic's engineering post "Effective harnesses for long-running agents" (2025-11-26) describes a feature list kept as JSON, with a `passes` field that starts as false. The authors chose JSON because models are less likely to overwrite it than Markdown. Use a format a program can validate, not prose.

**A progress log.** The list says what is left. It does not say what happened. A second file, the progress log, is append-only: one line per event, written by the agent at the end of each task and when it learns something.

```text
2026-12-18T09:14 t1 done: Finance confirmed the duplicate; refund promised within 5 business days
2026-12-18T09:31 t2 started. The customer's identity provider sends a different audience; the doc has the exact value
```

The log holds what the list cannot: why a choice was made, what failed and was tried again, what the next context should not repeat. The same post has the agent read this file, and the git history, at the start of every session. Keep the two apart. The list is small and strict, so the harness can check it. The log is loose text for a reader.

**The harness owns the transitions.** If the model edits the JSON file with a file tool, it can mark a task done that it never did, delete a task it finds hard, or leave the file half-written. So the model does not write the file. It calls a tool, `update_task(id, status, note)`, and the harness decides whether the move is legal. Here is that tool, with a rule table and the answers the model gets back:

```python
MOVES = {"pending": {"in_progress", "blocked"}, "in_progress": {"done", "blocked", "pending"},
         "blocked": {"pending"}, "done": set()}

def update_task(tasks, task_id, status, note=""):
    task = next((t for t in tasks if t["id"] == task_id), None)
    if task is None:
        return f"error: no task {task_id}; ids are {[t['id'] for t in tasks]}"
    if status not in MOVES[task["status"]]:
        return f"error: {task_id} is {task['status']}; it can only become {sorted(MOVES[task['status']]) or 'nothing (it is final)'}"
    if status == "in_progress" and any(t["status"] == "in_progress" for t in tasks):
        return "error: another task is in progress; finish or block it first"
    if status == "blocked" and not note:
        return f"error: say why {task_id} is blocked; add a note"
    task["status"] = status
    if note:
        task["notes"] = note
    return f"ok: {task_id} is now {status}"
```

With `t1` done, `t2` in progress and `t3` pending, four calls print the lines below: `t3` to `done`, `t3` to `in_progress`, `t2` to `done`, then `t1` to `in_progress`.

```text
error: t3 is pending; it can only become ['blocked', 'in_progress']
error: another task is in progress; finish or block it first
ok: t2 is now done
error: t1 is done; it can only become nothing (it is final)
```

These are the same kind of result as in [Lesson 3.3](../m03-agent-tools/3-3-tool-results-and-errors-that-help-the-model-recover.md): an error the model can read and act on. The rules are small on purpose. A task cannot jump from pending to done, or "done" would not mean "was started". One task in progress means a run that is cut off has one task to resume, not three. A blocked task needs a reason, so a reader knows what to unblock. The `progress.py` given in Dispatch does not enforce that rule, or "one in progress": the loop or your own code must. The Code card enforces both. Done is final, so no agent quietly reopens finished work. The model may add tasks (re-planning) but cannot rename or delete one. The Code card builds this state machine.

**Atomic writes.** The harness writes the list after every change. A process that is killed during `write_text` leaves half a file, and the next context loads garbage. The cure is old and cheap: write the new text to a temporary file in the same folder, flush it to disk, then rename it over the real file. A rename on one file system is atomic, so a reader sees the old file or the new one, never a mix.

```python
import json, os
from pathlib import Path

def save_atomically(path, data):
    path = Path(path)
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "w") as f:
        f.write(json.dumps(data, indent=1))
        f.flush()
        os.fsync(f.fileno())          # the bytes are on disk before the rename
    os.replace(tmp, path)             # atomic on one file system
```

The log is different. It only grows, one line at a time, so a crash costs at most the last line. Append to it; do not rewrite it.

**What each new context reads first.** When a run starts, or restarts after compaction, the first message holds the task list and the last lines of the log, or just the next task. Lesson 6.4 described the same trick from the Manus team (2025-07-18): an agent that rewrites its to-do list keeps its plan at the end of the context, where the model attends to it. In a harness the loop puts it there; you do not have to hope.

**Re-planning edits the list, not the history.** When a step fails and the plan has to change (AI Engineering L21), append new tasks with new ids, mark the old one blocked with the reason, and write a log line. Never rewrite a done task: the history of what was really done stays true.

## 2 · Why it matters

- **A summary is not a ledger.** "About a dozen tickets done" cannot be audited. A list with statuses can be counted, diffed and shown to a person.
- **The model proposes, the harness disposes.** Moving status changes behind a tool means no run can claim work it did not do, and every illegal move comes back as an error the model can fix.
- **Half-written state is worse than none.** One atomic save is the difference between "resume from task 13" and "the run cannot start".
- **It is the base of everything in this module.** Checkpoints, fresh-context loops, triggered runs and background jobs all read and write this one file.

## 3 · In Dispatch

Dispatch gets a new given file, `dispatch/progress.py`. It holds `TRANSITIONS` and `set_status()`, the state machine of this lesson, and two helpers that turn a conversation with `Turn` objects into plain JSON and back. In Lesson 9.2 you write the other half of the file: `save()` and `load()`, atomic, in one `state.json` that holds the task list and the checkpoint together, so the two can never disagree. This lesson has no local check of its own: the Code card is its check, and `python -m check 9.2` tests the same file.

## 4 · Try it

The Code card in this lesson runs in your browser; this part runs on your computer and takes about 10 minutes.

1. In your Dispatch copy, open `dispatch/progress.py` and read `TRANSITIONS` and `set_status()`. Compare them with the Code card's rules.
2. Make a task list for three tickets and try three illegal moves:

```bash
cd ~/dispatch
python3 -c "
from dispatch.progress import set_status
tasks = [{'id': f't{i}', 'title': f'Reply to ticket {i}', 'status': 'pending', 'notes': ''} for i in (1, 2, 3)]
set_status(tasks, 't1', 'in_progress')
for move in [('t1', 'pending'), ('t2', 'done'), ('t9', 'in_progress')]:
    try:
        set_status(tasks, *move)
        print(move, 'accepted')
    except ValueError as e:
        print(move, 'refused:', e)"
```

3. Write down your agent's four statuses in your own words, and one rule you would add (for example, a task blocked more than twice needs a person).

**What you should see:** (1) The same four statuses and the same table of moves as the card. (2) `('t1', 'pending') accepted`, because in progress may go back to pending, then `('t2', 'done') refused: task t2: pending -> done is not allowed` and `('t9', 'in_progress') refused: no task 't9'`. Note that the machine in `progress.py` enforces neither "one task at a time" nor "blocked needs a note": the loop does that when it picks the next task, and the card makes the list itself enforce both. (3) Your own rule, written as a line you could test.

## 5 · Check yourself

1. Why does the model call a tool to change a status, instead of editing the JSON file? **So the harness can refuse illegal moves and the model cannot claim work it did not do; a refusal comes back as an error it can read.**
2. What belongs in the task list, and what in the progress log? **The list holds what is left, in a strict format the harness checks; the log holds what happened and why, as loose, append-only text.**
3. Why does `in_progress` allow only one task at a time? **A run that is cut off then has exactly one task to resume.**
4. What makes a save atomic? **Writing a temporary file in the same folder, flushing it, then renaming it over the real file.**
5. A plan changes after a failed step. What happens to the finished tasks? **Nothing: they stay as they were. New tasks are appended and the failed one is marked blocked with its reason.**

## 6 · Use it at work

Take an agent you own, or will own, that can run longer than one context window. Write its task list schema (fields and statuses), who may change a status (only the harness, through a tool), and where the list and the log live. Record it in section 9 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open, and fill part 1 of the [long-run runbook](../../kit/long-run-runbook.md). If you have no agent yet, fill it for Dispatch's ticket batch.

<details>

<summary>Sources and further reading</summary>

- Anthropic, Effective harnesses for long-running agents (Justin Young, 2025-11-26): https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents (feature list in JSON with a `passes` field, chosen over Markdown because models are less likely to overwrite it; a progress file read at the start of each session; checked 2026-12-18).
- Yichao "Peak" Ji, Context Engineering for AI Agents: Lessons from Building Manus (2025-07-18): https://manus.im/blog/Context-Engineering-for-AI-Agents-Lessons-from-Building-Manus (the plan rewritten at the end of the context; checked 2026-12-18).
- roadmap.sh, AI Agents roadmap: node names only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

You give your agent forty open tickets and say: reply to each one. By ticket twelve, the conversation has been compacted. Where the plan used to be, there's now a summary. And the summary says "about a dozen done".

About a dozen. Is that twelve? Eleven? Can you check? No. A run that's longer than one context window needs a record of where it is that doesn't depend on what the model remembers.

[ pause ]

So give it a file. A task list. One JSON object per task: an id, a title, a status, and notes. The status is one of four values. Pending. In progress. Done. Blocked. That's the answer to "what's left?", for the model, for the harness, and for the person who comes to check.

Next to it, a progress log. The list says what's left. The log says what happened, and why. One line per event. Append only. Write a line when a task is done, and when you learn something the next context shouldn't have to learn again.

[ pause ]

Now the important part. Who changes the list? Not the model, directly. If the model edits the file, it can mark a task done that it never did. Or delete the hard one. Instead, the model calls a tool: update task, with an id, a status and a note. And the harness decides.

Pending can't jump straight to done: it has to be started first. Only one task in progress at a time, so a run that's cut off has exactly one thing to resume. Blocked needs a reason. Done is final. And when the model asks for something illegal, it gets an error it can read: "t3 is pending; it can only become blocked or in progress". It fixes its call, and carries on.

[ pause ]

One more thing: how you save. If the process is killed halfway through a write, you're left with half a file, and the next context loads garbage. So write the new version to a temporary file in the same folder, flush it, and rename it over the real one. A rename is atomic. A reader sees the old file or the new one, never a mix.

And when the plan changes after a failure, you add tasks. You don't rewrite the finished ones. History stays true.

In Dispatch, there's a new file, progress dot py, with the state machine from this lesson. In the next lesson you add saving and loading, and kill the run in the middle on purpose.

Your turn: the Code card builds the task list that refuses illegal moves.

</details>
