from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

PIE_ROOT = Path(__file__).resolve().parents[1]
RUN_DIR = PIE_ROOT / "runs" / "aperture_interface_core_update_sequence_v0_1"

PACKAGE_A = (
    PIE_ROOT
    / "candidates"
    / "aperture_owner_external_seat_core_update_package_v0_1"
    / "aperture_owner_external_seat_core_update_package_v0_1.json"
)
PACKAGE_B = (
    PIE_ROOT
    / "candidates"
    / "interface_measurement_registry_core_update_package_v0_1"
    / "interface_measurement_registry_core_update_package_v0_1.json"
)


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def source_checks(cluster: dict[str, list[str]]) -> dict[str, bool]:
    checks: dict[str, bool] = {}
    for name, members in cluster.items():
        checks[f"{name}_exist"] = all(Path(member).exists() for member in members)
    return checks


def audit_package_a(packet: dict[str, Any]) -> dict[str, Any]:
    frozen = packet["frozen_parent"]
    minimal = packet["minimal_change"]
    src = source_checks(packet["source_cluster"])
    checks = {
        "seed_parent_declared_cut": "declared\\_cut" in frozen["seed_parent"],
        "turn_parent_open_pressure": "open\\_pressure" in frozen["turn_parent"],
        "external_seat_present": "EXTERNALLY\\_SEATED" in minimal["equation"],
        "external_claim_present": "ExternalClaim" in minimal["claim_law"],
        "authority_debt_stage_present": any(stage["stage"] == "SeatDebtClosure" for stage in packet["stages"]),
        "promotion_gate_preserved": any(stage["stage"] == "PromotionGatePreserved" for stage in packet["stages"]),
        "depends_on_empty": packet.get("depends_on") == []
    }
    checks.update(src)
    passed = all(checks.values())
    return {
        "schema": "pie_core_update_candidate_audit_v0_1",
        "candidate_packet_path": str(PACKAGE_A),
        "candidate_name": packet["candidate_name"],
        "sequence_order": packet["sequence_order"],
        "checks": checks,
        "verdict": "CORE_UPDATE_CANDIDATE_PASS" if passed else "CORE_UPDATE_CANDIDATE_BLOCKED",
        "reason": (
            "seed cut, local turn parent, and external authority claim close coherently without internal authority forgery"
            if passed
            else "missing frozen-parent, seat-typing, or source-anchor requirements"
        ),
        "direct_read": "A = seed cut frozen parent + external authority seat + per-turn K_n pressure parent"
    }


def audit_package_b(packet: dict[str, Any], audit_a: dict[str, Any]) -> dict[str, Any]:
    frozen = packet["frozen_parent"]
    minimal = packet["minimal_change"]
    src = source_checks(packet["source_cluster"])
    checks = {
        "depends_on_a": packet.get("depends_on") == [str(PACKAGE_A)],
        "a_passed_first": audit_a["verdict"] == "CORE_UPDATE_CANDIDATE_PASS",
        "runtime_parent_present": "RuntimeClosure" in frozen["runtime_parent"],
        "runtime_owner_present": frozen["operator_owner"] == "PIEMainOperatorV18",
        "registry_equation_present": "\\mathcal M_I" in minimal["registry_equation"],
        "state_equation_present": "CARRIED\\_UNSEATED\\_DESCENDANT" in minimal["state_equation"],
        "descendant_slot_count": len(packet.get("descendant_slots", [])) >= 4,
        "measurement_stage_present": any(stage["stage"] == "MeasurementSlots" for stage in packet["stages"]),
        "registry_gate_present": any(stage["stage"] == "RegistryPromotionGate" for stage in packet["stages"])
    }
    checks.update(src)
    passed = all(checks.values())
    return {
        "schema": "pie_core_update_candidate_audit_v0_1",
        "candidate_packet_path": str(PACKAGE_B),
        "candidate_name": packet["candidate_name"],
        "sequence_order": packet["sequence_order"],
        "checks": checks,
        "verdict": "CORE_UPDATE_CANDIDATE_PASS" if passed else "CORE_UPDATE_CANDIDATE_BLOCKED",
        "reason": (
            "interface measurements close coherently as carried descendants of runtime closure once authority seating is typed first"
            if passed
            else "missing runtime owner, registry law, or dependency anchor"
        ),
        "direct_read": "B = runtime-closure parent + interface registry + carried measured descendants"
    }


def render_md(audit_a: dict[str, Any], audit_b: dict[str, Any], overall: dict[str, Any]) -> str:
    lines = [
        "# APERTURE_INTERFACE_CORE_UPDATE_SEQUENCE_v0_1",
        "",
        r"\[",
        r"\text{A: seed cut / external authority seat}\to\text{B: interface measurement registry}",
        r"\]",
        "",
        r"\[",
        r"\text{frozen parent}\to\text{forcing residue}\to\text{minimal lawful change}\to\text{self-audit}\to\text{recoverable promotion}",
        r"\]",
        "",
        f"- update_A_verdict: {audit_a['verdict']}",
        f"- update_A_reason: {audit_a['reason']}",
        f"- update_B_verdict: {audit_b['verdict']}",
        f"- update_B_reason: {audit_b['reason']}",
        f"- overall_verdict: {overall['verdict']}",
        "",
        f"- A direct_read: {audit_a['direct_read']}",
        f"- B direct_read: {audit_b['direct_read']}"
    ]
    return "\n".join(lines) + "\n"


def main() -> None:
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    packet_a = load_json(PACKAGE_A)
    packet_b = load_json(PACKAGE_B)
    audit_a = audit_package_a(packet_a)
    audit_b = audit_package_b(packet_b, audit_a)
    overall = {
        "schema": "pie_sequential_core_update_receipt_v0_1",
        "date": str(date.today()),
        "sequence": [
            {
                "candidate_name": packet_a["candidate_name"],
                "packet_path": str(PACKAGE_A),
                "audit_verdict": audit_a["verdict"]
            },
            {
                "candidate_name": packet_b["candidate_name"],
                "packet_path": str(PACKAGE_B),
                "audit_verdict": audit_b["verdict"]
            }
        ],
        "verdict": (
            "SEQUENTIAL_CORE_UPDATE_CANDIDATES_SEATED"
            if audit_a["verdict"] == "CORE_UPDATE_CANDIDATE_PASS"
            and audit_b["verdict"] == "CORE_UPDATE_CANDIDATE_PASS"
            else "SEQUENTIAL_CORE_UPDATE_SEQUENCE_BLOCKED"
        )
    }
    write_json(RUN_DIR / "aperture_owner_external_seat_core_update_audit_v0_1.json", audit_a)
    write_json(RUN_DIR / "interface_measurement_registry_core_update_audit_v0_1.json", audit_b)
    write_json(RUN_DIR / "aperture_interface_core_update_sequence_v0_1.json", overall)
    write_text(RUN_DIR / "APERTURE_INTERFACE_CORE_UPDATE_SEQUENCE_v0_1.md", render_md(audit_a, audit_b, overall))
    print(json.dumps(overall, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
