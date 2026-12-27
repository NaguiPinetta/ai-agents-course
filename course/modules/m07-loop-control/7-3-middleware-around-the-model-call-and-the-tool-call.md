# Lesson 7.3 · Middleware around the model call and the tool call

**Covers:** middleware as a function that wraps a call, a chain composer and why its order is a design decision, the two places a harness wraps (the model call and the tool call) and what belongs in each, short-circuits, and how three frameworks name the same idea. **Does not cover:** event hooks that block, change or log ([Lesson 7.4](7-4-hooks.md)), the retry logic itself ([Lesson 7.1](7-1-retries-and-error-recovery.md)), or tracing spans ([Module 12](../m12-observability/README.md)).
**Builds on:** AI Engineering L24 (a loop with a trace record for every step and limits checked in the loop body). Here the cross-cutting code leaves the loop body and moves into layers around the two calls that matter.

## 1 · The idea

**Code piles up around two calls.** Look at what Module 7 has asked of the loop so far: retry the model call, log it, count its tokens, check a tool's result, truncate it, time it. Written inline, every one of these lands in the loop body, between the same two lines: `model.complete(...)` and `tools.call(...)`. The loop that was ten lines in [Lesson 2.2](../m02-the-agentic-loop-by-hand/2-2-writing-the-loop.md) becomes a hundred, and each new concern touches all the others.

**A middleware wraps a call.** It is a function that gets the request and a `next` function. It can run code before, call `next`, run code after, and return the response. Or it can decide not to call `next` at all. A composer turns a list of middleware and the real call into one function:

```python
def compose(middlewares, handler):
    """middlewares[0] is the outermost layer: it runs first on the way in and last on the way out."""
    call = handler
    for mw in reversed(middlewares):
        call = (lambda mw, nxt: lambda req: mw(req, nxt))(mw, call)
    return call

def log(req, nxt):
    print("log: in ", req)
    resp = nxt(req)
    print("log: out", resp)
    return resp

def redact(req, nxt):
    return nxt({**req, "text": req["text"].replace("ops.rivera@example.com", "[email]")})
```

The loop calls the composed function exactly as it called the model before. It does not know how many layers there are. The Code card builds `compose`.

**Order is the design.** Here are three middleware, `redact`, `log` and a `cache` that only calls `next` on a miss, called twice with the same request:

```text
compose([redact, log, cache({})], model)          compose([log, redact, cache({})], model)
log: in  {'text': 'Refund for [email]'}           log: in  {'text': 'Refund for ops.rivera@example.com'}
model: called                                     model: called
log: out summary of: Refund for [email]           log: out summary of: Refund for [email]
log: in  {'text': 'Refund for [email]'}
log: out summary of: Refund for [email]
```

On the left, the log only ever sees redacted text, and the second request never reaches the model: the cache answered. On the right, one swap of two names, and the customer's address is in your logs. Every pair of layers has a question like this. Should the retry sit inside the cache (retry misses only) or outside? Should the token counter sit outside the retry (count only turns that succeeded) or inside (count every attempt you are billed for)? There is no default answer; there is a choice you write down.

**Short-circuits.** A middleware that does not call `next` ends the call where it stands. A cache hit returns a stored response. A guard returns an error. A circuit breaker ([Lesson 7.5](7-5-control-flow-budgets-circuit-breakers-and-doom-loops.md)) fails fast while the provider is down. Everything inside that layer, including the real call, never runs.

**Two places to wrap.** A harness has two calls worth wrapping, and they carry different concerns:

| Around the model call (request: messages, tools, system; response: a turn) | Around the tool call (request: name, arguments; response: a result) |
|---|---|
| retries and backoff (7.1), a fallback model | a timeout per tool, retries for idempotent reads only |
| redacting personal data before it leaves | truncating large results with a pointer ([Lesson 3.3](../m03-agent-tools/3-3-tool-results-and-errors-that-help-the-model-recover.md)) |
| counting tokens and cost ([Lesson 1.2](../m01-llm-basics-from-the-loops-seat/1-2-token-pricing-why-a-20-turn-run-costs-more-than-20-calls.md)) | reading the world back after the action ([Lesson 7.2](7-2-feedback-loops-and-verification.md)) |
| trimming or compacting the context ([Lesson 6.2](../m06-context-and-memory/6-2-context-rot-and-compaction.md)) | caching reads, rate limits per tool |
| logging and timing | logging and timing |

Keep the model and tool chains separate. A retry policy that is right for a model call (repeat it, nothing changed) is wrong for `send_reply`.

**Rules for writing one.** Return what `next` returned unless you mean to replace it. Do not swallow exceptions: re-raise, or turn them into a response the layer above expects. Do not mutate the request in place; pass a new one, as `redact` does, so the layers above still hold what they sent. Keep each middleware to one concern, so you can reorder it.

**The same idea in frameworks.** As of December 2026, three frameworks show the range:

- **LangChain `create_agent`** has wrap-style hooks `wrap_model_call` and `wrap_tool_call`, plus `before_model` and `after_model`. With several middleware, `before_*` run first to last, `after_*` last to first, and `wrap_*` are nested so that the first "wraps all others". Its built-ins include `ModelRetryMiddleware` and `ToolRetryMiddleware` (two retries, jitter on by default), `ModelCallLimitMiddleware` and `ToolCallLimitMiddleware`.
- **Microsoft Agent Framework** has three kinds: agent middleware around a whole run, function middleware around each tool call, and chat middleware around each model request. Each is `async def mw(context, call_next)`. For agent middleware `[A1, A2]` and run middleware `[R1, R2]` the order is `A1 -> A2 -> R1 -> R2 -> Agent -> R2 -> R1 -> A2 -> A1`.
- **OpenAI Agents SDK** offers lifecycle hooks (`on_llm_start`, `on_tool_start` and their `_end` pairs) that are called before and after; the docs do not describe them as able to change or stop a call. Changing and stopping go through guardrails and tool approval.

**Middleware or hook?** Middleware holds the call, so it can retry, time and replace it. That power is also its risk: a broken middleware can break every call. A hook ([Lesson 7.4](7-4-hooks.md)) is a callback at a named point with a small set of answers: carry on, change this, block this. Hooks are easier to let other people add, from a plugin or a settings file, because they cannot take over the call. Dispatch uses both: `call_model()` in `loop_v3.py` is its one model-call middleware (the retry), and hooks cover the rest.

## 2 · Why it matters

- **The loop stays readable.** Concerns move into layers you can test one by one, and the loop body keeps its ten lines.
- **Order bugs are real bugs.** Personal data in logs, double-billed retries and stale cached answers can all come from two correct layers in the wrong order.
- **Frameworks are middleware stacks.** When you configure one, you are choosing layers and their order. Knowing the model tells you where your code runs.

## 3 · In Dispatch

Dispatch keeps one middleware in code: `call_model()` in `dispatch/loop_v3.py`, which wraps `model.complete()` with retries ([Lesson 7.1](7-1-retries-and-error-recovery.md)). The other concerns of this module are hooks, which you write next. This lesson adds no file to the local check: the Code card builds the composer, and the step below wraps your 2.2 loop's model without changing the loop.

## 4 · Try it

The Code card in this lesson runs in your browser, and it is this lesson's check. This part runs on your computer and takes about 15 minutes.

1. Save this as `mw_try.py` in your Dispatch folder and run it. It wraps the model in a middleware chain; your loop does not change:

```python
from dispatch.cassette import ReplayModel
from dispatch.tools import toolbox
from dispatch.world import World
from dispatch.loop import run

def compose(middlewares, handler):
    call = handler
    for mw in reversed(middlewares):
        call = (lambda mw, nxt: lambda req: mw(req, nxt))(mw, call)
    return call

def log_model(req, nxt):
    turn = nxt(req)
    print(f"model: {len(req['messages'])} messages in, stop={turn.stop_reason}, "
          f"tokens={turn.usage.input_tokens}+{turn.usage.output_tokens}")
    return turn

class Wrapped:
    """Looks like a model to the loop; every call goes through the middleware chain."""
    def __init__(self, model, middlewares):
        self.model = model
        self.call = compose(middlewares, lambda r: model.complete(r["messages"], r["tools"], r["system"]))
    def complete(self, messages, tools=None, system="", **options):
        return self.call({"messages": messages, "tools": tools, "system": system})

model = ReplayModel("cassettes/2.2-happy.json")
res = run(Wrapped(model, [log_model]), model.task, toolbox(World()), lambda n, a: True)
print(res.stop, res.turns)
```

```bash
python3 mw_try.py
```

2. Add a second middleware, `count`, that adds each turn's input and output tokens to a dict, put it in the list, and print the total after the run.
3. Write down one pair of layers your agent at work would need, and which one goes outside.

**What you should see:** (1) `model: 1 messages in, stop=tool_use, tokens=812+96`, then `model: 4 messages in, stop=end_turn, tokens=1290+71` (the user message, the model's turn and two tool results), then `done 2`. (2) A total of 2269 tokens, whichever order you choose, because nothing here retries. (3) For example: redaction outside logging, so nothing personal is logged.

## 5 · Check yourself

1. What can a middleware do that a plain callback before the call cannot? **Hold the call: run code after it, retry it, replace its response, or skip it.**
2. In `compose([a, b], handler)`, which runs first on the way in, and which last on the way out? **`a` both times: it is the outermost layer.**
3. Redaction and logging: which goes outside, and why? **Redaction, so the log only ever sees redacted data.**
4. Why keep separate chains for model calls and tool calls? **Their concerns differ; a retry that is safe for a model call can repeat a side effect in a tool.**
5. Why might you offer hooks rather than middleware to plugin authors? **A hook cannot take over the call, so a broken one does less damage.**

## 6 · Use it at work

List the layers around the model call and the tool call in your agent at work, in order from outside to inside, including the ones a framework or SDK adds for you. Mark each pair whose order you have not chosen on purpose. Record the list in section 7 of your [harness document](../../kit/harness-document.md), in the middleware table of the [hook and recovery map](../../kit/hook-and-recovery-map.md), marked decided, guess (?) or open. If you have no agent yet, do it for Dispatch.

<details>

<summary>Sources and further reading</summary>

- LangChain, Custom middleware: https://docs.langchain.com/oss/python/langchain/middleware/custom and Built-in middleware: https://docs.langchain.com/oss/python/langchain/middleware/built-in (hook names, order, retry and limit middleware; checked 2026-12-18).
- Microsoft Agent Framework, Agent middleware: https://learn.microsoft.com/en-us/agent-framework/agents/middleware/ (three kinds, `call_next`, order, termination; page updated 2026-10-28, checked 2026-12-18).
- OpenAI Agents SDK, Lifecycle reference: https://openai.github.io/openai-agents-python/ref/lifecycle/ (`RunHooks`, `AgentHooks`; checked 2026-12-18).
- roadmap.sh, AI Agents roadmap: node name "Middleware" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

Look at everything this module asks of your loop. Retry the model call. Log it. Count its tokens. Check the tool's result. Truncate it. Time it. Write all that inline, and it lands between the same two lines: the model call, and the tool call. Your ten-line loop becomes a hundred, and every change touches everything else.

Middleware is the way out. A middleware is a function that gets the request and a "next" function. It can do something before, call next, do something after. Or not call next at all.

A small composer takes a list of these, plus the real call, and gives you back one function. The loop calls it exactly as before. It has no idea how many layers there are.

[ pause ]

The first layer in the list is the outermost. It runs first on the way in and last on the way out. And that order is the design.

Here's an example. Three layers: one removes the customer's email address, one logs, and one caches. Redact outside, log inside: the log only ever sees the redacted text, and the second identical request is answered from the cache without reaching the model. Now swap two names in the list. Same layers. And the customer's address is in your logs.

Every pair of layers has a question like that. Is the retry inside the cache or outside? Does the token counter count every attempt you're billed for, or only the turns that worked? There's no default answer. There's a choice, and you write it down.

[ pause ]

You wrap two calls, and they need different things. Around the model call: retries, a fallback model, redaction, cost counting, trimming the context. Around the tool call: timeouts, truncation, checking the world afterwards, caching reads. Keep the chains apart. Repeating a model call is safe. Repeating "send reply" is not.

Frameworks all have this, with different names. Wrap model call and wrap tool call in one. Chat, function and agent middleware in another. Hooks that only watch, in a third.

So when should you use a hook instead? Middleware holds the call: it can retry it, time it, replace it. A hook is simpler: at this point, carry on, change this, or block this. That makes hooks safer to let other people write.

That's the next lesson. In Dispatch, you'll build a hook system and use it to stop a bad reply before it's sent.

</details>
