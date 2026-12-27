# Lesson 9.3 · Ralph loops

**Covers:** the Ralph pattern (the same prompt, a fresh context on every iteration, the state on disk), what each iteration reads and writes, the outer loop that decides when to stop, when the pattern works, when it burns money, and the stop conditions it does not come with. **Does not cover:** keeping one long run alive with compaction ([Lesson 6.2](../m06-context-and-memory/6-2-context-rot-and-compaction.md)), the task list and progress log it reads ([Lesson 9.1](9-1-task-lists-and-progress-files.md)), verification inside one run ([Lesson 7.2](../m07-loop-control/7-2-feedback-loops-and-verification.md)), a doom loop inside one run ([Lesson 7.5](../m07-loop-control/7-5-control-flow-budgets-circuit-breakers-and-doom-loops.md)), or scheduling loops as a user of a coding agent, which the Working with AI agents course covers ([Lesson 13.5](https://github.com/NaguiPinetta/ai-agents-at-work-course/blob/main/course/modules/m13-parallel-and-background-work/13-5-loops-and-scheduled-tasks.md)).
**Builds on:** AI Engineering L21 (decompose a goal, re-plan when a step fails). In a Ralph loop the agent re-plans from the files at the start of every iteration, because it remembers nothing else.

## 1 · The idea

**The shortest agent harness.** In a post dated 2025-07-14, Geoffrey Huntley describes a technique he calls Ralph. At its core it is a shell loop: `while :; do cat PROMPT.md | claude-code ; done`. The same prompt file goes to a coding agent, which works and exits, and the loop starts it again. There is no memory between runs: every iteration begins with an empty context window.

That is the opposite of Lesson 6.2, where you kept one run alive by compacting its context. A Ralph loop never lets the context grow: it ends the run and starts a new one. The cost is that all knowledge must be on disk. The gain is that context rot never builds up, and every iteration is as sharp as the first.

**Three things live on disk.** The loop works because each fresh run can find out where it is:

- **The spec**: what "done" means, written once, read every time.
- **The progress file**: which tasks are done and which are next. This is Lesson 9.1's task list and log.
- **The tests**: a check that tells the run, and the loop, whether the work is right.

Huntley's rules for the prompt are short. One item per loop: if a run drifts, narrow it. Let the agent choose the most important item. Put what a later run needs into the code, the tests and the notes, because "future loops will not have the reasoning in their context window". Here is the idea as a prompt for Dispatch (the course's own wording):

```text
Read SPEC.md and tasks.json.
Pick the first task with status pending. Do only that task.
Run the check for it. If it fails, fix the code; never edit the check.
When the check passes: mark the task done in tasks.json with a note,
add one line to progress.log, and stop.
```

**Backpressure is the other half.** Huntley's word for what pushes back on bad work is backpressure: tests for each unit changed, type checkers and static analysers, and a fast feedback cycle. Without it, each fresh run is free to leave placeholder code and call it finished. With it, a run that did poor work is told so by something that is not the model.

**The driver is outside the agent.** Huntley's bash loop has no stop condition: it runs until the to-do list is exhausted or it goes off track. A harness cannot accept that, so the loop becomes a small program that starts a run, then asks an independent check whether the work is done. Here is the core, with a stub agent that completes the first pending task in a file. The Code card builds the full driver, with a budget and a done check before the first run.

```python
def ralph(run_once, is_done, max_iterations=10, stall_limit=3):
    stalls, prev = 0, None
    for i in range(1, max_iterations + 1):
        r = run_once(i)                       # one fresh agent run
        if is_done():                         # the check decides, not the agent
            return "done", i
        stalls = stalls + 1 if r["fingerprint"] == prev else 0
        prev = r["fingerprint"]
        if stalls >= stall_limit:             # nothing on disk changed, three runs in a row
            return "stalled", i
    return "max_iterations", max_iterations
```

With four tasks and a stub agent that does one per run, then with a stub that gets stuck from run 3, it returns `('done', 4)` and `('stalled', 5)`. The **fingerprint** is a hash of the files that matter, here the task list.

**When it works.** Ralph fits work with a clear spec, a cheap and trustworthy check, and progress that shows up on disk. Huntley says it is best for bootstrapping greenfield projects, and that he would not use it on an existing codebase. Tasks must be small enough to finish in one context. A task that takes two contexts is never finished, only restarted.

**When it burns money.** Each of these turns the loop into a meter:

- **A vague spec.** The loop cannot converge on something nobody defined.
- **No real check.** The run "passes" by editing the test, or leaving a stub. Anthropic's harness post (2025-11-26) lists the same failure: features marked as passing without end-to-end testing.
- **A task bigger than one context.** Every run spends its first third re-reading and re-discovering.
- **Flaky checks.** A test that fails at random looks like no progress.
- **Re-reading everything.** Huntley calls re-reading the specs every loop wasteful. It is the price of the design.

Here is what a loop costs, with example rates of $2 and $10 per million input and output tokens (not any provider's price). One run that reads 80,000 tokens and writes 6,000 costs $0.22. Fifty runs cost $11.00; a loop left overnight on a stuck task, 200 runs, costs $44.00. Nobody notices $0.22.

**Stop conditions you write down.** Every Ralph driver needs all of these, each with its own stop reason, as in Lesson 2.5 and Lesson 7.5:

| Stop | Fires when | Reason it exists |
|---|---|---|
| `done` | the independent check passes | the only stop you want |
| `max_iterations` | N runs have happened | a number of runs you chose in advance |
| `budget` | spent money is at or over the limit, checked before a run starts | a run is never started once the money is gone |
| `stalled` | the fingerprint is unchanged for N runs | the loop is spinning |
| `blocked` task | one task was attempted N times and is not done | a person has to look; mark it blocked ([Lesson 9.1](9-1-task-lists-and-progress-files.md)) |

When the codebase breaks, Huntley chooses between `git reset --hard` and a restart, or a rescue prompt, and often regenerates the to-do list. A harness should make that a written choice too: what state the loop may reset to, and who decides.

**Side effects need more care here, not less.** Each iteration is a new process, so the outbox of [Lesson 9.2](9-2-checkpoints-and-resume.md) matters, and so does the policy of [Lesson 8.3](../m08-human-in-the-loop-and-sandboxing/8-3-permissions-and-approvals.md). A loop that can send email with no person in front of it is the worst case: it sends again on every iteration that thinks it is not done. Run Ralph where the output is files in a sandbox ([Lesson 8.2](../m08-human-in-the-loop-and-sandboxing/8-2-the-file-system-as-a-workspace.md)) and let a person review the result.

## 2 · Why it matters

- **It trades memory for freshness.** A loop that restarts has no rot and no summary that forgot a decision. What it needs is files worth reading.
- **Its cost is a number you can bound.** Iterations times the cost of one run; the stops make that a decision, not a surprise.
- **The check is the product.** In a Ralph loop the tests set the quality of the result. A weak check does not make a loop slow; it makes it confidently wrong.
- **It shows the shape of a harness.** The agent is one component. The driver, the files and the checks are the rest.

## 3 · In Dispatch

This lesson changes no Dispatch file and has no local check; its Code card is the check. The task list and `state.json` of Lessons 9.1 and 9.2 are the state on disk, and `python -m check 9.2` is a cheap, offline done check. In the Try it below you write the prompt and run a driver with a stub agent against a task file.

## 4 · Try it

The Code card in this lesson runs in your browser; this part runs on your computer and takes about 15 minutes.

1. In a new folder, write `PROMPT.md` for the Dispatch batch: five lines, one task per run, never edit the check, mark done and stop.
2. Save the driver above as `ralph.py`, add a stub agent that marks the first pending task in a `tasks.json` of four tasks done (returning `{"fingerprint": <hash of the file>}`), and a done check that reads the same file.
3. Run it. Then make the stub stop changing the file from its third run and run it again.
4. Write the five stop conditions for your own agent with a number for each.

**What you should see:** (1) A prompt that names the files, the one-task rule and the check. (2) and (3) `('done', 4)` for the first run, then `('stalled', 5)`: the stuck stub cost three runs that changed nothing. (4) A table like the one above, with your numbers.

## 5 · Check yourself

1. What does a Ralph loop reset on every iteration, and what does it keep? **It resets the context window; it keeps the spec, the progress file and the tests on disk.**
2. Why must the done check be independent of the agent? **The agent can say it is finished when it is not; a test or validator run by the harness is not the model's opinion.**
3. Name two situations where Ralph burns money. **A vague spec or a task bigger than one context; also a weak check, a flaky check, or re-reading everything each run.**
4. What does the `stalled` stop watch, and why check the budget before a run starts? **A fingerprint of the files that matter, unchanged for N runs; a run that starts over budget has already cost the money.**
5. Why is a loop that can send email unattended the worst case? **Every iteration that thinks it is not done can send again; there is no person and no outbox in front of it.**

## 6 · Use it at work

For a task at work with a clear spec and a cheap check, write the Ralph setup on paper: the prompt, the three files, the done check, and the five stops with numbers. If the check is weak, say what you would add before running a loop on it. Record it in section 9 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open, and fill part 3 of the [long-run runbook](../../kit/long-run-runbook.md). If you have no agent yet, fill it for Dispatch's ticket batch.

<details>

<summary>Sources and further reading</summary>

- Geoffrey Huntley, Ralph Wiggum as a "software engineer" (2025-07-14): https://ghuntley.com/ralph/ (the bash loop, one item per loop, fresh context, backpressure, best for greenfield, no built-in stop; checked 2026-12-18).
- Anthropic, Effective harnesses for long-running agents (2025-11-26): https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents (features marked passing without end-to-end testing; checked 2026-12-18).
- roadmap.sh, AI Agents roadmap: node names only.

All text and examples in this lesson are original. The rates in the cost example are examples, not prices.

</details>

<details>

<summary>Video script</summary>

Here is an agent harness in one line. While true, send the same prompt file to a coding agent. That's it. In July 2025, Geoffrey Huntley called it Ralph. The agent works, exits, and the loop starts it again, with an empty context window.

Think about what that means. In the compaction lesson, you kept one run alive for hours by summarising its history. Ralph does the opposite. It ends the run, and starts a fresh one. No context rot. No summary that forgot a decision. Every iteration is as sharp as the first.

[ pause ]

The price is that everything has to be on disk. Three things. The spec: what done means. The progress file: what's done, what's next. And the tests: is it right? Each run reads them, picks one item, does it, runs the check, updates the progress file, and stops.

Huntley's advice is short. One item per loop. Put what later runs need into the code and the tests, because they won't have your reasoning. And backpressure: tests, type checkers, a feedback cycle that turns fast. Something that isn't the model has to tell a run it did poor work.

[ pause ]

Now the part the bash one-liner doesn't have: a way to stop. It runs until the to-do list is empty or it goes off the rails. So your harness wraps it in a driver. Start a run. Then run an independent check: is the work done? The check decides, not the agent. If yes, stop. If not, go again, with limits.

Five stops. Done. A maximum number of iterations. A budget, checked before a run starts, because a run over budget has already cost you the money. A stall: if a fingerprint of the files hasn't changed for three runs, you're paying for nothing. And a blocked task: if one item has been tried three times, mark it blocked and call a person.

[ pause ]

When does it work? A clear spec. A cheap, trustworthy check. Progress you can see on disk. Small tasks. Huntley says it's best for starting a project from nothing, and he wouldn't use it on an existing codebase.

When does it burn money? A vague spec. A check the agent can fool, by editing the test. A task bigger than one context. A flaky test. With example rates, one run is twenty-two cents. Fifty runs, eleven dollars. A stuck loop left overnight, forty-four. Nobody notices twenty-two cents.

And keep side effects out. A loop that can email customers with nobody watching will send the same email every time it thinks it isn't done.

Your turn: the Code card builds the driver, with all five stops.

</details>
