---
title: "Code: a jail with read and write zones"
after: "**Scratch and output.**"
timeout: 8
---
Write `check_path(root, path, mode, realpath)`. `root` is an absolute, already resolved folder such as
`"/work/ws"`. `realpath(p)` is given: it turns an absolute path into the real one (it removes `.` and `..` and
follows symbolic links), like `os.path.realpath`. Return the real path when the call may go ahead; otherwise raise
`PermissionError` with a message for the model:

1. join: `posixpath.join(root, path)` (an absolute `path` replaces the root, which is what you want to catch);
2. resolve: pass the joined path to `realpath`;
3. outside the root (compare whole path parts, so `/work/ws-evil` is not inside `/work/ws`):
   `"<path> is outside the workspace"`;
4. `mode == "write"` and the real path is not inside `<root>/scratch` or `<root>/out`:
   `"<path> is read-only; write under scratch/ or out/"`.

Reading is allowed anywhere inside the root.

```python starter
import posixpath

def check_path(root, path, mode, realpath):
    return posixpath.join(root, path)
```

```python tests
import posixpath

LINKS = {"/work/ws/etc_link": "/etc", "/work/ws/out/latest": "/work/ws/out/run-7"}

def realpath(p):
    """A stub of os.path.realpath with two symbolic links."""
    p = posixpath.normpath(p)
    for link, target in LINKS.items():
        if p == link or p.startswith(link + "/"):
            p = posixpath.normpath(target + p[len(link):])
    return p

def chk(path, mode="read"):
    return get("check_path")("/work/ws", path, mode, realpath)

def refused(path, mode, want):
    try:
        got = chk(path, mode)
    except PermissionError as e:
        expect(str(e), want)
        return
    raise Fail(f"check_path({path!r}, {mode!r}) returned {got!r}; it should raise PermissionError: {want}")

def test_reads_inside():
    """Reads anywhere inside the root are fine, after resolving"""
    expect(chk("repo/src/refunds.py"), "/work/ws/repo/src/refunds.py")
    expect(chk("repo/../notes/T-1042.md"), "/work/ws/notes/T-1042.md")

def test_dotdot_and_absolute():
    """.. that climbs out, and absolute paths, are refused"""
    refused("../../etc/passwd", "read", "../../etc/passwd is outside the workspace")
    refused("/etc/passwd", "read", "/etc/passwd is outside the workspace")

def test_symlink():
    """A symbolic link that points outside is refused (resolve first, then check)"""
    refused("etc_link/passwd", "read", "etc_link/passwd is outside the workspace")

def test_lookalike():
    """A sibling folder whose name starts with the root's name is outside"""
    refused("../ws-evil/x.md", "read", "../ws-evil/x.md is outside the workspace")

def test_write_zones():
    """Writes go only to scratch/ and out/"""
    expect(chk("scratch/repro.py", "write"), "/work/ws/scratch/repro.py")
    expect(chk("out/report.md", "write"), "/work/ws/out/report.md")
    expect(chk("out/latest/report.md", "write"), "/work/ws/out/run-7/report.md")
    refused("repo/src/refunds.py", "write", "repo/src/refunds.py is read-only; write under scratch/ or out/")
    refused("scratchpad/x.py", "write", "scratchpad/x.py is read-only; write under scratch/ or out/")
    refused("scratch/../repo/setup.py", "write", "scratch/../repo/setup.py is read-only; write under scratch/ or out/")
```

```python solution
import posixpath

def inside(child, parent):
    return child == parent or child.startswith(parent.rstrip("/") + "/")

def check_path(root, path, mode, realpath):
    full = realpath(posixpath.join(root, path))
    if not inside(full, root):
        raise PermissionError(f"{path} is outside the workspace")
    if mode == "write" and not any(inside(full, posixpath.join(root, z)) for z in ("scratch", "out")):
        raise PermissionError(f"{path} is read-only; write under scratch/ or out/")
    return full
```

```python wrong
# expect: ../ws-evil/x.md is outside the workspace
import posixpath

def check_path(root, path, mode, realpath):
    full = realpath(posixpath.join(root, path))
    if not full.startswith(root):
        raise PermissionError(f"{path} is outside the workspace")
    if mode == "write" and not (full.startswith(root + "/scratch/") or full.startswith(root + "/out/")):
        raise PermissionError(f"{path} is read-only; write under scratch/ or out/")
    return full
```

```python wrong
# expect: etc_link/passwd is outside the workspace
import posixpath

def inside(child, parent):
    return child == parent or child.startswith(parent.rstrip("/") + "/")

def check_path(root, path, mode, realpath):
    full = posixpath.normpath(posixpath.join(root, path))
    if not inside(full, root):
        raise PermissionError(f"{path} is outside the workspace")
    if mode == "write" and not any(inside(full, posixpath.join(root, z)) for z in ("scratch", "out")):
        raise PermissionError(f"{path} is read-only; write under scratch/ or out/")
    return realpath(full)
```
