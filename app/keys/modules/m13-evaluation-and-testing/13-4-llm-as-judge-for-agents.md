# Key points · 13.4 LLM-as-judge for agents

## What this lesson covers
at: using a model to grade an agent run when no rule can
One narrow binary criterion per judge, the trajectory as input, calibration against human labels and the biases that matter for traces.

## Judge only what rules cannot
at: Use a judge only for what a rule cannot decide
Rules decide whether a tool ran; a judge reads for policy promises or sensible searches. It costs tokens and adds noise, so make its errors measurable.

## A narrow yes or no question
at: Three choices in that prompt are deliberate
One criterion, a binary verdict with a definition of fail, and the reason before the verdict so you can read the evidence.

## Binary over a scale
at: With a 1 to 5 scale you have to agree what a 3 is
You draw the line once with pass or fail. A graded quality splits into several yes or no questions you count.

## Calibrate against people
at: A judge's verdict is a measurement
Compare the judge with human labels: agreement, true-positive rate on bad runs, true-negative rate on good ones.

## Agreement is a trap
at: A judge that says `pass` to everything agrees with people 75% of the time
A judge passing everything agrees often and catches nothing. Read both rates, and fix a low true-positive rate by sharpening the question, not the threshold.

## Biases on traces
at: AI Engineering L25 lists the general ones
Length, self-preference and position bias bite. Use a narrow question, binary verdicts and a calibration set with the cases where bias hurts; pin the judge and re-measure.

## Why it matters
at: A judge you did not calibrate is an opinion
Two rates turn a pass percentage into something you can trust, spend judge cost where rules fail, and make disagreements fixable.

## In Dispatch
at: Dispatch has no judge module
The judge is a function returning pass or fail; tests use a stub. Calibration and thresholds work the same on a real model call.
