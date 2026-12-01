from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
FACTORY = PIE_ROOT / "tools" / "run_ratio_construendi_v0_1.py"
AUDIT_JSON = PIE_ROOT / "runs" / "ratio_construendi_core_update_audit_v0_1" / "ratio_construendi_core_update_audit_v0_1.json"
OUT_DIR = PIE_ROOT / "runs" / "ratio_construendi_perturbation_v0_1"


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


def packet() -> dict[str, Any]:
    return {
        "schema": "pie_residue_packet_v0_1",
        "residue_id": "rho_ratio_construendi_perturb",
        "source_domain": "core",
        "residue_text": "the existing operator seat requires a backward-compatible domain refinement",
        "forced_roles": ["invariant", "trajectory", "witness", "provenance", "residue"],
        "indicators": {"under_specified": True},
    }


def scenario(name: str, expected: str, receipt: dict[str, Any], satisfied: bool) -> dict[str, Any]:
    return {
        "name": name,
        "expected": expected,
        "closure": receipt["closure"],
        "survivors": receipt["survivor_routes"],
        "witness": receipt["witness"],
        "valentia": receipt["valentia"]["outward_ports"],
        "satisfied": satisfied,
    }


def main() -> None:
    factory = load_module(FACTORY, "run_ratio_construendi_v0_1_perturb")
    audit = load_json(AUDIT_JSON)
    baseline = factory.build_receipt(
        packet(),
        primary_obstruction="under_specified",
        action_class="operator_refinement",
    )

    scenarios = [
        scenario(
            "full_constraint_pile",
            "exactly one bound refinement witness survives",
            baseline,
            baseline["survivor_routes"] == ["Gamma::operator_refinement"]
            and baseline["closure"] == "CONSTRUCTION_WITNESS_BOUND",
        )
    ]
    for constraint, rejected_route in (
        ("diagnostic_fit", "Gamma::operator_derivation"),
        ("invariant_preservation", "Gamma::invariant_break"),
        ("trajectory_accounting", "Gamma::shortcut"),
        ("witness_realization", "Gamma::description_only"),
        ("provenance_binding", "Gamma::unreceipted"),
    ):
        receipt = factory.build_receipt(
            packet(),
            primary_obstruction="under_specified",
            action_class="operator_refinement",
            disabled_constraints=[constraint],
        )
        scenarios.append(
            scenario(
                f"delete_{constraint}",
                f"{rejected_route} re-enters and destroys unique witnessed closure",
                receipt,
                rejected_route in receipt["survivor_routes"]
                and len(receipt["survivor_routes"]) > 1
                and receipt["witness"] is None
                and receipt["closure"] == "CONSTRUCTION_OPEN_CARRIED",
            )
        )

    no_reentry = factory.build_receipt(
        packet(),
        primary_obstruction="under_specified",
        action_class="operator_refinement",
        residue_reentry=False,
    )
    scenarios.append(
        scenario(
            "delete_residue_reentry",
            "the witness may exist but the construction class loses its next-pressure port and cannot close recursively",
            no_reentry,
            "next_pressure" not in no_reentry["valentia"]["outward_ports"]
            and "rho_construction_residue_reentry_disabled" in no_reentry["carried_residue"]
            and no_reentry["closure"] == "CONSTRUCTION_OPEN_CARRIED",
        )
    )

    mapping_conflict_detected = False
    try:
        factory.build_receipt(
            packet(),
            primary_obstruction="under_specified",
            action_class="seat_recovery",
        )
    except ValueError:
        mapping_conflict_detected = True
    scenarios.append(
        {
            "name": "conflicting_action_declaration",
            "expected": "a preselected action cannot override the construction pressure",
            "observed": mapping_conflict_detected,
            "satisfied": mapping_conflict_detected,
        }
    )

    passed = all(item["satisfied"] for item in scenarios)
    receipt = {
        "schema": "pie_ratio_construendi_perturbation_v0_1",
        "checks": {
            "core_audit_passed": audit["verdict"] == "RATIO_CONSTRUENDI_CORE_UPDATE_CANDIDATE_PASS",
            "all_perturbations_match_expectation": passed,
            "every_constraint_is_load_bearing": all(
                row["load_bearing"]
                for row in baseline["constraint_valere"].values()
            ),
            "residue_recursion_is_load_bearing": scenarios[-2]["satisfied"],
        },
        "scenarios": scenarios,
        "passed": sum(item["satisfied"] for item in scenarios),
        "total": len(scenarios),
        "verdict": "RATIO_CONSTRUENDI_PERTURBATION_SATISFIED" if passed else "RATIO_CONSTRUENDI_PERTURBATION_BLOCKED",
        "valentia": baseline["valentia"],
        "direct_read": "delete any member and a specific counterfeit route returns; delete residue reentry and the factory cannot continue building",
        "carried_residue": [],
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "ratio_construendi_perturbation_v0_1.json").write_text(
        json.dumps(receipt, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
