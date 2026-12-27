# Style guide

Read this before writing any page. The exemplar is
[Lesson 2.2 · Writing the loop](../course/modules/m02-the-agentic-loop-by-hand/2-2-writing-the-loop.md), its keys file
`app/keys/modules/m02-the-agentic-loop-by-hand/2-2-writing-the-loop.md`, its Python exercise in
`exercises/modules/m02-the-agentic-loop-by-hand/2-2-writing-the-loop/` and its local check in
`dispatch/check/exercises/m02.py`. Copy their shape.

## Voice
- Plain English, short sentences, for working engineers. Define a term the first time a lesson uses it, even if
  AI Engineering defined it: one clause is enough.
- Advanced, not long. Never re-teach an AI Engineering lesson: link it in **Builds on** and start where it stopped.
- Show the mechanism (code, a request and response, a trace) before naming the idea.
- Honest about choices: say what each option costs. Never "always" or "never" unless it is true.
- Prose is vendor-neutral. Vendor names appear in code, in comparison tables and in a dated sentence
  ("As of December 2026, the OpenAI Agents SDK …").
- Text is original. roadmap.sh gave node names only; never copy its text or any other source. Quote at most one
  short sentence per source, in quotation marks, with credit.
- The learner's agent at work is never described as if we knew it: say "your agent" and ask questions.

## Lesson page template
```
# Lesson N.M · Title

**Covers:** ... **Does not cover:** ... (each pointer names the lesson that does, as a relative link)
**Builds on:** AI Engineering L.. (one line: what that lesson already gave you)

## 1 · The idea
## 2 · Why it matters
## 3 · In Dispatch
## 4 · Try it
## 5 · Check yourself
## 6 · Use it at work

<details>

<summary>Sources and further reading</summary>

- ... (every vendor or protocol fact: the source URL, and "checked 2026-12-14")

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

...

</details>
```
- Length: sections 1 to 6 about 1,000 to 1,600 words. Video script 400 to 600 words.
- **1 · The idea**: the mechanism with code or a real request and response first. Python in ```python blocks
  (run for real before it is written), JSON in ```json blocks. Bold lead sentences (`**The stop reason.**`) start
  sub-topics; exercises attach after them.
- **2 · Why it matters**: 2 to 4 bullets, each starting with a bold short claim, tied to running agents at work.
- **3 · In Dispatch**: what changes in Dispatch in this lesson, which file, and the Dispatch stage it reaches.
- **4 · Try it**: on the learner's computer, 10 to 20 minutes, in their Dispatch copy. Numbered steps, commands
  in ```bash blocks. End with `python -m check <id>` when the lesson has a local check. Then a paragraph that
  starts exactly with `**What you should see:**`, numbered to match the steps. If the lesson has Code or Check it
  cards, say "The Code cards in this lesson run in your browser; this part runs on your computer."
- **5 · Check yourself**: 4 or 5 numbered questions, each on one line, each followed on the same line by its
  answer in bold: `1. Question? **Answer.**` (the app parses exactly this shape).
- **6 · Use it at work**: 2 to 4 lines. One concrete action on an agent the learner owns or will own, and the
  section of the [harness document](../course/kit/harness-document.md) it feeds (section number = module number),
  marked decided, guess (?) or open. Fallback: fill it for Dispatch.
- The heading words "Try it", "Check yourself" and "Use it at work" are exact: the app turns them into cards.

## Fact rules (accurate as of December 2026)
- Every vendor, SDK, protocol, benchmark or pricing fact comes from `docs/facts/` and is written with its date
  ("as of December 2026"). If it is not there, check the provider's docs first (lock-matrix row 28), add the
  fact with its URL to a new dated file in `docs/facts/`, then write it. Facts in an UNVERIFIED section stay out.
- No version numbers in prose except in a dated sentence. No prices without a date and a source.
- MCP is taught at spec revision 2026-07-28 (stateless requests, `server/discover`, multi round-trip requests;
  sampling, roots and logging deprecated). The 2025 handshake is mentioned only as legacy.
- Code: Python 3.12 and later, standard library unless the module says otherwise. Code in Dispatch passes its check.

## Checks: every hands-on exercise has one
1. **Check it cards** (browser validators, `app/src/lib/check/modules/mNN.js`):
   ```js
   export const browser = {
     'modules/m03-agent-tools/3-2-input-and-output-schemas-and-strict-mode': [
       { after: '**Strict mode.**', k: 'input', title: 'Check it: a strict tool',
         prompt: 'Write the send_reply tool for OpenAI strict mode.', validator: 'toolDefinition',
         args: { strict: true, expect: { names: ['send_reply'] } }, placeholder: '{ "type": "function", ... }',
         sample: '<a correct answer>', wrong: '<a plausible wrong answer>' }
     ]
   };
   ```
   Validators (`agent.js`): `toolDefinition`, `serverJson`, `mcpbManifest`, `skillMd`, `pluginJson`, `agentCard`,
   `permissionPolicy`, `evalCases`, `traceJsonl`, plus `yaml` and `markdownSections`. `npm test` runs every
   `sample` (must pass) and every `wrong` (must fail).
2. **Code cards** (Pyodide, `exercises/<lesson path>/<n>-<name>.md`): front matter `title`, `after`; blocks
   `python starter`, `python tests`, `python solution`, one or more `python wrong` with `# expect: <text>`. Tests are
   `def test_*()` with helpers `get`, `expect`, `expect_call`, `expect_raises`, `Fail`. Exercises are
   self-contained (a stub model inside the tests, no files, no network). The starter runs and fails.
3. **Local checks** (`dispatch/check/exercises/mNN.py`): `EXERCISES = {id: {title, checks: [Check(name, test, hint)]}}`.
   A test gets `ctx` (`ctx.module(...)`, `ctx.cassette(name)`, `ctx.world_and_tools()`) and calls `need(cond, why)`.
   Each check is one fact; each hint names the step or TODO to redo. Cassettes go in `tools/make_cassettes.py`
   (named `<id>-<scenario>`). Every exercise has `dispatch/tests/solutions/<id>/good/` and `bad/` (files overlaid on
   `dispatch/dispatch/`); the unittest suite proves good passes, bad fails, and the untouched starter fails.

## Module README template
```
# Module N · Title

One or two sentences: what this module is about.

| | Page | Time |
|---|---|---|
| N.1 | [Title](N-1-slug.md) | 25 min |

**Builds on:** AI Engineering ...
**Dispatch after this module:** the stage, in one line.
**Adds to the kit:** the [tool](../../kit/<stem>.md).

## Milestone: use it at work

- **At work you can now:** one line.
- **Tool:** [name](../../kit/<stem>.md), and where it lands in the learner's project.
- **Harness document section:** N, what it now holds.
- **Done when:** 3 to 5 checkboxes a lead can review in 15 minutes.
- **Local check:** `python -m check <ids>` and what it verifies.
```

## Kit tool page template (`course/kit/<stem>.md`)
Title; one paragraph: the question it answers, which module builds it, where it lands, which harness document
section it fills, and which AI Engineering kit tool it extends. Then the tool (checklist, fill-in table with a
"decided, guess or open" column, or a ready file in a fenced block). Then "Done when".

## Keys files (`app/keys/<same path as the lesson>.md`)
```
# Key points · N.M Title

## What this lesson covers
at: <a phrase copied word for word from the Covers line>
One to three short lines, max 60 words.

## <Key title>
at: <a phrase copied word for word from the passage this key summarises>
...
```
Rules (checked by `npm test`): every reading card must contain the `at:` phrase of at least one key; each `at:`
phrase appears in exactly one reading card; max 60 words per key; at least 3 keys. Reading cards are the lesson
split at `##` headings and then into pieces of about 150 words (code blocks count). Try it, Check yourself and Use
it at work need no keys. `at:` phrases are 5 to 12 words of plain prose (no code, links or bold inside).
