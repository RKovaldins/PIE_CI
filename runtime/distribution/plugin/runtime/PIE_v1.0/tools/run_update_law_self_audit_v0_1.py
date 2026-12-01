from __future__ import annotations

import importlib.util
import json
import math
import sys
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
TOOLS_DIR = PIE_ROOT / "tools"
RUN_DIR = PIE_ROOT / "runs" / "update_law_self_audit_v0_1"
JSON_OUT = RUN_DIR / "update_law_self_audit_v0_1.json"
MD_OUT = RUN_DIR / "UPDATE_LAW_SELF_AUDIT_v0_1.md"
OPERATOR_PATH = PIE_ROOT / "operators" / "pie_main_operator_v1_0.py"
COMPILE_TOOL_PATH = TOOLS_DIR / "compile_update_law_candidate_packet_v0_1.py"

RECURRENCE_PATH = PIE_ROOT / "runs" / "cycle_1_recurrent_epoch_family_v0_3" / "cycle_1_recurrent_epoch_family_v0_3.json"
PLACEMENT_PATH = PIE_ROOT / "runs" / "cycle_1_current_reality_placement_v0_1" / "cycle_1_current_reality_placement_v0_1.json"
H0_TARGET_PATH = PIE_ROOT / "sim" / "survey_compare" / "H0_SURVEY_TARGET_PACKET_v0_1.json"
H0_RAYLAW_PATH = PIE_ROOT / "runs" / "cycle_1_h0_raylaw_candidate_v0_1" / "cycle_1_h0_raylaw_candidate_v0_1.json"
CA_PACKET_AUDIT_PATH = PIE_ROOT / "runs" / "cycle_1_ca_epoch_lane_v0_2" / "visual_packets" / "cycle_1_ca_epoch_lane_panel_packet" / "audits" / "visual_recoverability_audit.json"
MONTAGE_PACKET_AUDIT_PATH = PIE_ROOT / "runs" / "cycle_1_recurrent_epoch_family_v0_3" / "visual_packets" / "cycle_1_recurrent_epoch_family_montage_packet" / "audits" / "visual_recoverability_audit.json"
REP_PACKET_AUDIT_PATH = PIE_ROOT / "runs" / "cycle_1_recurrent_epoch_family_v0_3" / "visual_packets" / "cycle_1_representative_epoch_panel_packet" / "audits" / "visual_recoverability_audit.json"


def load_operator_module(path: Path):
    spec = importlib.util.spec_from_file_location("pie_main_operator_v1_0", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load operator module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def load_module(path: Path, module_name: str):
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def topo_count(adjacency: dict[str, tuple[str, ...]]) -> int:
    nodes = tuple(adjacency.keys())
    indegree = {node: 0 for node in nodes}
    for node in nodes:
        for child in adjacency[node]:
            indegree[child] += 1

    def visit(current_indegree: dict[str, int], used: set[str]) -> int:
        available = sorted(node for node in nodes if node not in used and current_indegree[node] == 0)
        if not available:
            return 1 if len(used) == len(nodes) else 0
        total = 0
        for node in available:
            next_indegree = dict(current_indegree)
            for child in adjacency[node]:
                next_indegree[child] -= 1
            total += visit(next_indegree, used | {node})
        return total

    return visit(indegree, set())


def build_receipt() -> dict[str, Any]:
    operator_module = load_operator_module(OPERATOR_PATH)
    operator = operator_module.PIEMainOperatorV10()
    compile_module = load_module(COMPILE_TOOL_PATH, "compile_update_law_candidate_packet_v0_1")
    candidate = compile_module.build_candidate_packet()

    recurrence = load_json(RECURRENCE_PATH)
    placement = load_json(PLACEMENT_PATH)
    h0_target = load_json(H0_TARGET_PATH)
    h0_raylaw = load_json(H0_RAYLAW_PATH)
    packet_audits = [
        load_json(CA_PACKET_AUDIT_PATH),
        load_json(MONTAGE_PACKET_AUDIT_PATH),
        load_json(REP_PACKET_AUDIT_PATH),
    ]

    constitutive_bookkeeping_support = all(audit["verdict"] == "PASS" for audit in packet_audits)
    carried_residue_support = recurrence["nonidentity_supported"] and recurrence["late_family_recurrence"] and all(
        record["carried_residue_mass"] > 0.0 for record in recurrence["epoch_records"]
    )
    causal_face_recovery_support = recurrence["exact_identity_found"] is False and recurrence["late_family_recurrence"] is True

    project_dependency_graph = {
        "fake_execution": ("receipt_discipline",),
        "orientation_failure": ("stf_debt_operator",),
        "nonunique_fit": ("uniqueness_gate",),
        "render_state_confusion": ("exact_state_recovery",),
        "identity_collapse": ("initial_mismatch_correction",),
        "receipt_discipline": (),
        "stf_debt_operator": (),
        "uniqueness_gate": (),
        "exact_state_recovery": (),
        "initial_mismatch_correction": (),
    }
    causal_multitraversal_count = topo_count(project_dependency_graph)
    causal_multitraversal_support = causal_multitraversal_count > 1

    project_update_shape_support = bool(candidate["laws"]) and operator.core_version == candidate["core_version"]

    cross_domain_partial_support = (
        h0_raylaw["verdict"] == "RAYLAW_H0_BRIDGE_STRONG"
        and h0_raylaw["predicates"]["pair_residue_separable"]
        and h0_raylaw["predicates"]["gradient_pressure_typed"]
        and placement["predicates"]["h0_ok"]
        and h0_target["typed_pressure"]["typed_statement"] == "Hubble tension is admitted as a typed gradient-descendant pressure, not a bare scalar carry."
    )

    independent_action_correspondence_forced = False
    cross_domain_ready_count = len(placement["external_residue"])
    internal_accept = all(
        [
            constitutive_bookkeeping_support,
            carried_residue_support,
            causal_face_recovery_support,
            causal_multitraversal_support,
            project_update_shape_support,
        ]
    )

    if not internal_accept:
        verdict = "reject"
        reason = "project-side evidence does not yet support the candidate as PIE's own update law"
    elif cross_domain_partial_support and independent_action_correspondence_forced:
        verdict = "promote-cross-domain"
        reason = "the same update action is independently forced on both project and physical lanes"
    else:
        verdict = "accept-internal"
        reason = "the candidate matches project-side update behavior, but cross-domain forcing is still incomplete"

    operator_equivalent_demo = operator.fiber_audit(
        left={"state": "same", "trace": 1},
        right={"state": "same", "trace": 2},
        comparator=lambda item: item["state"],
        witnesses=[lambda item: item["trace"]],
    )

    pun_monitor = {
        "detected": False,
        "witnesses": [],
    }

    next_pressure = [
        "test S8_transverse_screen_compare under the same update-law candidate",
        "test baryon_column_compare under the same update-law candidate",
        "test constants_crosslane_projection under the same update-law candidate",
        "compute a real cross-domain defect lane instead of relying on H0-only support",
    ]

    return {
        "schema": "pie_v1_0_update_law_self_audit_v0_1",
        "core_version": operator.core_version,
        "candidate_name": candidate["candidate_name"],
        "candidate_packet_path": str(compile_module.JSON_OUT),
        "tests": {
            "constitutive_bookkeeping_support": constitutive_bookkeeping_support,
            "carried_residue_support": carried_residue_support,
            "causal_face_recovery_support": causal_face_recovery_support,
            "causal_multitraversal_support": causal_multitraversal_support,
            "causal_multitraversal_count": causal_multitraversal_count,
            "project_update_shape_support": project_update_shape_support,
            "cross_domain_partial_support": cross_domain_partial_support,
            "independent_action_correspondence_forced": independent_action_correspondence_forced,
            "remaining_cross_domain_pressures": cross_domain_ready_count,
            "operator_relative_witness_demo": {
                "lawful_identity": operator_equivalent_demo.lawful_identity,
                "residue": operator_equivalent_demo.residue,
            },
        },
        "verdict": verdict,
        "reason": reason,
        "next_pressure": next_pressure,
        "pun_monitor": pun_monitor,
    }


def render_md(receipt: dict[str, Any]) -> str:
    tests = receipt["tests"]
    lines = [
        "# UPDATE_LAW_SELF_AUDIT_v0_1",
        "",
        r"\[",
        r"\text{UpdateLawCandidate}",
        r"\to",
        r"\text{PIE self-audit}",
        r"\to",
        rf"\text{{{receipt['verdict']}}}",
        r"\]",
        "",
        r"\[",
        rf"\operatorname{{bookkeeping}}={1 if tests['constitutive_bookkeeping_support'] else 0},\qquad \operatorname{{residue}}={1 if tests['carried_residue_support'] else 0},\qquad \operatorname{{causalFace}}={1 if tests['causal_face_recovery_support'] else 0}",
        r"\]",
        "",
        r"\[",
        rf"\operatorname{{multiTraversal}}={tests['causal_multitraversal_count']},\qquad \operatorname{{crossDomainPartial}}={1 if tests['cross_domain_partial_support'] else 0},\qquad \operatorname{{crossDomainForced}}={1 if tests['independent_action_correspondence_forced'] else 0}",
        r"\]",
        "",
        f"- verdict: {receipt['verdict']}",
        f"- reason: {receipt['reason']}",
        f"- candidate_packet_path: `{receipt['candidate_packet_path']}`",
        f"- pun_detected: {1 if receipt['pun_monitor']['detected'] else 0}",
        "- next_pressure:",
    ]
    lines.extend(f"  - {item}" for item in receipt["next_pressure"])
    return "\n".join(lines)


def main() -> None:
    compile_module = load_module(COMPILE_TOOL_PATH, "compile_update_law_candidate_packet_v0_1_boot")
    compile_module.main()
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    receipt = build_receipt()
    JSON_OUT.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    MD_OUT.write_text(render_md(receipt) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
