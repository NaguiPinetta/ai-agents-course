# Lesson 2.6 · The harness map

**Covers:** the ten parts of an agent harness (system prompts, tools, skills, sandboxing, file system, memory and context, feedback loop and verification, guardrails, human-in-the-loop, observability): what each one is, where Dispatch gets it in this course, and one question to ask about your own agent. **Does not cover:** how to build any one part (the module named next to it does), or choosing a framework that ships some parts for you ([Lesson 11.1](../m11-choosing-a-harness/11-1-manual-or-framework-the-decision.md)).
**Builds on:** AI Engineering L24 (an agent built from a loop, tools, limits, a gate and a trace) and [Lesson 2.1](2-1-reason-act-observe-what-the-model-does-and-what-the-harness-does.md) (what the model does and what the harness does). Here you name every part of the harness side, so the rest of the course has a map.

## 1 · The idea

**Everything that is not the model.** Write down every line of code and configuration in your agent that the model provider did not ship. That list is the harness. A LangChain post (March 2026) puts it in one line: "If you're not the model, you're the harness." The loop you wrote in [Lesson 2.2](2-2-writing-the-loop.md) is its spine: it calls the model, runs tools, counts limits and decides when to stop. The ten parts below hang off that spine. Each is a set of decisions you make whether you write them down or not.

<!-- diagram: the loop as a central ring, with the ten harness parts arranged around it, each labelled with the module that builds it -->

**1 · System prompts.** The standing instructions sent with every call: the agent's role, its rules, the shape of its answers, plus project instructions loaded from files. They shape what the model is likely to do, never what it must do ([Lesson 2.1](2-1-reason-act-observe-what-the-model-does-and-what-the-harness-does.md)). Dispatch gets them in Module 5. *Ask about your agent:* where does its system prompt live, and who reviews a change to it?

**2 · Tools.** The functions the model may ask for, each with a name, a description and an input schema, and the code that runs them, checks their arguments and turns their errors into results. MCP is the standard way to offer tools from another process. Dispatch gets them in Module 3, and as MCP servers in Module 4. *Ask:* which of its tools only read, and which write or send?

**3 · Skills.** Folders of instructions, scripts and reference files that the agent loads only when a task needs them, so their full text does not sit in every call. Dispatch gets them in Module 5. *Ask:* which long instructions does your agent carry on every call that it needs only sometimes?

**4 · Sandboxing.** The walls around whatever the agent runs: a process, a container, a virtual machine, and limits on the network. A sandbox limits the damage when a tool call goes wrong, whoever asked for it. Dispatch gets one in Module 8. *Ask:* if your agent ran a destructive command today, what could it reach?

**5 · File system.** A workspace the agent can read and write: notes, progress files, large tool outputs saved instead of pasted into the conversation. It is both a tool and a place to keep state between steps. Dispatch gets it in Module 8, uses it as context in Module 6, and as a progress file in Module 9. *Ask:* where does your agent keep work that must survive a crash?

**6 · Memory and context.** What goes into each call's window, and what is kept between runs. Inside a run: what is sent, compacted, cached or dropped. Across runs: what is remembered about users, tasks and past results, and when it is forgotten. Dispatch gets both in Module 6. *Ask:* what happens to your agent's conversation when it reaches the context limit?

**7 · Feedback loop and verification.** How the agent learns, during a run, whether its last step worked: retries, tests it runs on its own output, checks before it says "done". Without it, the model's claim of success is the only evidence ([Lesson 2.1](2-1-reason-act-observe-what-the-model-does-and-what-the-harness-does.md)). Dispatch gets it in Module 7, and an eval suite in Module 13. *Ask:* how does your agent check its work before it reports success?

**8 · Guardrails.** Checks in code on what goes into the model and what comes out: blocked topics, personal data, prompt injection, answers that break policy. Unlike a system prompt, a guardrail holds even when the model is fooled. Dispatch gets them in Module 14, run from the hooks of Module 7. *Ask:* which of your agent's outputs reach a person or a system with no check in between?

**9 · Human-in-the-loop.** The points where a person approves, edits, steers or stops the agent. You already have the first one: the approval check before `send_reply`. Dispatch gets permissions, interrupts and approval pages people actually read in Module 8. *Ask:* which actions need a yes, and who gives it at three in the morning?

**10 · Observability.** The record of what happened: every model call, tool call, decision, cost and stop reason, kept so a person can explain a run after the fact. You started it with the trace in Lesson 2.2. Dispatch gets traces in a standard format, and metrics, in Module 12. *Ask:* could you explain yesterday's worst run from its trace alone?

**Reading any harness with the map.** Frameworks and products name these parts differently and ship some of them prebuilt. One calls its guardrails "middleware", another calls its human-in-the-loop "interrupts", a third bundles memory and planning into a "harness agent". The map lets you compare them anyway: for each of the ten parts, is it built in, configurable, or yours to write? That comparison is how you will choose a harness in [Module 11](../m11-choosing-a-harness/11-1-manual-or-framework-the-decision.md).

**What the map leaves out.** The loop's own control (limits, stop reasons, retries, hooks) is the spine, not a part. It is Module 2 and Module 7. Long-running work (Module 9) and multi-agent designs (Module 10) combine the parts rather than add new ones.

## 2 · Why it matters

- **Most of an agent is harness.** When an agent fails at work, the fix is usually in one of these ten parts, not in the model. The map tells you where to look.
- **Gaps hide in parts nobody owns.** A team that never decided on memory still has a memory policy: whatever the framework does by default. Naming the part makes the choice visible.
- **It is a shared vocabulary.** "Our guardrails pass, but we have no verification step" is a sentence a team can act on. "The agent is flaky" is not.

## 3 · In Dispatch

Nothing in Dispatch's code changes in this lesson. Dispatch v0 already has three of the ten parts in a first form: tools (`dispatch/tools.py`), human-in-the-loop (the approval check in your loop) and observability (the trace). Its system prompt is an empty string, and the other six parts do not exist yet. Each later module adds one of them, and the map above says which. Dispatch stays at v0, with limits from Lesson 2.5.

## 4 · Try it

This part runs in your browser and takes about 15 minutes.

1. Pick your agent at work, or Dispatch if you have none.
2. Write a short Markdown file with a title line and one heading per part, using these exact heading names: System prompts, Tools, Skills, Sandboxing, File system, Memory and context, Feedback loop and verification, Guardrails, Human-in-the-loop, Observability.
3. Under each heading write two lines: what your agent has today, and your answer to that part's question, marked decided, guess (?) or open.
4. Paste your map into the Check it card below this step.

**What you should see:** (1) One agent named at the top of your file. (2) Ten headings, each starting with the exact part name. (3) For Dispatch, most lines are "none yet" with the module that adds the part; for a real agent, expect several "guess (?)" and "open" answers. That is the point: they are your list for the rest of the course. (4) The card passes when the title and all ten headings are present, and names any heading that is missing.

## 5 · Check yourself

1. What is the harness? **Everything in an agent that is not the model: its code, configuration and the decisions they hold.**
2. How does a guardrail differ from a rule in the system prompt? **A guardrail is a check in code that holds even when the model is fooled; a prompt rule only makes behaviour likely.**
3. Which three parts does Dispatch v0 already have? **Tools, human-in-the-loop (the approval check) and observability (the trace).**
4. What does the feedback loop and verification part answer? **How the agent checks that a step worked before it reports success.**
5. How does the map help you compare frameworks? **For each part you can ask whether it is built in, configurable or yours to write.**

## 6 · Use it at work

Keep the harness map you wrote in the Try it next to your agent's code. Copy each part marked open into section 2 of your [harness document](../../kit/harness-document.md) with a name next to it, marked decided, guess (?) or open. If you have no agent yet, keep the Dispatch map.

<details>

<summary>Sources and further reading</summary>

- LangChain, The Anatomy of an Agent Harness (March 10, 2026): https://www.langchain.com/blog/the-anatomy-of-an-agent-harness ("If you're not the model, you're the harness"; checked 2026-12-14).
- Anthropic, Effective harnesses for long-running agents (November 26, 2025): https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents (the harness includes system prompt, tools and context management; checked 2026-12-14).
- roadmap.sh, AI Agents roadmap: node names "In the harness" with system prompts, tools, skills, sandboxing, file system, memory and context, feedback loop and verification, guardrails, human-in-the-loop and observability only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

You've written the loop. Now let's map everything around it.

Here's a simple test. List every piece of your agent the model provider didn't ship. Every line of code, every config file, every decision. That list is the harness. One line from a LangChain post says it well: if you're not the model, you're the harness. And the loop you wrote is its spine.

Ten parts hang off that spine. Let's walk through them quickly. For each, there's one question to ask about your own agent.

[ pause ]

System prompts: the standing instructions on every call. Where does yours live, and who reviews a change?

Tools: what the model may ask for, and the code that runs them. Which of yours only read, and which write or send?

Skills: instructions and scripts loaded only when a task needs them. What does your agent carry on every call that it only needs sometimes?

Sandboxing: the walls around what the agent runs. If it ran a destructive command today, what could it reach?

File system: a workspace for notes, progress and big outputs. Where does work live that has to survive a crash?

[ pause ]

Memory and context: what goes into each call, and what's kept between runs. What happens when your conversation hits the context limit?

Feedback loop and verification: how the agent finds out its last step worked. How does yours check before it says done?

Guardrails: checks in code on what goes in and what comes out. Unlike a prompt, they hold even when the model is fooled. Which outputs reach a person with no check in between?

Human-in-the-loop: where a person approves, edits or stops the agent. Which actions need a yes, and who gives it at three in the morning?

Observability: the record of what happened. Could you explain yesterday's worst run from its trace alone?

[ pause ]

Dispatch already has three of these in a first form: tools, the approval check, and the trace. The other seven arrive one module at a time, and the map tells you which module.

The map also works on other people's harnesses. Frameworks name these parts differently. One says middleware, another says interrupts. For each of the ten, just ask: is it built in, configurable, or mine to write? That's how you'll compare frameworks later in the course.

Your exercise: write a harness map for your own agent, ten headings, two lines each. What you have, and your answer to the question. Expect a lot of guesses and open answers. That's fine. That list is your plan for the rest of this course.

</details>
