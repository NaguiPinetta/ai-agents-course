#!/usr/bin/env python3
"""Writes every course cassette into dispatch/cassettes/ by importing tools/cassettes/mNN.py (one file per module).
Responses are hand-written in each provider's documented format (as of 2026-12-14); not captured from a live model.
Run from the repo root:  python3 tools/make_cassettes.py
"""
import importlib
import pkgutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cassettes  # noqa: E402
from cassettes._lib import OUT  # noqa: E402

for m in sorted(pkgutil.iter_modules(cassettes.__path__), key=lambda m: m.name):
    if m.name.startswith("m"):
        importlib.import_module(f"cassettes.{m.name}")
print(f"wrote {len(list(OUT.glob('*.json')))} cassettes to {OUT}")
