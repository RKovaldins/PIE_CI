from __future__ import annotations

import importlib.util
import json
import sys
from datetime import date
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
COMPILER = PIE_ROOT / "tools" / "compile_ratio_construendi_core_update_package_v0_1.py"
AUDITOR = PIE_ROOT / "tools" / "run_ratio_construendi_core_update_audit_v0_1.py"
PERTURBER = PIE_ROOT / "tools" / "run_ratio_construendi_perturbation_v0_1.py"
PACKET_JSON = PIE_ROOT / "candidates" / "ratio_construendi_core_update_package_v0_1" / "ratio_construendi_core_update_package_v0_1.json"
AUDIT_JSON = PIE_ROOT / "runs" / "ratio_construendi_core_update_audit_v0_1" / "ratio_construendi_core_update_audit_v0_1.json"
PERTURB_JSON = PIE_ROOT / "runs" / "ratio_construendi_perturbation_v0_1" / "ratio_construendi_perturbation_v0_1.json"
RUN_DIR = PIE_ROOT / "runs" / "ratio_construendi_core_update_sequence_v0_1"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> None:
    load_module(COMPILER, "compile_ratio_construendi_core_update_package_v0_1_sequence").main()
    load_module(AUDITOR, "run_ratio_construendi_core_update_audit_v0_1_sequence").main()
    load_module(PERTURBER, "run_ratio_construendi_perturbation_v0_1_sequence").main()
    packet = load_json(PACKET_JSON)
    audit = load_json(AUDIT_JSON)
    perturb = load_json(PERTURB_JSON)
    seated = (
        audit["verdict"] == "RATIO_CONSTRUENDI_CORE_UPDATE_CANDIDATE_PASS"
        and perturb["verdict"] == "RATIO_CONSTRUENDI_PERTURBATION_SATISFIED"
    )
    receipt = {
        "schema": "pie_ratio_construendi_core_update_sequence_v0_1",
        "date": str(date.today()),
        "sequence": [
            {"step": "freeze_parent", "object": packet["prior_core_version"]},
            {"step": "compile_minimal_child", "object": packet["candidate_core_version"]},
            {"step": "bind_failure_runtime", "object": packet["runtime_binding"]["surface"]},
            {"step": "self_audit", "verdict": audit["verdict"]},
            {"step": "perturb_until_satisfaction", "verdict": perturb["verdict"]},
            {"step": "recoverable_promotion", "parent_projection": packet["recovery"]["parent_projection"]},
        ],
        "verdict": "RATIO_CONSTRUENDI_CORE_UPDATE_SEATED" if seated else "RATIO_CONSTRUENDI_CORE_UPDATE_BLOCKED",
        "audit_checks": {"passed": audit["passed"], "total": audit["total"]},
        "perturbation_scenarios": {"passed": perturb["passed"], "total": perturb["total"]},
        "valentia": audit["valentia"],
        "direct_read": audit["direct_read"],
        "carried_residue": sorted(set(audit["carried_residue"] + perturb["carried_residue"])),
    }
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    (RUN_DIR / "ratio_construendi_core_update_sequence_v0_1.json").write_text(
        json.dumps(receipt, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    (RUN_DIR / "RATIO_CONSTRUENDI_CORE_UPDATE_SEQUENCE_v0_1.md").write_text(
        "\n".join(
            [
                "# RATIO_CONSTRUENDI_CORE_UPDATE_SEQUENCE_v0_1",
                "",
                "typed residue -> constraint pile -> invariant/trajectory intersection -> compile -> bind -> perturb -> residue",
                "",
                f"- verdict: `{receipt['verdict']}`",
                f"- audit: `{audit['passed']}/{audit['total']}`",
                f"- perturbation: `{perturb['passed']}/{perturb['total']}`",
                f"- outward valentia: `{', '.join(receipt['valentia']['outward_ports'])}`",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
