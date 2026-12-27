# Lesson 9.6 · Harnesses for long-running agents

**Covers:** the five questions every long-running harness must answer, one published design (an initializer run, then coding runs that share a feature list and a progress file), how its parts map onto Lessons 9.1 to 9.5, the failure modes it names and the defence for each, how to read any long-run design with five questions, and when a long run needs none of this. **Does not cover:** a planner that hands work to workers ([Module 10](../m10-agent-architectures/README.md)), choosing a framework for these parts ([Module 11](../m11-choosing-a-harness/README.md)), measuring long runs ([Module 12](../m12-observability/README.md) and [Module 13](../m13-evaluation-and-testing/README.md)), or handing work off between sessions as a user, which the Working with AI agents course covers ([Lesson 13.6](https://github.com/NaguiPinetta/ai-agents-at-work-course/blob/main/course/modules/m13-parallel-and-background-work/13-6-forking-and-handing-off.md)).
**Builds on:** AI Engineering L21 (decompose, track, re-plan) and Lessons 9.1 to 9.5. This lesson puts them together and checks them against a design someone else published.

## 1 · The idea

**Five questions.** A run that outlives one context window, one process or one person's attention needs answers to five questions. Each lesson of this module is one of them.

| Question | Lesson | The answer in one line |
|---|---|---|
| Where am I? | 9.1 | a task list the harness owns, and a progress log |
| What if I am killed? | 9.2 | a checkpoint saved twice per step, and an outbox for side effects |
| When do I stop? | 9.3 | an independent done check, and iteration, budget and stall limits |
| Who starts me, and what if twice? | 9.4 | an input contract, a deduplicator, a lock and a result record |
| Who watches and who can cancel? | 9.5 | a job table, heartbeats, a cancel rule and a place to review |

<!-- diagram: the five questions as a ring around one run: task list, checkpoint and outbox, done check and limits, trigger guards, job table and review -->

**One published design.** As of December 2026, Anthropic's engineering post "Effective harnesses for long-running agents" (Justin Young, 2025-11-26) describes a harness for an agent that builds a large application over many sessions, each with a fresh context. It has two kinds of session.

The **initializer** is the first session. It sets up the environment. It writes a feature list in JSON (more than 200 entries in the post's example of a claude.ai clone), where each entry has a category, a description, the steps to test it and a `passes` field that starts false. It writes a progress file, `claude-progress.txt`. It writes `init.sh`, a script that starts the development server. And it makes an initial git commit.

Every later session is a **coding run**. It makes incremental progress on one feature and leaves a structured update behind. Each one begins the same way:

1. Run `pwd`, to know where it is.
2. Read the git log and the progress file.
3. Read the feature list and pick the highest-priority unfinished feature.
4. Start the server with `init.sh` and run a basic end-to-end test, to catch a broken state before starting new work.

One rule governs the feature list: an agent may change only the `passes` field. Removing or editing tests is called "unacceptable" in the post's prompt. The agents are told to test like a person would, with browser automation; the authors report that this found more bugs than unit tests or `curl` alone.

**Map it onto the module.** None of these parts is new to you. This is our reading, not the post's wording:

| In the post | In this module |
|---|---|
| the feature list, with `passes` as the only field the agent may edit | the task list of 9.1: the harness owns the status |
| the progress file and the git log | the progress log of 9.1, and git as a checkpoint you can revert to (9.2) |
| `init.sh` and an end-to-end test at the start of each session | a check of the starting state before new work: a resume that verifies before it continues |
| one feature per session, each in a fresh context | one item per iteration, as in the Ralph loop (9.3) |
| the first session that only sets things up | the plan made once, then read from disk |

Notice what the post's design does not need. Its side effects are edits to files under git, which an agent can revert. Dispatch's side effects are emails. That is why Dispatch needs an outbox, and the post's design can rely on git. The question to ask of any design is what its side effects are, and whether a repeat can be undone.

**The failure modes it names, and the defence for each.** The post lists five. Each maps to a part of this module:

| Failure mode named in the post | Defence in your harness |
|---|---|
| trying to one-shot the whole job, leaving half-built, undocumented work | one task per run or per iteration; the harness refuses a second task in progress (9.1) |
| a later run declares the project finished too early | an independent done check, not the agent's opinion (9.3) |
| leaving the environment broken or progress undocumented | the second checkpoint after each step, and a log line per task (9.1, 9.2) |
| marking a feature as passing without testing it end to end | status changes through a tool the harness validates, and a test the agent may not edit (9.1, 9.3) |
| time lost working out how to run the app | an `init.sh`-style script and a starting check, written once (9.6) |

OpenAI's post on harness engineering (2026-02-11) reports single Codex runs of "upwards of six hours". Runs of that length meet crashes, rot and drift, and the same five questions apply.

**Read any long-run design with five questions.** When you meet a framework, a template or a colleague's design, ask each of these and write the answer down.

1. Where is the task list, and who may change it?
2. What is saved and when, and what happens to a side effect that was in flight?
3. What decides "done", and what stops the run if it never is?
4. If the trigger fires twice, or while a run is going, what happens?
5. Who can see the run, who can cancel it, and where is the result reviewed?

A framework that answers some of these, such as saved state and resume, has answered those. The rest are still yours.

**When a long run needs none of this.** A task that fits in one window and a few minutes needs the limits of Lesson 2.5 and nothing else. Every part here has a cost: files to keep, states to test, a table to sweep. Add them in the order the questions hurt: a run that is killed and sends twice needs 9.2 first; a loop that runs all night needs 9.3's stops first.

**The runbook.** The module's tool, the [long-run runbook](../../kit/long-run-runbook.md), is one page that answers the five questions for one agent. Writing it is the Try it of this lesson.

## 2 · Why it matters

- **The questions outlast the tools.** Frameworks change names; the five questions do not. You can check a new SDK against them in an afternoon.
- **A published design is a worked example.** The same parts, a task list, a progress file, one item per session and a starting check, appear in a design from outside this course. They are not arbitrary.
- **Gaps are cheaper on paper.** A missing outbox found in a runbook review costs a paragraph. Found in production, it costs an apology.

## 3 · In Dispatch

Module 9 ends with Dispatch v7. `dispatch/progress.py` saves and loads the task list and the checkpoint atomically. `dispatch/loop_v5.py` runs a list of tasks, saves twice per step, records side effects in an outbox keyed by the call id, and resumes after a crash. The local check `9.2` is the module's check, and it kills the run after every tool call to prove the resume is safe at any point.

## 4 · Try it

The Check it card in this lesson runs in your browser; this part runs on your computer and takes about 20 minutes.

1. Run the check, then kill the loop at every point by hand. Save this as `sweep.py` in `~/dispatch` and run it:

```python
import tempfile
from pathlib import Path
from dispatch.cassette import ReplayModel
from dispatch.tools import toolbox
from dispatch.world import World
from dispatch import loop_v5

tasks = [{"id": "t1", "title": "Ticket T-1042: the customer was charged twice. Reply to them."},
         {"id": "t2", "title": "Ticket T-1043: SSO login fails. Reply to them."}]
for n in range(1, 7):
    w = World(); t = toolbox(w); m = ReplayModel("cassettes/9.2-batch.json")
    folder = Path(tempfile.mkdtemp()) / "run"
    try:
        r = loop_v5.run(m, tasks, t, lambda a, b: True, folder, crash_after=n)
        crashed = False
    except loop_v5.Crash:
        crashed, r = True, loop_v5.resume(folder, m, t, lambda a, b: True)
    print(n, "crashed" if crashed else "no crash", r.stop, [x["ticket_id"] for x in w.outbox])
```

```bash
cd ~/dispatch
python3 -m check 9.2
python3 sweep.py
```

2. Read the five questions above and answer each for Dispatch in one line.
3. Write the runbook for Dispatch's nightly ticket batch in the Check it card below, with the six headings it asks for. Use the kit page as your template.

**What you should see:** (1) `10/10 checks pass`, then six lines. Lines 1 to 5 say `crashed done ['T-1042', 'T-1043']` and line 6 says `no crash done ['T-1042', 'T-1043']`: a kill at any of the five tool calls, then a resume, and every reply sent exactly once. Now move the outbox write after the checkpoint in your own loop and run the sweep again: some lines show `'T-1042', 'T-1042'`. (2) Five one-line answers. (3) A runbook that passes the card.

## 5 · Check yourself

1. Name the five questions of a long-running harness. **Where am I, what if I am killed, when do I stop, who starts me and what if twice, and who watches and cancels.**
2. In the published initializer-and-coding-runs design, what may an agent change in the feature list? **Only the `passes` field.**
3. What does every coding run do before it starts new work? **Reads the git log and progress file, reads the feature list, starts the server, and runs a basic end-to-end test.**
4. Why does Dispatch need an outbox when that design does not? **Dispatch's side effects are emails that cannot be reverted; the design's side effects are file edits under git.**
5. When does a run need none of this? **When it fits in one window and a few minutes: then the limits of Lesson 2.5 are enough.**

## 6 · Use it at work

Fill in the whole [long-run runbook](../../kit/long-run-runbook.md) for one agent you own or will own, then ask a teammate to find the question you answered worst. Record it in section 9 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open, and put a name next to every open item. If you have no agent yet, fill it for Dispatch.

<details>

<summary>Sources and further reading</summary>

- Anthropic, Effective harnesses for long-running agents (Justin Young, 2025-11-26): https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents (initializer and coding sessions, feature list in JSON with `passes`, `claude-progress.txt`, `init.sh`, git, the start-of-session steps, the failure modes; checked 2026-12-18).
- OpenAI, Harness engineering: leveraging Codex in an agent-first world (Ryan Lopopolo, 2026-02-11): https://openai.com/index/harness-engineering/ (single Codex runs "upwards of six hours"; checked 2026-12-14).
- roadmap.sh, AI Agents roadmap: node names only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

A long-running agent is not a long chat. It is a harness that has to answer five questions.

Where am I? A task list the harness owns, and a progress log. What if I'm killed? A checkpoint saved twice per step, and an outbox for anything that left the building. When do I stop? An independent done check, with limits on iterations, money and stalls. Who starts me, and what if they start me twice? An input contract, a deduplicator, a lock, a record of the result. And who's watching, who can cancel, and where does a person review the work? A job table, heartbeats, a cancel rule, and a place to look.

[ pause ]

Those are the five lessons of this module. Now let's check them against a design someone else published.

In November 2025, Anthropic described a harness for an agent that builds a large app over many sessions, each with a fresh context. Two kinds of session. The first is an initializer. It sets everything up. A feature list in JSON, over two hundred entries in their example, each with test steps and a passes field that starts false. A progress file. A script that starts the dev server. And an initial git commit.

Every later session is a coding run. It does one feature, then leaves a structured update behind. And every one starts the same way. Check where you are. Read the git log and the progress file. Read the feature list and pick the top unfinished feature. Start the server, and run a basic end-to-end test, to catch a broken state before starting new work.

And one rule: the agent may change only the passes field. Editing the tests is called unacceptable.

[ pause ]

Look at what's in there. The feature list is a task list the harness protects. The progress file and git are the log and the checkpoint. One feature per session is Ralph's one item per loop. And the post names the failure modes: trying to do everything at once, declaring victory early, leaving a mess, and marking things as passing without testing. Each one has a defence you now know how to build.

One difference. That design's side effects are file edits under git, which you can revert. Dispatch sends emails. That's why Dispatch needs an outbox.

So when you meet any framework or template for long-running agents, ask the five questions. Whatever it doesn't answer is still your job.

And if your task fits in one window and a few minutes, you need none of this. Limits are enough. Add the parts in the order the questions hurt.

In Dispatch, the check kills your loop after every tool call, one at a time. Every reply must go out exactly once.

Then you write the one-page runbook, in the Check it card.

Next module: architectures. One agent, or a planner and workers?

</details>
