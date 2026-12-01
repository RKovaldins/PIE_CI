from __future__ import annotations

import importlib.util
import sys
from pathlib import Path


BASE_PATH = (
    Path(__file__).resolve().parent
    / "provenance"
    / "pie_repository_sort_lineage_v0_1"
    / "run_pie_repository_sort_v0_4.py"
)
SPEC = importlib.util.spec_from_file_location("pie_repository_sort_v0_4_impl", BASE_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"Cannot load {BASE_PATH}")
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


if __name__ == "__main__":
    raise SystemExit(MODULE.main())
