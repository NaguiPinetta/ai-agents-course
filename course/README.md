# AI Agents

An advanced course for AI engineers. It assumes the AI Engineering course (tool calling, a first agent with limits,
an approval gate and traces, MCP basics, agent evals, context engineering) and goes deeper, around one idea:
**the model is not the agent. The harness is the part you build, and it decides whether the agent can be trusted.**

**How it works.** Each lesson has a page, an "In Dispatch" section where the running agent grows, a Try it with an
automatic check, Check yourself questions, and one "Use it at work" action on an agent you own. Those actions build
your **harness document**. Each module ends with a milestone that adds one tool to your kit.

**Two kinds of checks.** In the browser: tool definitions, MCP manifests, skills and traces are validated as you type,
and the Python exercises run in the page. On your computer: `python -m check <exercise>` runs your Dispatch against
recorded model responses, offline, and checks the tools it called, why it stopped, what waited for approval and what
it recorded.

**Start here:** [Module 0 · Orientation](modules/m00-orientation/README.md).
