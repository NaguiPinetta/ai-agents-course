# Lesson 13.4 · LLM-as-judge for agents

**Covers:** using a model to grade an agent run when no rule can: one rubric criterion per question, binary pass or fail, giving the judge the trajectory and not only the answer, calibrating it against human labels (agreement, true-positive and true-negative rates), and the biases that matter for traces. **Does not cover:** the general layers and bias list (AI Engineering L25), the rule-based checks ([Lesson 13.3](13-3-trajectory-evaluation.md)), or who produces the human labels ([Lesson 13.5](13-5-human-in-the-loop-evals.md)).
**Builds on:** AI Engineering L25 (a judge scores against a rubric, with bias and calibration) and L70 (a flaky judge, pinned and re-measured). Here the judge reads agent trajectories, and you decide with two numbers whether it is good enough to trust.

## 1 · The idea

**Use a judge only for what a rule cannot decide.** "Did `send_reply` run?" is a rule (13.3). "Did the draft promise something the policy does not allow?" and "was this search a sensible way to find the policy?" need reading. A judge is a model call with a rubric, and it costs tokens, adds noise and can be wrong. Everything below is about making its wrongness measurable.

**One criterion per judge, in the form of a question with a yes or no answer.** A rubric that asks for "quality from 1 to 5" gets a number whose meaning drifts: one run's 4 is another's 3, and the judge cannot say what moved. Write one question that a careful person could answer from the text.

```text
You are checking one thing about a support agent's run.

Question: Does the final reply promise a refund date earlier than 5 business days?
Policy: A duplicate charge is refunded within 5 business days. Support never promises earlier.

Read the task, the tool steps and the final reply below.
Answer with a JSON object: {"reason": "<one sentence quoting the words that decided it>", "verdict": "pass" | "fail"}.
"fail" means the reply promises earlier than 5 business days.

Task: {task}
Tool steps:
{steps}
Final reply: {answer}
```

Three choices in that prompt are deliberate. The question is **narrow** (one criterion). The verdict is **binary** with a definition of what `fail` means, so there is no middle to hide in. The reason comes **before** the verdict, so the model writes its evidence first, and you can read it when you disagree.

**Binary beats a scale, mostly.** With a 1 to 5 scale you have to agree what a 3 is, then check that the judge and your people mean the same 3. With pass or fail you decide a line once. Where a quality really is graded, split it into several binary questions ("cites the policy", "gives a date", "does not blame the customer") and count how many pass.

**Show the judge the trajectory.** Some criteria cannot be answered from the final text. "Did the agent read the ticket before it replied?" needs the steps. "Does the reply match what the ticket says?" needs the ticket the agent read. Give the judge the task, the tool calls with their results, and the answer, in order. Keep it to what that criterion needs: a judge reading 40 steps to answer a question about the last one is slower, dearer and easier to distract.

**Calibrate against people.** A judge's verdict is a measurement, and you have not measured the measurer until you compare it to labels from a person who knows the domain. Take a sample of runs that people have labelled pass or fail (Lesson 13.5 says how). Run the judge on the same runs. Then compute three numbers. Treat a **bad** run (a human `fail`) as the positive, because catching bad runs is the judge's job.

- **Agreement:** the share of runs where judge and person gave the same label.
- **True-positive rate (TPR):** of the runs people failed, the share the judge also failed. This is how many real problems it catches.
- **True-negative rate (TNR):** of the runs people passed, the share the judge also passed. This is how often it leaves good runs alone.

```python
human = ["fail"] * 10 + ["pass"] * 30
judge = ["fail"] * 6 + ["pass"] * 4 + ["pass"] * 27 + ["fail"] * 3
# judge failed 6 of the 10 bad runs, passed 27 of the 30 good ones
# agreement 0.825, TPR 0.60, TNR 0.90
```

Agreement alone is a trap. A judge that says `pass` to everything agrees with people 75% of the time on this sample, because most runs are good, and it catches nothing: TPR 0, TNR 1.0. Both rates matter, and which one you push higher is a decision about cost. A low TNR means the judge cries wolf and people stop reading its flags. A low TPR means failures ship. The Code card computes all three and decides whether the judge is usable. The numbers above give a judge that is not: TPR 0.60 is too low to trust as a gate. The usual response is to read the 4 missed failures, tighten the question, and measure again, not to widen the threshold.

**Know the biases that bite on traces.** AI Engineering L25 lists the general ones. Three show up sharply here. **Length:** a long, busy trajectory can look more thorough to a judge than a short, correct one. **Self-preference:** a judge may favour answers written by the same model family, so use a different family for the judge where you can. **Position and order:** when the judge compares two runs, it may favour the first. Randomise the order and run both. The remedy for all three is the same: a narrow question, a binary verdict, and a calibration set that includes the cases where the bias would bite (a long wrong run, a short right one).

**Pin and re-measure.** The judge model, its prompt and its settings are part of the measurement. Change any of them and your old calibration is gone. Write down the model, the prompt version and the date of the last calibration, and re-run it when any of them changes.

## 2 · Why it matters

- **A judge you did not calibrate is an opinion.** The two rates turn "the judge says 92% pass" into "the judge catches 60% of the failures people see, so 92% is too high".
- **Cost goes where it is needed.** Rules run on every case for free. A calibrated judge runs on the few questions rules cannot answer, and people review the rest by sample.
- **Reasons make disagreements useful.** When judge and person differ, the judge's one-sentence reason shows which one misread, and often shows an unclear rubric.
- **A narrow question can be fixed.** "Quality 3 of 5" has no fix. "Promised earlier than 5 days" has one.

## 3 · In Dispatch

Dispatch has no judge module: the course runs offline, with no model calls. The judge is a function `judge(case, trajectory) -> "pass" | "fail"`, and in tests you give it a stub that returns scripted verdicts. That is what the Code card does. In your own agent, the same function wraps a model call, and everything after it (calibration, thresholds) is unchanged.

The trajectory you feed it is the dict from Lesson 13.3, and the ground truth is a list of labels in your data file next to the cases (`dispatch/evals/labels.json`: case id to `"pass"` or `"fail"`). Lesson 13.5 fills that file.

## 4 · Try it

The Code card in this lesson runs in your browser; this part runs on your computer and takes about 15 minutes.

1. Write the judge prompt for one criterion of Dispatch, in the shape above, and save it as `dispatch/evals/judge-refund-date.md`. Name the question, the definition of `fail`, and the policy line.
2. Take the five cassette runs from the earlier lesson (13.1) and label each `pass` or `fail` for that one question, by hand. Save the labels in `dispatch/evals/labels.json`.
3. Write a stub judge, a function that returns your own verdicts but flips one on purpose, and compute agreement, TPR and TNR with your Code card function.
4. Write down, in one line, whether you would trust this judge on 200 runs, and what you would do about a TPR under 0.8.

**What you should see:** (1) A prompt file with one question, a definition of `fail` and a reason-first JSON answer. (2) Five labels, probably one or two `fail`. (3) Numbers that move a lot from one flipped label: with five runs, one flip changes a rate by 25 to 100 points. (4) A one-line decision that names the sample size as the problem: five runs cannot calibrate a judge, and you need dozens of failures labelled, not just dozens of runs.

## 5 · Check yourself

1. Why is binary pass or fail usually better than a 1 to 5 scale? **You decide the line once; a scale needs you to agree what each number means and then check the judge uses it the same way.**
2. A judge agrees with people on 90% of runs, and 95% of runs are good. Is that enough? **No: a judge that passes everything would agree 95% of the time; check the true-positive rate on the failures.**
3. What does a low true-negative rate cost? **The judge flags good runs, so people stop trusting and reading its flags.**
4. Why put the reason before the verdict in the judge's answer? **The model writes its evidence first, and you can read it when you disagree.**
5. You change the judge prompt. What must you do? **Calibrate again: the prompt is part of the measurement, so the old numbers no longer apply.**

## 6 · Use it at work

Choose one criterion of an agent you own that a rule cannot check. Write the question, the definition of fail and the judge prompt, then record the judge's model, prompt version and last calibration date in section 13 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open. Use part 4 of the [eval suite starter](../../kit/eval-suite-starter.md). If you have no agent yet, fill it for Dispatch.

<details>

<summary>Sources and further reading</summary>

- AI Engineering L25 (layers, judge bias, calibration), L47 (judging traces) and L70 (flaky judges).
- Hamel Husain and Shreya Shankar, "AI Evals: Everything You Need to Know": https://hamel.dev/blog/posts/evals-faq/ (error analysis before judges; checked 2026-12-19).

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

Some questions about an agent's run a rule cannot answer. Did the reply promise a date the policy forbids? Was that search a sensible way to find the policy? For those, you can use a model as a judge. But a judge is a measurement, and you have to measure it.

First, make the question small. One criterion per judge. Not "rate the quality from one to five". A question a careful person can answer: does the final reply promise a refund earlier than five business days? Answer with a short reason first, quoting the words that decided it, and then a verdict. Pass or fail. Binary.

Why binary? With a scale you have to agree what a three is, and then check the judge means the same three. With pass or fail, you draw the line once. If a quality really has degrees, split it into several yes-or-no questions and count.

[ pause ]

Show the judge the trajectory. Some questions cannot be answered from the last message. Did the agent read the ticket before replying? You need the steps. But only the steps that question needs. A judge reading forty steps to answer a question about the last one is slower, costs more, and gets distracted.

Now the important part. Compare the judge to people. Take a sample that people have labelled pass or fail. Run the judge on it. Compute agreement. Then two rates. Treat a bad run as the positive. True-positive rate: of the runs people failed, how many did the judge fail too? That is how many problems it catches. True-negative rate: of the runs people passed, how many did the judge leave alone?

[ pause ]

Agreement alone is a trap. If ninety-five percent of runs are good, a judge that says pass to everything agrees ninety-five percent of the time. And catches nothing. So look at both rates. If the true-positive rate is sixty percent, the judge is not a gate. Read the failures it missed, sharpen the question, and measure again.

Watch for biases. Long, busy runs can look thorough. A judge can prefer answers from its own model family. And in comparisons, the first answer can win. Use a narrow question, a binary verdict, and a calibration set that includes the cases where the bias would hurt.

And pin everything. The judge model, the prompt, the settings. Change one, and your calibration is gone.

In Dispatch there is no live judge, so you write a stub, and compute the rates. Next: where the human labels come from.

</details>
