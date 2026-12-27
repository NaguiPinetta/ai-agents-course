# Lesson 13.2 · Unit and integration tests for a harness

**Covers:** the tests that need no model quality judgement: unit tests for tools, schemas and policy, integration tests that run the loop against a cassette, and a short list of what not to test. **Does not cover:** scoring what the agent did on a task ([Lesson 13.3](13-3-trajectory-evaluation.md)), judge models ([Lesson 13.4](13-4-llm-as-judge-for-agents.md)), or recording cassettes from a live model (the optional `record.py`, Lesson 0.5).
**Builds on:** AI Engineering L29 (unit tests are plain deterministic tests for the code around a model) and L73 (a hand-written loop against a stub model). Here those two ideas become a test suite for a whole harness.

## 1 · The idea

**Split what is deterministic from what is not.** An agent has a model in the middle and ordinary code around it: tool functions, argument checks, a permission policy, a loop, a trace writer. Almost all of that code gives the same output for the same input. It deserves ordinary tests that run in milliseconds, with no model and no network. The model is the only part that varies, and you replace it with a recording.

**Unit tests: tools, schemas and policy.** Each test calls one function and checks one fact. For Dispatch, three facts worth a test are: a missing argument produces an error that names the argument, an unknown tool produces an error that lists the real ones, and `send_reply` only writes to the outbox of the ticket's own customer. These are the error messages the model reads (Lesson 2.2), so a test that checks their content protects the model's chance to recover.

```python
import unittest

from dispatch.tools import ToolError, base_tools, toolbox, validate_args


class ToolUnits(unittest.TestCase):          # no model anywhere
    def test_missing_argument_names_it(self):
        schema = base_tools()[0].input_schema            # lookup_ticket
        with self.assertRaises(ToolError) as cm:
            validate_args(schema, {})
        self.assertIn("ticket_id", str(cm.exception))

    def test_unknown_tool_lists_the_real_ones(self):
        with self.assertRaises(ToolError) as cm:
            toolbox().call("delete_everything", {})
        self.assertIn("lookup_ticket", str(cm.exception))

    def test_send_reply_only_writes_the_outbox(self):
        tb = toolbox()
        tb.call("send_reply", {"ticket_id": "T-1042", "body": "hi"})
        self.assertEqual([m["to"] for m in tb.world.outbox], ["ops.rivera@example.com"])
```

The same style covers the policy from Lesson 8.3 (a table of tool, arguments and the expected `allow`, `ask` or `deny`), the workspace jail (a path with `..`, an absolute path, a look-alike folder), and the budget arithmetic from Lesson 2.5. A good unit test fails for one reason, and its name says which.

**Integration tests with a cassette.** A unit test cannot tell you that the loop sends the tool result back with the right call id. For that you run the whole loop against a **cassette**: recorded model responses replayed in order (the course's `ReplayModel`). The cassette can carry an `expect` block on each step, which says what the harness must have sent before that response comes back. A broken expectation lands in `model.problems`.

```python
from dispatch.cassette import ReplayModel
from dispatch.loop import run


class LoopIntegration(unittest.TestCase):    # a cassette instead of a model
    def test_bad_calls_recover(self):
        m = ReplayModel("cassettes/2.2-bad-calls.json")
        res = run(m, m.task, toolbox(), lambda n, a: True)
        self.assertEqual(res.stop, "done")
        self.assertEqual(m.problems, [])      # the loop sent back what the cassette expects

    def test_the_loop_stops_when_the_cassette_is_not_enough(self):
        m = ReplayModel("cassettes/2.2-cutoff.json")
        res = run(m, m.task, toolbox(), lambda n, a: True)
        self.assertEqual((res.stop, m.calls), ("max_tokens", 1))
```

Both ran and passed in the course's reference copy. Note what they prove and what they do not. They prove the harness behaves correctly given **this** model response. They say nothing about whether a live model would choose that response. That second question is the subject of the rest of the module.

**A stub for a single behaviour.** When no cassette fits, a stub is a few lines: a class with `complete(messages)` that returns scripted turns. Make it check what it is sent, as the cassette does, and make it raise when the loop asks for more turns than the script has. A stub that silently repeats its last answer turns a loop that never ends into a test that passes. The Code card builds this stub.

**What not to test.** Four things look like tests and are not worth it.

- **The exact wording of a model's answer.** It changes with the model, and a failing test on a comma teaches the team to ignore failures.
- **That a live model picks a given tool.** That is an eval (13.3), measured over many cases, not a test that must pass every time.
- **Provider internals.** Do not assert the exact bytes of a request to a vendor SDK. Test your adapter's output shape once, and trust the SDK.
- **Code you did not write.** A test that `json.loads` parses JSON protects nothing.

Where the line falls: a test is right when a failure means "a person broke the harness", and an eval is right when a failure means "the model did worse". Mixing them makes one red build mean two different things.

## 2 · Why it matters

- **A fast base makes the rest trustworthy.** If tools and policy are red, no eval score means anything. Running these first, in seconds, saves a slow and costly eval run on broken code.
- **Cassettes make failures reproducible.** A bug that "happens sometimes" with a live model becomes a cassette that happens every time, and stays as a test.
- **Error messages are an interface.** The model recovers from "missing required argument: ticket_id" and not from "invalid input". Testing the text is testing the agent's behaviour.
- **Framework upgrades stop being a leap of faith.** When you move harnesses (Module 11) or upgrade an SDK, the same cassettes and the same tests tell you what changed.

## 3 · In Dispatch

You write no new Dispatch module here. The lesson adds a test file of your own, `tests/test_harness.py`, using only the standard library `unittest`. It imports the pieces you already built: `dispatch/tools.py`, your `loop.py`, and the course's `cassette.py`. The checks of earlier modules (`python -m check 2.2`, `7.5`, `8.3`) are integration tests of this kind, written for you. Your own file is where you keep the ones those checks do not cover: a case you found in error analysis (13.1), or a bug you fixed.

The Code card builds the stub model that checks what the loop sends. It is the same idea as the cassette `expect` block, in twenty lines you can read.

## 4 · Try it

The Code card in this lesson runs in your browser; this part runs on your computer and takes about 15 minutes.

1. In your Dispatch copy, create `tests/test_harness.py` with the two classes above, plus the imports at the top of each block.
2. Run it:

```bash
cd ~/dispatch
python3 -m unittest tests/test_harness.py -v
```

3. Break something on purpose: change the error text in `ToolBox.call` so it no longer lists the available tools, and run again. Put the text back.
4. Add one test of your own: a cassette from an earlier lesson, and one fact about the run (for example that `2.2-runaway` stops with `max_turns` and the model was called exactly as many times as `max_turns`).

**What you should see:** (1) A new test file. (2) Five tests run and pass, each named after the fact it checks, in well under a second. (3) After the edit, `test_unknown_tool_lists_the_real_ones` fails and names the missing word `lookup_ticket`; the other four stay green, which shows each test fails for one reason. (4) Your test passes, and fails if you change `max_turns` in the call without changing the assertion.

## 5 · Check yourself

1. Why does a cassette-based test run without a model, and what does it prove? **It replays recorded responses, so it proves the harness behaves correctly for that response, not that a live model would choose it.**
2. A stub model repeats its last turn forever when the script runs out. What goes wrong? **A loop that never ends can pass its test, so the stub should raise when it is asked for more turns than it has.**
3. Name something not worth a unit test. **The exact wording of a model answer (or provider internals, or code you did not write).**
4. A test fails because the model chose a different tool. Is it a unit test? **No, it is an eval: a failure there means the model did worse, not that a person broke the harness.**
5. Why test the text of a tool error? **The model reads it to recover; a vague message removes its chance to retry correctly.**

## 6 · Use it at work

List the deterministic parts of an agent you own: its tools, argument checks, policy and loop. Check which have a test that runs without a model, and write the gaps into section 13 of your [harness document](../../kit/harness-document.md) as decided, guess (?) or open. Use the [eval suite starter](../../kit/eval-suite-starter.md), part 2. If you have no agent yet, fill it for Dispatch.

<details>

<summary>Sources and further reading</summary>

- AI Engineering L29 (test types and where the layers run) and L73 (a loop against a stub), for the background this lesson extends.
- Python `unittest`: https://docs.python.org/3/library/unittest.html (standard library test runner).

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

An agent has a model in the middle. And a lot of ordinary code around it. The tools. The argument checks. The permission policy. The loop. The trace writer. Almost all of that code gives the same output for the same input. So test it like ordinary code. No model. No network. Milliseconds.

Start with units. Does a missing argument produce an error that names the argument? Does an unknown tool produce an error that lists the real tools? Does send reply write to the right customer? These error messages are what the model reads when it recovers from a mistake. If you test the text, you protect the agent's chance to try again.

[ pause ]

A unit test cannot tell you that your loop sends a tool result back with the right call id. For that you run the whole loop against a cassette. A cassette is a recording of model responses, replayed in order. It can also say what the harness must have sent before each response. If the loop sends the wrong thing, the cassette notes a problem, and your test asserts there are none.

Be clear about what this proves. It proves that the harness behaves correctly given this response. It does not prove a live model would give that response. That is a different question, and it belongs to evals.

[ pause ]

Sometimes no cassette fits, and you write a stub: a class with one method that returns scripted turns. Two rules. Make it check what it is sent. And make it raise when the loop asks for more turns than the script holds. A stub that repeats its last answer forever can turn a loop that never ends into a test that passes.

What should you not test? The exact wording of a model's answer: it changes, and a test that fails on a comma teaches your team to ignore red. Whether a live model picks a certain tool: that is an eval, measured over many cases. Provider internals. And code you didn't write.

Here is the line. A test fails when a person broke the harness. An eval fails when the model did worse. Mix them, and one red build means two things.

In Dispatch you write a small test file with the standard library, and keep in it the cases that earlier checks do not cover. Next: scoring what the agent actually did, the trajectory.

</details>
