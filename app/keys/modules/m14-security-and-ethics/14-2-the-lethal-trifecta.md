# Key points · 14.2 The lethal trifecta

## What this lesson covers
at: the three things that together let an
The three legs of the trifecta, how to break them, taint tracking as a hook, why a read tool can be a way out, and redacting logs.

## Three legs
at: Simon Willison named a dangerous
Private data, untrusted content, and a way to communicate outward. With all three in one run, a stranger's text can send your data to the stranger. Remove any leg and that attack has no path.

## A URL is a message
at: The last row surprises people. fetchurl is
`fetch_url` is marked read, yet a query string delivers data to the server. A tool's declared effect is not where its arguments end up.

## The attack, step by step
at: model did what the text said, with
An obedient model reads the hostile ticket, reads another customer's ticket, emails and fetches the data out, then sends the honest reply.

## Three ways to cut a leg
at: Cut the private data. Scope the run
Scope the run to one ticket, keep untrusted text out of runs with private data, or restrict the way out. The last is the one you can most often enforce in code.

## Follow the run
at: a static rule is not enough. A
A run starts clean and turns dangerous at some step. One flag, tainted, set by the harness at the first untrusted result, never cleared.

## The guard in code
at: The hook shape is the one from
`observe` sets taint after every tool; `check` decides before every outward tool once tainted.

## Deny or ask
at: Deny when there is no good reason
Deny when there is no good reason for the call. Ask when it is legitimate but the run is no longer trusted, and show the whole body.

## Two limits
at: The trusted list is a bet. Portal
The trusted list is a bet; taint is coarse and raises approval load. A third limit, the reply body itself carrying data, is the next lesson.

## Logs are a way out too
at: Logs are a way out too. The
Traces leave the place where data was protected, so `log_line` redacts what is written.

## The redactor's limits
at: The model still reads the real text; only
Redact the log copy only; the model needs the real text. Regexes miss names, spelled-out and URL-encoded addresses. Keep content capture off as the first layer.

## Why it matters
at: cannot stop the model from obeying, but
You cannot stop obeying but you can stop what it does. Where a tool sends data matters more than its name. Danger moves during a run. Logs leak too.

## In Dispatch
at: The class Guard has four things for
You write `guard.py`: observe, check, redact and log_line. The check drives its own loop over three cassettes.
