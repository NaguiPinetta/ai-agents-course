"""Course tests for the local checker: every exercise passes its good solution and fails its bad one and the
untouched starter; the network is really blocked; replay and adapters behave. Run from the repo root:
    python3 -m unittest discover -s dispatch/tests
"""
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
DISPATCH = HERE.parent
SOL = HERE / "solutions"
sys.path.insert(0, str(DISPATCH))


def copy_with(overlay: Path | None) -> Path:
    tmp = Path(tempfile.mkdtemp()) / "dispatch-copy"
    shutil.copytree(DISPATCH, tmp, ignore=shutil.ignore_patterns("tests", "__pycache__"))
    if overlay:
        for f in (x for x in overlay.rglob("*") if x.is_file() and "__pycache__" not in x.parts):
            dest = tmp / "dispatch" / f.relative_to(overlay)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(f, dest)
    return tmp


def check(exercise: str, root: Path):
    return subprocess.run([sys.executable, "-m", "check", exercise, "--dir", str(root)], cwd=root,
                          capture_output=True, text=True, timeout=60)


def registry():
    from check.__main__ import registry as reg
    return reg()


class Exercises(unittest.TestCase):
    def test_every_exercise_has_solutions(self):
        for ex in registry():
            self.assertTrue((SOL / ex / "good").is_dir(), f"{ex}: no good solution")
            self.assertTrue((SOL / ex / "bad").is_dir(), f"{ex}: no bad solution")

    def test_good_passes_bad_and_starter_fail(self):
        for ex in registry():
            with self.subTest(exercise=ex):
                req = registry()[ex].get("requires")  # an optional framework (Module 11): skip when not importable
                if req and importlib.util.find_spec(req[0]) is None:
                    self.skipTest(req[1])
                r = check(ex, copy_with(SOL / ex / "good"))
                self.assertEqual(r.returncode, 0, f"{ex} good solution should pass:\n{r.stdout}{r.stderr}")
                r = check(ex, copy_with(SOL / ex / "bad"))
                self.assertEqual(r.returncode, 1, f"{ex} bad solution should fail:\n{r.stdout}{r.stderr}")
                self.assertIn("hint:", r.stdout)
                if not (SOL / ex / "starter-passes").exists():
                    r = check(ex, copy_with(None))
                    self.assertEqual(r.returncode, 1, f"{ex} untouched starter should fail:\n{r.stdout}")


class Network(unittest.TestCase):
    def test_blocked(self):
        code = ("import sys; sys.path.insert(0, %r)\nfrom check import block_network, NetworkBlocked\nblock_network()\n"
                "import urllib.request\ntry:\n    urllib.request.urlopen('http://example.com', timeout=2)\n    print('open')\n"
                "except Exception as e:\n    print('blocked' if 'blocked' in str(e) else 'other:' + str(e))\n") % str(DISPATCH)
        out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=30).stdout.strip()
        self.assertEqual(out, "blocked")


class Replay(unittest.TestCase):
    def test_both_providers_parse(self):
        from dispatch.cassette import ReplayModel
        for p in (DISPATCH / "cassettes").glob("*.json"):
            m = ReplayModel(p)
            t = m.complete([{"role": "user", "content": m.task}], [])
            self.assertIn(t.stop_reason, {"end_turn", "tool_use", "max_tokens"}, p.name)
            for c in t.calls:
                self.assertIsInstance(c.args, dict)

    def test_exhausted_and_repeat(self):
        from dispatch.cassette import CassetteExhausted, ReplayModel
        m = ReplayModel(DISPATCH / "cassettes" / "2.2-cutoff.json")
        m.complete([{"role": "user", "content": "x"}], [])
        with self.assertRaises(CassetteExhausted):
            m.complete([{"role": "user", "content": "x"}], [])
        r = ReplayModel(DISPATCH / "cassettes" / "2.2-runaway.json")
        ids = set()
        for _ in range(5):
            ids.add(r.complete([{"role": "user", "content": "x"}], []).calls[0].id)
        self.assertEqual(len(ids), 5, "repeated calls get fresh ids")

    def test_request_adapters_round_trip(self):
        from dispatch.model import ToolCall, Turn, to_anthropic, to_openai
        from dispatch.tools import base_tools
        msgs = [{"role": "user", "content": "hi"},
                {"role": "assistant", "turn": Turn("", [ToolCall("c1", "lookup_ticket", {"ticket_id": "T-1"}), ToolCall("c2", "search_docs", {"query": "q"})], "tool_use")},
                {"role": "tool", "call_id": "c1", "name": "lookup_ticket", "content": "r1", "is_error": False},
                {"role": "tool", "call_id": "c2", "name": "search_docs", "content": "r2", "is_error": True}]
        specs = [t.spec() for t in base_tools()]
        a = to_anthropic(msgs, specs, "sys")
        self.assertEqual(len(a["messages"]), 3, "both tool results go back in one user message")
        self.assertTrue(a["messages"][2]["content"][1]["is_error"])
        o = to_openai(msgs, specs)
        self.assertEqual([i.get("type") for i in o["input"][1:]], ["function_call", "function_call", "function_call_output", "function_call_output"])
        self.assertEqual(json.loads(o["input"][1]["arguments"]), {"ticket_id": "T-1"})


if __name__ == "__main__":
    unittest.main()
