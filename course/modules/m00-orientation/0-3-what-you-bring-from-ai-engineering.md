# Lesson 0.3 · What you bring from AI Engineering

**Covers:** a map from the AI Engineering lessons you finished to the modules of this course, what this course assumes you can already do, and a 10-minute self-test for each of the four skills it builds on: backend development, Git and terminal, REST APIs, and prompt and context engineering. **Does not cover:** re-teaching any of those lessons (each module's **Builds on** line links them), or the course's running example ([Lesson 0.4](0-4-meet-the-case-dispatch-and-your-agent-at-work.md)).
**Builds on:** the whole of AI Engineering v2.1, in particular L19 and L24 on agents and L73 on agent SDKs. This lesson tells you where each of those threads continues.

## 1 · The idea

**This course starts where that one stopped.** AI Engineering took you from a single model call to a working agent with limits, an approval gate and a trace (L24), then to MCP servers and clients (L71, L72) and a hand-written loop compared with an SDK (L73). This course does not walk that road again. Each module names the lessons it builds on and starts at the point where they ended. If a module feels too fast, the fix is to reread the lesson in its **Builds on** line, not to slow the module down.

**The map.** Read the right column as "you already have this; the module goes deeper".

| Module | Builds on (AI Engineering v2.1) | What is new here |
|---|---|---|
| 1 LLM basics from the loop's seat | L03, L04, L05; Module 03 RAG | The same ideas measured inside a loop: tokens that grow every turn, cut-off replies, streaming |
| 2 The agentic loop by hand | L19, L21, L24; L73 | The loop for two provider shapes, with an offline check, and the harness map |
| 3 Agent tools | L11, L20, L46; kit: tool-and-mcp-register | Tool contracts, strict schemas, errors written for a model |
| 4 MCP in depth | L71, L72; lab-13 | The current spec revision, auth, and Dispatch's tickets and mail as servers |
| 5 System prompts, skills and plugins | Module 10 (coding-agent-agreement) | Skills, progressive disclosure and plugins for your own agent |
| 6 Context and memory | Module 04 (L64 to L69, context-manifest); L22, L45 | Compaction and file memory inside a running loop |
| 7 Loop control | L24 limits; L29 | Hooks and recovery from provider and tool failures |
| 8 Human in the loop and sandboxing | L24 approval gate; L20 guardrails | Permission policies and sandboxes |
| 9 Long-running tasks | L21 | Progress files, checkpoints and resumed runs |
| 10 Agent architectures | L43, L44; Module 03 RAG | Planner and workers, handoffs, agent-to-agent protocols |
| 11 Choosing a harness | L73 | Porting Dispatch to a framework and deciding with evidence |
| 12 Observability | L27, L52 | Traces in the OpenTelemetry shape |
| 13 Evaluation and testing | L25, L29, L47, L70; kit: eval-and-threat-plan | An eval suite for Dispatch that runs in CI |
| 14 Security and ethics | L26, L68; Module 06; kit: eval-and-threat-plan | A threat model for agents that act |
| 15 Agents in production | Module 07; inference lessons; kit: serving-and-cost-plan | Cost, latency, routing and versioning for agents |

**What is never re-taught.** Tool calling basics (L11, L20), the end-to-end agent with limits, approval gate and trace (L24), MCP and the Claude Agent SDK basics (L71 to L73), agent evals (L47), context engineering (Module 04), and the AI Engineering kit tools: the agent spec, the tool and MCP register, and the eval and threat plan. Where you filled those kit tools for a project, keep them. This course's kit reads them as inputs.

**The four skills underneath.** Four skills are assumed before any of that. Each has a test you should be able to pass in about 10 minutes without looking anything up beyond reference docs.

**Backend development.** You can write a small Python program with functions, classes and modules, read a stack trace, and run code from another folder by fixing the import path. Test: write a module `tickets.py` with a function that loads a JSON file of tickets and returns the open ones, and a second file that imports and calls it. Run it from the terminal.

**Git and terminal.** You can move around folders, copy and inspect files, set an environment variable for one session, and commit work on a branch. Test: copy a folder, create a branch, change one file, commit it, and show the diff of the last commit. Then set `DEMO=1` for one command only and print it from Python with `os.environ`.

**REST APIs.** You can read an API reference, build a JSON request with the right method, URL and headers, and read the status code and body that come back, including an error. Test: explain, line by line, what this request does and which part would change for another provider.

```bash
curl https://api.example.com/v1/items \
  -H "Authorization: Bearer $EXAMPLE_KEY" \
  -H "content-type: application/json" \
  -d '{"name": "first"}'
```

**Prompt and context engineering.** You can write a system prompt with a role, rules and an output format; you know that everything the model sees is context you assembled; and you can say what you would cut when a context grows too long. Test: write a five-line system prompt for an agent that drafts support replies, then list three things that should never be in its context.

If a test goes badly, refresh before Module 2. For prompts and context, reread AI Engineering L08 and L09 and Module 04. For APIs, reread L07 Using LLM APIs. For Git and the terminal, any short hands-on tutorial will do; this course uses only the basics.

## 2 · Why it matters

- **Advanced means short.** Lessons here are 25 minutes because they do not repeat what you know. The map tells you which lesson to reread when one goes too fast.
- **Gaps show up later, at a bad time.** A weak spot in REST APIs shows up in Module 4 as an auth bug; a weak spot in Git shows up when you cannot compare your Dispatch with the last working version. Ten minutes now saves an evening later.
- **Your kit is not wasted.** The agent spec, register and threat plan you wrote are the starting point of the harness document; this course deepens them rather than starting over.

## 3 · In Dispatch

Nothing changes in Dispatch in this lesson. The four skills are exactly what Dispatch asks of you: Python modules (backend), copying it and comparing versions (Git and terminal), the provider request and response shapes in `dispatch/model.py` (REST APIs), and the tool descriptions in `dispatch/tools.py` (prompt and context engineering).

## 4 · Try it

This part runs on your computer, in a scratch folder. About 15 minutes.

1. Do the backend test: write `tickets.py` and a caller, and run it.
2. Do the Git and terminal test in the same folder, and run:

```bash
DEMO=1 python3 -c "import os; print(os.environ.get('DEMO'))"
python3 -c "import os; print(os.environ.get('DEMO'))"
```

3. Do the REST test: write one sentence for each line of the `curl` request above.
4. Do the prompt test: write the five-line system prompt and the three things to keep out.
5. Rate each skill yes, shaky or no.

**What you should see:** (1) the open tickets printed by the second file. (2) A commit on a branch and its diff; then `1` from the first command and `None` from the second, because the variable was set for one command only. (3) Method POST (implied by `-d`), the URL with its version, the bearer key read from the environment, the JSON content type and the body; a different provider changes the URL, the auth header name and sometimes a version header. (4) A prompt with role, rules and format; a "keep out" list such as API keys, other customers' data and full raw logs. (5) Four honest ratings.

## 5 · Check yourself

1. A module goes too fast for you. Slow the module down, or reread the lesson in its Builds on line? **Reread the lesson in its Builds on line; the module assumes it.**
2. Does this course re-teach basic tool calling? **No. That is AI Engineering L11 and L20; Module 3 starts from tool contracts.**
3. You wrote an agent spec in AI Engineering. Throw it away, or use it as input? **Use it as input: the harness document builds on it.**
4. In `DEMO=1 python3 script.py`, is `DEMO` set for the session or for that command only? **For that command only.**
5. Moving a request from one provider to another, which usually changes: the JSON idea of a request, or the URL and auth headers? **The URL and the auth headers; the idea of a JSON request stays.**

## 6 · Use it at work

Fill section 4 of the [agent inventory](../../kit/agent-inventory.md) with your four ratings and what you will refresh, and add one line to section 0 of your [harness document](../../kit/harness-document.md) listing the AI Engineering kit tools you already have for your agent, marked decided, guess (?) or open. If you have none, write "none yet" and fill them for Dispatch as you go.

<details>

<summary>Sources and further reading</summary>

- The lesson-to-module map comes from this course's outline ("Builds on" column), which lists the AI Engineering v2.1 lessons each module starts from.
- roadmap.sh, AI Agents roadmap: node names "Backend development", "Git and terminal", "REST APIs" and "Prompt and context engineering" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

You've finished AI Engineering. You built an agent with limits, an approval gate and a trace. You built an MCP server and a client. You wrote a loop by hand and compared it with an SDK. This course doesn't walk that road again.

Every module names the lessons it builds on, and starts where they stopped. So if a module ever feels too fast, don't slow it down. Go back to the lesson in its Builds on line, reread it, and come back.

[ pause ]

Here's how the threads continue. Tokens and context windows come back in Module 1, but measured inside a loop, where the conversation grows every turn. Your end-to-end agent from L24 comes back in Module 2, written again for two provider shapes, with an offline check. Tool calling becomes tool contracts in Module 3. Your MCP server becomes Dispatch's tickets and mail, as servers, in Module 4. Context engineering becomes compaction and memory inside a running loop. Evals become a suite that runs in CI. And the kit you built, the agent spec, the tool register, the threat plan: keep them. This course reads them as inputs.

[ pause ]

Underneath all of that are four skills the course takes for granted. Here's a ten-minute test for each.

Backend: write a small Python module that loads tickets from a JSON file and returns the open ones, and call it from a second file.

Git and terminal: copy a folder, make a branch, commit a change, show the diff. Then set an environment variable for one command, and see that it's gone for the next one.

REST APIs: take a curl request with a bearer key, a content type and a JSON body, and explain every line. Then say what would change for another provider. Usually the URL and the auth headers. The idea stays the same.

Prompt and context engineering: write a five-line system prompt for an agent that drafts support replies, and list three things that must never be in its context.

[ pause ]

Be honest with yourself. A weak spot in REST shows up in Module 4 as an auth bug at eleven at night. A weak spot in Git shows up when your agent breaks and you can't compare it with the last version that worked. Ten minutes now saves that evening.

Rate each skill: yes, shaky, or no. Write it in your agent inventory, with what you'll refresh.

Next: meet the case. Dispatch, the agent you'll build, and the document for your agent at work.

</details>
