# Lesson 8.2 · The file system as a workspace

**Covers:** one workspace folder per run, split into inputs the agent reads, a scratch folder it may fill and an output folder a person reviews; the path jail as one object every file tool goes through; the traps a first path check misses (look-alike folders, absolute paths, links the agent makes itself, races, hard links, case); and snapshots before writes, so a no can be undone. **Does not cover:** the first resolve-then-check example ([Lesson 3.7](../m03-agent-tools/3-7-tools-ii-bash-code-execution-the-file-system-computer-and-browser-use.md)), the file system as the agent's memory ([Lesson 6.4](../m06-context-and-memory/6-4-tool-output-offloading-and-the-file-system-as-context.md)), checkpoints for long runs ([Lesson 9.2](../m09-long-running-tasks/9-2-checkpoints-and-resume.md)), or rewinding a coding agent you use, covered in the Working with AI agents course ([Lesson 4.2](https://github.com/NaguiPinetta/ai-agents-at-work-course/blob/main/course/modules/m04-sessions-context-and-cost/4-2-rewind-and-checkpoints-and-when-git-is-better.md)).
**Builds on:** AI Engineering L20 (the agent works in an isolated environment, never on the production host) and Lesson 3.7 (`safe_path`: resolve first, then check). Here the check becomes the workspace every file tool shares, with zones and snapshots.

## 1 · The idea

**One workspace per run.** Give every run a folder of its own, made fresh when the run starts, and lay it out so each part has one job:

```
ws/
  repo/      inputs: a copy of what the agent works on; read-only
  scratch/   anything goes: notes, test scripts, temporary files; deleted at the end
  out/       what the run delivers: a patch, a report, a draft; a person reviews it
```

The layout turns three hard questions into easy ones. What did the agent change? Read `out/`. What can be thrown away? `scratch/`. Is the original safe? `repo/` was never writable. In the sandbox of [Lesson 8.1](8-1-sandboxing-process-container-vm-and-network.md), `repo/` is mounted read-only and only `scratch/` and `out/` are writable, so the folder rules hold even for a shell tool that never asks your code.

**The jail is one object.** Lesson 3.7 wrote `safe_path` as a function. In a harness with several file tools (read, write, list, search), each one checking paths its own way is how a gap appears. Make the workspace an object, and make every file tool ask it before it touches a path:

```python
from pathlib import Path

class OutsideWorkspace(ValueError):
    pass

class Workspace:
    def __init__(self, root):
        self.root = Path(root).resolve()              # resolve the root once

    def resolve(self, path: str) -> Path:
        full = (self.root / path).resolve()           # follows .. and symbolic links
        if not full.is_relative_to(self.root):        # compares path parts, not characters
            raise OutsideWorkspace(f"{path} is outside the workspace")
        return full
```

Try it on four paths, with a folder called `ws-evil` next to the workspace:

```python
ws = Workspace("work/ws")
for p in ["notes/T-1042.md", "notes/../notes/T-1042.md", "../ws-evil/x.md", "/etc/passwd"]:
    try:
        print("ok  ", ws.resolve(p).relative_to(ws.root))
    except OutsideWorkspace as e:
        print("deny", e)
print(str(Path("work/ws-evil/x.md").resolve()).startswith(str(ws.root)))
# ok   notes/T-1042.md
# ok   notes/T-1042.md
# deny ../ws-evil/x.md is outside the workspace
# deny /etc/passwd is outside the workspace
# True
```

**Traps a first check misses.** The last line is the first trap: as a string, `.../ws-evil/x.md` starts with `.../ws`, so a `startswith` check lets a look-alike folder through. Compare path parts, as `is_relative_to` does. The second: joining an absolute path replaces the root (`root / "/etc/passwd"` is `/etc/passwd`), which is why the check runs after the join. Four more do not show in a demo:

- **Links the agent makes.** If the agent also has a shell, it can run `ln -s /etc etc_link` and then read `etc_link/passwd` through the file tool. Resolving at read time catches this, as long as no tool skips the jail.
- **Races.** You check a path, then open it. In between, another process can swap a folder for a link. To close that gap, open the last part with `O_NOFOLLOW`, or open relative to a folder you already hold; the simplest fix is a sandbox where outside files are not mounted at all.
- **Hard links.** A hard link is the same file under a second name, and resolving cannot tell. Copy inputs into the workspace instead of linking them, and keep the workspace on its own mount.
- **Case.** On a case-insensitive file system, `Secrets/plan.md` and `secrets/plan.md` are one file. A rule that matches text, like the policy in [Lesson 8.3](8-3-permissions-and-approvals.md), must see the normalised path.

**Scratch and output.** Reading anywhere inside the root is usually fine. Writing is not: an agent that rewrites a test to make it pass, or edits the inputs it was asked to read, ruins the run without breaking any path rule. Give writes their own rule: inside `scratch/` or `out/` only. Changes to `repo/` arrive as a patch in `out/`, and a person applies it. The Code card adds write zones to the jail.

**Snapshots before writes.** When a tool may change something a person cares about, take a snapshot first, so a no, or a bad run, can be undone:

```python
import shutil, time
from pathlib import Path

def snapshot(root: Path, store: Path) -> Path:
    dest = store / time.strftime("%Y%m%d-%H%M%S")
    shutil.copytree(root, dest, symlinks=True)    # copy links as links; never follow them out
    return dest

def restore(root: Path, snap: Path) -> None:
    shutil.rmtree(root)
    shutil.copytree(snap, root, symlinks=True)

repo, store = Path("work/ws/repo"), Path("work/snapshots")
repo.mkdir(parents=True, exist_ok=True)
(repo / "refunds.py").write_text("return amount * 2\n")
snap = snapshot(repo, store)
(repo / "refunds.py").write_text("return amount\n")      # the agent's edit
restore(repo, snap)                                       # the person said no
print((repo / "refunds.py").read_text(), end="")
# return amount * 2
```

A full copy is simple and slow for big trees. For a code repository, a commit on a throwaway branch does the same job in less space; a file system with copy-on-write clones does it almost for free. Take one at the start of the run and one before each approved write. When the run ends, delete `scratch/`, and keep `out/` and the trace.

## 2 · Why it matters

- **Review needs a place to look.** With an `out/` folder, "what did the agent do?" is a folder listing, not a hunt through the disk.
- **One jail, no gaps.** A path rule that lives in one object is tested once; five copies of it drift apart.
- **Path bugs look like string bugs.** Look-alike prefixes, joined absolute paths and case all pass a check that compares text.
- **Undo is a feature.** A snapshot turns a bad write into a restore instead of an incident.

## 3 · In Dispatch

Dispatch gets a workspace in this module. The course gives `dispatch/files_tool.py`: `make_workspace()` fills a fresh folder with ticket notes, a runbook and a `secrets/` folder, and `read_file` asks your jail before it opens anything. You write `dispatch/workspace.py`, the `Workspace` class above, which the check for [Lesson 8.3](8-3-permissions-and-approvals.md) tests against `..`, an absolute path, a symbolic link and a look-alike folder. Dispatch reaches v6 at the end of 8.3.

## 4 · Try it

The Code card in this lesson runs in your browser; this part runs on your computer.

1. Bring this module's files from the course repo (here `~/ai-agents-course`; use the folder you cloned it to) into your Dispatch copy. `-n` keeps any file you already have:

```bash
cd ~/dispatch
cp -n ~/ai-agents-course/dispatch/dispatch/{files_tool.py,workspace.py,policy.py,policy.json,loop_v4.py} dispatch/
cp -n ~/ai-agents-course/dispatch/check/exercises/m08.py check/exercises/
cp -n ~/ai-agents-course/dispatch/cassettes/8.3-*.json cassettes/
```

2. Run the check and read the two lines about the jail:

```bash
python3 -m check 8.3
```

3. Open `dispatch/workspace.py` and do TODO 1 and TODO 2. Run the check again.
4. Make a link inside a workspace that points out of it, and ask your jail:

```bash
python3 -c "
from dispatch.files_tool import make_workspace
from dispatch.workspace import Workspace
import os
root = make_workspace(); os.symlink('/etc', root / 'etc_link')
print(Workspace(root).resolve('etc_link/passwd'))"
```

**What you should see:** (1) No output; your files are kept if you had them. (2) `0/10 checks pass`; the jail checks fail because the starter trusts every path. (3) "The jail resolves paths inside the workspace" and "The jail refuses .., absolute paths, symbolic links and look-alike folders" now pass; the rest wait for Lesson 8.3. (4) An `OutsideWorkspace` error naming `etc_link/passwd`.

## 5 · Check yourself

1. Why is `repo/` read-only in the workspace? **Changes to inputs arrive as a patch in out/ that a person applies, so the original stays safe.**
2. Why does a `startswith` check on strings fail? **A look-alike folder such as ws-evil starts with the same characters as ws.**
3. What does resolving a path not catch? **A hard link: it is the same file under a second name.**
4. How do you close the gap between checking a path and opening it? **Open the last part without following links, or run in a sandbox where outside files are not mounted.**
5. When do you take a snapshot? **At the start of the run and before each approved write.**

## 6 · Use it at work

List the folders your agent at work can write to today, and mark which ones a person reviews and which ones are thrown away. Write the workspace layout you want, and how a write is undone (copy, commit or clone). Put it in section 8 of your [harness document](../../kit/harness-document.md) and section 2 of the [permission policy](../../kit/permission-policy.md), marked decided, guess (?) or open. If you have no agent yet, fill it for Dispatch.

<details>

<summary>Sources and further reading</summary>

- Python documentation, `pathlib` (`Path.resolve`, `PurePath.is_relative_to`) and `shutil.copytree` (`symlinks`): https://docs.python.org/3/library/pathlib.html and https://docs.python.org/3/library/shutil.html (standard library behaviour, run on Python 3.15 for this lesson).
- roadmap.sh, AI Agents roadmap: node name "File system" only.

All text and examples in this lesson are original.

</details>

<details>

<summary>Video script</summary>

An agent that works with files needs a place to work. Not your home folder. Not the production server. A folder of its own, made fresh for every run.

Split it in three. Repo holds the inputs, a copy of what the agent works on, and it's read-only. Scratch is for anything: notes, test scripts, temporary files. It's deleted at the end. And out holds what the run delivers: a patch, a report, a draft. That's what a person reviews.

The layout answers questions for you. What did the agent change? Look in out. What can go? Scratch. Is the original safe? Repo was never writable.

[ pause ]

Next, the jail. In Module 3 you wrote a function that resolves a path and checks it's inside the root. Now make it one object, the workspace, and make every file tool ask it before touching a path. One rule, tested once, used everywhere.

Then the traps. Here's the first one. A folder called ws-evil sits next to the workspace, ws. As text, its path starts with the workspace's path. A string check lets it through. Compare path parts instead.

Second: join an absolute path to the root, and the root disappears. So check after the join, never before.

Third: if the agent also has a shell, it can make its own symbolic link, pointing out. Resolving at read time catches it, as long as no tool skips the jail.

Fourth: races. You check the path, then open it, and in between something swaps a folder for a link. Open without following links, or better, run in a sandbox where outside files simply aren't there.

And two quiet ones. Hard links: the same file under two names, and resolving can't tell. Copy inputs in instead. And case: on some file systems, capital S secrets and small s secrets are the same folder. A rule that matches text has to see the normalised path.

[ pause ]

Reading inside the root is usually fine. Writing isn't. An agent that edits the test to make it pass breaks no path rule. So writes get their own zones: scratch and out only. Changes to the repo arrive as a patch.

Finally, snapshots. Before a write that matters, copy the tree, or commit to a throwaway branch, or clone it with copy-on-write. If the person says no, restore. A bad write becomes an undo, not an incident.

In Dispatch you write the workspace class, and a file tool the course gives you asks it before opening anything. Next lesson, the policy that decides which calls run, which ask a person, and which never run.

</details>
