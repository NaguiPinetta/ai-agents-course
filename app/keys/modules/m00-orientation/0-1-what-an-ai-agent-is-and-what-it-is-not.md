# Key points · 0.1 What an AI agent is, and what it is not

## What this lesson covers
at: a precise, testable definition of an AI agent
A testable definition of an agent, three questions that tell it from a workflow, a chat or a single call, and the price of letting a model choose the next step.

## Two programs, one task
at: with the same model and the same two tools
A workflow runs the steps its code fixes. An agent loop asks the model what to do next, each time.

## The model decided
at: The model decided it from what the first call returned.
The agent skipped a doc search nobody told it to skip, because it saw the ticket was closed. That choice is what makes it an agent.

## The definition, part by part
at: the path through the task is not written in code
A model **chooses the next action** from tools, **based on the results** of earlier actions, until it is done **or the program stops it**. Three questions: who picks, does it act, does it see results?

## What is not an agent
at: each of your messages starts a short agent run
Single calls, one-shot tool calls, workflows, RAG pipelines and chat without tools are not agents. None is worse for it.

## A spectrum, not a label
at: A workflow can have one step where a model routes the request
Ask where the model chooses and what it may choose between: that is where risk and cost sit. Vendors draw the same line (as of December 2026).

## Why it matters
at: Vendors and teams call many things agents.
The test protects you from unwanted non-determinism. Agency costs varying calls, money and time, and every tool is an action the model may take. Known steps call for a workflow.

## In Dispatch
at: is an agent by all three questions
Dispatch's model decides whether to read, search or draft, and sees each result first. Lesson 2.3 rebuilds part of it as a workflow.
