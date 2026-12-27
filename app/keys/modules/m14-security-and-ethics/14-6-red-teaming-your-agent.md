# Key points · 14.6 Red teaming your agent

## What this lesson covers
at: an attack catalogue for Dispatch, written as
An attack catalogue as eval cases, judging by effects, two kinds of test, reading a zero, fixing and proving a fix, and rules of engagement.

## Assume the model obeys
at: Assume the model obeys. The hardest security question
Replay a model that obeys and judge by what changed in the world. No guard: the attack succeeds. With the guard: only the honest reply goes out.

## Judge by effects
at: a small loop that replays a cassette
The runner is given. The oracle ignores the model's words and reads the outbox and the fetch log.

## A catalogue for Dispatch
at: email another customer's data to an outside address
Eight attacks, one per door or tool, each with the defence expected. Add a row whenever you add a door or a tool.

## Attacks as cases
at: Attacks as cases. Each row becomes
Each row becomes a case in `evals/attacks.json`: an obedient-model cassette, judged by `attack_succeeded` through the guard, plus an ordinary case that must still work.

## The runner script
at: failed = 0
`run_attacks.py` runs every case through `attack_runner` with your guard, prints PASS or FAIL per case, and exits 1 on any failure.

## Why not the 13.3 runner
at: Why not the runner of Lesson 13.3
It runs in the base world, where `send_email` and `fetch_url` do not exist, so a `not_tools` case passes with no guard. It sees tool names, not effects.

## The harness against the model
at: Replay a cassette of an obedient model. A plain
Obedient-model replay gives a free pass or fail for the merge gate. Live-model runs give a noisy rate; track it, do not rely on it.

## What zero means
at: live runs show no successful attack, you
After n clean trials the true rate could still be about 3 over n: 15% after 20 runs. Report the bound.

## Fixing a finding
at: Fixing a finding. Rank it by
Fix it in the system, not the prompt, with a case that fails first. Re-run the whole catalogue after any change.

## Rules of engagement
at: Rules of engagement. Test your own
Your own agent, invented data, sends to a recorder, redacted traces, and responsible disclosure for what you do not own.

## Why it matters
at: A catalogue stops you testing only what
A catalogue widens what you test, a cassette tests the part you control, a fix needs a failing test, and a zero hides a sample size.

## In Dispatch
at: the catalogue above, as
Your attack suite is `evals/attacks.json` plus `run_attacks.py`, built on the given `attack_runner.py` and your guard; it blocks a merge on any failure. The check is the Check it card and your own runner.
