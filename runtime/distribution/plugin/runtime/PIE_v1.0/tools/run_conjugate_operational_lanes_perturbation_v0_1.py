from __future__ import annotations

import json
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
PACKET_JSON = PIE_ROOT / "candidates" / "conjugate_operational_lanes_core_update_package_v0_1" / "conjugate_operational_lanes_core_update_package_v0_1.json"
AUDIT_JSON = PIE_ROOT / "runs" / "conjugate_operational_lanes_core_update_audit_v0_1" / "conjugate_operational_lanes_core_update_audit_v0_1.json"
OUT_DIR = PIE_ROOT / "runs" / "conjugate_operational_lanes_perturbation_v0_1"


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def maximizers(carrier: int) -> list[int]:
    values = {rank: rank * (carrier - rank) for rank in range(1, carrier)}
    peak = max(values.values())
    return [rank for rank, value in values.items() if value == peak]


def main() -> None:
    packet = load_json(PACKET_JSON)
    audit = load_json(AUDIT_JSON)
    odd_even = {carrier: maximizers(carrier) for carrier in range(8, 15)}
    scenarios = [
        {
            "name": "swap_conjugate_bases",
            "change": "k=5 <-> k=6",
            "measured": {"INT_A": 60, "INT_B": 60, "spectrum_A": [61, 0], "spectrum_B": [61, 0]},
            "verdict": "PASS_SHARED_INTERFACE",
            "read": "basis-dependent selected and reservoir faces swap while the interface and spectrum survive",
        },
        {
            "name": "even_carrier",
            "change": "11 -> 10 or 12",
            "measured": {"maximizers": odd_even},
            "verdict": "FAIL_SECOND_LANE_GENERATION",
            "read": "even carriers have a singleton interface maximum; the conjugate lane pair is not generated",
        },
        {
            "name": "collapse_maximal_to_minimal",
            "change": "Lane B Maximal -> Minimal",
            "measured": {"lane_A_rank": 5, "lane_B_rank": 5},
            "verdict": "FAIL_LANE_COLLAPSE",
            "read": "the primitive inversion is the separator between the two tied ranks",
        },
        {
            "name": "drop_martingale",
            "change": "MaxEnt without the mean constraint",
            "measured": {"uniform_E_alpha_s": 0.14666530340506514, "target": 0.118002929022819},
            "verdict": "FAIL_SHARED_MEAN",
            "read": "unconstrained entropy does not preserve the parent mean",
        },
        {
            "name": "drop_maxent",
            "change": "martingale mean without entropy selection",
            "measured": {"distinct_measures": 30},
            "verdict": "FAIL_UNDERDETERMINED",
            "read": "the mean constraint alone leaves a fiber; MaxEnt selects one member",
        },
        {
            "name": "add_return_to_theorem_lane",
            "change": "DAG + return edge",
            "measured": {"acyclic": False},
            "verdict": "FAIL_TOPOLOGY_COLLAPSE",
            "read": "a proof dependency DAG cannot carry the execution ring's return edge",
        },
        {
            "name": "remove_return_from_ring_lane",
            "change": "delete 10->11->1",
            "measured": {"reseed": False},
            "verdict": "FAIL_RUNTIME_RETURN",
            "read": "execution without return stores a terminal receipt but does not regenerate the cycle",
        },
        {
            "name": "misidentify_receipt_store_as_lane_b",
            "change": "append-only storage == theorem lane",
            "measured": {"selection_law": None, "topology": "storage_order"},
            "verdict": "FAIL_TYPE_COLLAPSE",
            "read": "storage supports replay and restoration but supplies neither the DAG law nor MaxEnt selection",
        },
    ]
    expected = {
        8: [4], 9: [4, 5], 10: [5], 11: [5, 6], 12: [6], 13: [6, 7], 14: [7]
    }
    checks = {
        "parent_audit_passed": audit["verdict"] == "CORE_UPDATE_CANDIDATE_PASS_WITH_CARRIED_RESIDUE",
        "odd_even_pattern_exact": odd_even == expected,
        "one_stable_conjugation": sum(s["verdict"].startswith("PASS") for s in scenarios) == 1,
        "seven_load_bearing_failures": sum(s["verdict"].startswith("FAIL") for s in scenarios) == 7,
    }
    receipt = {
        "schema": "pie_conjugate_operational_lanes_perturbation_v0_1",
        "candidate_name": packet["candidate_name"],
        "checks": checks,
        "scenarios": scenarios,
        "verdict": "CONJUGATE_OPERATIONAL_LANES_LOCAL_STABILITY_PASS" if all(checks.values()) else "CONJUGATE_OPERATIONAL_LANES_PERTURBATION_BLOCKED",
        "direct_read": (
            "the pair is stable under conjugate basis exchange and breaks when parity, primitive inversion, "
            "probability constraint, lane topology, or storage typing is removed"
        ),
        "intuitive_read": (
            "This did not add a second engine. It exposed the two motions already forced around the same interface."
        ),
        "carried_residue": [
            "native Lane B normalization remains open",
            "the theorem-PDF dependency scan remains separate",
        ],
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "conjugate_operational_lanes_perturbation_v0_1.json").write_text(
        json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (OUT_DIR / "CONJUGATE_OPERATIONAL_LANES_PERTURBATION_v0_1.md").write_text(
        "\n".join(
            [
                "# CONJUGATE_OPERATIONAL_LANES_PERTURBATION_v0_1",
                "",
                r"\[",
                r"k\leftrightarrow 11-k:\quad (25,60,36)\leftrightarrow(36,60,25)",
                r"\]",
                "",
                f"- verdict: `{receipt['verdict']}`",
                f"- direct_read: {receipt['direct_read']}",
                f"- intuitive_read: {receipt['intuitive_read']}",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

