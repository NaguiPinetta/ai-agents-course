# Key points · 10.6 The Agent2Agent protocol

## What this lesson covers
at: the Agent Card an agent publishes at a well-known address
A2A, the Agent Card and its required fields, skills, tasks and states, the difference from MCP, and what a remote agent changes for your harness.

## The problem A2A addresses
at: without either side exposing its prompts, plans or tools
Find an agent run by someone else, learn what it does, send it work and get results back.

## The Agent Card
at: Every A2A server must publish an Agent Card
Served at `/.well-known/agent-card.json`, or found through a registry or a configured URL.

## Required fields
at: an Agent Card requires eight fields
Name, description, supported interfaces, version, capabilities, input and output modes, and skills. Interfaces and skills have required fields of their own.

## Proto names and wire names
at: the specification says all JSON on the wire uses camelCase
The proto is snake_case, the wire is camelCase. Serve camelCase.

## Skills are read by a model
at: A client agent chooses among remote agents by their skill descriptions
Say what a skill does, returns and does not do. They are not Module 5's Agent Skills.

## Messages become tasks
at: The reply is either a message or a
A task has an id, a context id, a status, a history and artifacts, with eight states. Input and auth required are the waiting states.

## Artifacts and the version header
at: The two waiting states are the protocol's version of an approval gate
Results use artifacts. Clients poll, cancel or stream, and send an A2A version header on every request.

## A2A and MCP
at: They answer different questions.
MCP connects an agent to tools and data; A2A connects an agent to another agent as a peer. They combine.

## A remote agent in your harness
at: Treat it as the least trusted tool you have.
Its output is untrusted, its tokens are billed elsewhere, its latency is unbounded, and calls that can act need policy and approval.

## When not to use it
at: Inside one process, a protocol adds a network
Use plain workers in one process; reach for A2A across teams or vendors.

## Why it matters
at: Every skill you publish is something you must support.
The card is the contract, a task is not a function call, a remote agent is outside your limits, and the layers differ.

## In Dispatch
at: You write the Agent Card the finished Dispatch would publish
The card is checked in the browser; its draft-only skill leaves approval of `send_reply` in place.
