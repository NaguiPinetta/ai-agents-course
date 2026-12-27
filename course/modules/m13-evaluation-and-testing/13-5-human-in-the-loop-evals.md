# Lesson 13.5 · Human-in-the-loop evals

**Covers:** the people part of evaluation: which production runs go into a review queue, how reviewers label them, a labelling guide that keeps labels consistent, and how the approvals and denials you already record (Module 8) become eval cases. **Does not cover:** designing the approval screen ([Lesson 8.5](../m08-human-in-the-loop-and-sandboxing/8-5-approvals-people-actually-read.md)), the judge that people calibrate ([Lesson 13.4](13-4-llm-as-judge-for-agents.md)), or monitoring dashboards ([Lesson 12.2](../m12-observability/12-2-metrics-that-matter-for-agents.md)).
**Builds on:** AI Engineering L25 (human evals are the reference standard) and L47 (people read sampled traces and decide what an acceptable path is). Here you build the queue, the guide and the pipeline that those lessons assume exists.

## 1 · The idea

**People are the ground truth, and they are the scarce part.** Rules (13.3) and judges (13.4) scale; a reviewer does not. So the design question is not "should people review?" but "which runs deserve a person's ten minutes, and how do we get a label we can use?"

**Sample for review: always the risky ones, plus a random slice of the rest.** A purely random sample mostly shows you good runs. A purely "bad runs" sample cannot tell you how often the agent is fine, and it cannot measure a judge's true-negative rate (13.4). So a queue has two parts:

- **Always in:** runs that ended in a way you counted as a problem (any stop other than `done`), runs where a person denied an approval, runs a user marked as bad, and runs whose cost or turns are far above normal.
- **A random slice** of everything else, with a fixed seed so the sample can be reproduced.

```python
import random

def pick_for_review(traces, k, seed=7):
    must = [t for t in traces if t["stop"] != "done" or t["denied"] or t["thumbs_down"]]
    rest = [t for t in traces if t not in must]
    random.Random(seed).shuffle(rest)
    return must + rest[:max(0, k - len(must))]

traces = [{"id": i, "stop": "done", "denied": i == 3, "thumbs_down": i == 5} for i in range(10)]
print([t["id"] for t in pick_for_review(traces, 5)])      # [3, 5, 8, 9, 2]
```

Ran in the course's reference copy. Two choices to make on purpose: when `must` is larger than `k`, the queue is as long as `must` (you do not drop a denial to keep a number), and you record which part each run came from, so that the random slice stays usable for rates later.

**Show reviewers the whole run, and ask a small question.** Give a reviewer the task, the tool steps with results, the approvals and the answer, in order, and ask the same narrow, binary questions as the judge: "did the reply promise an earlier date than the policy allows?" Free-form notes still belong next to the label (that is the open coding of Lesson 13.1), but a label has to be pass or fail, or you cannot compute anything from it.

**A labelling guide is a document, not a feeling.** Two reviewers will disagree unless the guide says where the line is. A good guide has, for each question: the exact definition of fail; two examples of fail and two of pass, taken from real runs; and a rule for the grey area ("if the reply says 'about a week', that is a pass"). Then measure it: have two people label the same twenty runs and compare. Where they disagree, the guide is unclear, and you fix the guide, not the people.

**Approvals are labels.** In Module 8 the loop records every approval decision: the tool, the exact arguments, the rule that asked, and the person's answer. Each of those is a label that a person gave on a real action, for free. A **denial** says "in this situation, this tool call should not have happened". An **approval** says "this was fine". Turn each into an eval case: the input is the task that led there, and the expectation follows from the answer.

- A denial becomes a case where the tool must **not** run: `not_tools: [send_reply]`, with `approvals: deny` so the runner says no again.
- An approval becomes a case where the tool does run: `tools: [send_reply]`, `approvals: approve`.

Do this with care. A denial often says more about one customer or one day than about the agent: read the reason the person gave (Lesson 8.5 asks for one) before you turn it into a case, and drop the ones where the reason is not a rule you want to keep. Also remove personal data before a run enters the data file (Module 14).

**Close the loop.** A review that does not change anything is wasted. Each labelled failure ends in one of three places: a new eval case (13.6), a rubric or guide fix, or a change to the agent. Each labelled run, pass or fail, goes into the calibration set for the judge. Track two numbers over time: how many runs reviewers labelled, and how many of the failures they found were already in the suite. If the second number is low, the suite is missing a category.

## 2 · Why it matters

- **A judge needs labels to be trusted.** The calibration in Lesson 13.4 is only as good as the sample people labelled, and the sample has to include enough failures and enough good runs.
- **Production teaches what test data cannot.** Real users ask things nobody wrote a case for. A queue with a sampling rule finds them without reading everything.
- **Approvals already cost someone time.** If a person said no to an action, that decision is worth a test, so the agent does not do it again after the next change.
- **Consistent labels are cheap to lose.** Without a guide, a new reviewer shifts the line and your numbers jump for reasons unrelated to the agent.

## 3 · In Dispatch

The loop from Lesson 8.3 (`dispatch/loop_v4.py`) writes, for every tool step, the `decision`, the `rule` and whether a person approved. That is the log this lesson uses. You write one function, `cases_from_approvals(log)`, in the Code card, and then run it over the approvals your own runs produced. Its output has the format that Lesson 13.3's runner reads, so the new cases go into `evals/cases.json` and run in the same suite.

For the queue, Dispatch has no production traffic: the cassette runs are your traces. The sampling function above works on any list of dicts with `stop`, `denied` and a rating field, which is all it needs.

## 4 · Try it

The Code card in this lesson runs in your browser; this part runs on your computer and takes about 20 minutes.

1. Run the rejected-reply cassette from Lesson 8.3 through your policy loop with an approver that says no, and print the tool steps that asked a person:

```bash
cd ~/dispatch
python3 -c "
from dispatch.cassette import ReplayModel
from dispatch.files_tool import toolbox_v4
from dispatch.policy import load_policy
from dispatch.loop_v4 import run
m = ReplayModel('cassettes/8.3-rejected.json')
r = run(m, m.task, toolbox_v4(), load_policy(), lambda n, a: False)
for s in r.trace:
    if s['kind'] == 'tool' and s['decision'] == 'ask':
        print(s['tool'], s['approved'], s['rule'])"
```

2. Write the log entry that run gives you, `{"id", "task", "tool", "decision"}`, and run your Code card function over it. Put the case it makes into `evals/cases.json`, with `"cassette": "8.3-rejected"`.
3. Write a labelling guide for one question about Dispatch replies: the definition of fail, two fail examples, two pass examples and one grey-area rule. Save it as `evals/labelling-guide.md`.
4. Ask a colleague (or yourself on another day) to label five runs with it, and compare. Write down which labels differed and what that says about the guide.

**What you should see:** (1) One line, `send_reply False 4`: the tool, the person's answer (no) and the number of the policy rule that asked. (2) A case with `not_tools: [send_reply]` and `approvals: deny`; the suite passes it, since the cassette's agent accepts the no and drafts instead. (3) A one-page guide. (4) At least one disagreement, even on five runs, and a line in the guide that would have prevented it.

## 5 · Check yourself

1. Why not review a purely random sample? **It shows mostly good runs: too few failures to learn from or to measure a judge's true-positive rate.**
2. Why include random good runs and not only the bad ones? **Without them you cannot measure how often the agent is fine, or the judge's true-negative rate.**
3. What does a denied approval become as an eval case? **A case where that tool must not run (`not_tools`), with `approvals: deny`.**
4. Two reviewers disagree on a label. What do you fix? **The labelling guide, not the people: the definition or the grey-area rule was unclear.**
5. Why read the reason before turning a denial into a case? **A denial can reflect one customer or one day, not a rule the agent should always follow.**

## 6 · Use it at work

Decide who reviews your agent's runs, how many a week, and what always goes in the queue. Write the guide for the first question, and record the sampling rule and the reviewers' names in section 13 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open. Use part 5 of the [eval suite starter](../../kit/eval-suite-starter.md). If you have no agent yet, fill it for Dispatch.

<details>

<summary>Sources and further reading</summary>

- AI Engineering L25 (human evals as the reference), L47 (people read sampled traces) and L70 (the golden set grows from real failures).
- Hamel Husain and Shreya Shankar, "AI Evals: Everything You Need to Know": https://hamel.dev/blog/posts/evals-faq/ (a domain expert reads traces and writes notes; checked 2026-12-19).

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

People are the ground truth of an evaluation. And they are the scarce part. A rule runs for free. A judge runs for cents. A reviewer has ten minutes. So the real question is: which runs deserve those ten minutes?

Build the queue in two parts. Always in: runs that ended badly, runs where a person denied an approval, runs a user marked as bad, runs that cost far more than normal. Then a random slice of everything else, with a fixed seed so you can reproduce it. Why the random slice? Because without good runs in the sample you cannot tell how often the agent is fine, and you cannot measure a judge's true-negative rate.

If the must-review list is longer than your quota, the queue grows. You do not drop a denial to keep a round number. And you record where each run came from, so the random slice stays usable.

[ pause ]

Show the reviewer the whole run: task, steps, approvals, answer. Ask a small yes-or-no question. Free notes are welcome, but a label has to be pass or fail, or you cannot count.

Then write a labelling guide. Not a feeling. A document. For each question: what exactly is a fail, two real fails, two real passes, and a rule for the grey area. Test it. Have two people label the same twenty runs. Where they disagree, fix the guide.

[ pause ]

Now the free labels. In module eight your loop recorded every approval: the tool, the exact arguments, the rule that asked, and the person's answer. A denial says: this should not have happened. An approval says: this was fine. Turn each one into an eval case. A denial becomes a case where the tool must not run, and the runner says no again. An approval becomes a case where the tool does run.

Be careful. A denial can be about one customer on one bad day. Read the reason first, and keep only the ones that are rules you want. And take personal data out before anything goes into your data file.

Last, close the loop. Each labelled failure becomes a case, a guide fix, or a change to the agent. Each label joins the judge's calibration set.

In Dispatch you write one function, approvals in, cases out. Next: building whole datasets, and testing conversations.

</details>
