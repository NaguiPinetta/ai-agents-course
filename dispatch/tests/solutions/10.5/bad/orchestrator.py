"""An orchestrator and its workers (Lesson 10.5 bad solution: one shared messages list)."""
from __future__ import annotations

from dataclasses import dataclass, field

from .tools import ToolBox, ToolError
from .world import World

# ---------- given: do not edit ----------

DELEGATE_TOOL = {
    "name": "delegate",
    "description": "Hand sub-tasks to workers. Each sub-task names a worker and says everything that worker needs: "
                   "workers cannot see this conversation. Returns one result per sub-task.",
    "input_schema": {"type": "object", "required": ["tasks"], "additionalProperties": False,
                     "properties": {"tasks": {"type": "array", "items": {
                         "type": "object", "required": ["worker", "task"],
                         "properties": {"worker": {"type": "string"}, "task": {"type": "string"}}}}}},
}


@dataclass
class Worker:
    name: str
    model: object                  # has .complete(messages, tools, system) -> Turn
    tools: list                    # the Tool objects THIS worker may use
    world: World
    approve: object = None         # approve(name, args) -> bool; None means "never approved"
    max_turns: int = 50


class TokenBudget:
    """Counts input + output tokens. A child shares its parent's count: spending in the child spends in the parent."""

    def __init__(self, limit: int, parent: "TokenBudget | None" = None):
        self.limit, self.spent, self.parent = limit, 0, parent

    @property
    def left(self) -> int:
        return max(0, self.limit - self.spent)

    @property
    def exhausted(self) -> bool:
        return self.spent >= self.limit

    def spend(self, usage) -> None:
        n = usage.input_tokens + usage.output_tokens
        self.spent += n
        if self.parent:
            self.parent.spent += n
            p = self.parent.parent
            while p:
                p.spent += n
                p = p.parent

    def child(self, cap: int) -> "TokenBudget":
        return TokenBudget(min(cap, self.left), parent=self)


@dataclass
class WorkerResult:
    stop: str          # "done" | "max_turns" | "budget" | "max_tokens"
    text: str = ""
    turns: int = 0
    tokens: int = 0


def worker_loop(model, messages: list, tools: ToolBox, approve, budget: TokenBudget, max_turns: int = 50) -> WorkerResult:
    """The reference loop (Lesson 2.2) on the messages list you pass in, with a token budget."""
    res = WorkerResult(stop="max_turns")
    for n in range(1, max_turns + 1):
        if budget.exhausted:
            res.stop = "budget"
            return res
        turn = model.complete(messages, tools.specs(), "")
        res.turns = n
        budget.spend(turn.usage)
        res.tokens += turn.usage.input_tokens + turn.usage.output_tokens
        messages.append({"role": "assistant", "turn": turn})
        if turn.stop_reason in ("max_tokens", "model_context_window_exceeded"):
            res.stop = "max_tokens"
            return res
        if not turn.calls:
            res.stop, res.text = "done", turn.text
            return res
        for c in turn.calls:
            is_error = False
            if not tools.has(c.name):
                content, is_error = f"error: no tool named {c.name!r}", True
            elif tools.needs_approval(c.name) and not (approve and approve(c.name, c.args)):
                content = "denied: a person did not approve this action"
            else:
                try:
                    content = tools.call(c.name, c.args)
                except ToolError as e:
                    content, is_error = f"error: {e}", True
            messages.append({"role": "tool", "call_id": c.id, "name": c.name, "content": content, "is_error": is_error})
        if budget.exhausted:
            res.stop = "budget"
            return res
    return res


def parse_delegate(args: dict) -> list:
    """The delegate call's arguments as [(worker, task), ...]; ValueError when they are malformed."""
    tasks = args.get("tasks") if isinstance(args, dict) else None
    if not isinstance(tasks, list) or not tasks:
        raise ValueError("delegate needs a non-empty list 'tasks'")
    out = []
    for t in tasks:
        if not isinstance(t, dict) or not isinstance(t.get("worker"), str) or not isinstance(t.get("task"), str):
            raise ValueError("each sub-task needs a 'worker' and a 'task', both strings")
        out.append((t["worker"], t["task"]))
    return out


@dataclass
class OrchestratorResult:
    stop: str                      # "done" | "max_turns" | "budget" | "max_tokens"
    answer: str = ""
    tokens: int = 0                # spent by every agent together
    trace: list = field(default_factory=list)


# ---------- yours ----------

def run_orchestrator(model, task: str, workers: dict, budget: int, max_turns: int = 8) -> OrchestratorResult:
    total = TokenBudget(budget)
    result = OrchestratorResult(stop="max_turns")
    messages = [{"role": "user", "content": task}]
    turns, spent_before = 0, 0
    stop = "max_turns"
    for n in range(1, max_turns + 1):
        if total.exhausted:
            stop = "budget"
            break
        turn = model.complete(messages, [DELEGATE_TOOL], "")
        turns = n
        total.spend(turn.usage)
        messages.append({"role": "assistant", "turn": turn})
        if turn.stop_reason in ("max_tokens", "model_context_window_exceeded"):
            stop = "max_tokens"
            break
        if not turn.calls:
            stop, result.answer = "done", turn.text
            break
        for c in turn.calls:
            if c.name != "delegate":
                messages.append({"role": "tool", "call_id": c.id, "name": c.name, "is_error": True,
                                 "content": f"error: no tool named {c.name!r}; the only tool is delegate"})
                continue
            try:
                subtasks = parse_delegate(c.args)
            except ValueError as e:
                messages.append({"role": "tool", "call_id": c.id, "name": c.name, "is_error": True, "content": f"error: {e}"})
                continue
            lines = []
            for i, (name, text) in enumerate(subtasks):
                w = workers.get(name)
                if w is None:
                    lines.append(f"[{name}] error: no worker named {name!r}; workers: {', '.join(workers)}")
                    continue
                share = total.left // (len(subtasks) - i + 1)       # one share each, plus one for the orchestrator
                child = total.child(share)
                messages.append({"role": "user", "content": text})  # BAD: workers share the orchestrator's conversation
                fresh = messages
                box = ToolBox(w.tools, w.world)                      # only this worker's tools
                r = worker_loop(w.model, fresh, box, w.approve, child, w.max_turns)
                result.trace.append({"kind": "agent", "agent": name, "parent": "orchestrator", "turns": r.turns,
                                     "tokens": r.tokens, "stop": r.stop})
                note = "" if r.stop == "done" else f"(stopped: {r.stop}) "
                lines.append(f"[{name}] {note}{r.text}".rstrip())
            messages.append({"role": "tool", "call_id": c.id, "name": c.name, "is_error": False, "content": "\n".join(lines)})
    own = total.spent - sum(s["tokens"] for s in result.trace)
    result.trace.append({"kind": "agent", "agent": "orchestrator", "parent": None, "turns": turns, "tokens": own, "stop": stop})
    result.stop, result.tokens = stop, total.spent
    return result
