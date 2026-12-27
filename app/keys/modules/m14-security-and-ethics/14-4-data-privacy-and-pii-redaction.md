# Key points · 14.4 Data privacy and PII redaction

## What this lesson covers
at: model provider, logs and traces, memory, eval
Where agent data goes, sending less, reversible pseudonyms, retention for every copy, useful redaction, and what a regex cannot find.

## Count the copies
at: holds an e-mail address, a phone number
One ticket lands in the model request, the trace, memory, eval sets and screenshots. The safeguards of the original do not travel with the copies.

## Send less
at: send less. The cheapest personal data to
The cheapest data to protect never enters the context. Let tools return only the fields the task needs.

## A vault of pseudonyms
at: the model sees tokens, the harness keeps the real values
The model sees `[email_1]`; the harness keeps the mapping and restores real values at the edge.

## A restore is a privilege
at: attacker's address got a token too, and
The attacker's address gets a token too and is restored just as faithfully. Run the guard before you restore.

## What goes to the provider
at: What goes to the provider. Anything in
Ask five questions of every provider: retention, training use, region, other handlers, a no-retention mode. Defaults can send traces to a vendor.

## Redaction that stays useful
at: Redaction that keeps the trace useful. A
Numbered placeholders keep a trace debuggable. Test upper-case addresses, ids, dates, Luhn look-alikes and double redaction.

## What the redactor must survive
at: an address in upper case or mixed case is the same
Upper-case addresses, ids, dates, Luhn look-alikes and double redaction. A pattern still misses names, street addresses, spelled-out and URL-encoded ones; redaction lowers exposure, it does not make a trace publishable.

## Law, and who to ask
at: Law, and who to ask. Data protection
This lesson states no legal requirement. Ask a data protection contact which rules apply, and record the answer or mark it open.

## People in the data
at: People in the data. The customer in
People did not choose to be in a model's context. Say so, tell recipients when a reply was drafted by an agent, and name who is accountable.

## Why it matters
at: The trace is the biggest copy. Written
The trace is the biggest copy, less in means less out, defaults are decisions, and useful redaction is designed.

## In Dispatch
at: redactor stays the check for the log
No new local check. The `seen` dict gives log lines numbered placeholders; a data-flow table joins your threat model.
