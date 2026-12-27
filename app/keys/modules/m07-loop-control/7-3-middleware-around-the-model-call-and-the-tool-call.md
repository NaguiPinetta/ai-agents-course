# Key points · 7.3 Middleware around the model call and the tool call

## What this lesson covers
at: middleware as a function that wraps a call
Middleware that wraps a call, a chain composer and why its order matters, the model call and the tool call as the two places to wrap, short-circuits, and three frameworks' versions.

## Code piles up around two calls
at: every one of these lands in the loop body
Retries, logging, token counts, checks and truncation all sit between the model call and the tool call. Inline, they turn a ten-line loop into a hundred.

## A middleware wraps a call
at: It does not know how many layers there are.
A middleware gets the request and `next`: it can act before, call `next`, act after, or not call it. A composer turns a list into one function; the first item is the outermost layer.

## Order is the design
at: On the left, the log only ever sees redacted text
Swap redaction and logging, and personal data lands in the logs. Retry inside or outside a cache, count tokens inside or outside a retry: each pair is a choice to write down.

## Short-circuits and two places
at: Everything inside that layer, including the real call, never runs.
A cache hit, a guard or an open breaker can end the call without `next`. Model-call layers: retries, redaction, cost, context. Tool-call layers: timeouts, truncation, checks, caching.

## Rules for writing one
at: Keep the model and tool chains separate.
Keep model and tool chains apart. Return what `next` returned, never swallow exceptions, pass a new request instead of mutating, and keep one concern per layer.

## The same idea in frameworks
at: agent middleware around a whole run, function middleware around each tool call
LangChain has `wrap_model_call`, `wrap_tool_call`, `before_model` and `after_model`; Microsoft Agent Framework has agent, function and chat middleware; the OpenAI Agents SDK's lifecycle hooks only observe (as of December 2026).

## Middleware or hook
at: That power is also its risk
Middleware holds the call: it can retry, time and replace it, and break every call. A hook gives a small set of answers, so it is safer to let others add.

## Why it matters
at: Concerns move into layers you can test one by one
The loop stays readable, order bugs are real bugs, and every framework you configure is a middleware stack.

## In Dispatch
at: Dispatch keeps one middleware in code
`call_model()` in `loop_v3.py` is the retry middleware; the rest of Module 7's concerns become hooks.
