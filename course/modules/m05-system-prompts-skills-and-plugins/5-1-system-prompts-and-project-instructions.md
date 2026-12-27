# Lesson 5.1 · System prompts and project instructions

**Covers:** how your own harness builds the system prompt: the layers it is made of (provider, product, organisation, user, project files), the order and the owner of each, what belongs in the prompt and what belongs in a tool or in code, and where project instruction files go in the request. **Does not cover:** instructions loaded on demand ([Lesson 5.2](5-2-skills-skill-md-and-progressive-disclosure.md)), the token budget and caching of the whole window ([Lesson 6.1](../m06-context-and-memory/6-1-context-in-a-loop-what-fills-the-window-turn-by-turn.md), [Lesson 6.3](../m06-context-and-memory/6-3-prompt-caching-for-agents.md)), prompt injection through instruction files ([Lesson 14.1](../m14-security-and-ethics/14-1-prompt-injection-and-jailbreaks-in-agents.md)), or versioning prompts ([Lesson 15.4](../m15-agents-in-production/15-4-prompt-and-agent-versioning.md)).
**Builds on:** AI Engineering L09 (what a system prompt is and how to write one), L64 and L65 (context sources, assembly and ordering) and L77 (a project context file, from the user's seat). Here you are the harness: you decide which layers exist, in what order they reach the model, and who may change each one.

## 1 · The idea

**What the model actually receives.** A coding agent or a support agent seems to "know" its rules. It knows them because the harness sends them on every call. As of December 2026, the Anthropic Messages API takes them in a top-level `system` field, and the OpenAI Responses API in `instructions`. Here is the start of a Dispatch request once the harness has built its prompt:

```json
{"system": "<product source=\"dispatch/prompts/base.md\">\nYou are Dispatch, the operations agent of a small software team.\nRead a ticket before you answer anything about it.\n</product>\n\n<user source=\"settings\">\nSign drafts as Sam.\n</user>\n\n<project source=\"AGENTS.md\">\nReplies to Nordic customers are in English.\n</project>",
 "messages": [{"role": "user", "content": "Ticket T-1042: draft the reply."}],
 "tools": [{"name": "lookup_ticket", "description": "Look up one support ticket by its id. ..."}]}
```

That string did not come from one file. A small function assembled it from several sources:

```python
ORDER = ["product", "org", "user", "project"]   # broad and stable first, specific last

def assemble(layers):
    """layers: [{"layer": "project", "source": "AGENTS.md", "text": "..."}] -> one system prompt."""
    parts = []
    for name in ORDER:
        for l in layers:
            if l["layer"] == name and l["text"].strip():
                parts.append(f'<{name} source="{l["source"]}">\n{l["text"].strip()}\n</{name}>')
    return "\n\n".join(parts)
```

Each layer keeps a tag with its name and source, so the model can tell a product rule from a line someone wrote in a repository, and so can you when you read a trace. Empty layers disappear instead of leaving an empty heading.

**Five layers, five owners.** Every agent's instructions come in layers, whether or not its code admits it:

| Layer | Who writes it | Example | Can your harness change it? |
|---|---|---|---|
| Provider | the model's maker, in training and in provider-side policy | refusing clearly harmful requests | no |
| Product | you, the harness team | role, how to use the tools, output shape | yes, in code review |
| Organisation | an admin or platform team | "never quote prices; link the price page" | loads it, does not edit it |
| User | the person using the agent | "sign drafts as Sam" | stores it per user |
| Project | whoever edits the repository or workspace | `AGENTS.md`, `CLAUDE.md` | reads it from disk |

The provider layer is invisible and fixed. You build on it; you cannot remove it. The other four are text your harness loads, and each needs an owner and a review path. A product prompt that anyone can change without review is a production change with no test.

**Order is a decision.** Two rules pull together here. Put stable text first: providers cache a request's prefix only up to the first change, so the product layer, which never changes between calls, goes before anything per user or per project ([Lesson 6.3](../m06-context-and-memory/6-3-prompt-caching-for-agents.md)). And put broad text before specific text, so that the most specific instruction is the last one the model reads. Then say in the product layer what wins on a conflict, for example "If a project or user instruction conflicts with the rules above, follow the rules above and say so." Leaving it unstated means the model picks.

Real tools make the same choices, and they differ. As of December 2026, Claude Code loads its instruction files from broadest to most specific (managed policy, user, project, local), so "a project instruction appears in context after a user instruction". The AGENTS.md format, used by many coding agents, says the file closest to the edited file wins, and that explicit user chat prompts override everything.

**System slot or user message.** Where the project layer goes is a security choice, not just a format. The system slot carries the most weight with the model. A project file is text from a repository, and a freshly cloned repository can contain anything. As of December 2026, Claude Code sends `CLAUDE.md` content "as a user message after the system prompt, not as part of the system prompt itself". The cost of that choice is weaker adherence; the gain is that a hostile file does not speak with the product's authority. Your harness can do either, but decide it on purpose, and load project files only from folders the user has marked as trusted.

**Prompt, tool or code.** Not everything belongs in the prompt. A short test sorts most cases:

| The need | Where it goes | Why |
|---|---|---|
| Who the agent is, how it works, the shape of its answers | system prompt (product layer) | needed on every call, rarely changes |
| Facts that change or are large: a ticket, a policy, a price list | a tool (`lookup_ticket`, `search_docs`) | fetched fresh, only when needed |
| A procedure needed only for some tasks | a skill ([Lesson 5.2](5-2-skills-skill-md-and-progressive-disclosure.md)) | its body costs nothing until used |
| A rule that must hold every time | code: the approval gate, a hook, a policy | a prompt makes behaviour likely, never certain |

The last row is the one teams get wrong. "Never send a reply without approval" in the prompt is a wish. The approval check in your loop ([Lesson 2.2](../m02-the-agentic-loop-by-hand/2-2-writing-the-loop.md)) is the rule. Keep the sentence in the prompt anyway, so the model plans around the rule instead of running into it, and keep the check in code.

**A structure for the product layer.** Five short sections cover most agents: role and scope (what it does and for whom, and what it does not do); how to work (read before writing, which tool for which question); limits the code enforces, restated so the model plans for them; the output shape; and what to do when unsure (ask, or stop and say what is missing). Write each line so that someone could check it in a trace. "Read the ticket before answering about it" can be checked. "Be thorough" cannot.

## 2 · Why it matters

- **Instructions are code without a compiler.** A changed line in the product layer changes every run. Owners, review and an order of layers turn it from a text field into something you can reason about.
- **Conflicts are certain.** With four editable layers, some user or project line will contradict a product rule. A stated precedence makes the outcome predictable; an unstated one makes it random.
- **Order costs money.** A volatile line placed before stable text breaks the cache prefix on every call, and you pay full price for text that never changed.
- **The project layer is an entry point.** Anyone who can write to a repository can write to your agent's instructions. Where you place that text decides how much authority it gets.

## 3 · In Dispatch

Until now Dispatch's system prompt has been an empty string ([Lesson 2.6](../m02-the-agentic-loop-by-hand/2-6-the-harness-map.md)). This lesson gives it a product layer: a short base prompt with the five sections above. Lesson 5.2 then adds the skills catalog after it, through `system_prompt(base, skills)` in `dispatch/skills.py`, and the check for 5.2 passes a base prompt in exactly that way. Dispatch moves toward v3: skills and project instructions.

## 4 · Try it

The Code card in this lesson runs in your browser; this part runs on your computer.

1. In your Dispatch copy, create a folder for prompts and open a new file:

```bash
cd ~/dispatch
mkdir -p prompts
touch prompts/base.md
```

2. Write Dispatch's product layer in `prompts/base.md`: a title line, then five headings: Role, How to work, Limits, Output, When unsure. Two to four lines under each. Under Limits, restate the approval rule and the turn limit, and add one line on which layer wins a conflict.
3. Read it as the model would: is every line checkable in a trace? Rewrite any line that is not.
4. Paste the file into the Check it card below.

**What you should see:** (1) an empty `prompts/base.md`. (2) A file of about 20 lines, short enough to read in a minute. (3) Lines like "Be helpful" gone or replaced by an action someone could verify. (4) The card reports each of the five sections, and fails if one is missing.

## 5 · Check yourself

1. Which layer can your harness not change? **The provider layer: the model's trained behaviour and provider-side policy.**
2. Why put the product layer before per-user and per-project text? **It is stable, so the cached prefix survives, and broad text before specific text lets the specific line come last.**
3. What does sending project files as a user message instead of in the system slot trade? **Some adherence, for less authority given to text that anyone with write access to the repository controls.**
4. "Never send a reply without approval": prompt or code? **Both: code enforces it; the prompt line lets the model plan around it.**
5. A price list that changes weekly: system prompt or tool? **A tool, so it is fetched fresh and only when a task needs it.**

## 6 · Use it at work

For an agent you own, list every layer that reaches its model, with the file or setting it comes from, its owner and its position in the request. Mark whether a conflict rule is written down. Record it in section 5 of your [harness document](../../kit/harness-document.md), marked decided, guess (?) or open, and copy the layer table into the [skill and instructions templates](../../kit/skill-and-instructions-templates.md). If you have no agent yet, fill it for Dispatch. The user's view of the same files, in Claude Code and Codex, is in the Working with AI agents course, [Module 5 · Project instructions](https://github.com/NaguiPinetta/ai-agents-at-work-course/tree/main/course/modules/m05-project-instructions).

<details>

<summary>Sources and further reading</summary>

- Anthropic, Prompting best practices: https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices (the `system` parameter; newer models respond more strongly to the system prompt; checked 2026-12-18).
- OpenAI, Responses API reference: https://developers.openai.com/api/reference/resources/responses/methods/create (`instructions`; checked 2026-12-14).
- Anthropic, Prompt caching: https://platform.claude.com/docs/en/build-with-claude/prompt-caching (prefix order and exact-match hits; checked 2026-12-14).
- Claude Code, How Claude remembers your project: https://code.claude.com/docs/en/memory (load order of instruction files; `CLAUDE.md` delivered as a user message; checked 2026-12-18).
- AGENTS.md: https://agents.md/ (closest file wins; explicit user prompts override; checked 2026-12-18).
- roadmap.sh, AI Agents roadmap: node names "System prompts" and "Project instructions" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

Your agent seems to know its rules. It doesn't. It's told them, on every single call, by the harness. And that text, the system prompt, is almost never one file.

Look at what Dispatch actually sends. A product block: who Dispatch is, how it works. A user block: sign drafts as Sam. A project block, from a file in the repository: replies to Nordic customers are in English. Three sources, each tagged with where it came from, assembled by a function you write.

[ pause ]

Every agent has five layers of instructions. The provider's, trained into the model, which you can't see or change. The product's, which is yours. An organisation's, from an admin. A user's preferences. And project files, like AGENTS dot M D, which live in a repository. Four of those five are text your harness loads, and each one needs an owner. A product prompt anyone can edit without review is a production change with no test.

Order is a decision. Stable text goes first, because providers cache the prefix of a request only up to the first change. And broad text goes before specific text, so the most specific line is the last one the model reads. Then write down what wins on a conflict. If you don't, the model picks.

[ pause ]

Where the project layer goes is a security choice. The system slot carries the most weight. But a project file is text from a repository, and a cloned repository can contain anything. One widely used coding agent sends its project file as a user message, after the system prompt, on purpose. It trades a little adherence for not giving repository text the product's authority. You can choose either. Choose on purpose.

Not everything belongs in the prompt at all. Who the agent is and how it works: prompt. Facts that change, like a ticket or a price list: a tool, fetched fresh. A procedure needed only sometimes: a skill, which is next lesson. And a rule that must hold every time, like never sending without approval: code. The prompt sentence helps the model plan. The check in your loop is the rule.

[ pause ]

For Dispatch, you'll write the product layer now: role, how to work, limits, output, and what to do when unsure. Make every line something you could check in a trace. "Read the ticket before answering" can be checked. "Be thorough" can't.

Next lesson, the catalog of skills goes right after this prompt. Names and descriptions only. The rest loads when the model asks.

</details>
