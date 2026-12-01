from __future__ import annotations

import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "intake" / "external_random_papers_v0_1" / "run_external_random_paper_intake_v0_1.py"


def main() -> int:
    cmd = [sys.executable, str(SCRIPT)]
    completed = subprocess.run(cmd, cwd=str(ROOT))
    return completed.returncode


if __name__ == "__main__":
    raise SystemExit(main())
