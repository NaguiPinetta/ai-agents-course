# Lesson 8.1 · Sandboxing: process, container, VM and network

**Covers:** the four boundaries you can put around the tools your harness runs (a limited process, a container, a virtual machine and a closed network), what each one stops and what it does not, egress allow-lists, and failing closed when the sandbox cannot start. **Does not cover:** the guards that live inside a tool, such as a command allowlist ([Lesson 3.7](../m03-agent-tools/3-7-tools-ii-bash-code-execution-the-file-system-computer-and-browser-use.md)), the workspace folder and its path jail ([Lesson 8.2](8-2-the-file-system-as-a-workspace.md)), permission rules ([Lesson 8.3](8-3-permissions-and-approvals.md)), the threat model behind them ([Module 14](../m14-security-and-ethics/README.md)), or choosing sandbox modes in a coding agent you use, covered in the Working with AI agents course ([Lesson 6.2](https://github.com/NaguiPinetta/ai-agents-at-work-course/blob/main/course/modules/m06-permissions-and-sandboxing/6-2-codex-sandbox-modes-and-approval-policies.md), [Lesson 6.4](https://github.com/NaguiPinetta/ai-agents-at-work-course/blob/main/course/modules/m06-permissions-and-sandboxing/6-4-sandboxing-and-why-skipping-approvals-is-a-choice.md)).
**Builds on:** AI Engineering L20 (sandboxing, least privilege and action allow-lists as guardrails for computer use) and Lesson 3.7 (guards inside the tool). Here you build the boundary around the tool, and learn which layer stops which mistake.

## 1 · The idea

**A sandbox answers one question.** If the model asks for the worst call this tool allows, what can the call reach? Lesson 3.7 narrowed what the model can ask for: an allowlist of commands, a root for paths. Those guards are code, and code has gaps. A sandbox limits what the process can do when a guard misses. You want both: the guard gives the model a clear error it can recover from, and the sandbox holds when the guard fails.

**Layer 1: a limited process.** The cheapest boundary is the way you start the child process. Give it an empty environment, so it inherits no tokens. Start it in the workspace. Put limits on CPU time and file size, give it its own process group, and kill the whole group at a deadline:

```python
import os, resource, signal, subprocess, sys, tempfile

def limits():
    resource.setrlimit(resource.RLIMIT_CPU, (2, 2))                    # seconds of CPU time
    resource.setrlimit(resource.RLIMIT_FSIZE, (1_000_000, 1_000_000))  # bytes in any file it writes

def run_tool(argv, workdir, timeout=10):
    env = {"PATH": "/usr/bin:/bin", "HOME": workdir, "LANG": "C.UTF-8"}   # nothing inherited
    p = subprocess.Popen(argv, cwd=workdir, env=env, text=True, preexec_fn=limits,
                         start_new_session=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    try:
        out, _ = p.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)                # the whole group, children too
        out, _ = p.communicate()
        return "timeout", out[-500:]
    return p.returncode, out[-500:]
```

Now try it on four calls: one that prints its environment, one that spins forever, one that sleeps past the deadline and one that writes a five megabyte file.

```python
ws = tempfile.mkdtemp()
os.environ["BILLING_TOKEN"] = "example-secret"          # set in the harness, must not leak
print(run_tool(["/usr/bin/env"], ws))
print(run_tool([sys.executable, "-c", "while True: pass"], ws))
print(run_tool(["/bin/sleep", "30"], ws, timeout=1))
print(run_tool([sys.executable, "-c", "open('big', 'w').write('x' * 5_000_000)"], ws)[0])
# (0, 'PATH=/usr/bin:/bin\nHOME=/var/folders/.../tmpmm5ov5xf\nLANG=C.UTF-8\n')
# (-24, '')
# ('timeout', '')
# 1
```

The token stayed in the harness. The busy loop died on its CPU limit (signal 24), the sleeper hit the deadline, and the oversized write failed. Run the tool as a separate user with few rights and this layer also stops writes to files your own account owns. What it does not stop: reading any file that user can read, and any network call.

**Layer 2: a container.** A container gives the process its own view of the file system, its own process list and its own network, using kernel namespaces, with control groups for limits. You mount only the workspace, make everything else read-only, and drop the extra powers a process could gain. As of December 2026, Docker's run reference documents the flags for each of those choices; one tool is shown here as an example:

```bash
docker run --rm --network none --read-only --tmpfs /tmp \
  --cap-drop ALL --security-opt no-new-privileges \
  --pids-limit 128 --memory 1g --cpus 1 --user 1000:1000 \
  -v "$PWD/ws/repo":/work/repo:ro -v "$PWD/ws/out":/work/out \
  python:3.12-slim python -m pytest -q /work/repo
```

Now the tool cannot see your home folder at all, cannot fork without limit, and with `--network none` has only a loopback device. The cost is a start-up of a second or so and an image to maintain. The limit: every container shares the host's kernel, so a kernel bug is a way out.

**Layer 3: a virtual machine or a sandboxed kernel.** When the code is less trusted (code the agent wrote from a stranger's ticket, or many customers' runs on one host), put a kernel of its own between the tool and the host. As of December 2026, Firecracker runs "lightweight virtual machines (microVMs)" on KVM and lists boot in under 125 ms and under 5 MiB of overhead per VM; gVisor takes another route, an "application kernel" in user space that intercepts system calls so they do not reach the host kernel. Both cost more set-up and operations work than a container; in return a kernel bug in the guest is not a way into the host.

**Layer 4: the network.** Most real damage from an agent leaves through the network: data posted to an attacker's server, a package installed from a look-alike name, a request to a cloud metadata address. Start with no network. When a tool needs some, send it through a proxy that allows names, not addresses:

```python
import ipaddress
from urllib.parse import urlsplit

ALLOW = {"pypi.org", "files.pythonhosted.org", "api.tracker.example"}

def egress_ok(url: str) -> bool:
    u = urlsplit(url)
    host = (u.hostname or "").rstrip(".").lower()
    if u.scheme != "https" or not host:
        return False
    try:
        ipaddress.ip_address(host)        # a bare IP address skips every name rule
        return False
    except ValueError:
        pass
    return host in ALLOW                  # exact names; no "contains", no "endswith"

for url in ["https://pypi.org/simple/requests/", "https://pypi.org.evil.example/x",
            "https://evilpypi.org/", "http://pypi.org/", "https://169.254.169.254/latest/meta-data/",
            "https://API.Tracker.Example./v1/issues"]:
    print("allow" if egress_ok(url) else "block", url)
# allow https://pypi.org/simple/requests/
# block https://pypi.org.evil.example/x
# block https://evilpypi.org/
# block http://pypi.org/
# block https://169.254.169.254/latest/meta-data/
# allow https://API.Tracker.Example./v1/issues
```

The check runs in the proxy, outside the sandbox, so code inside cannot change it. DNS lookups can carry data out too, so a closed sandbox also gets no resolver of its own.

**What each layer stops.**

| Layer | Stops | Does not stop | Cost |
|---|---|---|---|
| Limited process | runaways, fork bombs, inherited secrets, huge files | reading what the user can read; network | almost none |
| Container | the rest of the file system, other processes, unlisted network | kernel bugs | seconds to start; an image |
| VM or sandboxed kernel | kernel bugs reaching the host | what you mount in or allow out | more set-up, more memory |
| Network allow-list | data and calls leaving to unlisted hosts | misuse of an allowed host | a proxy to run |

**Fail closed.** A sandbox that silently does not start is worse than none, because everyone thinks it is there. As of December 2026, the Claude Agent SDK's Python sandbox settings include a network list of allowed domains and need bubblewrap and socat on Linux; if the sandbox cannot start, the SDK runs unsandboxed with a warning unless you set `failIfUnavailable`. Whatever you build on, write the rule down: no sandbox, no tool run, and an error result that says why.

## 2 · Why it matters

- **Guards fail; boundaries hold.** An allowlist misses a flag, a path check misses a link. The sandbox decides how bad that miss is.
- **The network is the way out.** A tool with no network cannot send your data anywhere, whatever the model was told by a ticket or a web page.
- **Each layer has a price.** A process limit is free, a VM is not. Pick by how far you trust the code the tool runs, and write the reason down.
- **Silent fallbacks hide risk.** Failing closed turns "we thought it was sandboxed" into an error you see on day one.

## 3 · In Dispatch

From this module on, Dispatch can read files in a workspace, and a later module adds a tool that runs a repository's tests to reproduce a bug. This lesson does not change a Dispatch file. You write the sandbox profile for that future `run_tests` tool: the boundary, the user and limits, what is mounted, the network and what happens when the sandbox cannot start. It goes into section 1 of the [permission policy](../../kit/permission-policy.md).

## 4 · Try it

The Check it card in this lesson runs in your browser; this part runs on your computer.

1. Save the `run_tool` example as `sandbox.py` in a scratch folder and run it with `python3 sandbox.py`.
2. Add one line that tries to reach the network from the limited process, and run the file again:

```python
print(run_tool([sys.executable, "-c", "import urllib.request; urllib.request.urlopen('https://example.com', timeout=5)"], ws))
```

3. If you have Docker, run the same line inside a container with no network:

```bash
docker run --rm --network none python:3.12-slim python -c "import urllib.request; urllib.request.urlopen('https://example.com', timeout=5)"
```

4. Write the sandbox profile for Dispatch's `run_tests` tool as Markdown, with a title line and the sections Boundary, User and limits, File system, Network and If it fails. Paste it into the Check it card below.

**What you should see:** (1) The four results shown in the comments, with your own temporary path. (2) Exit code 0: process limits do nothing for the network. (3) An error such as a name resolution failure: the container has only a loopback device. (4) The card reports every section present.

## 5 · Check yourself

1. Why keep the guards of Lesson 3.7 once the tool runs in a sandbox? **They give the model a clear error it can act on; the sandbox only limits the damage when a guard misses.**
2. What does a container not protect against that a VM does? **A bug in the shared host kernel.**
3. Why does an egress allow-list match exact host names? **A "contains" or "ends with" test lets look-alike names such as pypi.org.evil.example through.**
4. Why block bare IP addresses in the allow-list? **They skip every name rule, including the cloud metadata address.**
5. What should happen when the sandbox cannot start? **The tool does not run, and the model gets an error result saying why.**

## 6 · Use it at work

For each tool that runs code or commands in your agent at work, write which of the four layers it runs inside today, the network it can reach, and what happens if its sandbox fails to start. Put it in section 8 of your [harness document](../../kit/harness-document.md) and section 1 of the [permission policy](../../kit/permission-policy.md), marked decided, guess (?) or open. If you have no agent yet, fill it for Dispatch's `run_tests`.

<details>

<summary>Sources and further reading</summary>

- Docker, `docker container run` reference, the none network driver and bind mounts: https://docs.docker.com/reference/cli/docker/container/run/, https://docs.docker.com/engine/network/drivers/none/ and https://docs.docker.com/engine/storage/bind-mounts/ (flags, `--network none` keeps only loopback, read-only mounts; checked 2026-12-18).
- Firecracker: https://firecracker-microvm.github.io/ (microVMs on KVM, start time and overhead; checked 2026-12-18).
- gVisor documentation: https://gvisor.dev/docs/ (an application kernel in user space; checked 2026-12-18).
- Anthropic, Claude Agent SDK Python reference: https://code.claude.com/docs/en/agent-sdk/python (`SandboxSettings`, network allowed domains, bubblewrap and socat on Linux, `failIfUnavailable`; checked 2026-12-14).
- roadmap.sh, AI Agents roadmap: node name "Sandboxing" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

In Module 3 you put guards inside your tools. An allowlist of commands. A root folder for paths. Those guards are good. They give the model a clear error it can act on. But they are code, and code has gaps. Today's question is different: when a guard misses, how far can the call reach? That's what a sandbox answers.

There are four layers, from cheap to strong.

[ pause ]

The first is free: how you start the process. Give it an empty environment, so it inherits none of your tokens. Start it in the workspace. Put a limit on CPU time and on file size. Give it its own process group, and at the deadline, kill the whole group. In the demo, a busy loop dies after two seconds of CPU, a sleeper hits the timeout, and a five megabyte write fails. And the secret in the harness's environment never shows up. What this layer can't do: stop the tool from reading files your user can read, or from using the network.

The second layer is a container. Its own view of the files, its own process list, its own network. Mount only the workspace, make the rest read-only, drop the extra powers, set a process limit, and turn the network off. Now the tool can't see your home folder at all. The catch: every container shares the host's kernel.

[ pause ]

The third layer gives the code a kernel of its own. A micro virtual machine that boots in a fraction of a second, or a kernel written to run in user space that catches system calls before they reach the host. You pay in set-up and memory. You use it when the code is less trusted: code an agent wrote from a stranger's ticket, or many customers sharing one host.

The fourth layer is the network, and it matters most. Data leaves through the network. So start with none. When a tool needs some, route it through a proxy with an allow-list of exact host names. Not "contains". Not "ends with". Exact. Block bare IP addresses, because they skip every name rule, including the cloud metadata address.

[ pause ]

One rule ties it together. Fail closed. If the sandbox doesn't start, the tool doesn't run, and the model gets an error that says why. Some tools fall back to running without a sandbox and print a warning nobody reads. Don't let yours.

For Dispatch, you write a sandbox profile for the tool that will run a repository's tests: the boundary, the user and limits, what's mounted, the network, and what happens when the sandbox can't start. Next lesson: the folder the agent works in, and how to keep every path inside it.

</details>
