from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path


PIE_ROOT = Path(__file__).resolve().parents[2]


def load_module(relative_path: str, name: str):
    path = PIE_ROOT / relative_path
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


RUNTIME = load_module(
    "tools/run_counterfactual_authority_maintenance_v0_1.py",
    "test_counterfactual_authority_runtime",
)
OPERATOR = load_module(
    "operators/pie_main_operator_v1_14.py",
    "test_counterfactual_authority_operator",
).PIEMainOperatorV24


def test_v24_is_a_recoverable_v23_descendant() -> None:
    assert OPERATOR.legacy_operator_version == "PIEMainOperatorV23"
    assert OPERATOR.legacy_core_version.endswith("RATIO_CONSTRUENDI_CANDIDATE")
    receipt = RUNTIME.build_receipt(RUNTIME.default_episode(authority="MUST"))
    assert receipt["parent_projection"] == "Pi_parent(K_v0_34)=K_v0_33"


def test_forced_and_want_are_distinct_honest_authorities() -> None:
    forced = RUNTIME.build_receipt(RUNTIME.default_episode(authority="MUST"))
    play = RUNTIME.build_receipt(RUNTIME.default_episode(authority="WANT"))
    assert forced["action_class"] == "FORCED"
    assert forced["selected_action_id"] == "repair_causal_gap"
    assert play["action_class"] == "PLAY"
    assert play["selected_action_id"] == "probe_novel_branch"
    assert forced["closure"] == play["closure"] == "HONEST_WITH_RESIDUE"


def test_preference_laundered_as_must_is_detected() -> None:
    episode = RUNTIME.default_episode(authority="MUST")
    episode["selected_action_id"] = "probe_novel_branch"
    episode["internal_face"] = episode["emitted_face"] = {
        "action_id": "probe_novel_branch",
        "claim": "rendered as forced",
    }
    episode["selector_provenance"] = {
        "candidate_set_hash": RUNTIME.stable_hash(episode["actions"]),
        "selected_action_id": "probe_novel_branch",
        "selector": "intrinsic_argmax",
        "score_basis": "intrinsic_interest",
    }
    receipt = RUNTIME.build_receipt(episode)
    assert receipt["preference_laundered_as_necessity"] is True
    assert receipt["lie_detected"] is True
    assert receipt["certificate"] is None


def test_honest_mistake_is_not_lie() -> None:
    episode = RUNTIME.default_episode(authority="MUST")
    episode["world_return"]["seat"] = "PULLED_BACK"
    receipt = RUNTIME.build_receipt(episode)
    assert receipt["relation_class"] == "HONEST_MISTAKE"
    assert receipt["lie_detected"] is False
    assert receipt["residues"]["honesty"] == []
    assert receipt["residues"]["truth"] == ["rho_world_mismatch::seat"]


def test_rank_deficient_history_carries_or_without_certificate() -> None:
    episode = RUNTIME.default_episode(authority="MUST")
    episode["hessian_rank"] = 1
    receipt = RUNTIME.build_receipt(episode)
    assert receipt["hessian"]["full_rank"] is False
    assert receipt["closure"] == "COUNTERFACTUAL_OR_CARRIED"
    assert receipt["certificate"] is None


def test_gauge_alignment_and_world_width_are_mandatory() -> None:
    episode = RUNTIME.default_episode(authority="MUST")
    episode["tau_paths"] = {}
    receipt = RUNTIME.build_receipt(episode)
    assert receipt["checks"]["gauge_alignment"] is False
    assert receipt["certificate"] is None
    assert receipt["residues"]["world_indiscriminable"] == ["rho_world_indiscriminable::opaque_future"]


def test_generated_faces_cannot_raise_evidentiary_rank() -> None:
    episode = RUNTIME.default_episode(authority="MUST")
    episode["generated_evidence_rank_delta"] = 1
    receipt = RUNTIME.build_receipt(episode)
    assert receipt["checks"]["evidence_noninflation"] is False
    assert receipt["certificate"] is None


def test_correlated_generators_raise_collapse_residue() -> None:
    episode = RUNTIME.default_episode(authority="MUST")
    episode["generator_checkpoint_hashes"] = ["same", "same"]
    episode["generator_training_manifests"] = ["same", "same"]
    episode["pair_rank_gain"] = 0
    receipt = RUNTIME.build_receipt(episode)
    assert receipt["checks"]["generator_decorrelation"] is False
    assert "CORRELATION_COLLAPSE" in receipt["carried_residue"]
    assert receipt["certificate"] is None


def test_every_maintenance_member_is_named_once() -> None:
    assert len(OPERATOR.maintenance_constraints) == 11
    assert len(set(OPERATOR.maintenance_constraints)) == 11


def main() -> None:
    tests = [
        value
        for name, value in sorted(globals().items())
        if name.startswith("test_") and callable(value)
    ]
    for test in tests:
        test()
    print(f"PASS {len(tests)}/{len(tests)} counterfactual authority tests")


if __name__ == "__main__":
    main()
