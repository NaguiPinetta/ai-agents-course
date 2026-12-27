# Key points · 15.4 Prompt and agent versioning

## What this lesson covers
at: what the version of an agent really is
Version the whole agent as one manifest with a content hash, record it in every trace, roll out behind evals and roll back.

## What changes when an agent changes
at: Ask what could make last week's run go differently this week.
Prompt, tool descriptions and schemas, skills, model id and settings, policy and tool order can each change a trajectory. Version all of them together.

## One manifest, one hash
at: A content hash is a short fingerprint of the bytes of a file
Hash each part, then hash the list of part hashes. You get a version for the whole agent and a record of which part moved.

## The manifest in code
at: 12 hex characters from the canonical JSON text of any value.
Canonical JSON text, sha256, 12 hex characters. `changed()` names the parts whose hash differs, including added and removed parts.

## Three details
at: Three details make the hash trustworthy.
Sorted keys, so key order is not a change. Lists keep order, because tool order is what the model sees. No secrets in the manifest.

## The model id is a version too
at: Anthropic documents every Claude model ID as a pinned snapshot
Pinned ids will be retired, so a model change is a deliberate release. Put settings such as effort in the manifest: defaults differ by model.

## Version in every trace
at: A version nobody can see is no use at two in the morning.
Put the manifest version on the root span, for example `gen_ai.agent.version`, and store the manifest's contents by hash.

## Roll out in steps
at: A new version earns traffic in steps
Offline evals against the current version, shadow runs with side effects off, a canary share, then everyone.

## The four steps
at: on the candidate and on the current version, on the same cases
Offline: no case that passed may fail, and cost and time stay within limits. Shadow: replay with side effects off. Canary: about 5 percent by task id. Then everyone, with the old version kept for weeks.

## Gates and samples
at: Small samples lie, in both directions.
Decide in advance how many tasks you need before deciding. Twenty canary tasks cannot show a two-point change.

## Roll back by pointing
at: If the version is a manifest, rollback is changing which manifest is live.
Keep the previous version, write the trigger, name the person who may flip it, and let a run finish on the version it started on.

## Why it matters
at: "What changed?" is the first question in every incident.
A manifest answers it at once, makes quiet drift visible, gives evals a subject and shows what to re-test before a model retires.

## In Dispatch
at: Dispatch has all five parts as files
Prompt, tools, skills, model id and policy are all files or settings. You write a small script that builds the manifest.
