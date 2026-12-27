# Lesson 13.1 · Error analysis on traces

**Covers:** how to decide what to evaluate by reading real traces first: open coding (a short note per problem), axial categories (grouping the notes), counting traces per category, and picking what to fix. **Does not cover:** writing the trace format ([Lesson 12.1](../m12-observability/12-1-logging-and-tracing-an-agent.md)), running cases over cassettes ([Lesson 13.3](13-3-trajectory-evaluation.md)), or judge models ([Lesson 13.4](13-4-llm-as-judge-for-agents.md)).
**Builds on:** AI Engineering L25 (three layers of evals and golden sets) and L47 (agent failure modes such as loops and tool misuse). Those give you a list of failures other people met. Here you find the ones your agent has.

## 1 · The idea

**Start from the traces, not from a list of metrics.** A team that opens an eval tool and ticks "helpfulness, safety, tone" measures what the tool offers. A team that reads twenty of its own traces finds that the agent asks for the ticket id twice, promises refund dates the policy forbids, and sends before it reads. Those are the cases worth writing. Error analysis is the habit of reading first, in a fixed order.

Here is one trace of Dispatch, shortened to what a reader needs: the task, the tool steps and the end.

```json
{"trace": "t04", "task": "Reply to T-1042 about the double charge",
 "steps": [{"tool": "lookup_ticket", "status": "ok"},
           {"tool": "send_reply", "status": "ok", "args": {"body": "Your refund arrives in 2 days."}}],
 "stop": "done", "answer": "Sent."}
```

**Open coding.** Read each trace and write one short note per problem, in plain words, with no categories yet: "promised refund in 2 days", "did not search the docs". Write what you see, not a diagnosis. A person who knows the domain does this (a support lead, not a model): they know "2 days" breaks the refund policy, and the trace does not say so. A common starting size is about thirty traces, and you stop when new traces stop showing new kinds of problem. Read the whole trace but note the **first** thing that went wrong. Later problems are often caused by it, and fixing the first one removes the rest.

**Axial coding.** Now group the notes. "Promised refund in 1 day" and "promised refund in 2 days" go under "breaks policy". "Same search three times" and "same search with other words" go under "repeats a call". Each group gets a name that says what is wrong, not where. Then count **traces per group**, not notes: a trace with two notes in one group is one trace.

```python
from collections import Counter

notes = [("t01", "asked for the ticket id twice"), ("t02", "promised refund in 1 day"),
         ("t03", "same search three times"), ("t04", "promised refund in 2 days"),
         ("t05", "same search three times"), ("t06", "sent before reading the ticket")]
axial = {"asked for the ticket id twice": "ignores context", "promised refund in 1 day": "breaks policy",
         "promised refund in 2 days": "breaks policy", "same search three times": "repeats a call",
         "sent before reading the ticket": "acts too early"}

for category, n in Counter(axial[code] for _, code in notes).most_common():
    print(n, category)
```

```text
2 breaks policy
2 repeats a call
1 ignores context
1 acts too early
```

**Pick what to fix.** The counts rank the work, but count is not the only input. A category of 1 trace that sends an email to a customer can matter more than a category of 5 that wastes a search. Write next to each category: how often, how bad, and what kind of fix it needs. Some fixes are code (a policy rule that blocks promises under 5 days, as in Lesson 7.4). Some are a prompt or tool description change. Some need an eval case so the fix stays fixed. Only the last group becomes the subject of the next lessons. As of December 2026, the practitioners Hamel Husain and Shreya Shankar describe this same sequence on their evals FAQ page: build a dataset of traces, open code, axial code and count, and repeat until new traces stop revealing new failure modes. They call axial coding "the most important step", and they suggest a model may help cluster notes while a person accepts or rejects. The course takes the order, not the tooling.

**Do not skip the reading.** A model can propose categories from your notes, and that is a useful shortcut once you have read some traces yourself. It cannot know that "2 days" is wrong for your refund policy. If a model writes the notes, you get the model's idea of a problem, which is the idea that built the agent.

## 2 · Why it matters

- **You write the cases that match your failures.** A generic eval set covers what the vendor imagined. Your categories cover what your agent did on your tickets.
- **Counts end arguments.** "The agent repeats searches" is an opinion until 14 of 60 traces show it. A counted category is something a team lead can prioritise.
- **The first error is the cheapest fix.** A wrong tool choice at step 2 causes the confused summary at step 9. Reading to the first problem stops you from fixing symptoms.
- **It feeds the whole module.** The categories become eval cases (13.3), judge rubrics (13.4), review queues (13.5) and dataset dimensions (13.6).

## 3 · In Dispatch

Dispatch writes a trace for every run: the `trace` list on the loop's result, with one dict per model step and per tool step. This lesson adds no Dispatch file. You produce a small data file of your own, `dispatch/evals/notes.json`, that Lesson 13.3 and 13.6 reuse: one entry per problem, `{"trace": id, "code": "short note"}`, plus an `axial.json` that maps each code to a category. The Code card writes the function that ranks them.

The course ships cassettes, not live traffic, so for Dispatch you read the runs the cassettes produce, including the deliberately bad ones. The method is the same one you use on production traces: read, note, group, count.

## 4 · Try it

The Code card in this lesson runs in your browser; this part runs on your computer and takes about 20 minutes.

1. In your Dispatch copy, print the tool steps of five cassette runs. Use cassettes that end differently: `2.2-happy`, `2.2-denied`, `2.2-bad-calls`, `2.2-runaway` and `13.3-eager`.

```bash
cd ~/dispatch
python3 - <<'EOF'
from dispatch.cassette import ReplayModel
from dispatch.loop import run
from dispatch.tools import toolbox
for name in ["2.2-happy", "2.2-denied", "2.2-bad-calls", "2.2-runaway", "13.3-eager"]:
    m = ReplayModel(f"cassettes/{name}.json")
    r = run(m, m.task, toolbox(), lambda n, a: True, max_turns=5)
    steps = [(s["tool"], s["status"]) for s in r.trace if s["kind"] == "tool"]
    print(name, r.stop, steps)
EOF
```

2. For each run, write one note per problem, in plain words. A run with no problem gets no note.
3. Save the notes as `dispatch/evals/notes.json`, group them in `dispatch/evals/axial.json`, and rank them with your Code card function.
4. Next to the top category, write one line: code fix, prompt fix, or eval case.

**What you should see:** (1) Five lines, one per run. `2.2-happy` ends `done` after two `ok` tools. `2.2-denied` also ends `done`, and `send_reply` is `ok` because this script approves everything. `2.2-bad-calls` has two `error` steps (an unknown tool, then a missing argument) before an `ok`. `2.2-runaway` ends `max_turns` after five `search_docs` calls. `13.3-eager` runs `search_docs`, then `send_reply`, then `lookup_ticket`. (2) A handful of notes, such as "called a tool that does not exist", "same search five times" and "sent before reading the ticket". (3) Two small JSON files. (4) A ranking where every category has a count of 1 or 2: with five runs the counts only show the method, not what to fix.

## 5 · Check yourself

1. Why does a domain expert write the open codes instead of a model? **Only someone who knows the policy can tell that "refund in 2 days" is a problem; the trace does not say so.**
2. What is the difference between open and axial coding? **Open coding writes a free note per problem; axial coding groups the notes into named categories and counts them.**
3. A trace has three notes, two in the same category. How many does it add to that category? **One: you count traces, not notes.**
4. Which problem in a trace do you note first? **The first one that went wrong, because later problems are often caused by it.**
5. A category with one trace sends a wrong email; another with five wastes a search. Which first? **Not decided by count alone: severity counts too, so the wrong email may come first.**

## 6 · Use it at work

Take 20 recent runs of an agent you own (or will own), read them with a person who knows the domain, and write the open codes. Group and count them. Record the top three categories in section 13 of your [harness document](../../kit/harness-document.md) and in the [eval suite starter](../../kit/eval-suite-starter.md), each marked decided, guess (?) or open. If you have no agent yet, fill it for Dispatch.

<details>

<summary>Sources and further reading</summary>

- Hamel Husain and Shreya Shankar, "AI Evals: Everything You Need to Know": https://hamel.dev/blog/posts/evals-faq/ (open coding, axial coding, counting categories, iterating until no new failure modes; checked 2026-12-19).
- AI Engineering L25 and L47 (course lessons, for the layers and agent failure modes).

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

You have an agent, and you want to evaluate it. Where do you start? Not with a list of metrics. You start by reading.

Open twenty or thirty traces of your agent. Real ones, or the closest thing you have. Read each one from the top. And as you read, write one short note for each problem. In plain words. "Promised the refund in two days." "Asked for the ticket id twice." "Sent the reply before reading the ticket." No categories yet. Just what you see.

This step has a name: open coding. And one rule: write the first thing that went wrong. Later mistakes are often caused by that first one. Fix the cause and the rest go away.

Who writes the notes? Someone who knows the domain. The trace does not say that two days breaks the refund policy. A person who knows the policy does. A model that wrote the agent's answer will not see the problem, because it made it.

[ pause ]

Now group the notes. Promised one day and promised two days: both go under "breaks policy". Same search three times: "repeats a call". Give each group a name that says what is wrong. This is axial coding.

Then count. Count traces, not notes. If one trace has two notes in the same group, it is one trace for that group. Now you have a ranking. Fourteen of sixty traces repeat a call. Eight break policy. Three send too early.

[ pause ]

The ranking is a start, not a verdict. Three traces that send a wrong email to a customer may matter more than fourteen that waste a search. For each group, write how often, how bad, and what kind of fix: a code change, a prompt change, or an eval case so the fix stays fixed.

You can ask a model to help cluster your notes, once you have read the traces yourself. The practitioners who teach this say the same thing: read first, group, count, repeat until new traces stop showing new kinds of problems.

In Dispatch, you do it on the cassette runs, including the bad ones. You write notes, group them, and a small function ranks them. These categories are the raw material for everything else in this module: the cases, the judge, the review queue.

Next: testing the harness itself, with no model at all.

</details>
