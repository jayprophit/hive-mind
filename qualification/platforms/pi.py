"""Require a Raspberry Pi device tree before running on-board tests."""
import platform
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[2]
model = Path("/proc/device-tree/model")
if not model.is_file() or not model.read_bytes().startswith(b"Raspberry Pi"):
    sys.exit("No Raspberry Pi device tree. Refusing to report a Pi result.")
print(model.read_bytes().rstrip(b"\0").decode(), platform.machine(), platform.platform(), flush=True)
for suite in ("tests", "federation/tests"):
    subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", suite, "-v"],
                   cwd=root, check=True)
