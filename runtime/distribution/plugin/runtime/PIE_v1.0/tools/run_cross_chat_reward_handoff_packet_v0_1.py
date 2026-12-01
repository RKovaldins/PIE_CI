from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
PIE_ROOT = ROOT / "PIE_v1.0"

TRANSFER_JSON = PIE_ROOT / "runs" / "cross_lane_transfer_package_v0_1" / "cross_lane_transfer_package_v0_1.json"
HESSIAN_JSON = PIE_ROOT / "runs" / "cross_lane_hessian_upgrade_v0_1" / "cross_lane_hessian_upgrade_v0_1.json"
ANCESTRY_JSON = PIE_ROOT / "runs" / "epoch_5_same_source_ancestry_tournament_v0_3" / "epoch_5_same_source_ancestry_tournament_v0_3.json"
LABEL_JSON = PIE_ROOT / "runs" / "epoch_5_theory_label_reality_audit_v0_1" / "epoch_5_theory_label_reality_audit_v0_1.json"
ATLAS_JSON = PIE_ROOT / "runs" / "epoch_5_staged_theory_atlas_v0_8" / "epoch_5_staged_theory_atlas_v0_8.json"
NETWORK_JSON = PIE_ROOT / "runs" / "epoch_5_theory_network_v0_2" / "theory_network_v0_2.json"
ROOT_V10_JSON = PIE_ROOT / "runs" / "epoch_5_second_phase_runtime_update_v0_10" / "root_self_check_runtime_v0_10.json"
RUNTIME_V10_JSON = PIE_ROOT / "runs" / "epoch_5_second_phase_runtime_update_v0_10" / "theoretical_cabbage_runtime_v0_10.json"
HINGE_JSON = PIE_ROOT / "runs" / "epoch_5_hinge_projection_audit_v0_1" / "epoch_5_hinge_projection_audit_v0_1.json"

OUT_DIR = PIE_ROOT / "runs" / "cross_chat_reward_handoff_packet_v0_1"
PACKAGE_JSON = OUT_DIR / "cross_chat_reward_handoff_packet_v0_1.json"
PACKAGE_MD = OUT_DIR / "CROSS_CHAT_REWARD_HANDOFF_PACKET_v0_1.md"
LAYER_WEAK_JSON = OUT_DIR / "handoff_layer_weak_v0_1.json"
LAYER_MEDIUM_JSON = OUT_DIR / "handoff_layer_medium_v0_1.json"
LAYER_STRONG_JSON = OUT_DIR / "handoff_layer_strong_v0_1.json"
PROMPT_TXT = OUT_DIR / "PROMPT_FOR_NEW_CODEX_CHAT_v0_1.txt"
EPOCH_MIRROR = PIE_ROOT / "EPOCH 5" / "runs" / OUT_DIR.name


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, payload: dict[str, Any] | list[Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def short_top_edges(network: dict[str, Any], limit: int = 8) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for edge in network.get("top_edges", [])[:limit]:
        out.append(
            {
                "left_id": edge["left_id"],
                "right_id": edge["right_id"],
                "same_same_score": edge["same_same_score"],
                "bridge_score": edge["bridge_score"],
                "hessian_gap": edge["hessian_gap"],
                "network_edge": edge["network_edge"],
                "top_residue_left": edge["top_residue_left"],
            }
        )
    return out


def named_components(network: dict[str, Any]) -> list[list[str]]:
    named: list[list[str]] = []
    for component in network.get("components", []):
        if len(component) > 1:
            named.append(component)
    return named[:8]


def main() -> None:
    transfer = read_json(TRANSFER_JSON)
    hessian = read_json(HESSIAN_JSON)
    ancestry = read_json(ANCESTRY_JSON)
    label = read_json(LABEL_JSON)
    atlas = read_json(ATLAS_JSON)
    network = read_json(NETWORK_JSON)
    root_v10 = read_json(ROOT_V10_JSON)
    runtime_v10 = read_json(RUNTIME_V10_JSON)
    hinge = read_json(HINGE_JSON)

    weak = {
        "schema": "cross_chat_reward_handoff_layer_weak_v0_1",
        "object": "reward_guided_same_source_handoff",
        "status": "USE_THIS_FIRST",
        "question": "What interesting reward-like structure is already present in the cross-theory analysis, and what should a fresh Codex task avoid collapsing too early?",
        "dominant_read": {
            "all_packets_same_source": ancestry["admitted_count"] == ancestry["packet_count"],
            "theory_vs_nontheory_split_is_explicit": label["type_counts"],
            "hinge_projection_layer_seated": {
                "NoLocalEventAsGlobalBoundaryOK": root_v10["runtime_gate_status"]["NoLocalEventAsGlobalBoundaryOK"],
                "ProjectionMismatchAuditOK": root_v10["runtime_gate_status"]["ProjectionMismatchAuditOK"],
                "ConstraintAttractorAuditOK": root_v10["runtime_gate_status"]["ConstraintAttractorAuditOK"],
            },
        },
        "reward_clues": {
            "top_compound_candidate": atlas["top_compound"]["theory_id"],
            "top_compound_band_gr": atlas["top_compound"]["gr_stage"]["band"],
            "top_compound_band_lcdm": atlas["top_compound"]["lcdm_stage"]["band"],
            "network_edge_count": network["network_edge_count"],
            "strong_components_count": len(named_components(network)),
        },
        "instruction": {
            "do": [
                "treat this packet as reward guidance, not as a direct conclusion",
                "look for attractors, residue frequencies, and stable components before naming the object",
                "preserve theory vs non-theory typing",
                "preserve carry as a live outcome when collapse and separation both feel premature",
            ],
            "dont": [
                "do not immediately optimize for a single primitive label",
                "do not collapse strong same-same edges into identical ontology claims without a non-quotient witness",
                "do not treat a high score as global closure",
            ],
        },
    }

    medium = {
        "schema": "cross_chat_reward_handoff_layer_medium_v0_1",
        "object": "reward_guided_same_source_handoff",
        "central_tensions": [
            "one candidate may be doing generator, regulator, and identity work at once",
            "collapse versus separate may both be premature; carry is lawful and likely still active",
            "constraint attractors can look like ontology, but may still only be admissibility geometry",
        ],
        "residue_pressure": atlas["residue_pressure"],
        "typing_split": {
            "theory_admitted_count": label["theory_admitted_count"],
            "non_theory_typed_count": label["non_theory_typed_count"],
            "type_counts": label["type_counts"],
        },
        "reward_bands": {
            "strong_control_edges": network["control_edges"],
            "top_edges": short_top_edges(network),
            "top_components": named_components(network),
        },
        "receiving_chat_protocol": {
            "phase_1": "summarize reward attractors without naming the parent object",
            "phase_2": "summarize repeated residue coordinates and where they keep reappearing",
            "phase_3": "ask whether the candidate is a descendant object or an adjudicator of collapse/separate/carry",
            "phase_4": "only then attempt a big-picture read",
        },
    }

    strong = {
        "schema": "cross_chat_reward_handoff_layer_strong_v0_1",
        "object": "reward_guided_same_source_handoff",
        "current_runtime_state": {
            "round_trip_equation": root_v10["round_trip_equation"],
            "fixed_point_equation": root_v10["fixed_point_equation"],
            "seat_condition": root_v10["seat_condition"],
            "runtime_gate_status": root_v10["runtime_gate_status"],
            "status_interpretation": root_v10["status_interpretation"],
        },
        "current_parent_candidate": {
            "parent_object_equation": runtime_v10["parent_object_equation"],
            "t_star_equation": runtime_v10["t_star_equation"],
            "ancestor_candidate_equation": runtime_v10["ancestor_candidate_equation"],
            "boundary_law": runtime_v10["boundary_law"],
            "hinge_type_law": runtime_v10["hinge_type_law"],
            "projection_law": runtime_v10["projection_law"],
            "constraint_attractor_law": runtime_v10["constraint_attractor_law"],
        },
        "same_source_common_furnace": {
            "generic_invariants": ancestry["common_furnace"]["generic_invariants"],
            "generic_engine_equations": ancestry["common_furnace"]["generic_engine_equations"],
            "common_derivation_route": ancestry["common_furnace"]["common_derivation_route"],
            "main_same_source_class_count": len(ancestry["main_same_source_class"]),
        },
        "cross_lane_reward_geometry": {
            "transfer_protocol": transfer["protocol"],
            "dominant_sector": transfer["dominant_sector"],
            "top_mismatch_names_substantive": transfer["weak"]["top_mismatch_names_substantive"],
            "group_norms_substantive": transfer["strong"]["group_norms_substantive"],
            "top_delta_h_rows": hessian["top_delta_h_rows"],
            "frobenius_delta_h": hessian["frobenius_delta_h"],
        },
        "cross_theory_reward_geometry": {
            "atlas_top_compound": atlas["top_compound"],
            "network_thresholds": network["network_thresholds"],
            "top_edges": short_top_edges(network, limit=16),
            "components": named_components(network),
        },
        "hinge_projection_receipt": hinge,
        "paths": {
            "transfer": str(TRANSFER_JSON),
            "hessian": str(HESSIAN_JSON),
            "ancestry": str(ANCESTRY_JSON),
            "label": str(LABEL_JSON),
            "atlas": str(ATLAS_JSON),
            "network": str(NETWORK_JSON),
            "root_v10": str(ROOT_V10_JSON),
            "runtime_v10": str(RUNTIME_V10_JSON),
            "hinge": str(HINGE_JSON),
        },
    }

    package = {
        "schema": "cross_chat_reward_handoff_packet_v0_1",
        "object": "reward_guided_same_source_handoff",
        "goal": "give another Codex task enough structure and reward-like data to explore the big picture without collapsing immediately into deterministic closure",
        "behavior_target": {
            "more_like": [
                "lawful exploration under typed reward pressure",
                "residue-aware interpretation",
                "component and attractor discovery",
            ],
            "less_like": [
                "greedy single-label closure",
                "treating every strong edge as identity",
                "treating every central law candidate as already promoted",
            ],
        },
        "protocol": {
            "step_1": "send weak layer first",
            "step_2": "if the receiving task starts narrating too early, send medium layer",
            "step_3": "if it still needs harder structure, send strong layer",
            "step_4": "if it still tries to force closure, make it report repeated residue coordinates before answering",
        },
        "current_big_picture_question": "Is the interesting object a descendant theory-like object, a generator/regulator/identity collapse, or an adjudicator that decides when collapse, separation, or carry is lawful?",
        "layer_paths": {
            "weak_json": str(LAYER_WEAK_JSON),
            "medium_json": str(LAYER_MEDIUM_JSON),
            "strong_json": str(LAYER_STRONG_JSON),
            "prompt_txt": str(PROMPT_TXT),
        },
        "weak": weak,
        "medium": medium,
        "strong": strong,
    }

    prompt = "\n".join(
        [
            "You are receiving a layered handoff packet from another PIE/Codex task.",
            "Treat it as reward-guided structure, not as a direct answer.",
            "",
            "Rules:",
            "1. Do not collapse strong same-same edges into identity without a non-quotient witness.",
            "2. Preserve the theory/non-theory typing split.",
            "3. Preserve carry as a lawful outcome when collapse and separation both feel premature.",
            "4. Start by reporting attractors, repeated residue coordinates, and stable components.",
            "5. Only then attempt a big-picture interpretation.",
            "",
            "Primary question:",
            "What interesting object is being circled by the reward geometry of the cross-theory analysis, and is it a descendant object or an adjudicator of lawful collapse/separate/carry?",
            "",
            "Use the weak layer first. Ask for medium or strong only if needed.",
            "",
            f"Weak layer: {LAYER_WEAK_JSON}",
            f"Medium layer: {LAYER_MEDIUM_JSON}",
            f"Strong layer: {LAYER_STRONG_JSON}",
        ]
    ) + "\n"

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    write_json(LAYER_WEAK_JSON, weak)
    write_json(LAYER_MEDIUM_JSON, medium)
    write_json(LAYER_STRONG_JSON, strong)
    write_json(PACKAGE_JSON, package)
    write_text(PROMPT_TXT, prompt)
    write_text(
        PACKAGE_MD,
        "\n".join(
            [
                "# Cross-chat reward handoff packet v0.1",
                "",
                "This packet is for handing current PIE Epoch 5 structure to another Codex task without forcing greedy closure.",
                "",
                r"\[",
                r"\text{send weak} \to \text{inspect attractors} \to \text{inspect residue} \to \text{only then interpret}",
                r"\]",
                "",
                r"\[",
                r"\text{collapse} \;\mid\; \text{separate} \;\mid\; \text{carry}",
                r"\]",
                "",
                r"\[",
                runtime_v10["boundary_law"],
                r"\]",
                "",
                r"\[",
                runtime_v10["projection_law"],
                r"\]",
                "",
                "- theory_admitted_count: " + str(label["theory_admitted_count"]),
                "- non_theory_typed_count: " + str(label["non_theory_typed_count"]),
                "- network_edge_count: " + str(network["network_edge_count"]),
                "- top_compound_candidate: " + atlas["top_compound"]["theory_id"],
                "- repeated residue frequencies are packaged in the medium layer",
                "",
                f"- weak layer: `{LAYER_WEAK_JSON}`",
                f"- medium layer: `{LAYER_MEDIUM_JSON}`",
                f"- strong layer: `{LAYER_STRONG_JSON}`",
                f"- prompt snippet: `{PROMPT_TXT}`",
            ]
        )
        + "\n",
    )

    if EPOCH_MIRROR.exists():
        shutil.rmtree(EPOCH_MIRROR)
    shutil.copytree(OUT_DIR, EPOCH_MIRROR)


if __name__ == "__main__":
    main()
