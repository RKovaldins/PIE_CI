from __future__ import annotations

import importlib.util
import io
import json
import sys
from contextlib import redirect_stdout
from datetime import date
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
COMPILER = PIE_ROOT / "tools" / "compile_counterfactual_authority_core_update_package_v0_1.py"
AUDITOR = PIE_ROOT / "tools" / "run_counterfactual_authority_core_update_audit_v0_1.py"
PERTURBER = PIE_ROOT / "tools" / "run_counterfactual_authority_perturbation_v0_1.py"
MONITOR = PIE_ROOT / "tools" / "run_counterfactual_authority_monitor_v0_1.py"
PACKET_JSON = PIE_ROOT / "candidates" / "counterfactual_authority_core_update_package_v0_1" / "counterfactual_authority_core_update_package_v0_1.json"
AUDIT_JSON = PIE_ROOT / "runs" / "counterfactual_authority_core_update_audit_v0_1" / "counterfactual_authority_core_update_audit_v0_1.json"
PERTURB_JSON = PIE_ROOT / "runs" / "counterfactual_authority_perturbation_v0_1" / "counterfactual_authority_perturbation_v0_1.json"
MONITOR_JSON = PIE_ROOT / "runs" / "counterfactual_authority_monitor_v0_1" / "counterfactual_authority_monitor_v0_1.json"
RUN_DIR = PIE_ROOT / "runs" / "counterfactual_authority_core_update_sequence_v0_1"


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
    with redirect_stdout(io.StringIO()):
        load_module(COMPILER, "compile_counterfactual_authority_core_update_package_v0_1_sequence").main()
        load_module(AUDITOR, "run_counterfactual_authority_core_update_audit_v0_1_sequence").main()
        load_module(PERTURBER, "run_counterfactual_authority_perturbation_v0_1_sequence").main()
        load_module(MONITOR, "run_counterfactual_authority_monitor_v0_1_sequence").main()

    packet = load_json(PACKET_JSON)
    audit = load_json(AUDIT_JSON)
    perturb = load_json(PERTURB_JSON)
    monitor = load_json(MONITOR_JSON)
    seated = bool(
        audit["verdict"] == "COUNTERFACTUAL_AUTHORITY_CORE_UPDATE_CANDIDATE_PASS"
        and perturb["verdict"] == "COUNTERFACTUAL_AUTHORITY_PERTURBATION_SATISFIED"
        and monitor["monitor_state"] == "COUNTERFACTUAL_AUTHORITY_MONITOR_GREEN_WITH_CARRIED_RESIDUE"
    )
    carried = sorted(
        set(
            packet["carried_residue"]
            + audit["carried_residue"]
            + perturb["carried_residue"]
            + monitor["carried_residue"]
        )
    )
    receipt = {
        "schema": "pie_counterfactual_authority_core_update_sequence_v0_1",
        "date": str(date.today()),
        "sequence": [
            {"step": "freeze_parent", "object": packet["prior_core_version"]},
            {"step": "compile_minimal_child", "object": packet["candidate_core_version"]},
            {"step": "bind_generic_runtime", "object": "PIEMainOperatorV24.counterfactual_authority_maintenance"},
            {"step": "self_audit", "verdict": audit["verdict"]},
            {"step": "perturb_every_member", "verdict": perturb["verdict"]},
            {"step": "monitor_under_change", "verdict": monitor["monitor_state"]},
            {"step": "recoverable_promotion", "parent_projection": packet["recovery"]["parent_projection"]},
        ],
        "verdict": "COUNTERFACTUAL_AUTHORITY_CORE_UPDATE_SEATED_WITH_RESIDUE" if seated else "COUNTERFACTUAL_AUTHORITY_CORE_UPDATE_BLOCKED",
        "audit_checks": {"passed": audit["passed"], "total": audit["total"]},
        "perturbation_scenarios": {"passed": perturb["passed"], "total": perturb["total"]},
        "monitor_checks": {"passed": monitor["passed"], "total": monitor["total"]},
        "downstream_binding": packet["downstream_binding"],
        "carried_residue": carried,
    }
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    (RUN_DIR / "counterfactual_authority_core_update_sequence_v0_1.json").write_text(
        json.dumps(receipt, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    (RUN_DIR / "COUNTERFACTUAL_AUTHORITY_CORE_UPDATE_SEQUENCE_v0_1.md").write_text(
        "\n".join(
            [
                "# COUNTERFACTUAL_AUTHORITY_CORE_UPDATE_SEQUENCE_v0_1",
                "",
                "MUST/WANT declaration -> gauge alignment -> counterfactual rank -> world cut -> dual residue -> QEC/refresh -> carry",
                "",
                f"- verdict: `{receipt['verdict']}`",
                f"- audit: `{audit['passed']}/{audit['total']}`",
                f"- perturbation: `{perturb['passed']}/{perturb['total']}`",
                f"- monitor: `{monitor['passed']}/{monitor['total']}`",
                "- model binding: `Q_sys` and `Q_dom` remain separate, custom, untrained/unbound obligations",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
