# Key points · 6.6 Maintaining memory: RAG, vector databases, user profiles and files

## What this lesson covers
at: how a memory store differs from a document index
Three shapes for long-term memory, retrieval that scores memories, keys and upserts, namespaces per user, and keeping every copy in sync when a memory changes.

## Memory is retrieval, with writes
at: A RAG index over documents is built once and read many times
Memory items are short, written on every run, updated, and owned by a user, customer or team. Retrieval ideas carry over from RAG; maintenance does not.

## Three shapes
at: Files win more often than people expect.
Files (readable, diffable, easy to delete from), a small always-loaded user profile, and a search index for many items. Anthropic's memory tool is file-shaped on purpose.

## Scoring a memory
at: The simplest scorer counts shared words.
A bag-of-words cosine counts shared words, normalised for length. It ranks the SSO memory first for an SSO question, and scores zero when the words differ.

## Lexical, embeddings, hybrid
at: so a lexical scorer finds nothing
Lexical misses synonyms; embeddings miss exact ids. A hybrid adds both; add recency and importance, and keep a minimum score so irrelevant memories stay out.

## Keys and namespaces
at: Give every fact a stable key
A stable key turns a second write into an upsert, not a disagreeing duplicate. Filter by user or tenant in code, before scoring, on every read.

## One system of record
at: A fact can live in several places at once
A fact may sit in a file, an embedding, a profile block and a summary. Keep one system of record and rebuild indexes from it, so an update or delete reaches every copy.

## Why it matters
at: Maintenance, not retrieval, is the hard part.
Duplicates and copies that disagree make memory worse than none. Scorers fail differently, leaks between users are design bugs, and files are a serious option.

## In Dispatch
at: over one JSON file whose path the caller chooses
`memory.py` supersedes a key written twice, recalls by words then recency, and forgets for real. The check replays a run that saves a fix and a new run that finds it.
