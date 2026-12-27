# Lesson 13.7 · Benchmarks: what they measure and what they do not

**Covers:** what six public agent benchmarks (SWE-bench Verified, τ-bench and τ²-bench, GAIA, WebArena, Terminal-Bench, BrowseComp) say they measure, what a score on them can and cannot tell you about your agent, and a short test for whether a benchmark claim transfers to your task. **Does not cover:** building your own suite ([Lesson 13.3](13-3-trajectory-evaluation.md) and [13.6](13-6-eval-datasets-simulated-users-and-multi-turn-evals.md)) or choosing a harness ([Module 11](../m11-choosing-a-harness/README.md)).
**Builds on:** AI Engineering L25 (a public benchmark is not your golden set) and L47 (trajectory and cost metrics). Here you read benchmark claims the way you read a vendor's spec sheet: for what the number is a number of.

## 1 · The idea

**A benchmark score is a measurement of one set of tasks, run one way.** The question is never "is 70% good?" but "70% of what, run how, and how close is that to my work?" Each benchmark below has an owner, a task set and a way of scoring. The facts here are from the benchmarks' own papers or pages, as of December 2026. No leaderboard numbers are given: they change monthly, and a number without its date and its harness is the very thing this lesson warns about.

| Benchmark | What it says it measures | A point to know before you quote it |
|---|---|---|
| **SWE-bench Verified** | Resolving real GitHub issues in code repositories: 500 human-validated samples (OpenAI and the SWE-bench authors, 2024-08-13) | The post that introduced it says the original had tests that were often overly specific or unrelated, and underspecified issues, and that scaffold choice moves scores a lot (one model went from 2.7% to 28.3% on SWE-bench Lite across scaffolds) |
| **τ-bench** and **τ²-bench** | An agent using tools and following a policy while talking to a simulated user; τ² (Sierra) describes a "dual-control environment" | It reports **pass^k**, reliability over repeated trials. The 2024 paper reports that even strong function-calling agents then succeeded on under 50% of tasks and that pass^8 was under 25% in the retail domain |
| **GAIA** | General assistant questions needing reasoning, browsing, multimodality and tool use: 466 questions (2023) | 300 of the questions have their answers held out for the leaderboard |
| **WebArena** | Completing long web tasks on self-hosted sites from four domains: shopping, forums, software development and content management (2023) | At publication the best GPT-4 agent reached 14.41% against 78.24% for humans: a 2023 snapshot, which shows how fast any score dates |
| **Terminal-Bench** | Agents on hard terminal tasks; from Stanford and the Laude Institute (the site names both), run with the Harbor framework | The site and its repository did not agree on the version when this was checked, so quote the version you ran |
| **BrowseComp** | 1,266 questions where one short answer is hard to find on the web (OpenAI, 2025-04-10) | Its own post says it does not measure common queries, long answers or ambiguity, nor that results generalise to all browsing |

**What a benchmark number leaves out.** Five gaps come up again and again.

- **The task mix.** A benchmark's tasks are not your tickets. A strong score on repository bug fixes says little about an agent that answers customer mail. The question is overlap: how many of your task types, tools and failure categories (13.1) appear in it?
- **The harness.** The same model scores very differently under different scaffolds, as the SWE-bench Verified post shows. A number is for a (model, harness, settings) triple. If your harness differs, the number does not transfer, and a leaderboard row that does not name its harness cannot be reproduced.
- **Contamination and fitting.** A public set of questions can end up in training data, and teams can tune to a public set until the score measures the tuning. Benchmarks that hold back answers (GAIA keeps 300) are a partial defence. Hold out your own cases for the same reason (13.6).
- **Cost and repeats.** A score rarely says what it cost in tokens, time or retries. Cost matters: Anthropic's write-up of its multi-agent research system reports that token usage alone explained 80% of the variance in performance on BrowseComp, so a higher score may mostly be a larger budget. And a single run is not reliability: pass^k asks for success on every one of k trials, which is the standard a support agent has to meet.
- **What counts as correct.** Tests that reject a valid fix, or an answer key with one phrasing, change the number without changing the agent. The SWE-bench Verified post reports that in its annotation 38.3% of the original samples were flagged as underspecified and 61.1% had tests that might unfairly reject valid solutions: a measure can be wrong in both directions.

**A short test for a claim.** When someone says "this model is at 70% on benchmark X, so it will handle our work", write four lines.

1. **The claim**, in their words, with the date and the source.
2. **What the benchmark measures**, from its own page.
3. **How it differs from my task**: task mix, tools, harness, scoring, cost, repeats.
4. **The verdict**: transfers, partly transfers, or does not, and what you would run yourself to find out.

Almost every claim ends with the same last line: run your own cases (13.3) on your own harness, with the model in question, and compare. A benchmark is a reason to try a model, not a reason to skip trying it.

## 2 · Why it matters

- **Model choices are made on these numbers.** A team that switches models on a leaderboard row, without its own cases, finds the change in production.
- **Marketing quotes the best condition.** The model, scaffold, number of attempts and budget behind a headline score are often the most favourable ones. Asking what was held constant is a normal question.
- **Your suite is the benchmark that matters.** It has your tasks, your tools, your policy and your failure categories. Public benchmarks tell you what is worth testing on it.
- **Numbers date fast.** WebArena's 2023 best agent scored 14.41%. Quoting an old score as current is an easy mistake and an expensive one.

## 3 · In Dispatch

Dispatch does not run any of these benchmarks: most need a sandbox, live models and hours of compute, and the course runs offline. What it has is the other side: a small suite (`evals/cases.json`, Lesson 13.3) that you own, with your tools, your approval rule and your stop reasons.

The exercise is to compare the two. For each benchmark in the table, one line: which of Dispatch's task types it overlaps with (reading a ticket, searching docs, sending with approval) and which of its checks Dispatch's suite does and the benchmark cannot, such as "did not send without approval".

## 4 · Try it

The Check it card in this lesson runs in your browser; this part runs on your computer and takes about 15 minutes.

1. Run Dispatch's suite and note what it measures, in one line per case:

```bash
cd ~/dispatch
python3 -m dispatch.evals
```

2. Choose one benchmark from the table and one claim you could plausibly hear: "Model X scores 70% on SWE-bench Verified, so it can fix the bugs in our support tool."
3. Write the four-line note (claim, measures, differences, verdict) as a Markdown file with those four headings. Write the note in the Check it card below, then keep it as `evals/benchmark-note.md`.
4. Add one line: which case of your own suite you would run first on that model.

**What you should see:** (1) The table of five cases: four `PASS`, one `FAIL`, exit code `1`. (2) A claim with a source and a date. (3) A note with the four headings; the card reports the missing ones. (4) A case from `evals/cases.json`, probably one that checks a tool order or an approval, since no public benchmark checks yours.

## 5 · Check yourself

1. What are two things the same model can differ on between two leaderboard rows? **The harness (scaffold) and settings such as attempts and budget.**
2. What does pass^k add to a single success rate? **Reliability: success on every one of k repeated trials of the same task.**
3. Why does a held-out answer set help? **The answers cannot be tuned to or leaked into training as easily, so the score is less likely to be inflated by fitting.**
4. Name something a benchmark number usually does not tell you. **Its cost in tokens or time (or the harness, or how well the tasks match yours).**
5. What is the last line of almost every benchmark-transfer note? **Run your own cases on your own harness with that model and compare.**

## 6 · Use it at work

Take a benchmark claim your team has heard or used to choose a model, and write the four-line note. Record the verdict and the case you would run first in section 13 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open, and use part 6 of the [eval suite starter](../../kit/eval-suite-starter.md). If you have no agent yet, fill it for Dispatch.

<details>

<summary>Sources and further reading</summary>

- OpenAI, "Introducing SWE-bench Verified" (2024-08-13): https://openai.com/index/introducing-swe-bench-verified/ (500 samples; flaws of the original; scaffold effects; checked 2026-12-19).
- Yao, Shinn, Razavi, Narasimhan, "τ-bench": https://arxiv.org/abs/2406.12045 (simulated users, policies, pass^k, reported reliability; checked 2026-12-19). τ²-bench, Sierra: https://github.com/sierra-research/tau2-bench (arXiv 2506.07982; checked 2026-12-14).
- Mialon et al., "GAIA: a benchmark for General AI Assistants": https://arxiv.org/abs/2311.12983 (466 questions, 300 held out; checked 2026-12-14).
- Zhou et al., "WebArena": https://arxiv.org/abs/2307.13854 (four domains; 14.41% versus 78.24% at publication; checked 2026-12-19).
- Terminal-Bench: https://www.tbench.ai/ and https://github.com/harbor-framework/terminal-bench (checked 2026-12-14).
- OpenAI, "BrowseComp" (2025-04-10): https://openai.com/index/browsecomp/ (1,266 questions; its stated limits; checked 2026-12-19).
- Anthropic, "How we built our multi-agent research system" (2025-06-13): https://www.anthropic.com/engineering/multi-agent-research-system (token usage and BrowseComp; checked 2026-12-18).

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

Someone says: this model scores seventy percent on a famous benchmark, so it will handle our work. Before you believe that, ask three things. Seventy percent of what? Run how? And how close is that to my work?

A benchmark is one set of tasks, run one way. SWE-bench Verified: five hundred real code issues, checked by people. Tau-bench: an agent that uses tools, follows a policy, and talks to a simulated user, and it reports reliability across repeated tries. GAIA: general assistant questions, with some answers held back. WebArena: long tasks on real-looking websites. Terminal-Bench: hard terminal tasks. BrowseComp: questions with one short answer that is hard to find.

None of them is your agent's job.

[ pause ]

Here are five things a score leaves out. The task mix: bug fixes in a repository say little about answering customer mail. The harness: the post that introduced SWE-bench Verified shows one model scoring under three percent with one scaffold and over twenty-eight with another. A number belongs to a model, a harness and settings. Contamination: a public question set can leak into training, and teams can tune to it. Cost and repeats: a higher score may mostly be a bigger budget. One published analysis found token usage alone explained eighty percent of the variance on BrowseComp. And one lucky run is not reliability. Tau-bench's pass-to-the-k asks for success every time, and the first paper found that strong agents fell below twenty-five percent at eight tries in one domain. And last, what counts as correct: the Verified post found the original tests could reject valid fixes.

[ pause ]

Also, scores date fast. At publication, the best agent on WebArena scored fourteen percent. Don't quote an old number as today's.

So here is a four-line test for any claim. One: the claim, with its source and date. Two: what the benchmark measures, from its own page. Three: how it differs from my task. Tools, harness, scoring, cost, repeats. Four: the verdict. Transfers, partly, or not, and what I would run to find out.

Almost every note ends the same way. Run your own cases, on your own harness, with that model. A benchmark is a reason to try a model. It is not a reason to skip trying it.

In Dispatch you write that note for a real claim, next to your own small suite. And that closes the module. Next: security.

</details>
