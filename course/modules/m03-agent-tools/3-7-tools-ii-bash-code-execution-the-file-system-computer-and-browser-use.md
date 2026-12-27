# Lesson 3.7 · Tools II: bash, code execution, the file system, computer and browser use

**Covers:** the tools that act with the full power of a machine: a bash session, code execution, file system access, and computer and browser use; who runs each, what can go wrong with each, and the guards that belong in the tool itself. **Does not cover:** the sandbox those tools run in, permission modes and approvals at scale ([Module 8](../m08-human-in-the-loop-and-sandboxing/README.md)), or the file system as the agent's memory ([Lesson 6.4](../m06-context-and-memory/6-4-tool-output-offloading-and-the-file-system-as-context.md)).
**Builds on:** AI Engineering L20 (computer-use agents: a different class of tool, with sandboxing, least privilege, action allow-lists, logs and budgets as guardrails). Here you see those tools as definitions and results in a loop, and write the guards that live in the tool.

## 1 · The idea

**General tools.** Every tool so far did one thing. These do anything a person at a keyboard could: run a command, write and run a program, read and edit any file, click anywhere on a screen. That is why agents that write code use them, and why they need guards that narrow tools never did. As of December 2026, they come in two kinds, as in [Lesson 3.6](3-6-tools-i-web-search-api-requests-and-database-queries.md):

| Tool | Who runs it (Anthropic, as of December 2026) | Main risk |
|---|---|---|
| Bash (`bash_20250124`) | your application, in a session it owns | any command your user account can run |
| Code execution (`code_execution_20260521`) | the provider, in a sandboxed container | data you upload, kept with the container |
| Text editor (`text_editor_20250728`) | your application | writing outside the workspace |
| Computer use (`computer_toolset_20260801`) | your application, on a machine you control | clicks you did not intend; instructions on screen |
| Browser use (`browser_toolset_20260801`) | your application | pages that carry instructions; actions on sites |

OpenAI's tools guide, as of December 2026, likewise runs its shell tool in hosted containers or your own runtime, and keeps computer-use harnesses in your runtime.

**Bash: the model chooses, you own the rest.** As of December 2026, Anthropic's bash tool page is direct: "Claude doesn't run commands itself", and "Your application owns everything else: the shell process, the timeout, and the safety checks." The model sends `{"command": "pytest -q"}`; your harness runs it in one long-lived shell and returns stdout and stderr. The same page lists the controls: run the session "in an isolated environment, such as a container or a virtual machine, as the least-privileged user that can do the work"; validate commands "with an allowlist rather than a blocklist"; limit CPU, memory and disk; log every command and its output; redact secrets from output; and give every command a deadline, returned as an error result when it passes. It also notes the API does not truncate results, so [Lesson 3.3](3-3-tool-results-and-errors-that-help-the-model-recover.md)'s size budget applies.

**Allowlist, not blocklist.** A blocklist of dangerous commands misses the one nobody listed, and a shell offers endless ways to chain, redirect and substitute. An allowlist names the programs, and for some of them the subcommands, the task needs: `pytest`, `ls`, `git status`, `git diff`. Anything else, and any `;`, `|`, `>` or `$(`, is refused with a message that lists what is allowed. The Code card writes it. An allowlist narrows the tool; it does not make the machine safe. That is the sandbox's job.

**Code execution on the provider's side.** As of December 2026, Anthropic's code execution tool runs Python and Bash on Anthropic's side, "in a secure, sandboxed environment", and the docs state that "The container has no internet access". You do not write a runner, but the files you upload and the code's outputs live in that container, which the docs say is kept for up to 30 days and is not eligible for zero data retention. The question it raises is about data, not about commands: what may leave your systems at all.

**The file system: confine every path.** A text editor or file tool takes a path from the model. Without a check, `../../.ssh/id_rsa` and `/etc/passwd` are paths too. Resolve the path first (that follows `..` and symbolic links) and refuse anything outside the workspace:

```python
from pathlib import Path

ROOT = Path("ws/repo").resolve()

def safe_path(p: str) -> Path:
    """The path inside the workspace that p names, or ValueError."""
    full = (ROOT / p).resolve()          # resolves .. and symbolic links
    if not full.is_relative_to(ROOT):
        raise ValueError(f"{p} is outside the workspace; use a path relative to the repo root")
    return full

for p in ["src/refunds.py", "../../.ssh/id_rsa", "/etc/passwd"]:
    try:
        print("ok  ", safe_path(p).relative_to(ROOT))
    except ValueError as e:
        print("deny", e)
# ok   src/refunds.py
# deny ../../.ssh/id_rsa is outside the workspace; use a path relative to the repo root
# deny /etc/passwd is outside the workspace; use a path relative to the repo root
```

Reads and writes deserve different rules: reading a file in the workspace is usually fine; overwriting one may need a diff a person can approve (Module 8).

**Computer and browser use.** These tools act on screens built for people. As of December 2026, Anthropic's computer use tool is a toolset of 17 member tools (`screenshot`, `left_click`, `type`, `key` and others) that your application runs, and each call carries a `toolset_name` your loop must dispatch on together with the name. Its docs recommend a dedicated virtual machine or container with minimal privileges, no access to login details, internet limited to an allowlist of domains, and a person confirming anything with real-world consequences, such as accepting terms or paying. They also warn that the model may follow "commands found in content even when they conflict with your instructions": a screenshot is a tool result, and a page can carry an instruction. As in AI Engineering L20, prefer an API when one exists; these tools are for the systems that have none.

## 2 · Why it matters

- **These tools have your agent's full privileges.** Whatever the process can do, a command or click can do. Least privilege is set by where the tool runs, not by its description.
- **Guards in the tool are cheap and specific.** An allowlist, a path check and a timeout each take a few lines and stop whole classes of mistakes before the sandbox is ever tested.
- **Screens and files carry instructions.** A README, a web page or a screenshot can tell the model to do something. Treat every result as untrusted input.
- **Provider-run sandboxes move data.** Code execution on the provider's side is convenient and keeps commands off your machine, but your files go to its container and stay there for a time.

## 3 · In Dispatch

Dispatch does not run commands or touch files yet. From Module 8 on, it reproduces bugs in a sandboxed copy of a repository, and these guards come back as code. In this lesson you do not change a file. You write the allowlist Dispatch will need for that work (programs and subcommands) and the workspace root its file tools may touch, on the [tool contract card](../../kit/tool-contract-card.md).

## 4 · Try it

The Code card in this lesson runs in your browser; this part runs on your computer.

1. Save the `safe_path` example above as `confine.py` in a scratch folder, create the workspace with `mkdir -p ws/repo`, and run it with `python3 confine.py`.
2. Make a symbolic link inside the workspace that points outside it, and try it:

```bash
ln -s /etc ws/repo/etc_link
python3 -c "import confine; print(confine.safe_path('etc_link/passwd'))"
```

3. Write the allowlist your agent at work needs for its shell tool (or Dispatch's, for running its tests): programs, and subcommands where it matters.

**What you should see:** (1) One `ok` line and two `deny` lines, as in the comment. (2) The loop's three lines again, then a `ValueError` for `etc_link/passwd`: `resolve()` followed the link to `/etc`, which is outside the root. A check on the unresolved string would have let it through. (3) For a coding agent, about five to ten entries; if the list needs `bash` or `sh` itself, the allowlist is not doing its job.

## 5 · Check yourself

1. Who runs the commands of a client-side bash tool? **Your application, in a shell session it owns, with its own timeout and checks.**
2. Why an allowlist instead of a blocklist for commands? **A blocklist misses whatever nobody listed; an allowlist permits only what the task needs.**
3. Why resolve a path before checking it? **Resolving follows .. and symbolic links, so a path that looks inside the workspace cannot point outside it.**
4. What new question does provider-side code execution raise? **What data may leave your systems, since uploads and outputs stay in the provider's container for a time.**
5. Why is a screenshot a security concern for computer use? **It is a tool result, and the page in it can carry instructions the model may follow.**

## 6 · Use it at work

For each general tool your agent at work has (shell, code execution, files, computer or browser), write where it runs, what user it runs as, and the guard that lives in the tool (allowlist, path root, timeout). Put them in section 3 of your [harness document](../../kit/harness-document.md) and on the [tool contract card](../../kit/tool-contract-card.md), each marked decided, guess (?) or open; the sandbox questions wait for section 8.

<details>

<summary>Sources and further reading</summary>

- Anthropic, Tool reference: https://platform.claude.com/docs/en/agents-and-tools/tool-use/tool-reference (tool types, server and client tools, client toolsets; checked 2026-12-18).
- Anthropic, Bash tool: https://platform.claude.com/docs/en/agents-and-tools/tool-use/bash-tool (who runs commands, security controls, timeouts, no truncation; checked 2026-12-18).
- Anthropic, Code execution tool: https://platform.claude.com/docs/en/agents-and-tools/tool-use/code-execution-tool (sandbox, no internet, retention; checked 2026-12-18).
- Anthropic, Computer use tool: https://platform.claude.com/docs/en/agents-and-tools/tool-use/computer-use-tool (toolset members, security recommendations, prompt injection warning; checked 2026-12-18).
- OpenAI, Tools guide: https://developers.openai.com/api/docs/guides/tools (shell and computer use runtimes; checked 2026-12-18).
- Python, pathlib: https://docs.python.org/3/library/pathlib.html (`resolve`, `is_relative_to`; standard library).
- roadmap.sh, AI Agents roadmap: node names "Bash and code execution", "File system access" and "Computer and browser use" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

Every tool so far did one thing. Look up a ticket. Search the docs. The tools in this lesson do anything a person at a keyboard could. Run a command. Write and run a program. Read and edit any file. Click anywhere on a screen. That's why coding agents use them. And it's why they need guards that narrow tools never did.

Start with who runs them. Some are client tools. A bash tool is just a description: the model picks the command, your application runs it. As one provider's docs put it, your application owns everything else: the shell, the timeout and the safety checks. Others run at the provider, like code execution in the provider's own sandboxed container.

[ pause ]

Bash first. The docs list the controls, and they're worth learning by heart. Run it isolated, in a container or a virtual machine, as the least privileged user that can do the work. Validate commands with an allowlist, not a blocklist. Limit CPU, memory and disk. Log every command and its output. Strip secrets from output. And give every command a deadline.

Why an allowlist? Because a blocklist misses the command nobody thought of, and a shell has endless ways to chain, redirect and substitute. Name the programs the task needs, and for some, the subcommands. Git status, yes. Git push, no. Refuse any semicolon, pipe or redirect.

[ pause ]

Code execution on the provider's side is different. No runner to write, no commands on your machine. But your files go to that container, and stay there for a while. The question becomes: what data may leave your systems at all?

The file system. A file tool takes a path from the model. Dot dot slash dot ssh is a path too. So resolve every path first, which follows the dots and any symbolic links, and refuse anything outside the workspace. Check the resolved path, never the string.

[ pause ]

Computer and browser use act on screens built for people. Screenshot, click, type. The guidance: a dedicated machine with minimal privileges, no logins it doesn't need, internet limited to an allowlist, and a person confirming anything with real-world consequences. And remember, a screenshot is a tool result. A page can carry an instruction, and the model may follow it. If there's an API, use it. These tools are for systems that have none.

All of these guards narrow the tool. None of them makes the machine safe. That's the sandbox, and that's module eight.

That completes module three. Dispatch now has tools written for a model, an approval on every write, and errors it can recover from. Next: the same tools, served over MCP.

</details>
