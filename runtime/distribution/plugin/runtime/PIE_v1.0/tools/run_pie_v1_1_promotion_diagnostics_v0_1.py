from __future__ import annotations

import importlib.util
import sys
from pathlib import Path


PIE_ROOT = Path(__file__).resolve().parents[1]
TOOLS = [
    PIE_ROOT / "tools" / "run_identity_boundary_check_v0_2.py",
    PIE_ROOT / "tools" / "run_update_law_self_audit_v0_5.py",
    PIE_ROOT / "tools" / "run_pie_v1_1_cycle_gate_check_v0_1.py",
    PIE_ROOT / "tools" / "run_pie_v1_1_epoch_domain_probe_v0_1.py",
]


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def main() -> None:
    for index, path in enumerate(TOOLS, start=1):
        load_module(path, f"pie_v1_1_diag_{index}").main()


if __name__ == "__main__":
    main()
