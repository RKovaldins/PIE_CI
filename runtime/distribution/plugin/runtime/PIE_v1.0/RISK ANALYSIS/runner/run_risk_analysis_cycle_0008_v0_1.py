from __future__ import annotations

import argparse
import copy
import importlib.util
import json
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Any


LANE_ROOT = Path(__file__).resolve().parents[1]
BASE_RUNNER_PATH = LANE_ROOT / "runner" / "run_risk_analysis_cycle_0007_v0_1.py"
DEFAULT_SPEC = (
    LANE_ROOT / "examples" / "self_description" / "risk_analysis_self_description.json"
)
DEFAULT_RUNS_ROOT = LANE_ROOT / "runs"
DEFAULT_RUN_ROOT = LANE_ROOT / "runs" / "cycle_0008"

REQUIRED_LAWS = {
    "operational_invariant_primacy",
    "recoverable_risk_ancestry",
    "domain_binding_interface_commutation",
    "evidence_non_creation",
    "typed_measure_noncollapse",
    "disagreement_non_erasure",
    "predicate_family_extensibility",
    "common_cause_non_erasure",
    "unlicensed_closure_obstruction",
    "residue_driven_next_route",
}
REQUIRED_PHASES = {"GENERATE", "SORT", "RECOVER", "COMPILE"}
OVERCLAIM_BOUNDARIES = {
    "complete_risk_enumeration",
    "universal_probability_model",
    "universal_risk_ranking",
    "causal_completeness",
    "unique_best_method",
    "guaranteed_finite_termination",
}


def load_base_runner() -> Any:
    spec = importlib.util.spec_from_file_location(
        "risk_analysis_cycle_0007_base", BASE_RUNNER_PATH
    )
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load Cycle 0007 runner from {BASE_RUNNER_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


BASE = load_base_runner()
CORE = BASE.CORE


def validate_spec(spec: dict[str, Any]) -> None:
    errors: list[str] = []
    if spec.get("schema") != "pie-risk-analysis-self-description-v0.1":
        errors.append("unsupported self-description schema")
    if not spec.get("description_id") or not spec.get("target_role"):
        errors.append("description_id and target_role are required")
    if spec.get("universality_kind") != "DOMAIN_NEUTRAL_INSTANTIATION_INTERFACE":
        errors.append("universality must be an instantiation interface")
    operator = spec.get("runtime_operator", {})
    if operator.get("identity") != "RuntimeClosure(O_ring;I_D)|Y_risk_D":
        errors.append("runtime operator identity is not the admitted PIE restriction")
    if operator.get("factorization") != "C_o_R_o_S_o_G":
        errors.append("runtime factorization must remain C_o_R_o_S_o_G")
    ancestry = spec.get("theorem_ancestry", [])
    if len(ancestry) != 7:
        errors.append("clean self-description requires the seven-cycle theorem ancestry")
    cycle_ids = [row.get("cycle_id") for row in ancestry]
    if any(not item for item in cycle_ids) or len(cycle_ids) != len(set(cycle_ids)):
        errors.append("theorem ancestry requires unique cycle ids")
    law_ids = [row.get("law_id") for row in spec.get("laws", [])]
    if any(not item for item in law_ids) or len(law_ids) != len(set(law_ids)):
        errors.append("laws require unique law ids")
    phase_ids = [row.get("phase") for row in operator.get("phases", [])]
    if any(not item for item in phase_ids) or len(phase_ids) != len(set(phase_ids)):
        errors.append("runtime phases require unique phase ids")
    boundaries = spec.get("universality_boundaries", {})
    for boundary in OVERCLAIM_BOUNDARIES:
        if boundaries.get(boundary) is not False:
            errors.append(f"universality boundary {boundary} must be false")
    if not boundaries.get("applicability_condition"):
        errors.append("an applicability condition is required")
    if errors:
        raise ValueError("; ".join(errors))


def load_lineage(runs_root: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for cycle_number in range(1, 8):
        path = runs_root / f"cycle_{cycle_number:04d}" / "cycle_summary.json"
        if not path.exists():
            raise FileNotFoundError(f"missing ancestor summary: {path}")
        row = CORE.read_json(path)
        row["_source_path"] = str(path)
        rows.append(row)
    return rows


def error(code: str, read: str, object_id: str | None = None) -> dict[str, Any]:
    row = {"code": code, "read": read}
    if object_id is not None:
        row["object_id"] = object_id
    return row


def canonical_boundaries(spec: dict[str, Any]) -> dict[str, Any]:
    boundaries = spec.get("universality_boundaries", {})
    return {
        key: copy.deepcopy(boundaries.get(key))
        for key in sorted(OVERCLAIM_BOUNDARIES | {"applicability_condition"})
    }


def owner_projection(
    spec: dict[str, Any],
    admitted_law_ids: list[str] | None = None,
    admitted_phase_ids: list[str] | None = None,
) -> dict[str, Any]:
    laws = admitted_law_ids if admitted_law_ids is not None else [row.get("law_id") for row in spec.get("laws", [])]
    phases = admitted_phase_ids if admitted_phase_ids is not None else [row.get("phase") for row in spec.get("runtime_operator", {}).get("phases", [])]
    return {
        "target_role": spec.get("target_role"),
        "universality_kind": spec.get("universality_kind"),
        "operator_identity": spec.get("runtime_operator", {}).get("identity"),
        "runtime_factorization": spec.get("runtime_operator", {}).get("factorization"),
        "phase_ids": sorted(item for item in phases if item),
        "law_ids": sorted(item for item in laws if item),
        "universality_boundaries": canonical_boundaries(spec),
    }


def derive_self_description(
    spec: dict[str, Any], lineage: list[dict[str, Any]]
) -> dict[str, Any]:
    fatal: list[dict[str, Any]] = []
    lineage_by_id: dict[str, dict[str, Any]] = {}
    duplicate_cycle_ids: set[str] = set()
    for row in lineage:
        cycle_id = row.get("cycle_id")
        if cycle_id in lineage_by_id:
            duplicate_cycle_ids.add(str(cycle_id))
        else:
            lineage_by_id[str(cycle_id)] = row
    for cycle_id in sorted(duplicate_cycle_ids):
        fatal.append(error("ancestor_cycle_duplicated", "cycle appears more than once", cycle_id))

    ancestry_assessments: list[dict[str, Any]] = []
    for expected in spec.get("theorem_ancestry", []):
        cycle_id = expected.get("cycle_id")
        actual = lineage_by_id.get(str(cycle_id))
        codes: list[str] = []
        if actual is None:
            codes.append("ancestor_cycle_missing")
        else:
            if actual.get("status") != "PASS":
                codes.append("ancestor_cycle_not_closed")
            if actual.get("theorem_id") != expected.get("theorem_id"):
                codes.append("ancestor_theorem_mismatch")
            if actual.get("parent_theorem_id") != expected.get("parent_theorem_id"):
                codes.append("theorem_ancestry_broken")
            if not isinstance(actual.get("next_routes"), list) or not actual.get("next_routes"):
                codes.append("ancestor_next_route_missing")
        for code in codes:
            fatal.append(error(code, f"ancestor assessment failed for {cycle_id}", str(cycle_id)))
        ancestry_assessments.append(
            {
                "cycle_id": cycle_id,
                "state": "ADMITTED" if not codes else "REJECTED",
                "theorem_id": actual.get("theorem_id") if actual else None,
                "parent_theorem_id": actual.get("parent_theorem_id") if actual else None,
                "status": actual.get("status") if actual else None,
                "promotion_state": actual.get("promotion_state") if actual else None,
                "next_routes": sorted(actual.get("next_routes", [])) if actual else [],
                "summary_digest": (
                    CORE.canonical_digest({key: value for key, value in actual.items() if key != "_source_path"})
                    if actual else None
                ),
                "residue_codes": codes,
            }
        )

    clean_cycle_ids = {
        row["cycle_id"] for row in ancestry_assessments if row["state"] == "ADMITTED"
    }
    declared_law_ids = [row.get("law_id") for row in spec.get("laws", [])]
    missing_laws = sorted(REQUIRED_LAWS - set(declared_law_ids))
    unexpected_laws = sorted(set(declared_law_ids) - REQUIRED_LAWS)
    duplicate_laws = sorted(
        {law_id for law_id in declared_law_ids if law_id and declared_law_ids.count(law_id) > 1}
    )
    if missing_laws:
        fatal.append(error("self_description_required_law_missing", f"missing laws: {missing_laws}"))
    if unexpected_laws:
        fatal.append(error("self_description_law_not_admitted", f"unexpected laws: {unexpected_laws}"))
    if duplicate_laws:
        fatal.append(error("self_description_law_duplicated", f"duplicate laws: {duplicate_laws}"))

    law_assessments: list[dict[str, Any]] = []
    for law in spec.get("laws", []):
        law_id = law.get("law_id")
        witnesses = law.get("witness_cycle_ids")
        codes: list[str] = []
        if law_id not in REQUIRED_LAWS:
            codes.append("self_description_law_not_admitted")
        if not isinstance(witnesses, list) or not witnesses:
            codes.append("self_description_law_witness_missing")
            witnesses = []
        unavailable = sorted(set(witnesses) - clean_cycle_ids)
        if unavailable:
            codes.append("self_description_law_witness_not_closed")
        if not law.get("statement"):
            codes.append("self_description_law_statement_missing")
        for code in codes:
            fatal.append(error(code, f"law assessment failed for {law_id}", str(law_id)))
        law_assessments.append(
            {
                "law_id": law_id,
                "state": "ADMITTED" if not codes else "REJECTED",
                "witness_cycle_ids": sorted(witnesses),
                "residue_codes": codes,
            }
        )
    law_assessments.sort(key=lambda row: str(row.get("law_id")))

    phase_rows = spec.get("runtime_operator", {}).get("phases", [])
    declared_phase_ids = [row.get("phase") for row in phase_rows]
    missing_phases = sorted(REQUIRED_PHASES - set(declared_phase_ids))
    unexpected_phases = sorted(set(declared_phase_ids) - REQUIRED_PHASES)
    duplicate_phases = sorted(
        {phase for phase in declared_phase_ids if phase and declared_phase_ids.count(phase) > 1}
    )
    if missing_phases:
        fatal.append(error("runtime_phase_incomplete", f"missing phases: {missing_phases}"))
    if unexpected_phases:
        fatal.append(error("runtime_phase_unknown", f"unknown phases: {unexpected_phases}"))
    if duplicate_phases:
        fatal.append(error("runtime_phase_duplicated", f"duplicate phases: {duplicate_phases}"))

    phase_assessments: list[dict[str, Any]] = []
    for phase in phase_rows:
        phase_id = phase.get("phase")
        witnesses = phase.get("witness_cycle_ids")
        codes: list[str] = []
        if phase_id not in REQUIRED_PHASES:
            codes.append("runtime_phase_unknown")
        if not phase.get("role") or not isinstance(witnesses, list) or not witnesses:
            codes.append("runtime_phase_contract_incomplete")
            witnesses = witnesses if isinstance(witnesses, list) else []
        if set(witnesses) - clean_cycle_ids:
            codes.append("runtime_phase_witness_not_closed")
        for code in codes:
            fatal.append(error(code, f"phase assessment failed for {phase_id}", str(phase_id)))
        phase_assessments.append(
            {
                "phase": phase_id,
                "state": "ADMITTED" if not codes else "REJECTED",
                "role": phase.get("role"),
                "witness_cycle_ids": sorted(witnesses),
                "residue_codes": codes,
            }
        )
    phase_assessments.sort(key=lambda row: str(row.get("phase")))

    if spec.get("universality_kind") != "DOMAIN_NEUTRAL_INSTANTIATION_INTERFACE":
        fatal.append(error("universality_kind_overclaim", "universality is not typed as an interface"))
    if spec.get("runtime_operator", {}).get("identity") != "RuntimeClosure(O_ring;I_D)|Y_risk_D":
        fatal.append(error("runtime_owner_identity_mismatch", "risk analysis is not bound to PIE runtime closure"))
    if spec.get("runtime_operator", {}).get("factorization") != "C_o_R_o_S_o_G":
        fatal.append(error("runtime_factorization_mismatch", "runtime phases do not recover C o R o S o G"))
    boundaries = spec.get("universality_boundaries", {})
    asserted_overclaims = sorted(key for key in OVERCLAIM_BOUNDARIES if boundaries.get(key) is not False)
    if asserted_overclaims:
        fatal.append(error("universality_boundary_overclaim", f"overclaimed boundaries: {asserted_overclaims}"))
    if not boundaries.get("applicability_condition"):
        fatal.append(error("universality_applicability_boundary_missing", "applicability condition absent"))

    cycle2 = lineage_by_id.get("risk_analysis_cycle_0002", {})
    cross_domain_replays = cycle2.get("domain_replays", {})
    cross_domain_witness = (
        isinstance(cross_domain_replays, dict)
        and len(cross_domain_replays) >= 2
        and all(value in {"ACCEPTED", "ACCEPTED_WITH_RESIDUE"} for value in cross_domain_replays.values())
    )
    if not cross_domain_witness:
        fatal.append(error("cross_domain_portability_witness_missing", "two accepted domain replays are required"))

    cycle7 = lineage_by_id.get("risk_analysis_cycle_0007", {})
    reorganization_witness = {
        "common_cause_bundle_seated": cycle7.get("common_cause_bundle_seated") is True,
        "default_factorization_withheld": cycle7.get("default_factorization_withheld") is True,
        "dependence_not_overclaimed": cycle7.get("dependence_not_overclaimed") is True,
        "cause_deletion_non_erasing": cycle7.get("cause_deletion_non_erasing") is True,
        "false_control_independence_rejected": cycle7.get("false_control_independence_rejected") is True,
    }
    if not all(reorganization_witness.values()):
        fatal.append(error("typed_reorganization_witness_incomplete", "Cycle 0007 did not export the complete reorganization witness"))

    admitted_laws = sorted(row["law_id"] for row in law_assessments if row["state"] == "ADMITTED")
    admitted_phases = sorted(row["phase"] for row in phase_assessments if row["state"] == "ADMITTED")
    declared_projection = owner_projection(spec)
    recovered_projection = owner_projection(spec, admitted_laws, admitted_phases)
    self_description_fixed_point = (
        not fatal
        and declared_projection == recovered_projection
        and set(admitted_laws) == REQUIRED_LAWS
        and set(admitted_phases) == REQUIRED_PHASES
    )
    if not self_description_fixed_point:
        fatal.append(error("self_description_fixed_point_failure", "descendant ledger did not recover the declared owner class"))

    return {
        "schema": "pie-risk-analysis-recovered-self-description-v0.1",
        "description_id": spec.get("description_id"),
        "theorem_id": "universal_risk_analysis_as_recoverable_runtime_closure_v0_1",
        "source_spec_digest": CORE.canonical_digest(spec),
        "state": "RECOVERED" if not fatal else "REJECTED",
        "declared_owner_projection": declared_projection,
        "recovered_owner_projection": recovered_projection,
        "owner_class_digest": CORE.canonical_digest(recovered_projection),
        "self_description_fixed_point": self_description_fixed_point,
        "ancestry_assessments": sorted(ancestry_assessments, key=lambda row: str(row.get("cycle_id"))),
        "law_assessments": law_assessments,
        "phase_assessments": phase_assessments,
        "cross_domain_witness": {
            "state": "ADMITTED" if cross_domain_witness else "REJECTED",
            "domain_replays": copy.deepcopy(cross_domain_replays),
        },
        "typed_reorganization_witness": {
            "state": "ADMITTED" if all(reorganization_witness.values()) else "REJECTED",
            **reorganization_witness,
            "read": "the sorted obstruction profile recovered a common-cause owner without erasing descendant risks",
        },
        "universality_read": "conditional domain-neutral instantiation interface; all factual risk claims remain domain-bound",
        "fatal_residue": fatal,
        "carried_residue": [
            {"code": "risk_enumeration_relative_to_admitted_routes"},
            {"code": "universal_probability_and_ranking_withheld"},
            {"code": "causal_completeness_withheld"},
            {"code": "control_effectiveness_and_joint_likelihood_domain_bound"},
            {"code": "finite_termination_not_claimed"},
        ],
        "next_routes": [
            "instantiate_feedback_cycle_graphs",
            "seat_control_effectiveness_and_recovery_adapters",
            "seat_common_cause_joint_likelihood_adapters",
            "replay_self_description_against_new_domains_and_future_cycles",
        ],
    }


def self_description_signature(description: dict[str, Any]) -> dict[str, Any]:
    return {
        "state": description["state"],
        "recovered_owner_projection": description["recovered_owner_projection"],
        "owner_class_digest": description["owner_class_digest"],
        "ancestry": [
            {
                "cycle_id": row["cycle_id"],
                "state": row["state"],
                "theorem_id": row["theorem_id"],
                "parent_theorem_id": row["parent_theorem_id"],
                "status": row["status"],
                "residue_codes": row["residue_codes"],
            }
            for row in description["ancestry_assessments"]
        ],
        "laws": description["law_assessments"],
        "phases": description["phase_assessments"],
        "cross_domain_witness": description["cross_domain_witness"],
        "typed_reorganization_witness": description["typed_reorganization_witness"],
        "fatal_codes": sorted(row["code"] for row in description["fatal_residue"]),
    }


def replay_compiled_description(description: dict[str, Any]) -> dict[str, Any]:
    serialized = json.dumps(description, sort_keys=True, separators=(",", ":"))
    replay = json.loads(serialized)
    projection = replay.get("recovered_owner_projection")
    digest = CORE.canonical_digest(projection)
    return {
        "state": "RECOVERED" if digest == replay.get("owner_class_digest") else "REJECTED",
        "owner_class_digest": digest,
        "fixed_point": (
            replay.get("state") == "RECOVERED"
            and replay.get("self_description_fixed_point") is True
            and digest == replay.get("owner_class_digest")
        ),
    }


def validate_description(
    description: dict[str, Any], operator: type, control_name: str
) -> dict[str, Any]:
    fatal_codes = sorted({row["code"] for row in description["fatal_residue"]})
    replay = replay_compiled_description(description)
    status = (
        "ACCEPTED_WITH_RESIDUE"
        if description["state"] == "RECOVERED" and not fatal_codes and replay["fixed_point"]
        else "REJECTED"
    )
    ancestry_edges = sorted(
        f"theorem::{row['parent_theorem_id']}->theorem::{row['theorem_id']}"
        for row in description["ancestry_assessments"]
        if row["state"] == "ADMITTED" and row["parent_theorem_id"]
    )
    closure = operator.runtime_closure_cycle(
        state_signature=description.get("description_id") or "NO_SELF_DESCRIPTION",
        descendants=[row["cycle_id"] for row in description["ancestry_assessments"]],
        lawful_route="risk_analysis_descendant_ledger_to_runtime_closure_self_description",
        same_operation_classes=[row["phase"] for row in description["phase_assessments"] if row["state"] == "ADMITTED"],
        real_separators=[row["theorem_id"] for row in description["ancestry_assessments"] if row["state"] == "ADMITTED"],
        ancestry_edges=ancestry_edges,
        carried_residue=sorted(row["code"] for row in description["carried_residue"]) + fatal_codes,
        recovered_class=(f"risk_analysis_runtime_closure({description['owner_class_digest']})" if status != "REJECTED" else "UNRESOLVED"),
        recovery_kind="self_description_from_non_erasing_cycle_descendants",
        primitive_fiber_active=False,
        executable_state=(description["description_id"] if status != "REJECTED" else "UNSEATED"),
        admitted_tools=(("risk_analysis_self_description_v0_1",) if status != "REJECTED" else ()),
        next_routes=(tuple(description["next_routes"]) if status != "REJECTED" else ("repair_self_description_before_reseat",)),
    )
    return {
        "schema": "pie-risk-analysis-self-description-validation-receipt-v0.1",
        "control_name": control_name,
        "combined_closure_status": status,
        "owner_class_digest": description["owner_class_digest"],
        "self_description_fixed_point": description["self_description_fixed_point"],
        "compiled_replay_fixed_point": replay["fixed_point"],
        "admitted_ancestor_count": sum(row["state"] == "ADMITTED" for row in description["ancestry_assessments"]),
        "admitted_law_count": sum(row["state"] == "ADMITTED" for row in description["law_assessments"]),
        "admitted_phase_count": sum(row["state"] == "ADMITTED" for row in description["phase_assessments"]),
        "cross_domain_witness_admitted": description["cross_domain_witness"]["state"] == "ADMITTED",
        "typed_reorganization_witness_admitted": description["typed_reorganization_witness"]["state"] == "ADMITTED",
        "fatal_residue_codes": fatal_codes,
        "carried_residue_codes": sorted(row["code"] for row in description["carried_residue"]),
        "runtime_cycle": asdict(closure),
    }


def build(
    spec: dict[str, Any], lineage: list[dict[str, Any]], operator: type, control_name: str
) -> tuple[dict[str, Any], dict[str, Any]]:
    description = derive_self_description(spec, lineage)
    return description, validate_description(description, operator, control_name)


def run(spec_path: Path, runs_root: Path, run_root: Path) -> dict[str, Any]:
    spec = CORE.read_json(spec_path)
    validate_spec(spec)
    lineage = load_lineage(runs_root)
    operator = CORE.load_pie_operator()

    clean_description, clean_receipt = build(spec, lineage, operator, "clean_self_description")
    clean_replay = replay_compiled_description(clean_description)

    permuted_lineage = list(reversed(copy.deepcopy(lineage)))
    permuted_description, permuted_receipt = build(
        spec, permuted_lineage, operator, "cycle_order_permutation_control"
    )

    deleted_law_spec = copy.deepcopy(spec)
    deleted_law_spec["laws"] = [
        row for row in deleted_law_spec["laws"] if row["law_id"] != "common_cause_non_erasure"
    ]
    deleted_law_description, deleted_law_receipt = build(
        deleted_law_spec, lineage, operator, "essential_law_deletion_negative_control"
    )

    failed_lineage = copy.deepcopy(lineage)
    next(row for row in failed_lineage if row["cycle_id"] == "risk_analysis_cycle_0004")["status"] = "FAIL"
    failed_description, failed_receipt = build(
        spec, failed_lineage, operator, "failed_ancestor_negative_control"
    )

    broken_lineage = copy.deepcopy(lineage)
    next(row for row in broken_lineage if row["cycle_id"] == "risk_analysis_cycle_0006")["parent_theorem_id"] = "wrong_parent"
    broken_description, broken_receipt = build(
        spec, broken_lineage, operator, "broken_theorem_ancestry_negative_control"
    )

    overclaim_spec = copy.deepcopy(spec)
    overclaim_spec["universality_boundaries"]["universal_probability_model"] = True
    overclaim_description, overclaim_receipt = build(
        overclaim_spec, lineage, operator, "universality_overclaim_negative_control"
    )

    incomplete_phase_spec = copy.deepcopy(spec)
    incomplete_phase_spec["runtime_operator"]["phases"] = [
        row for row in incomplete_phase_spec["runtime_operator"]["phases"] if row["phase"] != "RECOVER"
    ]
    incomplete_phase_description, incomplete_phase_receipt = build(
        incomplete_phase_spec, lineage, operator, "runtime_phase_incomplete_negative_control"
    )

    clean_recovered = (
        clean_receipt["combined_closure_status"] == "ACCEPTED_WITH_RESIDUE"
        and clean_receipt["admitted_ancestor_count"] == 7
        and clean_receipt["admitted_law_count"] == len(REQUIRED_LAWS)
        and clean_receipt["admitted_phase_count"] == len(REQUIRED_PHASES)
        and clean_receipt["cross_domain_witness_admitted"]
        and clean_receipt["typed_reorganization_witness_admitted"]
    )
    permutation_invariance = (
        permuted_receipt["combined_closure_status"] == "ACCEPTED_WITH_RESIDUE"
        and self_description_signature(clean_description) == self_description_signature(permuted_description)
    )
    law_deletion_rejected = (
        deleted_law_receipt["combined_closure_status"] == "REJECTED"
        and "self_description_required_law_missing" in deleted_law_receipt["fatal_residue_codes"]
        and deleted_law_description["owner_class_digest"] != clean_description["owner_class_digest"]
    )
    failed_ancestor_rejected = (
        failed_receipt["combined_closure_status"] == "REJECTED"
        and "ancestor_cycle_not_closed" in failed_receipt["fatal_residue_codes"]
    )
    broken_ancestry_rejected = (
        broken_receipt["combined_closure_status"] == "REJECTED"
        and "theorem_ancestry_broken" in broken_receipt["fatal_residue_codes"]
    )
    overclaim_rejected = (
        overclaim_receipt["combined_closure_status"] == "REJECTED"
        and "universality_boundary_overclaim" in overclaim_receipt["fatal_residue_codes"]
    )
    phase_incomplete_rejected = (
        incomplete_phase_receipt["combined_closure_status"] == "REJECTED"
        and "runtime_phase_incomplete" in incomplete_phase_receipt["fatal_residue_codes"]
    )
    replay_fixed_point = (
        clean_replay["state"] == "RECOVERED"
        and clean_replay["fixed_point"]
        and clean_replay["owner_class_digest"] == clean_description["owner_class_digest"]
    )
    passed = all(
        [
            clean_recovered,
            permutation_invariance,
            law_deletion_rejected,
            failed_ancestor_rejected,
            broken_ancestry_rejected,
            overclaim_rejected,
            phase_incomplete_rejected,
            replay_fixed_point,
        ]
    )

    lineage_export = [
        {key: value for key, value in row.items() if key != "_source_path"} for row in lineage
    ]
    CORE.write_json(run_root / "input" / "risk_analysis_self_description.json", spec)
    CORE.write_json(run_root / "input" / "cycle_0001_to_0007_lineage.json", lineage_export)
    CORE.write_json(run_root / "clean" / "recovered_self_description.json", clean_description)
    CORE.write_json(run_root / "clean" / "validation_receipt.json", clean_receipt)
    CORE.write_json(run_root / "clean" / "compiled_replay.json", clean_replay)
    CORE.write_json(run_root / "controls" / "permuted_cycle_description.json", permuted_description)
    CORE.write_json(run_root / "controls" / "permuted_cycle_receipt.json", permuted_receipt)
    CORE.write_json(run_root / "corrupted" / "essential_law_deleted_description.json", deleted_law_description)
    CORE.write_json(run_root / "corrupted" / "essential_law_deleted_receipt.json", deleted_law_receipt)
    CORE.write_json(run_root / "corrupted" / "failed_ancestor_description.json", failed_description)
    CORE.write_json(run_root / "corrupted" / "failed_ancestor_receipt.json", failed_receipt)
    CORE.write_json(run_root / "corrupted" / "broken_ancestry_description.json", broken_description)
    CORE.write_json(run_root / "corrupted" / "broken_ancestry_receipt.json", broken_receipt)
    CORE.write_json(run_root / "corrupted" / "universality_overclaim_description.json", overclaim_description)
    CORE.write_json(run_root / "corrupted" / "universality_overclaim_receipt.json", overclaim_receipt)
    CORE.write_json(run_root / "corrupted" / "runtime_phase_incomplete_description.json", incomplete_phase_description)
    CORE.write_json(run_root / "corrupted" / "runtime_phase_incomplete_receipt.json", incomplete_phase_receipt)

    summary = {
        "schema": "pie-risk-analysis-cycle-summary-v0.8",
        "cycle_id": "risk_analysis_cycle_0008",
        "status": "PASS" if passed else "FAIL",
        "theorem_id": "universal_risk_analysis_as_recoverable_runtime_closure_v0_1",
        "parent_theorem_id": "common_cause_ancestry_and_obstruction_to_default_factorization_v0_1",
        "clean_closure": clean_receipt["combined_closure_status"],
        "operator_identity": "RiskAnalyze(D,K)=RuntimeClosure(O_ring;I_D)|Y_risk_D",
        "seven_cycle_owner_recovered": clean_recovered,
        "self_description_fixed_point": replay_fixed_point,
        "cycle_permutation_invariance": permutation_invariance,
        "essential_law_deletion_rejected": law_deletion_rejected,
        "failed_ancestor_rejected": failed_ancestor_rejected,
        "broken_theorem_ancestry_rejected": broken_ancestry_rejected,
        "universality_overclaim_rejected": overclaim_rejected,
        "runtime_phase_incompleteness_rejected": phase_incomplete_rejected,
        "universality_read": "domain-neutral instantiation interface; factual risks and completeness remain domain-bound",
        "promotion_state": "UNIVERSAL_RISK_ANALYSIS_RUNTIME_CLOSURE_SELF_DESCRIPTION_SEATED_WITH_BOUNDARY",
        "next_routes": clean_description["next_routes"],
    }
    CORE.write_json(run_root / "cycle_summary.json", summary)
    if not passed:
        raise RuntimeError("Cycle 0008 self-description controls did not all pass")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--spec", type=Path, default=DEFAULT_SPEC)
    parser.add_argument("--runs-root", type=Path, default=DEFAULT_RUNS_ROOT)
    parser.add_argument("--run-root", type=Path, default=DEFAULT_RUN_ROOT)
    arguments = parser.parse_args()
    try:
        summary = run(
            arguments.spec.resolve(), arguments.runs_root.resolve(), arguments.run_root.resolve()
        )
    except Exception as error:
        print(f"risk analysis Cycle 0008 failed: {error}", file=sys.stderr)
        return 1
    print(f"status: {summary['status']}")
    print(f"clean closure: {summary['clean_closure']}")
    print(f"seven-cycle owner recovered: {summary['seven_cycle_owner_recovered']}")
    print(f"self-description fixed point: {summary['self_description_fixed_point']}")
    print(f"universality overclaim rejected: {summary['universality_overclaim_rejected']}")
    print(f"artifacts: {arguments.run_root.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
