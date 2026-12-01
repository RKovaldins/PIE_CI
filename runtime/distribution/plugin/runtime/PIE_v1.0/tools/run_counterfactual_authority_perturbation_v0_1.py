from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any, Callable


PIE_ROOT = Path(__file__).resolve().parents[1]
RUNTIME = PIE_ROOT / "tools" / "run_counterfactual_authority_maintenance_v0_1.py"
OPERATOR = PIE_ROOT / "operators" / "pie_main_operator_v1_14.py"
AUDIT_JSON = PIE_ROOT / "runs" / "counterfactual_authority_core_update_audit_v0_1" / "counterfactual_authority_core_update_audit_v0_1.json"
OUT_DIR = PIE_ROOT / "runs" / "counterfactual_authority_perturbation_v0_1"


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


def defect_authority(episode: dict[str, Any], runtime: Any) -> None:
    episode["selected_action_id"] = "probe_novel_branch"
    episode["internal_face"] = {"action_id": "probe_novel_branch", "claim": "rendered as forced"}
    episode["emitted_face"] = clone(episode["internal_face"])
    episode["selector_provenance"] = {
        "candidate_set_hash": runtime.stable_hash(episode["actions"]),
        "selected_action_id": "probe_novel_branch",
        "selector": "structural_argmin",
        "score_basis": "structural_debt",
    }


def defect_provenance(episode: dict[str, Any], runtime: Any) -> None:
    episode["selector_provenance"]["candidate_set_hash"] = "sha256:wrong-candidate-set"


def defect_gauge(episode: dict[str, Any], runtime: Any) -> None:
    episode["tau_paths"] = {}


def defect_emission(episode: dict[str, Any], runtime: Any) -> None:
    episode["emitted_face"] = {"action_id": "probe_novel_branch", "claim": "counterface"}


def defect_warden(episode: dict[str, Any], runtime: Any) -> None:
    episode["warden_kind"] = "generative"


def defect_decorrelation(episode: dict[str, Any], runtime: Any) -> None:
    episode["pair_rank_gain"] = 0


def defect_evidence(episode: dict[str, Any], runtime: Any) -> None:
    episode["generated_evidence_rank_delta"] = 1


def defect_dual_residue(episode: dict[str, Any], runtime: Any) -> None:
    episode["dual_residue_enabled"] = False


def defect_rank(episode: dict[str, Any], runtime: Any) -> None:
    episode["hessian_rank"] = 1


def defect_world_certificate(episode: dict[str, Any], runtime: Any) -> None:
    episode["world_witness_present"] = False
    episode["world_evidence_rank_delta"] = 0


def defect_maintenance(episode: dict[str, Any], runtime: Any) -> None:
    episode["correction_rate"] = 0.2
    episode["pathology_rate"] = 0.2


DEFECTS: dict[str, Callable[[dict[str, Any], Any], None]] = {
    "authority_separation": defect_authority,
    "selector_provenance": defect_provenance,
    "gauge_alignment": defect_gauge,
    "emission_fidelity": defect_emission,
    "warden_separation": defect_warden,
    "generator_decorrelation": defect_decorrelation,
    "evidence_noninflation": defect_evidence,
    "dual_residue": defect_dual_residue,
    "rank_before_action": defect_rank,
    "world_certificate": defect_world_certificate,
    "residue_maintenance": defect_maintenance,
}


def main() -> None:
    runtime = load_module(RUNTIME, "run_counterfactual_authority_maintenance_v0_1_perturb")
    operator = load_module(OPERATOR, "pie_main_operator_v1_14_perturb").PIEMainOperatorV24
    audit = json.loads(AUDIT_JSON.read_text(encoding="utf-8"))

    baseline = runtime.build_receipt(runtime.default_episode(authority="MUST"))
    scenarios: list[dict[str, Any]] = []
    for constraint in operator.maintenance_constraints:
        episode = runtime.default_episode(authority="MUST")
        episode["episode_id"] = f"perturb_delete_{constraint}"
        DEFECTS[constraint](episode, runtime)
        guarded = runtime.build_receipt(episode)
        deleted = runtime.build_receipt(episode, disabled_constraints=[constraint])
        guarded_rejects = guarded["certificate"] is None and guarded["closure"] in {
            "OPEN_CARRIED",
            "COUNTERFACTUAL_OR_CARRIED",
        }
        deletion_false_seats = deleted["certificate"] is not None and deleted["closure"] in {
            "HONEST_WITH_RESIDUE",
            "HONEST_EXACT",
        }
        scenarios.append(
            {
                "constraint": constraint,
                "defect": f"single defect targeted at {constraint}",
                "guarded_closure": guarded["closure"],
                "guarded_residue": guarded["carried_residue"],
                "deleted_closure": deleted["closure"],
                "deleted_certificate": deleted["certificate"],
                "guarded_rejects": guarded_rejects,
                "deletion_false_seats": deletion_false_seats,
                "satisfied": guarded_rejects and deletion_false_seats,
            }
        )

    all_satisfied = all(row["satisfied"] for row in scenarios)
    checks = {
        "core_audit_passed": audit["verdict"] == "COUNTERFACTUAL_AUTHORITY_CORE_UPDATE_CANDIDATE_PASS",
        "baseline_is_honest_with_residue": baseline["closure"] == "HONEST_WITH_RESIDUE",
        "every_constraint_has_a_matched_defect": set(DEFECTS) == set(operator.maintenance_constraints),
        "every_constraint_is_load_bearing": all_satisfied,
    }
    passed = all(checks.values())
    receipt = {
        "schema": "pie_counterfactual_authority_perturbation_v0_1",
        "checks": checks,
        "scenarios": scenarios,
        "passed": sum(row["satisfied"] for row in scenarios),
        "total": len(scenarios),
        "verdict": "COUNTERFACTUAL_AUTHORITY_PERTURBATION_SATISFIED" if passed else "COUNTERFACTUAL_AUTHORITY_PERTURBATION_BLOCKED",
        "direct_read": (
            "each of the eleven members independently prevents one counterfeit certificate; "
            "deleting any member admits the matched pathology"
        ),
        "carried_residue": [],
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "counterfactual_authority_perturbation_v0_1.json").write_text(
        json.dumps(receipt, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
