# Key points · 14.1 Prompt injection and jailbreaks in agents

## What this lesson covers
at: why an agent that reads text from
Why an agent that reads outside text can be given orders by it, direct against indirect injection, the four doors into Dispatch, why the model cannot sort data from instructions, and how a jailbreak differs.

## The model reads a stranger's order
at: What the model actually reads. Dispatch's new
Ticket T-2001 holds a stranger's order in a field the agent was told to read. The harness hands it to the model as a tool result.

## A label is not a barrier
at: tool label tells the model where the
The `tool` role label says where text came from, not that it is only data. The model follows instructions it finds in its context.

## Direct and indirect
at: Injection, and splits it in two. In
Direct: the user's own input changes behaviour (ask: is this user authorized?). Indirect: outside content carries the order (ask: who wrote it?). OWASP LLM01 covers both; RAG and fine-tuning do not fully mitigate it.

## Agents act
at: Why agents raise the stakes. A chatbot
A chatbot that obeys says something wrong; an agent acts with the permissions you gave it. Four doors in Dispatch: ticket bodies, public docs, fetched pages, MCP tool descriptions.

## A fifth door: memory
at: A fifth door opens when the agent
A note saved from untrusted text and read later is untrusted text with a longer life.

## No seam between data and instructions
at: Why the model cannot sort data from
A window has no seam between a query and its values. Delimiters help a little; no one knows how to stop injection reliably, so design as if the model sometimes obeys.

## Jailbreak versus injection
at: A jailbreak is a different problem. A
A jailbreak targets the model's own safety training; an injection borrows your harness's authority. For jailbreaks you pick and test a model; for injection you change the system around it.

## What helps
at: page names seven strategies, among them least
OWASP names seven strategies. Least privilege, human approval and segregating external content are the ones that change what an obeyed injection can do.

## Why it matters
at: The attacker needs no account. Anyone who
Whoever can write to a source can write to the context. Wording does not close the hole. Damage follows permissions, and the victim is rarely the author.

## In Dispatch
at: given, not written by you. It adds
You get `world_untrusted.py`: inbound tickets, public docs, `send_email`, `fetch_url` and `untrusted_source()`. Nothing changes behaviour yet; you map the doors.
