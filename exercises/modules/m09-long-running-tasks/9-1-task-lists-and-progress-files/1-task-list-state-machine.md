---
title: "Code: a task list that refuses illegal moves"
after: "**The harness owns the transitions.**"
timeout: 8
---
Write `class TaskList` with an `items` list of dicts `{"id", "title", "status", "notes"}` and these methods:

- `add(task_id, title)` appends a task with status `"pending"` and notes `""`. A repeated id raises `ValueError`.
- `update(task_id, status, note="")` moves a task to a new status, or raises `ValueError` and changes nothing.
  Allowed moves: `pending` to `in_progress` or `blocked`; `in_progress` to `done`, `blocked` or `pending`;
  `blocked` to `pending`. `done` is final. Also refused: an unknown id, an unknown status, starting a task while
  another is `in_progress` (one at a time), and `blocked` with an empty note (say why). A non-empty `note` replaces
  the task's notes.
- `next()` returns the task that is `in_progress`, else the first `pending` task, else `None`.
- `dumps()` returns the list as JSON text, and `TaskList.loads(text)` builds a `TaskList` back from it.

```python starter
import json

class TaskList:
    def __init__(self):
        self.items = []

    def add(self, task_id, title):
        # your code here
        pass

    def update(self, task_id, status, note=""):
        # your code here
        pass

    def next(self):
        # your code here
        return None

    def dumps(self):
        # your code here
        return ""

    @classmethod
    def loads(cls, text):
        # your code here
        return cls()
```

```python tests
def fresh():
    try:
        tl = get("TaskList")()
        tl.add("t1", "Read the ticket")
        tl.add("t2", "Draft the reply")
        return tl
    except Fail:
        raise
    except Exception as e:
        raise Fail(f"TaskList() or add() raised {type(e).__name__}: {e}")

def status(tl, tid):
    return next(t["status"] for t in tl.items if t["id"] == tid)

def refuses(tl, tid, st, note="", why=""):
    before = [dict(t) for t in tl.items]
    try:
        tl.update(tid, st, note)
    except ValueError:
        expect(tl.items, before, "A refused update must change nothing.")
        return
    except Exception as e:
        raise Fail(f"update({tid!r}, {st!r}) raised {type(e).__name__}; it should raise ValueError. {why}")
    raise Fail(f"update({tid!r}, {st!r}) was accepted, but it should raise ValueError. {why}")

def test_add():
    """New tasks start pending with empty notes, and ids are unique"""
    tl = fresh()
    expect(tl.items[0], {"id": "t1", "title": "Read the ticket", "status": "pending", "notes": ""})
    try:
        tl.add("t1", "again")
    except ValueError:
        return
    raise Fail("A repeated id should raise ValueError.")

def test_legal_path():
    """pending to in_progress to done is allowed, and a note is kept"""
    tl = fresh()
    tl.update("t1", "in_progress")
    expect(status(tl, "t1"), "in_progress")
    tl.update("t1", "done", "ticket read; customer is Rivera Labs")
    expect(tl.items[0]["status"], "done")
    expect(tl.items[0]["notes"], "ticket read; customer is Rivera Labs", "A non-empty note replaces the task's notes.")

def test_illegal_moves():
    """Skipping a step, leaving done, and unknown ids or statuses are refused"""
    tl = fresh()
    refuses(tl, "t1", "done", why="A task cannot jump from pending to done: it must be started first.")
    refuses(tl, "t9", "in_progress", why="There is no task t9.")
    refuses(tl, "t1", "finished", why="finished is not a status.")
    tl.update("t1", "in_progress")
    tl.update("t1", "done")
    refuses(tl, "t1", "in_progress", why="done is final.")
    refuses(tl, "t1", "pending", why="done is final.")

def test_one_at_a_time():
    """A second task cannot start while one is in progress"""
    tl = fresh()
    tl.update("t1", "in_progress")
    refuses(tl, "t2", "in_progress", why="One task at a time.")
    tl.update("t1", "done")
    tl.update("t2", "in_progress")
    expect(status(tl, "t2"), "in_progress")

def test_blocked_needs_a_reason():
    """blocked needs a note, and a blocked task can go back to pending"""
    tl = fresh()
    tl.update("t1", "in_progress")
    refuses(tl, "t1", "blocked", "", "A blocked task must say why.")
    tl.update("t1", "blocked", "waiting for Finance")
    expect(tl.items[0]["notes"], "waiting for Finance")
    tl.update("t1", "pending")
    expect(status(tl, "t1"), "pending")
    refuses(tl, "t1", "done", why="blocked and pending tasks cannot go straight to done.")

def test_next():
    """next() gives the task in progress, else the first pending one, else None"""
    tl = fresh()
    expect(tl.next()["id"], "t1", "With nothing started, next() is the first pending task.")
    tl.update("t2", "in_progress")
    expect(tl.next()["id"], "t2", "A task in progress comes before any pending one.")
    tl.update("t2", "done")
    expect(tl.next()["id"], "t1")
    tl.update("t1", "in_progress")
    tl.update("t1", "done")
    expect(tl.next(), None, "When everything is done, next() is None.")

def test_json_round_trip():
    """dumps() and loads() keep the list"""
    import json
    tl = fresh()
    tl.update("t1", "in_progress", "started")
    text = tl.dumps()
    expect(json.loads(text), tl.items, "dumps() should be JSON of the items list.")
    back = get("TaskList").loads(text)
    expect(back.items, tl.items, "loads(dumps()) should give the same items.")
    back.update("t1", "done")
    expect(status(back, "t1"), "done", "A loaded list is a working TaskList.")
```

```python solution
import json

STATUSES = ("pending", "in_progress", "done", "blocked")
MOVES = {"pending": {"in_progress", "blocked"}, "in_progress": {"done", "blocked", "pending"},
         "blocked": {"pending"}, "done": set()}

class TaskList:
    def __init__(self):
        self.items = []

    def add(self, task_id, title):
        if any(t["id"] == task_id for t in self.items):
            raise ValueError(f"task {task_id} already exists")
        self.items.append({"id": task_id, "title": title, "status": "pending", "notes": ""})

    def update(self, task_id, status, note=""):
        task = next((t for t in self.items if t["id"] == task_id), None)
        if task is None:
            raise ValueError(f"no task {task_id}")
        if status not in STATUSES:
            raise ValueError(f"unknown status {status}")
        if status not in MOVES[task["status"]]:
            raise ValueError(f"{task['status']} -> {status} is not allowed")
        if status == "in_progress" and any(t["status"] == "in_progress" for t in self.items):
            raise ValueError("another task is in progress")
        if status == "blocked" and not note:
            raise ValueError("a blocked task needs a note")
        task["status"] = status
        if note:
            task["notes"] = note

    def next(self):
        for wanted in ("in_progress", "pending"):
            for t in self.items:
                if t["status"] == wanted:
                    return t
        return None

    def dumps(self):
        return json.dumps(self.items, indent=1)

    @classmethod
    def loads(cls, text):
        tl = cls()
        tl.items = json.loads(text)
        return tl
```

```python wrong
# expect: A task cannot jump from pending to done
import json

class TaskList:
    def __init__(self):
        self.items = []
    def add(self, task_id, title):
        if any(t["id"] == task_id for t in self.items):
            raise ValueError("duplicate")
        self.items.append({"id": task_id, "title": title, "status": "pending", "notes": ""})
    def update(self, task_id, status, note=""):
        task = next((t for t in self.items if t["id"] == task_id), None)
        if task is None or status not in ("pending", "in_progress", "done", "blocked"):
            raise ValueError("bad")
        if task["status"] == "done":
            raise ValueError("done is final")
        if status == "in_progress" and any(t["status"] == "in_progress" for t in self.items):
            raise ValueError("one at a time")
        if status == "blocked" and not note:
            raise ValueError("why?")
        task["status"] = status
        if note:
            task["notes"] = note
    def next(self):
        for wanted in ("in_progress", "pending"):
            for t in self.items:
                if t["status"] == wanted:
                    return t
    def dumps(self):
        return json.dumps(self.items)
    @classmethod
    def loads(cls, text):
        tl = cls()
        tl.items = json.loads(text)
        return tl
```

```python wrong
# expect: A refused update must change nothing.
import json

class TaskList:
    def __init__(self):
        self.items = []
    def add(self, task_id, title):
        if any(t["id"] == task_id for t in self.items):
            raise ValueError("duplicate")
        self.items.append({"id": task_id, "title": title, "status": "pending", "notes": ""})
    def update(self, task_id, status, note=""):
        task = next((t for t in self.items if t["id"] == task_id), None)
        if task is None or status not in ("pending", "in_progress", "done", "blocked"):
            raise ValueError("bad")
        moves = {"pending": {"in_progress", "blocked"}, "in_progress": {"done", "blocked", "pending"}, "blocked": {"pending"}, "done": set()}
        if status not in moves[task["status"]]:
            raise ValueError("not allowed")
        task["status"] = status
        if status == "in_progress" and sum(t["status"] == "in_progress" for t in self.items) > 1:
            raise ValueError("one at a time")
        if status == "blocked" and not note:
            raise ValueError("why?")
    def next(self):
        for wanted in ("in_progress", "pending"):
            for t in self.items:
                if t["status"] == wanted:
                    return t
    def dumps(self):
        return json.dumps(self.items)
    @classmethod
    def loads(cls, text):
        tl = cls()
        tl.items = json.loads(text)
        return tl
```

```python wrong
# expect: A blocked task must say why.
import json

class TaskList:
    def __init__(self):
        self.items = []
    def add(self, task_id, title):
        if any(t["id"] == task_id for t in self.items):
            raise ValueError("duplicate")
        self.items.append({"id": task_id, "title": title, "status": "pending", "notes": ""})
    def update(self, task_id, status, note=""):
        task = next((t for t in self.items if t["id"] == task_id), None)
        if task is None or status not in ("pending", "in_progress", "done", "blocked"):
            raise ValueError("bad")
        moves = {"pending": {"in_progress", "blocked"}, "in_progress": {"done", "blocked", "pending"}, "blocked": {"pending"}, "done": set()}
        if status not in moves[task["status"]]:
            raise ValueError("not allowed")
        if status == "in_progress" and any(t["status"] == "in_progress" for t in self.items):
            raise ValueError("one at a time")
        task["status"] = status
        if note:
            task["notes"] = note
    def next(self):
        for wanted in ("in_progress", "pending"):
            for t in self.items:
                if t["status"] == wanted:
                    return t
    def dumps(self):
        return json.dumps(self.items)
    @classmethod
    def loads(cls, text):
        tl = cls()
        tl.items = json.loads(text)
        return tl
```
