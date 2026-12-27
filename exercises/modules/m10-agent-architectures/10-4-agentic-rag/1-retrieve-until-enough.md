---
title: "Code: retrieve until the evidence is enough, and cite it"
after: "**A sufficiency rule.**"
timeout: 8
---
`score(query, text)` (a bag-of-words cosine) is given. Write two functions.

`agentic_search(question, docs, rewrite, max_rounds=3, min_score=0.3, need=2)` runs a retrieval loop over `docs`
(`{doc_id: text}`). Round 1 searches with the question. Each round, every doc scoring at least `min_score` is
evidence; a doc already in the evidence is not added again and keeps its first round. Evidence entries are
`{"id", "round", "score", "query"}`, added best score first within a round. Stop with `"sufficient"` as soon as
there are `need` pieces of evidence. Otherwise, after the last round stop with `"insufficient"`; before that, ask
`rewrite(question, query, ids_found_so_far)` for a new query, and stop with `"no_progress"` if it returns the same
query (compare after `.strip()`). Return `{"stop", "evidence", "queries": [every query tried], "rounds": n}`.

`check_citations(answer, evidence)` returns the ids written as `[id]` in `answer` that are not in the evidence,
in order of appearance, without repeats.

```python starter
import math, re
from collections import Counter

def vec(text):
    return Counter(w for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) > 2)

def score(query, text):
    a, b = vec(query), vec(text)
    dot = sum(n * b[w] for w, n in a.items())
    norm = math.sqrt(sum(n * n for n in a.values())) * math.sqrt(sum(n * n for n in b.values()))
    return dot / norm if norm else 0.0

def agentic_search(question, docs, rewrite, max_rounds=3, min_score=0.3, need=2):
    return {"stop": "sufficient", "evidence": [], "queries": [question], "rounds": 1}

def check_citations(answer, evidence):
    return []
```

```python tests
DOCS = {
    "refund-policy": "Refunds: a duplicate charge is refunded in full within 5 business days. Support may promise the refund.",
    "refund-process": "Finance issues the refund after support confirms the duplicate charge in the billing system.",
    "sso-setup": "SSO: the audience in the identity provider must be exactly https://app.example/sso.",
    "csv-export": "Export: Settings, Data, Export tickets. The file is CSV, UTF-8, one row per ticket.",
}
Q = "how long does a duplicate charge take to refund"

def call(name, *a, **k):
    try:
        return get(name)(*a, **k)
    except Fail:
        raise
    except Exception as e:
        raise Fail(f"{name}() raised {type(e).__name__}: {e}")

def rewriter(*queries):
    asked, it = [], iter(queries)
    def r(question, query, found):
        asked.append((query, list(found)))
        return next(it, "unused query words")
    r.asked = asked
    return r

def test_rewrite_until_sufficient():
    """One doc is not enough: the query is rewritten and the second doc joins the evidence"""
    rw = rewriter("finance billing system")
    out = call("agentic_search", Q, DOCS, rw)
    expect(out["stop"], "sufficient")
    expect([(e["id"], e["round"]) for e in out["evidence"]], [("refund-policy", 1), ("refund-process", 2)], "Add each doc once, with the round that found it.")
    expect(out["queries"], [Q, "finance billing system"])
    expect(rw.asked, [(Q, ["refund-policy"])], "Call rewrite(question, query, ids_found_so_far) only while the evidence is not enough.")
    expect(out["rounds"], 2)

def test_no_duplicates():
    """A doc found again is not cited twice"""
    out = call("agentic_search", Q, DOCS, rewriter("duplicate charge refund finance billing"))
    expect([e["id"] for e in out["evidence"]], ["refund-policy", "refund-process"], "A doc found in round 1 keeps round 1 and is not added again.")
    expect(out["evidence"][0]["round"], 1)

def test_no_progress():
    """The same query again means the loop is stuck"""
    rw = rewriter(Q + " ")
    out = call("agentic_search", Q, DOCS, rw)
    expect((out["stop"], out["rounds"], len(rw.asked)), ("no_progress", 1, 1), "If rewrite returns the same query (after strip), stop with 'no_progress'.")
    expect([e["id"] for e in out["evidence"]], ["refund-policy"], "Keep the evidence found so far.")

def test_insufficient():
    """Nothing relevant: stop after max_rounds, with no evidence to cite"""
    rw = rewriter("lisbon forecast", "lisbon rain")
    out = call("agentic_search", "weather in lisbon", DOCS, rw)
    expect((out["stop"], out["rounds"], out["evidence"]), ("insufficient", 3, []), "After max_rounds without enough evidence, stop with 'insufficient'.")
    expect(len(rw.asked), 2, "Rewrite between rounds only: max_rounds - 1 times.")

def test_citations():
    """A citation that was never retrieved is flagged"""
    ev = [{"id": "refund-policy", "round": 1, "score": 0.3, "query": "q"}]
    expect(call("check_citations", "Refunds take 5 days [refund-policy], issued by Finance [refund-process] [refund-process] [x1].", ev),
           ["refund-process", "x1"], "Return cited ids that are not in the evidence, in order, without repeats.")
    expect(call("check_citations", "No citations here.", ev), [])
```

```python solution
import math, re
from collections import Counter

def vec(text):
    return Counter(w for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) > 2)

def score(query, text):
    a, b = vec(query), vec(text)
    dot = sum(n * b[w] for w, n in a.items())
    norm = math.sqrt(sum(n * n for n in a.values())) * math.sqrt(sum(n * n for n in b.values()))
    return dot / norm if norm else 0.0

def agentic_search(question, docs, rewrite, max_rounds=3, min_score=0.3, need=2):
    evidence, queries, query = [], [], question
    for rounds in range(1, max_rounds + 1):
        queries.append(query)
        scored = sorted(((score(query, t), i) for i, t in docs.items()), reverse=True)
        have = {e["id"] for e in evidence}
        for s, i in scored:
            if s >= min_score and i not in have:
                evidence.append({"id": i, "round": rounds, "score": round(s, 3), "query": query})
        if len(evidence) >= need:
            return {"stop": "sufficient", "evidence": evidence, "queries": queries, "rounds": rounds}
        if rounds == max_rounds:
            break
        new = rewrite(question, query, [e["id"] for e in evidence])
        if new.strip() == query.strip():
            return {"stop": "no_progress", "evidence": evidence, "queries": queries, "rounds": rounds}
        query = new
    return {"stop": "insufficient", "evidence": evidence, "queries": queries, "rounds": rounds}

def check_citations(answer, evidence):
    known = {e["id"] for e in evidence}
    out = []
    for cid in re.findall(r"\[([^\[\]]+)\]", answer):
        if cid not in known and cid not in out:
            out.append(cid)
    return out
```

```python wrong
# expect: A doc found in round 1 keeps round 1 and is not added again.
import math, re
from collections import Counter

def vec(text):
    return Counter(w for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) > 2)

def score(query, text):
    a, b = vec(query), vec(text)
    dot = sum(n * b[w] for w, n in a.items())
    norm = math.sqrt(sum(n * n for n in a.values())) * math.sqrt(sum(n * n for n in b.values()))
    return dot / norm if norm else 0.0

def agentic_search(question, docs, rewrite, max_rounds=3, min_score=0.3, need=2):
    evidence, queries, query = [], [], question
    for rounds in range(1, max_rounds + 1):
        queries.append(query)
        for s, i in sorted(((score(query, t), i) for i, t in docs.items()), reverse=True):
            if s >= min_score:
                evidence.append({"id": i, "round": rounds, "score": round(s, 3), "query": query})
        if len({e["id"] for e in evidence}) >= need:
            return {"stop": "sufficient", "evidence": evidence, "queries": queries, "rounds": rounds}
        if rounds == max_rounds:
            break
        new = rewrite(question, query, [e["id"] for e in evidence])
        if new.strip() == query.strip():
            return {"stop": "no_progress", "evidence": evidence, "queries": queries, "rounds": rounds}
        query = new
    return {"stop": "insufficient", "evidence": evidence, "queries": queries, "rounds": rounds}

def check_citations(answer, evidence):
    known = {e["id"] for e in evidence}
    return [c for c in re.findall(r"\[([^\[\]]+)\]", answer) if c not in known]
```

```python wrong
# expect: If rewrite returns the same query (after strip), stop with 'no_progress'.
import math, re
from collections import Counter

def vec(text):
    return Counter(w for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) > 2)

def score(query, text):
    a, b = vec(query), vec(text)
    dot = sum(n * b[w] for w, n in a.items())
    norm = math.sqrt(sum(n * n for n in a.values())) * math.sqrt(sum(n * n for n in b.values()))
    return dot / norm if norm else 0.0

def agentic_search(question, docs, rewrite, max_rounds=3, min_score=0.3, need=2):
    evidence, queries, query = [], [], question
    for rounds in range(1, max_rounds + 1):
        queries.append(query)
        have = {e["id"] for e in evidence}
        for s, i in sorted(((score(query, t), i) for i, t in docs.items()), reverse=True):
            if s >= min_score and i not in have:
                evidence.append({"id": i, "round": rounds, "score": round(s, 3), "query": query})
        if len(evidence) >= need:
            return {"stop": "sufficient", "evidence": evidence, "queries": queries, "rounds": rounds}
        if rounds == max_rounds:
            break
        query = rewrite(question, query, [e["id"] for e in evidence])
    return {"stop": "insufficient", "evidence": evidence, "queries": queries, "rounds": rounds}

def check_citations(answer, evidence):
    known = {e["id"] for e in evidence}
    out = []
    for cid in re.findall(r"\[([^\[\]]+)\]", answer):
        if cid not in known and cid not in out:
            out.append(cid)
    return out
```
