from __future__ import annotations

import importlib.util
import sys
from pathlib import Path


BASE_PATH = Path(__file__).with_name("run_pie_self_sort_v0_2.py")
OVERLAY_PATH = Path(__file__).with_name("PIE_SELF_SORT_EXECUTION_CONTRACT_v0_3.json")
SPEC = importlib.util.spec_from_file_location("pie_self_sort_v0_2_transport", BASE_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"Cannot load {BASE_PATH}")
BASE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = BASE
SPEC.loader.exec_module(BASE)


BASE.OVERLAY_PATH = OVERLAY_PATH
BASE.BASE.CONTRACT_PATH = OVERLAY_PATH


if __name__ == "__main__":
    raise SystemExit(BASE.BASE.main())
