# Lesson 6.6 · Maintaining memory: RAG, vector databases, user profiles and files

**Covers:** how a memory store differs from a document index, three shapes for long-term memory (files, a user profile, a search index), retrieval that scores memories (lexical, embeddings, hybrid, plus recency), keys and upserts so a fact is updated rather than duplicated, namespaces per user and team, and keeping every copy in sync when a memory changes. **Does not cover:** chunking, embeddings and retrieval pipelines for documents (AI Engineering Module 03 and L17), the agent deciding when and how to retrieve ([Lesson 10.4](../m10-agent-architectures/10-4-agentic-rag.md)), forgetting and poisoning ([Lesson 6.7](6-7-forgetting-and-aging-strategies.md)), or the kinds of memory ([Lesson 6.5](6-5-short-term-and-long-term-memory-episodic-and-semantic.md)).
**Builds on:** AI Engineering L45 (vector memory and retrieval, memory compression, entity memory) and L22 (memory retrieval and management). Those lessons designed the stores. Here you build one into a harness, with tools the model can call, and check it across two runs.

## 1 · The idea

**Memory is retrieval, with writes.** A RAG index over documents is built once and read many times; its items are long and rarely change. A memory store is the opposite. Its items are short facts, it is written during and after every run, the same fact gets updated ("the contact is now Bola"), and every item belongs to someone: a user, a customer, a team. The retrieval ideas carry over from AI Engineering. The maintenance does not, and that is where memory stores go wrong.

**Three shapes.** Most agents need one or more of these:

| Shape | Holds | Read | Good until |
|---|---|---|---|
| Files (JSON or Markdown) | keyed facts, notes | by key, by keyword, or the whole file | a few thousand items; then search gets slow and the file hard to review |
| User profile | a fixed set of fields: name, role, language, preferences | always loaded, after the system prompt | it grows past a short block; then move the long tail into the store |
| Search index (lexical, vector or both) | many short facts or episodes | top *k* by score | there is no limit on size; the limit is keeping it in sync |

Files win more often than people expect. A JSON or Markdown file is readable by the team, diffable in review, easy to back up and easy to delete from. As of December 2026, Anthropic's memory tool is file-shaped on purpose: the model asks to `view`, `create`, `str_replace`, `insert`, `delete` or `rename` files under `/memories`, and your code maps that path onto storage you control.

**Scoring a memory.** Retrieval ranks memories against what the agent is doing now. The simplest scorer counts shared words. A bag-of-words cosine is that idea, normalised for length:

```python
def vec(text):
    return Counter(w for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) > 2)

def cosine(a, b):
    dot = sum(n * b[w] for w, n in a.items())
    norm = math.sqrt(sum(n * n for n in a.values())) * math.sqrt(sum(n * n for n in b.values()))
    return dot / norm if norm else 0.0
```

Against four Dispatch memories, for the query "okafor cannot log in, sso broken again":

```text
0.31  customer:okafor:sso
0.14  customer:okafor:plan
0.00  customer:rivera:billing
0.00  team:refund-sla
0.00  'customer cannot sign in' vs the SSO memory
```

The last line is the weakness. "Sign in" and "SSO" share no words, so a lexical scorer finds nothing. **Embeddings** fix that: they score meaning, not spelling (AI Engineering L05). They have their own weakness: ids, ticket numbers and product codes, where exact words matter most. A **hybrid** scorer adds the two. For memory, add two more terms: **recency** (newer facts usually win) and **importance** (a fact a person confirmed outranks one the model guessed). Whatever you choose, keep a **minimum score**. Returning the top three when nothing is relevant fills the window with distractors ([Lesson 6.2](6-2-context-rot-and-compaction.md)).

**Keys make updates possible.** If every write appends a new item, the store fills with near-duplicates that disagree: three contacts for one customer, each retrieved with a similar score. Give every fact a stable **key** such as `customer:okafor:contact`, and make a write to an existing key an **upsert**: replace the value, keep the key. Retrieval can still be fuzzy, but updates are exact. Tell the model the key format in the tool description, so its writes land on the same keys.

**Namespaces keep users apart.** A memory about one customer must never surface for another, and one user's preferences must not shape another user's run. Partition the store: a file per user or tenant, or a namespace field that every read filters on, applied in code before scoring. Do not rely on the query to separate them. A query for "refund preference" matches every customer's refund preference.

**Every copy changes together.** A fact can live in several places at once: the source file, an embedding in a vector index, a cached profile block, a summary that mentions it. When it is updated or forgotten, all of them must change. Keep one **system of record** (the file or table) and treat every index as something you can rebuild from it. Then a delete is one delete plus a rebuild, not a hunt.

**When memory needs an agent.** For most agents, a `recall` tool that returns the top few facts is enough. When the agent must search several stores, reformulate a query that found nothing, or decide whether to retrieve at all, retrieval itself becomes a loop: agentic RAG, in [Lesson 10.4](../m10-agent-architectures/10-4-agentic-rag.md).

## 2 · Why it matters

- **Maintenance, not retrieval, is the hard part.** Duplicates, stale values and copies that disagree make memory worse than no memory. Keys and one system of record prevent most of it.
- **Lexical and semantic scorers fail differently.** Know which failure your agent can afford: missed synonyms, or missed ids.
- **Leaks between users are a design bug.** Namespaces applied in code are the only reliable fence.
- **Files are a serious option.** Readable, reviewable and easy to delete from: three properties a team will need the first time memory goes wrong.

## 3 · In Dispatch

You write `dispatch/memory.py`, Dispatch v4's second half: `remember(path, key, value, source, now)`, `recall(path, query, limit)` and `forget(path, key)` over one JSON file whose path the caller chooses. A key written twice is superseded, recall scores by query words and then recency, and forget removes the entry from the file. `memory_tools(path)` is given: it wraps `remember` and `recall` as two tools, and `remember` has `effect="write"`, so your 2.2 loop asks before the model saves anything.

The local check tests the three functions on temporary files, then replays two runs on the same memory file: in `6.6-remember` the model triages T-1043 and saves what it learned; in `6.6-recall`, a new conversation, it searches memory first and the cassette expects the saved fix in the result.

## 4 · Try it

The Code card in this lesson runs in your browser; this part runs on your computer.

1. Run the check before writing anything:

```bash
cd ~/dispatch
python3 -m check 6.6
```

2. Open `dispatch/memory.py` and work through TODO 1 to TODO 3. Run the check after each TODO.
3. Run both cassettes through your 2.2 loop with a real memory file, and read the file:

```bash
python3 -c "
from dispatch.cassette import ReplayModel; from dispatch.tools import ToolBox, base_tools; from dispatch.world import World
from dispatch.memory import memory_tools; from dispatch import loop
for name in ('6.6-remember', '6.6-recall'):
    m = ReplayModel(f'cassettes/{name}.json')
    box = ToolBox(base_tools() + memory_tools('memory/dispatch.json'), World())
    res = loop.run(m, m.task, box, lambda n, a: print('approve?', n, a['key']) or True)
    print(name, res.stop, m.problems)"
cat memory/dispatch.json
```

4. Change TODO 3 so `forget` only marks the entry as deleted and `recall` skips it. Run the check again, then put it back.

**What you should see:** (1) `0/5 checks pass`. (2) TODO 1 and TODO 2 bring it to four; TODO 3 to `5/5 checks pass`. (3) `approve? remember customer:okafor:sso`, then both runs end `done` with no problems, and the file holds one entry with `"source": "model"` and the fix. (4) "Forget removes the fact from the file" fails: the value is still on disk, which is exactly what a person who asked to be forgotten would find.

## 5 · Check yourself

1. Name two ways a memory store differs from a document index. **Its items are short facts written during every run, and the same fact gets updated; each item also belongs to a user, customer or team.**
2. Where does a lexical scorer fail, and where do embeddings fail? **Lexical misses synonyms such as "sign in" and "SSO"; embeddings are weak on exact ids, codes and ticket numbers.**
3. Why give every fact a stable key? **So a new value replaces the old one (an upsert) instead of adding a near-duplicate that disagrees.**
4. Where must the namespace filter run? **In code, before scoring, on every read; never by relying on the query.**
5. A fact is forgotten. What else must change? **Every copy: the embedding in any index, cached profile blocks and summaries; rebuild indexes from one system of record.**

## 6 · Use it at work

For one agent you own or will own, choose the store for each long-term item from Lesson 6.5 (file, profile or index), its key format, its namespace and its scorer, and name the system of record. Record it in section 6 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open, and fill part 6 of the [context and memory policy](../../kit/context-and-memory-policy.md). If you have no agent yet, fill it for Dispatch.

<details>

<summary>Sources and further reading</summary>

- Anthropic, Memory tool: https://platform.claude.com/docs/en/agents-and-tools/tool-use/memory-tool (file-shaped memory under `/memories`, the six commands, storage you control; checked 2026-12-18).
- roadmap.sh, AI Agents roadmap: node names "RAG and vector DBs", "User profile storage" and "File-based memory" only.

No vector database product is described in this lesson. All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

You've built RAG before. Chunk the documents, embed them, retrieve the top few. Memory looks the same. It isn't, and the difference is where memory stores go wrong.

A document index is built once and read many times. Long items, rarely changed. A memory store is the opposite. Short facts. Written during and after every run. The same fact gets updated: the customer's contact changed. And every item belongs to someone.

So retrieval carries over. Maintenance doesn't.

[ pause ]

Three shapes cover most agents. Files: JSON or Markdown, keyed facts. Readable, diffable, easy to delete from, and good for a few thousand items. A user profile: a handful of fields, always loaded. And a search index, lexical, vector or both, for when you have lots of items.

Don't underrate files. When memory goes wrong, and it will, the team will want to read it, review changes and delete things. Files make that easy.

[ pause ]

Scoring. The simplest scorer counts shared words: a bag-of-words cosine. Ask about "okafor sso broken" and the S-S-O memory comes first. Ask "customer cannot sign in" and it scores zero. "Sign in" and "S-S-O" share no words. Embeddings fix that. But embeddings are weak on exact ids and ticket numbers. So many teams use both. Add recency, add importance, and always keep a minimum score. Returning three irrelevant memories is worse than returning none.

[ pause ]

Now maintenance. Three rules.

One: keys. If every write appends, you end up with three contacts for one customer, all retrieved, all disagreeing. Give each fact a stable key, and make a second write to that key replace the first.

Two: namespaces. A memory about one customer must never show up for another. Filter by user or tenant in code, before scoring, on every read. Don't trust the query to do it.

Three: one system of record. A fact can live in a file, an embedding, a cached profile and a summary. When it changes, all of them must change. Keep one source and rebuild the rest from it.

[ pause ]

In Dispatch you write the file version: remember, recall and forget over one JSON file. A key written twice is replaced. Forget means gone from the file, not hidden. The check replays two runs on the same file: the first one saves a fix for a customer's login problem, and the second, a brand-new conversation, finds it.

Then break forget on purpose, so it only hides the entry, and watch the check find the value still on disk.

Next: forgetting, aging, and memory that's been poisoned.

</details>
