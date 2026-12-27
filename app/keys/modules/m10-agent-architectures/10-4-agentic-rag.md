# Key points · 10.4 Agentic RAG

## What this lesson covers
at: retrieval as a tool the model calls zero, one or many times
Retrieval as a tool, query rewriting, a sufficiency rule in code, and checkable citations, with the cost and failure modes of the loop.

## Where single-shot breaks
at: It breaks in four ways.
Wording mismatch, a multi-part question, wrong first results nobody revisits, and no retrieval needed at all.

## Retrieval as a tool
at: The model contributes three things a fixed pipeline lacks
It rewrites the query from what it learned, splits multi-part questions into searches, and decides when to stop.

## Results are evidence with ids
at: The harness keeps the set of ids it has returned.
Every document carries its id, and that set is the only thing the model may cite.

## A sufficiency rule
at: should not be left to the model alone
Write the rule in code, such as two documents above a minimum score. It is a floor: with less, answer "not enough" or hand over. A round limit is the ceiling.

## No progress and citations
at: A rewrite that returns the same query is the loop going in circles
Stop on a repeated query. A cited id that was never returned is invented, and one line of code catches it.

## What it costs
at: Three rounds is four calls where single-shot made one
Each round adds a call and tool results to a re-sent conversation. Measure rounds per question, insufficient endings and bad citations.

## A middle road
at: Retrieve once before the model starts
Retrieve once up front and expose the tool too, so the fast path stays fast.

## Untrusted documents
at: Retrieved text is data.
It should never add tools, change the policy or be obeyed.

## In Dispatch
at: Dispatch already has the tool
`search_docs` already returns ids. The sufficiency check, no-progress stop and citation check are the new rules.

## Citation tracking
at: Each piece of evidence is stored with the round
Store the round and query with each piece of evidence, then flag any cited id that was never returned, and check quotes against the text.

## Why it matters
at: Customers and documents rarely use the same words.
A rewrite loop fixes vocabulary mismatch; a code stop rule sets quality; citations are checkable; the loop has a price.
