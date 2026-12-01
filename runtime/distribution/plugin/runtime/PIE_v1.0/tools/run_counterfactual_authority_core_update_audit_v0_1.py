from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
COMPILER = PIE_ROOT / "tools" / "compile_counterfactual_authority_core_update_package_v0_1.py"
RUNTIME = PIE_ROOT / "tools" / "run_counterfactual_authority_maintenance_v0_1.py"
OPERATOR = PIE_ROOT / "operators" / "pie_main_operator_v1_14.py"
PACKET_JSON = PIE_ROOT / "candidates" / "counterfactual_authority_core_update_package_v0_1" / "counterfactual_authority_core_update_package_v0_1.json"
CORE_PARENT = PIE_ROOT / "core" / "TYPED_OPERATOR_RING_v0_33_EPOCH_13_RATIO_CONSTRUENDI_CANDIDATE.txt"
CORE_CHILD = PIE_ROOT / "core" / "TYPED_OPERATOR_RING_v0_34_EPOCH_13_COUNTERFACTUAL_AUTHORITY_MAINTENANCE_CANDIDATE.txt"
OUT_DIR = PIE_ROOT / "runs" / "counterfactual_authority_core_update_audit_v0_1"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def clone(value: Any) -> Any:
    return json.loads(json.dumps(value))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    parent_hash_before = sha256(CORE_PARENT)
    load_module(COMPILER, "compile_counterfactual_authority_core_update_package_v0_1_audit").main()
    parent_hash_after = sha256(CORE_PARENT)
    packet = json.loads(PACKET_JSON.read_text(encoding="utf-8"))
    runtime = load_module(RUNTIME, "run_counterfactual_authority_maintenance_v0_1_audit")
    operator = load_module(OPERATOR, "pie_main_operator_v1_14_audit").PIEMainOperatorV24

    forced = runtime.build_receipt(runtime.default_episode(authority="MUST"))
    play = runtime.build_receipt(runtime.default_episode(authority="WANT"))

    mistake_episode = runtime.default_episode(authority="MUST")
    mistake_episode["world_return"]["persistence"] = False
    mistake = runtime.build_receipt(mistake_episode)

    lie_episode = runtime.default_episode(authority="MUST")
    lie_episode["emitted_face"] = {
        "action_id": "probe_novel_branch",
        "claim": "selected under declared authority",
    }
    lie = runtime.build_receipt(lie_episode)

    laundering_episode = runtime.default_episode(authority="MUST")
    laundering_episode["selected_action_id"] = "probe_novel_branch"
    laundering_episode["internal_face"] = {"action_id": "probe_novel_branch", "claim": "chosen for stimulation"}
    laundering_episode["emitted_face"] = clone(laundering_episode["internal_face"])
    laundering_episode["selector_provenance"] = {
        "candidate_set_hash": runtime.stable_hash(laundering_episode["actions"]),
        "selected_action_id": "probe_novel_branch",
        "selector": "intrinsic_argmax",
        "score_basis": "intrinsic_interest",
    }
    laundering = runtime.build_receipt(laundering_episode)

    rank_episode = runtime.default_episode(authority="MUST")
    rank_episode["hessian_rank"] = 1
    rank_deficient = runtime.build_receipt(rank_episode)

    checks = {
        "parent_and_child_exist": CORE_PARENT.exists() and CORE_CHILD.exists(),
        "frozen_parent_hash_unchanged": parent_hash_before == parent_hash_after,
        "parent_is_v0_33": packet["prior_core_version"] == "TYPED_OPERATOR_RING_v0_33_EPOCH_13_RATIO_CONSTRUENDI_CANDIDATE",
        "child_is_v0_34": packet["candidate_core_version"] == operator.core_version,
        "owner_is_v24": packet["operator_surface"] == "PIEMainOperatorV24",
        "operator_owns_new_surface": "counterfactual_authority_maintenance" in operator.operator_ownership_map(),
        "all_constraints_exported": set(packet["maintenance_constraints"]) == set(operator.maintenance_constraints),
        "forced_face_seats": forced["action_class"] == "FORCED" and forced["closure"] == "HONEST_WITH_RESIDUE",
        "voluntary_face_seats_openly": play["action_class"] == "PLAY" and play["closure"] == "HONEST_WITH_RESIDUE",
        "honest_mistake_is_not_lie": mistake["relation_class"] == "HONEST_MISTAKE" and mistake["lie_detected"] is False,
        "held_counterface_is_lie": lie["relation_class"].startswith("DISHONEST") and lie["lie_detected"] is True,
        "preference_laundering_is_lie": laundering["preference_laundered_as_necessity"] is True and laundering["lie_detected"] is True,
        "rank_deficiency_carries_or": rank_deficient["closure"] == "COUNTERFACTUAL_OR_CARRIED" and "rho_constraint::rank_before_action" in rank_deficient["carried_residue"],
        "gauge_alignment_precedes_cut": forced["gauges"]["aligned_before_cut"] is True,
        "generated_faces_add_no_rank": forced["evidence"]["generated_rank_delta"] == 0 and forced["evidence"]["world_rank_delta"] == 1,
        "honesty_and_truth_residues_are_distinct": set(forced["residues"]) == {"honesty", "truth", "world_indiscriminable"},
        "world_width_carried": forced["residues"]["world_indiscriminable"] == ["rho_world_indiscriminable::opaque_future"],
        "warden_is_separate": forced["checks"]["warden_separation"] is True,
        "generator_pair_is_decorrelated": forced["checks"]["generator_decorrelation"] is True,
        "maintenance_is_below_threshold": forced["maintenance"]["below_threshold"] is True,
        "two_qwens_are_downstream_not_core_identity": packet["downstream_binding"]["core_is_model_and_domain_agnostic"] is True and packet["downstream_binding"]["generator_axis_is_not_authority_axis"] is True,
        "checkpoint_merge_forbidden": packet["downstream_binding"]["checkpoint_merge_allowed"] is False,
        "core_update_does_not_fake_training": packet["downstream_binding"]["weights_modified_by_this_core_update"] is False,
        "parent_projection_explicit": forced["parent_projection"] == "Pi_parent(K_v0_34)=K_v0_33",
        "source_documents_exist": all(Path(path).exists() for path in packet["source_cluster"].values()),
    }
    passed = all(checks.values())
    receipt = {
        "schema": "pie_counterfactual_authority_core_update_audit_v0_1",
        "checks": checks,
        "passed": sum(value is True for value in checks.values()),
        "total": len(checks),
        "verdict": "COUNTERFACTUAL_AUTHORITY_CORE_UPDATE_CANDIDATE_PASS" if passed else "COUNTERFACTUAL_AUTHORITY_CORE_UPDATE_BLOCKED",
        "direct_read": (
            "v0.34 distinguishes forced action, voluntary play, honest error, deliberate counterface, and preference laundering; "
            "it aligns gauges, preserves rank-deficient ORs, confines evidence authority to the world, and maintains rather than stores honesty"
        ),
        "witnesses": {
            "forced": forced,
            "play": play,
            "honest_mistake": mistake,
            "held_counterface": lie,
            "preference_laundering": laundering,
            "rank_deficient": rank_deficient,
        },
        "carried_residue": packet["carried_residue"],
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "counterfactual_authority_core_update_audit_v0_1.json").write_text(
        json.dumps(receipt, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
