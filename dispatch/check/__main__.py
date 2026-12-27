"""Usage:  python -m check <exercise> [--dir PATH]     e.g.  python -m check 2.2
Run it from your Dispatch folder (or pass --dir). Exit code 0 when every check passes, 1 otherwise."""
from __future__ import annotations

import argparse
import importlib
import pkgutil
import sys
from pathlib import Path

from . import block_network, run_checks
from . import exercises as _ex


def registry() -> dict:
    reg = {}
    for m in pkgutil.iter_modules(_ex.__path__):
        mod = importlib.import_module(f"{_ex.__name__}.{m.name}")
        reg.update(getattr(mod, "EXERCISES", {}))
    return reg


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="python -m check", description="Check a Dispatch exercise offline.")
    p.add_argument("exercise", nargs="?", help="exercise id, for example 2.2")
    p.add_argument("--dir", default=".", help="your Dispatch folder (default: the current folder)")
    p.add_argument("--list", action="store_true", help="list the exercises")
    a = p.parse_args(argv)
    reg = registry()
    if a.list or not a.exercise:
        for k in sorted(reg, key=lambda s: [int(x) for x in s.split(".")]):
            print(f"{k:6} {reg[k]['title']}")
        return 0
    if a.exercise not in reg:
        print(f"No exercise {a.exercise!r}. Try: python -m check --list")
        return 2
    root = Path(a.dir).resolve()
    if not (root / "dispatch").is_dir():
        print(f"{root} is not a Dispatch folder (no dispatch/ inside). Run this from your copy, or pass --dir.")
        return 2
    sys.path.insert(0, str(root))
    block_network()
    ex = reg[a.exercise]
    print(f"{a.exercise} · {ex['title']}")
    if ex.get("requires"):  # (module, message): an optional framework; skip cleanly when it is missing
        try:
            importlib.import_module(ex["requires"][0])
        except Exception:  # noqa: BLE001 - not installed, or not importable here
            for c in ex["checks"]:
                print(f"  - SKIPPED {c.name}")
            print(f"SKIPPED: {ex['requires'][1]}")
            return 0
    res = run_checks(ex["checks"], root)
    for r in res:
        if r["pass"]:
            print(f"  ✓ {r['name']}")
        else:
            print(f"  ✗ {r['name']}\n      why:  {r['why']}\n      hint: {r['hint']}")
    passed = sum(r["pass"] for r in res)
    print(f"{passed}/{len(res)} checks pass" + ("" if passed == len(res) else ". Fix the first ✗ and run the check again."))
    return 0 if passed == len(res) else 1


if __name__ == "__main__":
    sys.exit(main())
