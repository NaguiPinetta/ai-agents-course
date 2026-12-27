# Key points · 8.5 Approvals people actually read

## What this lesson covers
at: what makes an approval worth asking for
The effect instead of JSON, facts from the harness, diffs, what cannot be undone, batches bound to what was shown, approval fatigue, and the lethal trifecta.

## An approval is a screen
at: What the person sees decides whether asking helps.
Raw arguments are honest but hide what matters: who receives it, whether the ticket is open, whether it can be undone. Nobody looks that up forty times a day.

## Show the effect
at: Turn ids into the names, addresses and amounts
Look facts up in the harness, never from the model's text; show the whole payload; keep the raw arguments one click away.

## Writes are diffs
at: show a unified diff with a little context, and the size
A small diff is reviewable, a whole file is not. Long new files get a count and a link to the full text in `out/`.

## Reach and reversibility first
at: Put reach and reversibility on the first lines
Recipients, money and whether it can be recalled come first. Warnings come from facts the harness checks, not from the model.

## Batch, and bind the yes
at: Twelve refund replies with the same template should be one decision
Batch only calls with the same tool and risk, one line per item. Fingerprint each call; only approved fingerprints run.

## A changed call asks again
at: The third reply changed after the person looked at it
A call that differs from what the person saw does not ride on their yes.

## Approval fatigue
at: When almost everything asks, people stop reading and click yes
Measure approval rate, time to answer and asks per run per tool. Rubber-stamped tools move to allow behind a sandbox, or get a better screen.

## The lethal trifecta
at: Simon Willison named it in June 2025
Private data, untrusted content and a way to communicate out. With all three, the way out stays behind a person and the screen shows the full payload.

## Why it matters
at: A person approving raw JSON approves what they can guess
Facts from the harness resist manipulation, fatigue is measurable, and some asks are not negotiable.

## In Dispatch
at: In this lesson you give it a screen
`approve()` renders `send_reply` as its effect, with facts from Dispatch's world, and you read approval numbers from the trace.
