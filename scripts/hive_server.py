#!/usr/bin/env python3
"""Launch the Hive Mind full-stack app (stdlib HTTP API + dashboard)."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from hive_app.server import serve  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description="Run the Hive Mind full-stack app")
    ap.add_argument("--host", default="127.0.0.1", help="bind address (default localhost only)")
    ap.add_argument("--port", type=int, default=8787)
    ap.add_argument("--db", help="path to knowledge.db (default data/knowledge.db)")
    args = ap.parse_args()
    serve(args.host, args.port, args.db)
    return 0


if __name__ == "__main__":
    sys.exit(main())
