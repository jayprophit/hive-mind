"""Bounded read-only repository scanner used by Hive Mind CLI."""
from __future__ import annotations

import os
from collections import Counter

SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", ".mypy_cache", ".pytest_cache"}
TEST_PREFIXES = ("test_", "test-")


def scan_repository(root=".", max_files=50000):
    if type(max_files) is not int or max_files <= 0:
        raise ValueError("max_files must be a positive integer")
    root = os.path.abspath(str(root))
    if not os.path.isdir(root):
        raise ValueError("repository root is not a directory")
    files = 0
    by_ext = Counter()
    tests = 0
    python_modules = 0
    docs = 0
    errors = []
    modules = set()
    test_targets = set()
    markers = set()
    directories = 0

    def record_error(exc):
        if len(errors) >= 100:
            raise ValueError("traversal error limit exceeded")
        errors.append({"path": os.path.relpath(exc.filename or root, root), "errno": exc.errno})

    for base, dirs, names in os.walk(root, onerror=record_error, followlinks=False):
        directories += 1
        if directories > 50000:
            raise ValueError("directory limit exceeded")
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for name in sorted(names):
            if os.path.islink(os.path.join(base, name)):
                continue
            files += 1
            if base == root:
                markers.add(name.lower())
            if files > max_files:
                raise ValueError("file limit exceeded")
            ext = os.path.splitext(name)[1].lower() or "<none>"
            by_ext[ext] += 1
            if name.endswith(".py"):
                python_modules += 1
                if name.startswith(TEST_PREFIXES) or name.endswith("_test.py"):
                    tests += 1
                    test_targets.add(name[:-3].removeprefix("test_").removeprefix("test-").removesuffix("_test"))
                elif name != "__init__.py":
                    modules.add(name[:-3])
            if ext in (".md", ".rst", ".txt"):
                docs += 1
    # Filename hints only. Never infer test coverage or implementation status.
    gaps = []
    if not errors:
        if not any(m == "readme" or m.startswith("readme.") for m in markers):
            gaps.append("no_root_readme")
        if python_modules and not tests:
            gaps.append("no_python_test_filenames")
    return {"complete": not errors, "traversal_errors": errors,
            "gap_hints": gaps, "unmatched_python_stems": sorted(modules - test_targets) if not errors else [],
            "schema": "hive.repository-scan/v1", "root": root, "files": files,
            "python_modules": python_modules, "test_files": tests, "doc_files": docs,
            "by_extension": dict(sorted(by_ext.items()))}
