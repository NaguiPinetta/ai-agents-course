# Lesson 10.4 · Agentic RAG

**Covers:** retrieval as a tool the model calls zero, one or many times, how that differs from single-shot retrieval, query rewriting, a sufficiency rule written in code, tracking which documents were actually retrieved so citations can be checked, and the cost and failure modes of the loop. **Does not cover:** chunking, embeddings and retrieval pipelines (AI Engineering Module 03), memory stores that are written during runs ([Lesson 6.6](../m06-context-and-memory/6-6-maintaining-memory-rag-vector-databases-user-profiles-and-files.md)), or text in retrieved documents that tries to steer the model ([Lesson 14.1](../m14-security-and-ethics/14-1-prompt-injection-and-jailbreaks-in-agents.md)).
**Builds on:** AI Engineering Module 03 (retrieval and RAG systems: chunking, embeddings, retrieval pipelines, answering from retrieved text) and Lesson 6.6 (scoring with a minimum score; the point where retrieval becomes a loop). Here the retrieval pipeline is a given. The question is who decides to call it, how often, and when to stop.

## 1 · The idea

**Single-shot RAG.** The harness takes the user's question, retrieves the top few documents, pastes them into the prompt and calls the model once. The number of calls is fixed, the cost is predictable, and for many questions it is exactly right. It breaks in four ways. The question's words do not match the document's words. The question has two parts and one search finds only one of them. The first results are the wrong ones and nobody looks again. Or no retrieval was needed at all. Try Dispatch's own `search_docs` on three phrasings of problems its docs do cover:

```text
'customer cannot sign in'                              -> no matching docs
'sso invalid audience'                                 -> [sso-setup] SSO: the audience in the identity provider must be ...
'how do I get my money back for a double charge'       -> [refund-policy] Refunds: a duplicate charge is refunded in full ...
```

The first query describes the SSO problem in different words, and the search finds nothing. A person would search again with "SSO". Agentic RAG lets the model do that.

**Retrieval as a tool.** Instead of the harness retrieving once before the model starts, retrieval becomes a tool, like `search_docs`. The model decides whether to call it, with what query, and whether to call it again after reading the results. The ReAct paper ([Lesson 10.1](10-1-react.md)) used a Wikipedia API this way on HotpotQA and fact verification: look something up, read it, decide what to look up next. The model contributes three things a fixed pipeline lacks: it **rewrites the query** from what it learned ("sign in" becomes "SSO audience"), it **splits a multi-part question** into searches, and it **stops** when it has enough or says it has not.

**What the harness still owns.** A model left alone with a search tool can search too little (answer from memory), too much (eight searches for a one-document question), or forever. Four pieces of code keep it honest.

1. **Results are evidence with ids.** Every tool result starts each document with its id, as `search_docs` does: `[refund-policy] ...`. The harness keeps the set of ids it has returned. That set is the only thing the model may cite.
2. **A sufficiency rule.** "Do I have enough?" should not be left to the model alone. Write the rule in code: for example, at least two distinct documents above a minimum score. The rule is a floor: with less evidence than the rule asks for, the run answers "I could not find enough" or hands over to a person, and it does not guess. A round limit is the ceiling. Write the retrieval loop with both in the Code card below.
3. **A no-progress rule.** A rewrite that returns the same query is the loop going in circles (the doom loop of [Lesson 7.5](../m07-loop-control/7-5-control-flow-budgets-circuit-breakers-and-doom-loops.md)). Stop, and say so.
4. **Citation tracking.** Each piece of evidence is stored with the round and the query that found it. When the answer cites `[refund-faq]` and that id was never returned, the citation is invented. Code can catch that, and it can also check that a quoted phrase appears in the document text.

This is what the loop above produces for the question "how long does a duplicate charge take to refund", over four small documents, when the rewrite step is a stub that returns "finance billing system":

```python
{'stop': 'sufficient',
 'evidence': [{'id': 'refund-policy',  'round': 1, 'score': 0.314, 'query': 'how long does a duplicate charge take to refund'},
              {'id': 'refund-process', 'round': 2, 'score': 0.397, 'query': 'finance billing system'}],
 'queries': ['how long does a duplicate charge take to refund', 'finance billing system'], 'rounds': 2}
```

The first query found one document, which was not enough under the rule. The rewrite found the second. And a cited `[refund-faq]` is flagged, because only the two ids above were ever retrieved. The scorer here is the bag-of-words cosine from Lesson 6.6, so everything runs offline. At work the scorer would be your embedding or hybrid search; the loop around it does not change.

**What it costs.** Single-shot RAG is one retrieval and one model call. The loop is one model call per round, plus every tool result added to a conversation that is re-sent each round ([Lesson 1.2](../m01-llm-basics-from-the-loops-seat/1-2-token-pricing-why-a-20-turn-run-costs-more-than-20-calls.md)). Three rounds is four calls where single-shot made one, and the latency varies per question. Measure what you get for it: the share of questions that needed more than one round, the share that ended insufficient, and the share of answers with a bad citation. If almost every question is answered by round one, you are paying for a loop you do not use.

**A middle road.** Retrieve once before the model starts, as in single-shot, and expose the tool as well. The model sees good evidence at once, and calls for more only when the first results are thin. This keeps the fast path fast.

**The documents are untrusted.** Whatever a search returns goes into the model's context, so a document can contain text written to steer the model. Retrieved text is data. It should never add tools, change the policy, or be obeyed because it sounds like an instruction.

## 2 · Why it matters

- **Vocabulary mismatch is common.** Customers and documents rarely use the same words. A rewrite loop fixes what a better embedding only reduces.
- **A stop rule in code is a quality rule.** Without a floor the model answers from thin evidence with confidence. Without a ceiling it searches until the budget is gone.
- **Citations are checkable.** "Every cited id was retrieved" is one line of code, and it is the cheapest defence against a fabricated source.
- **The loop has a price.** More calls, variable latency and more tokens per answer. Count them before you replace a pipeline that works.

## 3 · In Dispatch

Dispatch's loop does not change in this lesson; it stays at v7. Dispatch already has the tool, `search_docs`, with ids in its results. This lesson adds the rules around it: the sufficiency check, the no-progress stop and the citation check. They go into the drafter and researcher you finish in Lesson 10.5.

## 4 · Try it

The Code card in this lesson runs in your browser, and it is this lesson's check. This part runs on your computer and takes about 10 minutes.

1. From your Dispatch folder, run `search_docs` on four queries and read the results:

```bash
python3 -c "
from dispatch.tools import search_docs
from dispatch.world import World
w = World()
for q in ['customer cannot sign in', 'sso invalid audience', 'how do I get my money back for a double charge', 'duplicate charge refund']:
    print(repr(q), '->', search_docs(w, q)[:80].replace(chr(10), ' | '))"
```

2. For the first query, write the query you would try next. Run it.
3. Write down a sufficiency rule for the question "why can nobody at Okafor log in with SSO": how many documents, from which kinds, and what the run does when the rule is not met.
4. Open `cassettes/2.2-happy.json` and look at the `search_docs` call. Is the query the question's own words, or a rewrite? Does the next model step cite the document by id?

**What you should see:** (1) `no matching docs` for the first query and a document for each of the others. (2) A query with a shared word, such as "SSO login", finds `sso-setup`: you did what the rewrite step does. (3) For example "at least one document that explains the error, and the ticket itself; otherwise ask a person". (4) The query is a rewrite ("refund duplicate charge", not the customer's sentence), and the reply states the five-business-day promise the document gives. There is no id in the reply text, which is what a citation rule would add.

## 5 · Check yourself

1. What does the model contribute in agentic RAG that a fixed pipeline lacks? **It rewrites the query from what it learned, splits multi-part questions, and decides when to stop.**
2. Why is the sufficiency rule written in code and not only in the prompt? **A model alone may answer from thin evidence with confidence; a code rule sets a floor, and a round limit sets a ceiling.**
3. How do you catch an invented citation? **Keep the set of ids the tool returned, and flag any cited id that is not in it.**
4. What does a rewrite that returns the same query mean? **No progress: the loop is going in circles, so stop and say so.**
5. When is single-shot RAG the better choice? **When almost every question is answered by one retrieval, and cost and latency must be predictable.**

## 6 · Use it at work

For one question type your agent answers from documents, decide how many documents count as enough, what the agent does when that is not met, and how many rounds it may use. Then check one real answer: are its citations all in the retrieved set? Record the rules in section 10 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open, and fill section 4 of the [architecture decision record](../../kit/architecture-decision-record.md). If you have no agent yet, do it for Dispatch's doc search.

<details>

<summary>Sources and further reading</summary>

- Yao and co-authors, "ReAct: Synergizing Reasoning and Acting in Language Models", first submitted 6 October 2022: https://arxiv.org/abs/2210.03629 (interaction with a simple Wikipedia API on question answering and fact verification; checked 2026-12-18).
- Anthropic, Effective context engineering for AI agents (September 29, 2025): https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents (just-in-time retrieval through tools; checked 2026-12-18).
- roadmap.sh, AI Agents roadmap: node names "RAG" and "Agentic RAG" only.

The sufficiency rule, the evidence format and the numbers in this lesson are the course's own. All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

Normal retrieval-augmented generation has a simple shape. Take the question. Search once. Paste the top results into the prompt. Call the model one time. It's cheap, it's predictable, and it's often exactly right.

Then a customer writes: nobody can sign in. Your docs say S-S-O. Your search finds nothing, because "sign in" and "S-S-O" share no words. A person would search again, with a better word. A one-shot pipeline can't.

So agentic RAG makes retrieval a tool. The model decides whether to search, what to search for, and whether to search again after reading what came back. It rewrites its own query. It splits a two-part question into two searches. And it decides when it has enough. This is the ReAct idea from the first lesson of this module, applied to search.

[ pause ]

But a model alone with a search tool can go wrong in three ways. It searches too little, and answers from memory. It searches too much. Or it searches forever. So the harness keeps four pieces of code.

One: results are evidence, with ids. Every document comes back tagged with its id, and the harness remembers every id it returned.

Two: a sufficiency rule. Don't leave "do I have enough?" to the model alone. Write it down: at least two documents above a minimum score. That's the floor. If you can't meet it, say "I could not find enough", or hand over to a person. Don't guess. And a round limit is the ceiling.

Three: a no-progress rule. If the rewrite is the same query as before, you're going in circles. Stop.

Four: citation tracking. The answer cites a document by id. If that id was never returned, the citation is made up, and one line of code can tell.

[ pause ]

What does it cost? One-shot is one call. The loop is a call per round, plus every result added to a conversation that gets re-sent each time. Three rounds can be four calls. So measure: how many questions needed more than one round? How many ended without enough evidence? How many answers had a bad citation? If nearly everything is answered in round one, you're paying for a loop you don't use.

A good middle road: retrieve once up front, and give the model the tool as well, for when the first results are thin.

And remember, whatever a search returns goes into the context. A document can contain text meant to steer the model. It's data, never orders.

In the browser, you'll write the loop with the sufficiency rule, the no-progress stop, and the citation check.

Next: more than one agent. Orchestrators, workers, and what it all costs.

</details>
