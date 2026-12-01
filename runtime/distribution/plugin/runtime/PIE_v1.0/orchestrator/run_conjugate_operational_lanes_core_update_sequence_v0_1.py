from __future__ import annotations

import importlib.util
import json
import sys
from datetime import date
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
RUN_DIR = PIE_ROOT / "runs" / "conjugate_operational_lanes_core_update_sequence_v0_1"
COMPILER = PIE_ROOT / "tools" / "compile_conjugate_operational_lanes_core_update_package_v0_1.py"
AUDITOR = PIE_ROOT / "tools" / "run_conjugate_operational_lanes_core_update_audit_v0_1.py"
PERTURBER = PIE_ROOT / "tools" / "run_conjugate_operational_lanes_perturbation_v0_1.py"
PACKET_JSON = PIE_ROOT / "candidates" / "conjugate_operational_lanes_core_update_package_v0_1" / "conjugate_operational_lanes_core_update_package_v0_1.json"
AUDIT_JSON = PIE_ROOT / "runs" / "conjugate_operational_lanes_core_update_audit_v0_1" / "conjugate_operational_lanes_core_update_audit_v0_1.json"
PERTURB_JSON = PIE_ROOT / "runs" / "conjugate_operational_lanes_perturbation_v0_1" / "conjugate_operational_lanes_perturbation_v0_1.json"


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
    load_module(COMPILER, "compile_conjugate_operational_lanes_core_update_package_v0_1_seq").main()
    load_module(AUDITOR, "run_conjugate_operational_lanes_core_update_audit_v0_1_seq").main()
    load_module(PERTURBER, "run_conjugate_operational_lanes_perturbation_v0_1_seq").main()
    packet = load_json(PACKET_JSON)
    audit = load_json(AUDIT_JSON)
    perturb = load_json(PERTURB_JSON)
    seated = (
        audit["verdict"] == "CORE_UPDATE_CANDIDATE_PASS_WITH_CARRIED_RESIDUE"
        and perturb["verdict"] == "CONJUGATE_OPERATIONAL_LANES_LOCAL_STABILITY_PASS"
    )
    receipt = {
        "schema": "pie_conjugate_operational_lanes_core_update_sequence_v0_1",
        "date": str(date.today()),
        "sequence": [
            {"step": "freeze_parent", "object": packet["prior_core_version"]},
            {"step": "compile_minimal_child", "object": packet["candidate_core_version"]},
            {"step": "self_audit", "verdict": audit["verdict"]},
            {"step": "perturb", "verdict": perturb["verdict"]},
            {"step": "recoverable_promotion", "parent_projection": packet["recovery"]["parent_projection"]},
        ],
        "verdict": "CONJUGATE_OPERATIONAL_LANES_CORE_UPDATE_SEATED_WITH_RESIDUE" if seated else "CONJUGATE_OPERATIONAL_LANES_CORE_UPDATE_BLOCKED",
        "direct_read": audit["direct_read"],
        "intuitive_read": audit["intuitive_read"],
        "carried_residue": sorted(set(audit["carried_residue"] + perturb["carried_residue"])),
    }
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    (RUN_DIR / "conjugate_operational_lanes_core_update_sequence_v0_1.json").write_text(
        json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (RUN_DIR / "CONJUGATE_OPERATIONAL_LANES_CORE_UPDATE_SEQUENCE_v0_1.md").write_text(
        "\n".join(
            [
                "# CONJUGATE_OPERATIONAL_LANES_CORE_UPDATE_SEQUENCE_v0_1",
                "",
                r"\[",
                r"\text{freeze }v0.30\to\text{compile }v0.31\to\text{audit}\to\text{perturb}\to\text{recoverable promotion}",
                r"\]",
                "",
                f"- verdict: `{receipt['verdict']}`",
                f"- direct_read: {receipt['direct_read']}",
                f"- intuitive_read: {receipt['intuitive_read']}",
                f"- carried_residue: {len(receipt['carried_residue'])}",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

