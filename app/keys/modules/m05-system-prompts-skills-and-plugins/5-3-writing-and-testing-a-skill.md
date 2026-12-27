# Key points · 5.3 Writing and testing a skill

## What this lesson covers
at: writing a skill body and description for a harness you own
Writing a skill's body and description, a selector baseline in the harness, a trigger test, a check that the right skill loads among several, and an output eval with and without the skill.

## Start from a run that went wrong
at: A skill worth writing fixes something you saw.
Run the task without the skill, read the trace, and turn what went wrong into steps with reasons. Reasons hold better than capitals; aggressive wording can over-trigger on newer models.

## The description carries the trigger
at: The model chooses from names and descriptions alone
Say "Use this skill when...", describe the user's intent, list cases where the user never names the domain, and stay well under 1,024 characters.

## A selector is a baseline
at: Most harnesses let the model choose.
A keyword selector in code is a baseline to beat and a shortlist for large catalogs, not the final chooser.

## Keywords miss and over-match
at: is not "charge", so the clearest refund case finds nothing
Word overlap misses paraphrases ("charged") and fires on near-misses ("invoice" on an address question). Only a test shows whether the model does better.

## A trigger test
at: The most useful negatives are near-misses like the second one
About 20 labelled queries, half near-miss negatives. Run each three times; pass on a trigger rate above or below 0.5. In your harness a trigger is a `load_skill` call in the trace.

## Do not overfit
at: Rewriting the description until all 20 queries pass
Edit on about 60% of the queries, measure on the held-back 40%, keep the best held-back version, and fix the general case, not the keywords.

## The right skill, and whether it helps
at: With more than one skill, test the choice
Count right skill, wrong skill, no skill; a wrong skill is worse than none. Grade outputs with and without the skill; drop assertions that pass either way.

## Why it matters
at: An untested skill is a guess twice over.
A skill may never load, or may not help. Near-misses fail quietly, descriptions drift with edits, and every load costs tokens.

## In Dispatch
at: You add a third skill
Add `csv-export` with ten trigger queries in its folder. No code changes; the 5.2 check loads all three skills.
