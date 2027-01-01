"""Bounded read-only repository scanner used by Hive Mind CLI."""
from __future__ import annotations

import os
from collections import Counter

SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", ".mypy_cache", ".pytest_cache"}
TEST_PREFIXES = ("test_", "test-")


def scan_repository(root=".", max_files=50000):
    root = os.path.abspath(str(root))
    if not os.path.isdir(root):
        raise ValueError("repository root is not a directory")
    files = 0
    by_ext = Counter()
    tests = 0
    python_modules = 0
    docs = 0
    for base, dirs, names in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for name in sorted(names):
            files += 1
            if files > max_files:
                raise ValueError("file limit exceeded")
            ext = os.path.splitext(name)[1].lower() or "<none>"
            by_ext[ext] += 1
            if name.endswith(".py"):
                python_modules += 1
                if name.startswith(TEST_PREFIXES):
                    tests += 1
            if ext in (".md", ".rst", ".txt"):
                docs += 1
    return {"schema": "hive.repository-scan/v1", "root": root, "files": files,
            "python_modules": python_modules, "test_files": tests, "doc_files": docs,
            "by_extension": dict(sorted(by_ext.items()))}
