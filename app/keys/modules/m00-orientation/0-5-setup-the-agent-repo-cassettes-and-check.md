# Key points · 0.5 Setup: the agent repo, cassettes and check

## What this lesson covers
at: what a cassette is and how the course's cassettes were made
Your copy of Dispatch, cassettes, the offline check, your first hand-written cassette, and optional real recording with your own key.

## Testing without a model
at: A cassette gives you that.
A **cassette** is a JSON file of a run's model responses, replayed in order: same answers every time, free and offline.

## Responses and expectations
at: Each `response` is a raw provider response
Raw Anthropic or OpenAI responses, turned into a `Turn` by the adapter. An `expect` block says what the harness must have sent back before a response is served.

## Hand-written, honestly
at: They are not captured from a live model.
Hand-written cassettes script the hard runs every time; a real model may phrase things differently. Record real runs to compare.

## The check
at: blocks the network for the whole run
One line per check, with a why and a hint. No check can call a provider, and no key is needed to pass the course.

## Recording a real cassette
at: refuses to run without it
`record.py` calls the provider with your key from the environment (endpoints as of December 2026), asks before sending, and bills you. Treat recordings like logs.

## Why it matters
at: Agents need tests that do not depend on luck.
A replay fails only when your harness changed. Scripted hard cases run every time. Keys and recordings need a written policy.

## In Dispatch
at: your first cassette, written by hand
You add `dispatch/my_cassette.json` from a starter; the check also confirms `record.py` refuses to run without a key.
