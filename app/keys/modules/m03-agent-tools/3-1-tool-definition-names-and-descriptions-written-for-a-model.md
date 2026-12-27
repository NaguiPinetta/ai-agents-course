# Key points · 3.1 Tool definition: names and descriptions written for a model

## What this lesson covers
at: what a model actually sees of a tool
What the model sees of a tool, how to write its **name** and **description** for a reader that cannot ask, argument names, and the anti-patterns behind wrong tool choices.

## The model sees text only
at: The model never sees your function.
The provider puts the name, description and schema into the prompt. The model knows nothing else about the tool.

## A definition is a prompt
at: A tool definition is a prompt, so write it
Write definitions like prompts. They are sent, and paid for, on every model call of every run.

## Names
at: A model scanning twenty tools reads names first.
A verb and a noun in snake_case, honest about side effects, unique in the toolbox. MCP allows dots; the Anthropic API does not.

## Four parts of a description
at: The description is where the model decides whether to call
What it does, **when to use it and when not**, what it returns, and caveats such as side effects and approvals. Aim for three or four sentences.

## Arguments
at: Each argument needs a name that cannot be misread
`ticket_id`, not `id`; a description with the format and an example; an `enum` for closed sets of values.

## Anti-patterns
at: The model has to guess everything else.
One-liners, implementation notes, twin tools with no tie-breaker, hidden side effects, run-wide orders in one tool, and arguments that ask for reasoning.

## Lint before the model sees it
at: Some of this can be checked by code
Code can check name shape, length, a "when" sentence, argument descriptions and vague names. It catches unfinished definitions, not bad ones.

## Why it matters
at: It cannot open your README or ask a colleague.
The description is the model's only documentation. Overlapping descriptions look like model failure, cost tokens every turn, and mislead approvers too.

## In Dispatch
at: Dispatch's three tools have descriptions of 25 to 33 words.
They say what each tool does but not when not to use it. You draft better ones now and ship them in `tools_v2.py` in Lesson 3.3.
