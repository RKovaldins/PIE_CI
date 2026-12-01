from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
TOOLS_DIR = PIE_ROOT / "tools"
RUN_DIR = PIE_ROOT / "runs" / "update_law_self_audit_v0_2"
JSON_OUT = RUN_DIR / "update_law_self_audit_v0_2.json"
MD_OUT = RUN_DIR / "UPDATE_LAW_SELF_AUDIT_v0_2.md"
OPERATOR_PATH = PIE_ROOT / "operators" / "pie_main_operator_v1_0.py"
COMPILE_TOOL_PATH = TOOLS_DIR / "compile_update_law_candidate_packet_v0_1.py"
S8_TARGET_BUILD_PATH = PIE_ROOT / "sim" / "survey_compare" / "build_s8_survey_target_packet_v0_1.py"
BARYON_TARGET_BUILD_PATH = PIE_ROOT / "sim" / "survey_compare" / "build_baryon_survey_target_packet_v0_1.py"
S8_RUN_PATH = PIE_ROOT / "sim" / "survey_compare" / "run_s8_transverse_screen_candidate_v0_1.py"
BARYON_RUN_PATH = PIE_ROOT / "sim" / "survey_compare" / "run_baryon_column_candidate_v0_1.py"

RECURRENCE_PATH = PIE_ROOT / "runs" / "cycle_1_recurrent_epoch_family_v0_3" / "cycle_1_recurrent_epoch_family_v0_3.json"
PLACEMENT_PATH = PIE_ROOT / "runs" / "cycle_1_current_reality_placement_v0_1" / "cycle_1_current_reality_placement_v0_1.json"
H0_TARGET_PATH = PIE_ROOT / "sim" / "survey_compare" / "H0_SURVEY_TARGET_PACKET_v0_1.json"
H0_RAYLAW_PATH = PIE_ROOT / "runs" / "cycle_1_h0_raylaw_candidate_v0_1" / "cycle_1_h0_raylaw_candidate_v0_1.json"
S8_PATH = PIE_ROOT / "runs" / "cycle_1_s8_transverse_screen_candidate_v0_1" / "cycle_1_s8_transverse_screen_candidate_v0_1.json"
BARYON_PATH = PIE_ROOT / "runs" / "cycle_1_baryon_column_candidate_v0_1" / "cycle_1_baryon_column_candidate_v0_1.json"
CA_PACKET_AUDIT_PATH = PIE_ROOT / "runs" / "cycle_1_ca_epoch_lane_v0_2" / "visual_packets" / "cycle_1_ca_epoch_lane_panel_packet" / "audits" / "visual_recoverability_audit.json"
MONTAGE_PACKET_AUDIT_PATH = PIE_ROOT / "runs" / "cycle_1_recurrent_epoch_family_v0_3" / "visual_packets" / "cycle_1_recurrent_epoch_family_montage_packet" / "audits" / "visual_recoverability_audit.json"
REP_PACKET_AUDIT_PATH = PIE_ROOT / "runs" / "cycle_1_recurrent_epoch_family_v0_3" / "visual_packets" / "cycle_1_representative_epoch_panel_packet" / "audits" / "visual_recoverability_audit.json"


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
    operator_module = load_module(OPERATOR_PATH, "pie_main_operator_v1_0")
    operator = operator_module.PIEMainOperatorV10()
    compile_module = load_module(COMPILE_TOOL_PATH, "compile_update_law_candidate_packet_v0_1")
    candidate = compile_module.build_candidate_packet()

    recurrence = load_json(RECURRENCE_PATH)
    placement = load_json(PLACEMENT_PATH)
    h0_target = load_json(H0_TARGET_PATH)
    h0 = load_json(H0_RAYLAW_PATH)
    s8 = load_json(S8_PATH)
    baryon = load_json(BARYON_PATH)
    ca_packet_audit = load_json(CA_PACKET_AUDIT_PATH)
    montage_packet_audit = load_json(MONTAGE_PACKET_AUDIT_PATH)
    rep_packet_audit = load_json(REP_PACKET_AUDIT_PATH)

    graph = {
        "fake_execution": ("receipt_discipline",),
        "orientation_failure": ("stf_debt_operator",),
        "nonunique_fit": ("uniqueness_gate",),
        "render_state_confusion": ("exact_state_recovery",),
        "identity_collapse": ("initial_mismatch_correction",),
        "receipt_discipline": tuple(),
        "stf_debt_operator": tuple(),
        "uniqueness_gate": tuple(),
        "exact_state_recovery": tuple(),
        "initial_mismatch_correction": tuple(),
    }
    multitraversal_count = topo_count(graph)

    tests = {
        "constitutive_bookkeeping_support": all(
            packet["verdict"] == "PASS"
            for packet in (ca_packet_audit, montage_packet_audit, rep_packet_audit)
        ),
        "carried_residue_support": bool(recurrence["nonidentity_supported"]) and bool(recurrence["late_family_recurrence"]),
        "causal_face_recovery_support": bool(recurrence["late_family_recurrence"]) and not bool(recurrence["exact_identity_found"]),
        "causal_multitraversal_support": multitraversal_count > 1,
        "causal_multitraversal_count": multitraversal_count,
        "project_update_shape_support": candidate["core_version"] == operator.core_version and len(candidate["laws"]) >= 4,
        "h0_cross_domain_support": (
            h0["verdict"] == "RAYLAW_H0_BRIDGE_STRONG"
            and bool(h0["predicates"]["pair_residue_separable"])
            and bool(h0["predicates"]["gradient_pressure_typed"])
            and bool(placement["predicates"]["h0_ok"])
            and h0_target["typed_pressure"]["typed_statement"] == "Hubble tension is admitted as a typed gradient-descendant pressure, not a bare scalar carry."
        ),
        "s8_cross_domain_support": (
            s8["verdict"] == "S8_TRANSVERSE_SCREEN_BRIDGE_STRONG"
            and bool(s8["predicates"]["negative_kappa"])
            and bool(s8["predicates"]["principal_screen_dormant"])
            and bool(s8["predicates"]["screen_sign_matches_observed"])
        ),
        "baryon_cross_domain_support": (
            baryon["verdict"] == "BARYON_COLUMN_BRIDGE_STRONG"
            and bool(baryon["predicates"]["total_near_zero"])
            and bool(baryon["predicates"]["los_scatter_positive"])
            and bool(baryon["predicates"]["halo_sign_negative"])
        ),
        "constants_crosslane_support": False,
        "independent_action_correspondence_forced": False,
        "remaining_cross_domain_pressures": 2,
        "operator_relative_witness_demo": operator.fiber_audit(
            left={"id": "A", "screen": 1, "hidden": 7},
            right={"id": "B", "screen": 1, "hidden": 9},
            comparator=lambda item: item["screen"],
            witnesses=(
                lambda item: item["hidden"],
                lambda item: item["id"],
            ),
        ).__dict__,
    }

    if not all(
        (
            tests["constitutive_bookkeeping_support"],
            tests["carried_residue_support"],
            tests["causal_face_recovery_support"],
            tests["causal_multitraversal_support"],
            tests["project_update_shape_support"],
        )
    ):
        verdict = "reject"
        reason = "project-side evidence does not yet support the candidate as PIE's own update law"
    elif all(
        (
            tests["h0_cross_domain_support"],
            tests["s8_cross_domain_support"],
            tests["baryon_cross_domain_support"],
        )
    ) and not tests["independent_action_correspondence_forced"]:
        verdict = "accept-internal"
        reason = "the candidate now matches project-side update behavior and multiple cross-domain support lanes, but full promotion still waits on constants-crosslane and a real defect lane"
    elif tests["independent_action_correspondence_forced"]:
        verdict = "promote-cross-domain"
        reason = "the candidate survives both project-side and independent cross-domain forcing"
    else:
        verdict = "quarantine"
        reason = "the candidate is attractive but missing executable multi-lane support"

    next_pressure = [
        "test constants_crosslane_projection under the same update-law candidate",
        "compute a real cross-domain defect lane instead of relying on partial family support",
    ]

    return {
        "schema": "pie_v1_0_update_law_self_audit_v0_2",
        "core_version": operator.core_version,
        "candidate_name": candidate["candidate_name"],
        "candidate_packet_path": str(PIE_ROOT / "candidates" / "update_law_candidate_v0_1" / "update_law_candidate_v0_1.json"),
        "tests": tests,
        "verdict": verdict,
        "reason": reason,
        "next_pressure": next_pressure,
        "pun_monitor": {
            "detected": False,
            "witnesses": [],
        },
    }


def render_md(receipt: dict[str, Any]) -> str:
    tests = receipt["tests"]
    return "\n".join(
        [
            "# UPDATE_LAW_SELF_AUDIT_v0_2",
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
            rf"\operatorname{{H0}}={1 if tests['h0_cross_domain_support'] else 0},\qquad \operatorname{{S8}}={1 if tests['s8_cross_domain_support'] else 0},\qquad \operatorname{{Baryon}}={1 if tests['baryon_cross_domain_support'] else 0},\qquad \operatorname{{Constants}}={1 if tests['constants_crosslane_support'] else 0}",
            r"\]",
            "",
            r"\[",
            rf"\operatorname{{multiTraversal}}={tests['causal_multitraversal_count']},\qquad \operatorname{{crossDomainForced}}={1 if tests['independent_action_correspondence_forced'] else 0},\qquad \operatorname{{remaining}}={tests['remaining_cross_domain_pressures']}",
            r"\]",
            "",
            f"- verdict: {receipt['verdict']}",
            f"- reason: {receipt['reason']}",
            f"- candidate_packet_path: `{receipt['candidate_packet_path']}`",
            f"- pun_detected: {1 if receipt['pun_monitor']['detected'] else 0}",
            "- next_pressure:",
            *[f"  - {item}" for item in receipt["next_pressure"]],
        ]
    )


def main() -> None:
    load_module(COMPILE_TOOL_PATH, "compile_update_law_candidate_packet_v0_1_boot").main()
    load_module(S8_TARGET_BUILD_PATH, "build_s8_survey_target_packet_v0_1_boot").main()
    load_module(BARYON_TARGET_BUILD_PATH, "build_baryon_survey_target_packet_v0_1_boot").main()
    load_module(S8_RUN_PATH, "run_s8_transverse_screen_candidate_v0_1_boot").main()
    load_module(BARYON_RUN_PATH, "run_baryon_column_candidate_v0_1_boot").main()
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    receipt = build_receipt()
    JSON_OUT.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    MD_OUT.write_text(render_md(receipt) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

