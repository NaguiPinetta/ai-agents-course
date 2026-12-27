# Eval suite starter

It answers: **how do we know a change to this agent made it better, not worse, and which of its failures are we
measuring?** Module 13 builds it, one lesson at a time. Keep one copy per agent next to its code (for example
`docs/eval-suite.md`, with the case file in the repository), and link it from section 13 of your
[harness document](harness-document.md) (Evaluation and testing). It extends the AI Engineering kit's eval and threat
plan: section 1 (the eval set) and section 2 (the gate) say what to store and where to gate; this page adds the
agent-specific parts: failure categories counted from traces, trajectory cases with an exit code, a judge with
measured agreement, a review queue and a benchmark note.

Mark every answer **decided**, **guess (?)** or **open**, and put a name next to every open item. Vendor and benchmark
facts are as of December 2026.

## 1 · Failure categories (Lesson 13.1)

| Question | Answer | Decided, guess or open |
|---|---|---|
| How many traces were read, by whom (a person who knows the domain), and when | | |
| Where the notes and the category map live | | |

| Category | Traces (count) | How bad | Fix: code, prompt or eval case | Owner |
|---|---|---|---|---|
| | | | | |

- [ ] The first failure of each trace was noted, not only the last.
- [ ] Counts are traces per category, not notes.
- [ ] The next review date is set (new traces, until new kinds of problem stop appearing).

## 2 · Tests with no model (Lesson 13.2)

| Part | Tested by (file) | Runs without a model | Decided, guess or open |
|---|---|---|---|
| Tools and their error messages | | | |
| Argument schemas | | | |
| Permission policy | | | |
| The loop, with a cassette | | | |
| Limits and budgets | | | |

- [ ] A failing test here means a person broke the harness; a failing eval means the model did worse. They are separate jobs.
- [ ] No test asserts a model's exact words.

## 3 · The case file and the gate (Lesson 13.3)

| Question | Answer | Decided, guess or open |
|---|---|---|
| Where the case file lives, and its format (YAML for the browser card, JSON for a stdlib runner) | | |
| Number of cases, and how many came from real failures | | |
| Command that runs the suite, and what makes it exit non-zero | | |
| The case that is known to fail (proof the gate closes) | | |
| Where it runs in CI, and what it blocks | | |

Expect keys in use: `tools`, `tools_in_order` (ordered, gaps allowed), `not_tools`, `stop`, `answer_contains`,
`max_turns`, `approvals` (`deny`, `approve`, `none`).

- [ ] Every case names what must not happen, not only what must.
- [ ] An empty suite fails the build.

## 4 · Judges (Lesson 13.4)

| Criterion (one narrow yes or no question) | Definition of fail | Judge model and prompt version | Agreement | True-positive rate | True-negative rate | Last calibrated | Decided, guess or open |
|---|---|---|---|---|---|---|---|
| | | | | | | | |

- [ ] The judge sees the trajectory it needs, not the whole log.
- [ ] A judge below its minimum true-positive rate is not used as a gate.
- [ ] The judge is calibrated again after any change to its model, prompt or settings.

## 5 · Review queue and dataset (Lessons 13.5 and 13.6)

| Question | Answer | Decided, guess or open |
|---|---|---|
| Who reviews, how many runs a week | | |
| What always enters the queue (stops, denials, bad ratings, cost outliers) | | |
| The random slice and its seed | | |
| Where the labelling guide lives; when two reviewers last labelled the same 20 runs | | |
| How denied approvals become cases, and who reads the reason first | | |
| Dimensions used for synthetic cases | | |
| Held-out cases: how many, and when they are run | | |
| Multi-turn cases: the simulated user (scripted or model) | | |

- [ ] Personal data is removed before a run enters the case file.
- [ ] Scores are reported per category, not only as an average.

## 6 · Benchmarks (Lesson 13.7)

| Claim heard (with source and date) | What the benchmark measures | Differences from our task | Verdict | The case we run first |
|---|---|---|---|---|
| | | | | |

## Done when

- [ ] Sections 1 to 6 have no empty row, or each empty row is marked open with a name.
- [ ] The suite runs with one command, and a known-bad case makes it exit non-zero.
- [ ] The gate would have caught the last real failure of the agent.
- [ ] Every judge has measured true-positive and true-negative rates.
