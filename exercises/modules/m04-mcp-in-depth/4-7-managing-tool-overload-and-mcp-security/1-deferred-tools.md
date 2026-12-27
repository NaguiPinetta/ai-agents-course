---
title: "Code: a tool search over deferred tools"
after: "**Search, then load.**"
timeout: 8
---
Your host has 40 MCP tools but sends the model only a few. Write `search_tools(query, catalog, k=3)`. `catalog` is
a list of MCP tool definitions (`name`, `description`, ...). Score each tool by how many distinct query words (lower
case, 3 letters or more) appear in its name or description (lower case; treat `_` in names as a space). Return
the names of the best `k` tools with a score above 0, best first; break ties by the order in `catalog`.

Then write `visible_tools(always, found, catalog)`: the full definitions the next model call gets. That is the
tools named in `always`, then the ones in `found` that are not already there, in that order, with no duplicates.

```python starter
def search_tools(query, catalog, k=3):
    return [t["name"] for t in catalog][:k]

def visible_tools(always, found, catalog):
    return catalog
```

```python tests
CATALOG = [
    {"name": "tickets.lookup_ticket", "description": "Look up one support ticket by its id."},
    {"name": "tickets.search_docs", "description": "Search the team's internal docs by keywords."},
    {"name": "billing.refund_charge", "description": "Refund one card charge to the customer."},
    {"name": "billing.list_invoices", "description": "List a customer's invoices with amounts and dates."},
    {"name": "crm.find_customer", "description": "Find a customer record by name or email."},
    {"name": "crm.merge_customers", "description": "Merge two duplicate customer records."},
] + [{"name": f"ops.tool_{i}", "description": "Restart a service in the cluster."} for i in range(34)]

def s(q, k=3):
    try:
        return list(get("search_tools")(q, CATALOG, k))
    except Fail:
        raise
    except Exception as e:
        raise Fail(f"search_tools() raised {type(e).__name__}: {e}")

def test_best_first():
    """The best match comes first"""
    got = s("refund a duplicate charge")
    expect(got[0], "billing.refund_charge", "Count matching query words; the tool with the most matches comes first.")

def test_k_and_zero():
    """At most k names, and nothing with a score of 0"""
    got = s("customer invoices", k=2)
    expect(got, ["billing.list_invoices", "billing.refund_charge"], "Two words match list_invoices; then ties keep catalog order.")
    expect(s("zebra"), [], "A tool that matches no query word is not returned.")

def test_short_words():
    """Words under 3 letters do not count"""
    expect(s("by id"), [], "Ignore query words shorter than 3 letters (they match almost everything).")

def test_names_count():
    """Words in the name count too"""
    expect(s("merge", k=1), ["crm.merge_customers"])
    expect(s("lookup", k=1), ["tickets.lookup_ticket"], "Search the name as well (with _ read as a space).")

def test_visible():
    """always first, then found, no duplicates"""
    try:
        got = get("visible_tools")(["tickets.search_docs"], ["crm.find_customer", "tickets.search_docs"], CATALOG)
    except Fail:
        raise
    except Exception as e:
        raise Fail(f"visible_tools() raised {type(e).__name__}: {e}")
    expect([t["name"] for t in got], ["tickets.search_docs", "crm.find_customer"], "Send the always-loaded tools, then the found ones, each once: never the whole catalog.")
    if not all("description" in t for t in got):
        raise Fail("Return full tool definitions, not only names: the model needs the description and schema to call them.")
```

```python solution
def search_tools(query, catalog, k=3):
    words = {w for w in query.lower().split() if len(w) >= 3}
    scored = []
    for i, t in enumerate(catalog):
        text = (t["name"].replace("_", " ") + " " + t.get("description", "")).lower()
        score = sum(1 for w in words if w in text)
        if score > 0:
            scored.append((-score, i, t["name"]))
    return [name for _, _, name in sorted(scored)[:k]]

def visible_tools(always, found, catalog):
    by_name = {t["name"]: t for t in catalog}
    names = []
    for n in list(always) + list(found):
        if n in by_name and n not in names:
            names.append(n)
    return [by_name[n] for n in names]
```

```python wrong
# expect: Ignore query words shorter than 3 letters
def search_tools(query, catalog, k=3):
    words = set(query.lower().split())
    scored = []
    for i, t in enumerate(catalog):
        text = (t["name"].replace("_", " ") + " " + t.get("description", "")).lower()
        score = sum(1 for w in words if w in text)
        if score > 0:
            scored.append((-score, i, t["name"]))
    return [name for _, _, name in sorted(scored)[:k]]

def visible_tools(always, found, catalog):
    by_name = {t["name"]: t for t in catalog}
    names = []
    for n in list(always) + list(found):
        if n in by_name and n not in names:
            names.append(n)
    return [by_name[n] for n in names]
```

```python wrong
# expect: each once: never the whole catalog
def search_tools(query, catalog, k=3):
    words = {w for w in query.lower().split() if len(w) >= 3}
    scored = []
    for i, t in enumerate(catalog):
        text = (t["name"].replace("_", " ") + " " + t.get("description", "")).lower()
        score = sum(1 for w in words if w in text)
        if score > 0:
            scored.append((-score, i, t["name"]))
    return [name for _, _, name in sorted(scored)[:k]]

def visible_tools(always, found, catalog):
    by_name = {t["name"]: t for t in catalog}
    return [by_name[n] for n in list(always) + list(found) if n in by_name]
```
