# Key points · 13.7 Benchmarks: what they measure and what they do not

## What this lesson covers
at: what six public agent benchmarks
SWE-bench Verified, tau-bench, GAIA, WebArena, Terminal-Bench and BrowseComp: what each says it measures and how to test whether a claim transfers.

## A score is one run of one set
at: A benchmark score is a measurement of one set of tasks
Ask: of what, run how, and how close to my work. Facts are dated and carry no leaderboard numbers.

## SWE-bench Verified and tau-bench
at: | Benchmark | What it says it measures | A point to know before you quote it | |---|---|---| | SWE-bench Verified
SWE-bench Verified has 500 human-validated issues and fixed flaws of the original; tau-bench uses simulated users and reports pass^k reliability.

## GAIA, WebArena and others
at: | Benchmark | What it says it measures | A point to know before you quote it | |---|---|---| | WebArena
GAIA holds back 300 answers; WebArena's 2023 best agent scored 14.41%; Terminal-Bench versions disagree; BrowseComp names its own limits.

## What a score leaves out
at: The task mix
Task mix, harness, contamination, cost and repeats, and what counts as correct can each change a number without changing your agent.

## Cost and repeats
at: Cost and repeats
Scores rarely give cost; one write-up says token use explained 80% of BrowseComp variance. One lucky run is not the reliability pass^k asks for.

## A four-line test
at: The claim, in their words
Write the claim, what it measures, how it differs from your task and a verdict. Most end with: run your own cases on your harness.

## Why it matters
at: Model choices are made on these numbers
Leaderboard switches skip your cases, headline scores use the best condition, your suite is the benchmark that matters, and numbers date fast.

## In Dispatch
at: Dispatch does not run any of these benchmarks
Dispatch has a small suite you own. Compare it to each benchmark: what overlaps, and what only your suite checks.
