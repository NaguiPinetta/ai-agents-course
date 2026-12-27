# Lesson 0.5 · Setup: the agent repo, cassettes and check

**Covers:** your own copy of Dispatch, what a cassette is and how the course's cassettes were made, how the offline check works, writing your first cassette by hand, and recording a real one with your own key if you want to. **Does not cover:** writing the loop that the cassettes test ([Lesson 2.2](../m02-the-agentic-loop-by-hand/2-2-writing-the-loop.md)), traces in a standard shape ([Lesson 12.1](../m12-observability/12-1-logging-and-tracing-an-agent.md)), or eval suites built from recorded runs ([Lesson 13.1](../m13-evaluation-and-testing/13-1-error-analysis-on-traces.md)).
**Builds on:** AI Engineering L24 (regression cases with a stub model in place of a real one) and L29 (testing AI systems). Here the stub becomes a recorded response in a real provider format, replayed with the network switched off.

## 1 · The idea

**Testing an agent without a model.** An agent's behaviour depends on what the model says, and a live model says something slightly different every time, costs money and needs a key. To test the harness, you want the opposite: the same model answers every time, for free, offline. A **cassette** gives you that. It is a JSON file holding the model's responses for one run, in the order the harness asks for them. A replay model hands them back one by one, as if a provider had sent them.

**What a cassette looks like.** Here is the shape, from `dispatch/cassette.py`:

```json
{"provider": "anthropic",
 "note": "where the responses came from",
 "task": "the user message the run starts with",
 "steps": [
   {"response": {"content": [{"type": "tool_use", "id": "toolu_01", "name": "lookup_ticket",
                              "input": {"ticket_id": "T-1042"}}],
                 "stop_reason": "tool_use"}},
   {"response": {"content": [{"type": "text", "text": "Draft reply: ..."}], "stop_reason": "end_turn"},
    "expect": {"tool_results": [{"call_id": "toolu_01", "is_error": false, "contains": "Rivera Labs"}]}}]}
```

Each `response` is a raw provider response: Anthropic Messages content blocks here, or OpenAI Responses output items when `provider` is `"openai"`. The adapter in `dispatch/model.py` turns it into the neutral `Turn` your loop sees. An `expect` block says what the harness must have sent back before that response is served: here, a result for call `toolu_01` that is not an error and mentions the customer. If the harness sent something else, the replay model writes the problem down and the check reports it.

**Honest about where they come from.** The course's cassettes are written by hand, in each provider's documented response format as of December 2026. They are not captured from a live model. That is a choice with a cost. Hand-written responses let us script exactly the runs a harness must survive, such as a model that never stops or a reply cut off mid-sentence, which a live model produces only by luck. The price is that a real model may phrase things differently, or use a field we did not write. That is why `record.py` exists: with your own key, you can record real runs in the same format and replay them with the same check.

**The check.** `python -m check <id>` loads the exercises, blocks the network for the whole run, replays cassettes against your code and prints one line per check: a tick, or a cross with a why and a hint that names the step to redo. Because sockets are blocked, a check cannot call a provider even by accident, and you never need a key to pass the course.

**Recording a real cassette.** `record.py`, in the top folder of Dispatch, is optional. It reads your key from an environment variable, refuses to run without it, runs Dispatch's tools against a live model with a simple loop, asks you before any `send_reply`, and saves every raw response as a cassette. As of December 2026 it calls the Anthropic Messages API at `https://api.anthropic.com/v1/messages`, with an `anthropic-version` header set to `2026-10-21`, and the OpenAI Responses API at `https://api.openai.com/v1/responses`, both with the key as a bearer token. It uses only the standard library. Every call it makes is billed to your account. A recording holds everything the model saw and said, so treat it like a log: no real customer data in it, and never commit a key.

## 2 · Why it matters

- **Agents need tests that do not depend on luck.** A replayed run fails for one reason only: your harness changed. That is what you want from a regression test.
- **The hard cases are the scripted ones.** A runaway model, a denied approval, a cut-off reply: you need these on every run of the tests, not once a month in production.
- **Recording is a work skill.** Teams that record real runs, scrub them and replay them catch harness regressions before users do. The cassette format here is a small version of that practice.
- **Keys and recordings are a policy question.** Who may hold a provider key, and where recorded conversations may be stored, are decisions your team should write down before anyone records anything.

## 3 · In Dispatch

You copy Dispatch to your computer and add one file: `dispatch/my_cassette.json`, your first cassette, written by hand. It starts as a starter with an empty `steps` list. The file lives inside the `dispatch/` package folder, next to the code, rather than in `cassettes/`, so the course's tests can supply a reference version of it. You also meet `record.py`, which the check runs only to confirm that it refuses to start without a key. Dispatch is at the starter stage.

## 4 · Try it

This part runs on your computer. You need Python 3.12 or later. About 20 minutes.

1. Copy Dispatch out of the course repo, so your work stays yours, and list the exercises:

```bash
cp -r ai-agents-course/dispatch ~/dispatch
cd ~/dispatch
python3 --version
python3 -m check --list
```

2. Open `cassettes/2.2-happy.json`. Find the two `tool_use` blocks in step 1 and the `expect` block in step 2.
3. Open `dispatch/my_cassette.json`. Keep the task ("What is the status of ticket T-1044?"). Write step 1 as an Anthropic response with one `tool_use` block that calls `lookup_ticket` with `{"ticket_id": "T-1044"}`, an `id` of your choice, and `"stop_reason": "tool_use"`.
4. Write step 2: one `text` block with the answer and `"stop_reason": "end_turn"`, plus an `expect` block naming your call's id, `"is_error": false` and a `contains` word the real tool result holds (look at T-1044 in `dispatch/world.py`).
5. Run the check, fix what it reports, and run it again:

```bash
python3 -m check 0.5
```

6. Look at `record.py` without a key, and see the request it would send:

```bash
python3 record.py --help
python3 record.py --provider anthropic --model any-model
python3 record.py --provider anthropic --model any-model --dry-run
```

7. Optional, with your own key and at your own cost: export `ANTHROPIC_API_KEY` (or `OPENAI_API_KEY` with `--provider openai`), choose a model id from the provider's models page, run `record.py` with `--out cassettes/my-recorded.json`, and compare the real responses with the hand-written ones.

**What you should see:** (1) your Python version and a list of exercise ids with titles, including `0.5` and `2.2`. (2) Two calls in one turn, and an `expect` that checks both results. (3) and (4) a file of two steps; a JSON syntax error shows up in the check with its line and column. (5) At first `1/5 checks pass` (only the `record.py` check, which you have not touched); at the end `5/5 checks pass`. If "The cassette replays to a final answer" fails on `contains`, your word is not in the tool's real output. (6) The usage text; a refusal that names `ANTHROPIC_API_KEY` and says nothing was sent; then the URL, headers with the key hidden, and the JSON body. (7) A cassette whose note says it was recorded live, with responses that look like yours but differ in ids, wording and token counts.

## 5 · Check yourself

1. Were the course's cassettes captured from a live model, or written by hand? **Written by hand in each provider's documented format; not captured live.**
2. Can a check call a provider by accident? **No: the network is blocked while checks run.**
3. In a cassette step, is `expect` checked before or after its response is served? **Before: it describes what the harness must have sent back first.**
4. You run `record.py` with no key set. Does it send a request? **No: it refuses, names the missing variable and sends nothing.**
5. A recorded cassette contains a real customer's email. Commit it, or scrub it first? **Scrub it first, or do not record with real data; a recording is a log of everything the model saw.**

## 6 · Use it at work

Fill section 5 of the [agent inventory](../../kit/agent-inventory.md): who may hold a provider key for your agent, where recorded runs may be stored and for how long, and which data must never appear in one. Copy the answers into section 0 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open. If you have no agent yet, answer for Dispatch on your own computer.

<details>

<summary>Sources and further reading</summary>

- Anthropic, API overview: https://platform.claude.com/docs/en/api/overview (base URL, `POST /v1/messages`, required headers; checked 2026-12-14).
- Anthropic, API versions: https://platform.claude.com/docs/en/api/versioning (`anthropic-version` values; checked 2026-12-14).
- OpenAI, Create a model response: https://developers.openai.com/api/reference/resources/responses/methods/create (`POST https://api.openai.com/v1/responses`, bearer auth, `max_output_tokens`; checked 2026-12-14).
- The cassette format: `dispatch/cassette.py` in this course's repository.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

An agent does what the model tells it. And a live model says something a little different every time, costs money, and needs a key. That's a terrible thing to test against.

To test the harness, you want the opposite. The same model answers, every time, for free, with no network. That's what a cassette is. A JSON file with the model's responses for one run, in order. A replay model hands them back one at a time, exactly as if a provider had sent them.

[ pause ]

Each step in a cassette holds a raw provider response. Content blocks in the Anthropic shape, or output items in the OpenAI shape. Dispatch's adapter turns either one into the same neutral turn. And a step can carry an expect block: what your harness must have sent back before this response is served. A result for this call id. Not an error. Mentioning this customer. If your harness sent something else, the check says so.

Now, an honest word about where these cassettes come from. We wrote them by hand, in each provider's documented format. They weren't captured from a live model. That's a choice. Hand-written runs let us script the cases a harness must survive, a model that never stops, a reply cut off mid-sentence, every single time. The cost is that a real model might phrase things differently.

So there's a recorder. Record dot py. With your own key, it runs Dispatch against a live model and saves the real responses in the same format. It refuses to run without a key. It asks you before anything is sent. And every call is on your bill. A recording holds everything the model saw, so treat it like a log. No real customer data, and never commit a key.

[ pause ]

The check ties it together. Python dash m check, and an exercise id. It blocks the network, replays cassettes against your code, and prints one line per check. A tick, or a cross with a reason and a hint. You never need a key to pass this course.

[ pause ]

Here's your setup. Copy Dispatch to your own folder. List the exercises. Read a course cassette, and find its tool calls and its expect block. Then write your first cassette, by hand. One tool call that looks up ticket T-1044. Then a final answer. With an expect block that checks the result your harness sends back. Run the check until all five pass. Then ask record dot py to run with no key, and watch it refuse.

And at work: decide who may hold a provider key for your agent, and where recorded runs may live. Most teams find that's still open.

Next module: LLM basics, seen from the seat of the loop.

</details>
