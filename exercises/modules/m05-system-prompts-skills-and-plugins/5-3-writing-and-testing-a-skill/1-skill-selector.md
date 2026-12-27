---
title: "Code: a skill selector"
after: "**A selector in the harness.**"
timeout: 8
---
Write `select(task, skills, k=1)`. `skills` maps a skill name to its description. Score each skill by the number of
distinct words its description shares with the task, where a word is a run of `a-z0-9` in lowercase, at least 3
characters long, and not in `STOP`. Return up to `k` names with a score of at least 1, best first; on equal scores,
alphabetical. A task that shares no word with any description returns `[]`: no skill is better than a random one.

```python starter
STOP = {"the", "and", "for", "use", "when", "this", "that", "with", "from", "such", "your", "their", "into", "even", "about"}

def select(task, skills, k=1):
    return list(skills)[:k]
```

```python tests
SKILLS = {
    "refund-replies": "Draft a reply to a customer who asks for money back, such as a double charge, a refund or a billing error. Use when a ticket is about a charge or an invoice.",
    "sso-triage": "Triage a single sign-on (SSO) login failure. Use when people cannot log in through their identity provider, or an SSO error such as invalid audience.",
    "csv-export": "Explain how to export tickets to CSV. Use when a customer asks for their data as a file or spreadsheet.",
}

def sel(task, k=1):
    try:
        out = get("select")(task, SKILLS, k)
    except Fail:
        raise
    except Exception as e:
        raise Fail(f"select() raised {type(e).__name__}: {e}")
    if not isinstance(out, list):
        raise Fail(f"select() should return a list of names, got {type(out).__name__}")
    return out

def test_best():
    """The skill sharing the most words wins"""
    expect(sel("SSO login fails with invalid audience"), ["sso-triage"])

def test_case_and_punctuation():
    """Words are lowercase runs of letters and digits"""
    expect(sel("Export: TICKETS -> csv!"), ["csv-export"], "Lowercase the text and split on anything that is not a-z or 0-9.")

def test_nothing():
    """No shared word means no skill"""
    expect(sel("What time is the meeting?"), [], "Return [] when no description shares a word with the task.")

def test_stopwords_and_short():
    """Stop words and words under 3 letters do not count"""
    expect(sel("use it when you can, to the end"), [], "Skip words in STOP and words shorter than 3 characters: 'use', 'when', 'it', 'to' should not match.")

def test_k_and_ties():
    """k limits the list; equal scores are alphabetical"""
    expect(sel("customer customer", k=3), ["csv-export", "refund-replies"], "Two skills share one word (customer): sort equal scores by name, and leave out skills that score 0.")
    expect(sel("customer ticket", k=3), ["refund-replies", "csv-export"], "Count distinct shared words: refund-replies shares two (customer, ticket), csv-export one.")

def test_k_default():
    """k=1 returns one name"""
    expect(len(sel("a customer asks about a double charge refund for the invoice")), 1)
```

```python solution
import re

STOP = {"the", "and", "for", "use", "when", "this", "that", "with", "from", "such", "your", "their", "into", "even", "about"}

def words(text):
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) > 2 and w not in STOP}

def select(task, skills, k=1):
    asked = words(task)
    scored = sorted(((len(asked & words(d)), n) for n, d in skills.items()), key=lambda x: (-x[0], x[1]))
    return [n for s, n in scored if s > 0][:k]
```

```python wrong
# expect: Return [] when no description shares a word
import re

def select(task, skills, k=1):
    asked = set(re.findall(r"[a-z0-9]{3,}", task.lower()))
    scored = sorted(((len(asked & set(re.findall(r"[a-z0-9]{3,}", d.lower()))), n) for n, d in skills.items()), key=lambda x: (-x[0], x[1]))
    return [n for s, n in scored][:k]
```

```python wrong
# expect: Lowercase the text and split
STOP = {"the", "and", "for", "use", "when", "this", "that", "with", "from", "such", "your", "their", "into", "even", "about"}

def select(task, skills, k=1):
    asked = {w for w in task.split() if len(w) > 2 and w not in STOP}
    scored = sorted(((len(asked & {w for w in d.split() if len(w) > 2}), n) for n, d in skills.items()), key=lambda x: (-x[0], x[1]))
    return [n for s, n in scored if s > 0][:k]
```
