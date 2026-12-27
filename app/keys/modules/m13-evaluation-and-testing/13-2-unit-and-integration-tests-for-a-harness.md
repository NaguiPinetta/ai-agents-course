# Key points · 13.2 Unit and integration tests for a harness

## What this lesson covers
at: the tests that need no model quality judgement
Unit tests for tools, schemas and policy, cassette integration tests for the loop, and a short list of what not to test.

## Deterministic and not
at: Split what is deterministic from what is not
Tools, checks, policy, loop and trace writer are ordinary code: test them in milliseconds with no model or network, and replace the model with a recording.

## Unit tests
at: The same style covers the policy from Lesson 8.3
One function, one fact per test. Error messages are what the model reads to recover, so test their content. The same style covers policy, jail and budgets.

## Integration tests with a cassette
at: A unit test cannot tell you that the loop sends the tool result back
Run the whole loop on recorded responses; an expect block says what the harness must have sent, and problems collect on the model.

## What a cassette proves
at: Note what they prove and what they do not
They prove the harness is right for that response, not that a live model would choose it. A stub should check what it is sent and raise when its script runs out.

## What not to test
at: The exact wording of a model's answer
Skip exact wording, live tool choice, provider internals and code you did not write. A test fails when a person broke the harness; an eval when the model did worse.

## Why it matters
at: A fast base makes the rest trustworthy
Fast tests make eval scores trustworthy, make failures reproducible, treat error text as an interface and make framework upgrades checkable.

## In Dispatch
at: You write no new Dispatch module here
You add tests/test_harness.py with unittest. Earlier checks are integration tests written for you; yours cover the cases they miss.
