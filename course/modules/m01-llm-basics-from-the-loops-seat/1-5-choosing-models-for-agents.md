# Lesson 1.5 · Choosing models for agents

**Covers:** what a loop needs from a model that a single call does not, how to compare candidates by cost per run and task success instead of price per token, open versus closed models for agents, when fine-tuning beats prompt work, and where embeddings, RAG and vector search sit in an agent. **Does not cover:** routing different steps to different models in production ([Lesson 15.1](../m15-agents-in-production/15-1-cost-management-and-model-routing.md)), agentic RAG ([Lesson 10.4](../m10-agent-architectures/10-4-agentic-rag.md)), or building the evals you choose with ([Lesson 13.3](../m13-evaluation-and-testing/13-3-trajectory-evaluation.md)).
**Builds on:** AI Engineering L05 (embeddings), Module 03 (retrieval and RAG systems) and L81 (self-host or API: a cost model). Here the question is narrower: which model should sit inside this loop?

## 1 · The idea

**A loop asks more of a model than a call does.** One good answer is not enough. The model must choose the right tool from a list, fill its arguments correctly, read a tool result it did not expect, recover from an error, and know when to stop, all while the context grows turn by turn (Lessons 1.1 and 1.2). A model that is excellent at single answers can still loop, call the same tool three times, or stop early. These are properties of the model in your harness, with your tools, so a leaderboard cannot measure them for you.

**Compare per run, not per token.** Lesson 1.2 showed that a run's cost is its price per token times a token count that grows with the square of the turns. A cheaper model that needs twice the turns, or fails one run in five and is retried, can cost more per finished task. The useful comparison is a small table built from your own runs. The numbers below are hypothetical, for three made-up candidates on the same 50 Dispatch tickets:

```text
candidate   passed   avg turns   cost per run   p95 time   open weights   strict tools
model-a      47/50      4.1         $0.090         38 s         no            yes
model-b      41/50      6.3         $0.052         51 s         no            yes
model-c      39/50      7.0         $0.035         64 s         yes           no
```

Cost per finished task is cost per run divided by the pass rate: about $0.096 for model-a, $0.063 for model-b and $0.045 for model-c. Which one wins depends on what a failure costs. If a failed run means a person redoes the ticket, eight more failures in 50 may cost far more than the savings. Write the requirement first, such as "passes at least 90% and answers within 60 seconds", then pick the cheapest model that meets it.

```python
def pick(candidates, min_pass, max_seconds):
    ok = [c for c in candidates if c["pass_rate"] >= min_pass and c["p95_s"] <= max_seconds]
    return min(ok, key=lambda c: c["cost_per_run"])["name"] if ok else None
```

**Open and closed models.** A **closed model** is used through the provider's API; you never hold the weights. An **open-weight model** publishes its weights, so you can run it on your own hardware or with a hosting provider of your choice. For agents the trade-off has specific edges:

- **Data and control.** Open weights can run where your data already lives, and the model does not change under you. A closed model can be updated or retired on the provider's schedule, so pin versions and re-run your evals when they change.
- **The API features your harness uses.** Strict tools, prompt caching, server-side tools and reasoning that survives tool calls (Lessons 1.2 to 1.4) are provider features, not model features. Running open weights yourself means checking which of them your serving stack offers, or building them.
- **The cost shape.** An API bills per token. Self-hosting bills per hour of hardware whether the agent is busy or not. AI Engineering L81 built that comparison; a long agent run moves it, because it uses many more tokens per task.

Neither is better in general. Many teams use both: a closed model for the hard planning turns and an open one for narrow, high-volume steps.

**Prompts first, fine-tuning later.** **Fine-tuning** trains a model further on your examples. For an agent, the first levers are cheaper and faster to change: the system prompt, the tool names and descriptions (Module 3), a few examples of good calls, and the structure of tool results. Each change takes minutes and is tested with the same eval. Fine-tuning earns its cost when one narrow step runs very often, a smaller tuned model can match a large one there, and you have hundreds of good examples and an eval to prove it. Its costs are real: collecting and cleaning data, a training run, a new eval cycle, and a re-tune whenever you move to a newer base model. Ask first whether the failure is in the model at all, or in the harness around it.

**Where embeddings, RAG and vector search fit.** An **embedding** is a vector that places text with similar meaning near each other; **vector search** finds the nearest ones; **RAG** puts what was found into the prompt. AI Engineering Module 03 built that pipeline for a single question. In an agent it changes place. Retrieval stops being a fixed step before the model and becomes a tool the model chooses to call, as often as it needs, with queries it writes itself. Dispatch's `search_docs` is that kind of tool, implemented with plain keyword matching. You could swap in embeddings without touching the loop. Choosing the embedding model is a separate decision from choosing the agent's model, measured with retrieval metrics, not task success. Module 10 turns this into agentic RAG ([Lesson 10.4](../m10-agent-architectures/10-4-agentic-rag.md)), and Module 6 uses the same tools for memory ([Lesson 6.6](../m06-context-and-memory/6-6-maintaining-memory-rag-vector-databases-user-profiles-and-files.md)).

## 2 · Why it matters

- **The model is the easiest part to swap.** With a thin adapter (Lesson 2.2) and a cost meter (Lesson 1.2), a model change is a config change plus an eval run. Keep it that way.
- **Benchmarks do not run your tools.** Public scores are a starting shortlist. Only runs on your own tasks, in your own harness, tell you the pass rate and the cost per run.
- **Fine-tuning hides harness bugs.** A tuned model can learn to work around a confusing tool description. Fix the description first; it helps every model.
- **Retrieval is a tool decision.** Putting search behind a tool keeps the loop the same whether the search is keywords, embeddings or both.

## 3 · In Dispatch

Dispatch does not pick a model yet. Its cassettes record one model name per provider, and the adapters in `dispatch/model.py` keep provider shapes out of the loop, which is what makes a later comparison cheap. The cost meter from Lesson 1.2 gives you cost per run. Pass rate comes later, from the eval suite in Module 13. In this lesson you fill the model rows of the loop cost sheet for Dispatch.

## 4 · Try it

The Code card in this lesson runs in your browser; this part runs on your computer.

1. In your Dispatch copy, list the model name and the provider of every cassette:

```bash
cd ~/dispatch
python3 -c "
import json, pathlib
for p in sorted(pathlib.Path('cassettes').glob('*.json')):
    c = json.loads(p.read_text())
    print(p.stem, c['provider'], c['steps'][0]['response'].get('model'))"
```

2. Open the [loop cost sheet](../../kit/loop-cost-sheet.md) and fill the "candidate models" table for Dispatch with two models you could use at work. Leave pass rate as open: you will measure it in Module 13.
3. Write your requirement in one line: the minimum pass rate and the longest acceptable run time.

**What you should see:** (1) One line per cassette, each with `anthropic` or `openai` and the model name recorded in it. The loop never reads those names; only the adapter cares about the provider. (2) A table with prices dated and sourced, and pass rate marked open. (3) A requirement you can test, not "the best model".

## 5 · Check yourself

1. Why can a cheaper model cost more per finished task? **It may need more turns, which grow input roughly with their square, and failed runs must be paid for and redone.**
2. Name one thing your harness may lose when you move from a provider's API to self-hosted open weights. **Provider features such as strict tools, prompt caching or preserved reasoning, unless your serving stack offers them.**
3. What should you try before fine-tuning an agent's model? **The system prompt, tool names and descriptions, examples, and the shape of tool results, each tested with an eval.**
4. In an agent, where does retrieval usually sit? **Behind a tool the model chooses to call, with its own queries, rather than as a fixed step before the model.**
5. Is the embedding model chosen by the agent's task success? **No. It is chosen with retrieval metrics; the agent's model is chosen with task success and cost per run.**

## 6 · Use it at work

For one agent you own or will own, write the requirement the model must meet (pass rate, time, data rules) and list two candidate models with dated prices. Record both in section 1 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open, and keep the table in the [loop cost sheet](../../kit/loop-cost-sheet.md). If you have no agent yet, fill it for Dispatch.

<details>

<summary>Sources and further reading</summary>

- No vendor facts are stated in this lesson. The candidate table uses hypothetical models and numbers.
- AI Engineering L05 (embeddings), Module 03 (retrieval and RAG systems) and L81 (self-host or API) for the background this lesson builds on.
- roadmap.sh, AI Agents roadmap: node names "Open vs closed models", "Fine-tuning vs prompt engineering", "Embeddings", "RAG" and "Vector search" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

Which model should sit inside your loop? It's a different question from which model gives the best single answer.

A loop asks more. The model has to pick the right tool from a list, fill in the arguments, read a result it didn't expect, recover from an error, and know when to stop. And it has to do that while the context keeps growing, turn after turn. A model that's brilliant at one-shot answers can still loop, call the same tool three times, or give up early. Those are properties of the model in your harness, with your tools. No leaderboard measures that for you.

[ pause ]

So compare per run, not per token. Remember: a run's cost grows with the square of its turns. A cheaper model that needs twice as many turns, or fails one run in five, can cost more for each task that actually gets done.

Build a small table from your own runs. Pass rate. Average turns. Cost per run. Slowest time. Then divide cost by pass rate to get cost per finished task. Write your requirement first, something like "passes ninety percent, answers inside a minute", and pick the cheapest model that meets it.

[ pause ]

Open or closed? With open weights you can run the model where your data lives, and it won't change under you. With a closed model, the provider can update or retire it, so pin the version and rerun your evals. But watch the features your harness leans on: strict tools, prompt caching, reasoning that survives tool calls. Those belong to the provider's API, not to the model. Self-host, and you'll need your serving stack to offer them, or you'll build them. Many teams use both kinds.

Fine-tuning? Not first. Start with the cheap levers: the system prompt, tool names and descriptions, a few good examples, the shape of tool results. Each change takes minutes and you test it with the same eval. Fine-tune when one narrow step runs constantly and a smaller tuned model can match a big one there. And ask whether the failure is really in the model, or in the harness around it.

[ pause ]

Last, embeddings, vector search and RAG. You built that pipeline before, for one question at a time. In an agent it moves. Retrieval becomes a tool the model chooses to call, as often as it needs, with queries it writes. Dispatch's search docs tool works that way, with plain keywords. Swap in embeddings and the loop doesn't change. And the embedding model is its own choice, judged by retrieval quality, not by task success.

That's Module 1. Next, you build the loop itself.

</details>
