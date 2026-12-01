from __future__ import annotations

import argparse
import copy
import importlib.util
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Any


LANE_ROOT = Path(__file__).resolve().parents[1]
BASE_RUNNER_PATH = LANE_ROOT / "runner" / "run_risk_analysis_cycle_0006_v0_1.py"
DEFAULT_PACK = (
    LANE_ROOT / "examples" / "controlled_access_service" / "conflicting_evidence_pack.json"
)
DEFAULT_LIKELIHOOD_REGISTRY = (
    LANE_ROOT / "examples" / "controlled_access_service" / "likelihood_adapter_registry.json"
)
DEFAULT_CONFLICT_REGISTRY = (
    LANE_ROOT / "examples" / "controlled_access_service" / "evidence_conflict_registry.json"
)
DEFAULT_COMMON_CAUSE_REGISTRY = (
    LANE_ROOT / "examples" / "controlled_access_service" / "common_cause_registry.json"
)
DEFAULT_RUN_ROOT = LANE_ROOT / "runs" / "cycle_0007"


def load_base_runner() -> Any:
    spec = importlib.util.spec_from_file_location(
        "risk_analysis_cycle_0006_base", BASE_RUNNER_PATH
    )
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load Cycle 0006 runner from {BASE_RUNNER_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


BASE = load_base_runner()
CORE = BASE.CORE
CYCLE5 = BASE.BASE


def require_provenance(value: Any) -> bool:
    return (
        isinstance(value, dict)
        and isinstance(value.get("source_ids"), list)
        and bool(value["source_ids"])
        and bool(value.get("method_id"))
        and isinstance(value.get("assumptions"), list)
    )


def unique_ids(rows: list[dict[str, Any]], key: str, label: str) -> None:
    values = [row.get(key) for row in rows]
    if any(not value for value in values):
        raise ValueError(f"every {label} requires {key}")
    if len(values) != len(set(values)):
        raise ValueError(f"duplicate {label} {key}")


def validate_common_cause_registry(
    registry: dict[str, Any], pack: dict[str, Any]
) -> None:
    errors: list[str] = []
    if registry.get("schema") != "pie-risk-common-cause-registry-v0.1":
        errors.append("unsupported common-cause registry schema")
    if not registry.get("registry_id"):
        errors.append("common-cause registry_id is required")
    if registry.get("domain_id") != pack["domain_binding"]["domain_id"]:
        errors.append("common-cause registry domain_id does not match the risk pack")
    if registry.get("completeness_claim") != "DECLARED_COMMON_CAUSES_ONLY":
        errors.append("completeness must remain DECLARED_COMMON_CAUSES_ONLY")
    try:
        unique_ids(registry.get("shared_dependencies", []), "dependency_id", "dependency")
        unique_ids(registry.get("controls", []), "control_id", "control")
        unique_ids(
            registry.get("control_independence_claims", []), "claim_id", "claim"
        )
        unique_ids(registry.get("causes", []), "cause_id", "cause")
    except ValueError as error:
        errors.append(str(error))
    if not registry.get("causes"):
        errors.append("the clean Cycle 0007 replay requires a declared common cause")
    for dependency in registry.get("shared_dependencies", []):
        if not dependency.get("kind") or not require_provenance(dependency.get("provenance")):
            errors.append(f"dependency {dependency.get('dependency_id')} lacks kind or provenance")
    for control in registry.get("controls", []):
        if control.get("effectiveness_state") != "UNSEATED":
            errors.append(
                f"control {control.get('control_id')} must not assert seated effectiveness"
            )
        if not require_provenance(control.get("provenance")):
            errors.append(f"control {control.get('control_id')} lacks provenance")
    for claim in registry.get("control_independence_claims", []):
        if claim.get("declared_state") not in {"INDEPENDENT", "NOT_INDEPENDENT"}:
            errors.append(f"claim {claim.get('claim_id')} has unsupported state")
        if not require_provenance(claim.get("provenance")):
            errors.append(f"claim {claim.get('claim_id')} lacks provenance")
    for cause in registry.get("causes", []):
        if not require_provenance(cause.get("provenance")):
            errors.append(f"cause {cause.get('cause_id')} lacks provenance")
    if errors:
        raise ValueError("; ".join(errors))


def rejected(row_id: Any, kind: str, code: str, read: str) -> dict[str, Any]:
    return {
        f"{kind}_id": row_id,
        "state": "REJECTED",
        "residue_code": code,
        "read": read,
    }


def canonical_control(control: dict[str, Any]) -> dict[str, Any]:
    value = copy.deepcopy(control)
    value["target_pressure_ids"] = sorted(set(value.get("target_pressure_ids", [])))
    value["dependency_ids"] = sorted(set(value.get("dependency_ids", [])))
    return value


def canonical_cause(cause: dict[str, Any]) -> dict[str, Any]:
    value = copy.deepcopy(cause)
    for key in (
        "descendant_pressure_ids",
        "affected_control_ids",
        "affected_evidence_source_ids",
        "shared_dependency_ids",
    ):
        value[key] = sorted(set(value.get(key, [])))
    return value


def assess_control(
    control: dict[str, Any], pressure_to_risks: dict[str, list[str]], dependency_ids: set[str]
) -> dict[str, Any]:
    control_id = control.get("control_id")
    pressures = control.get("target_pressure_ids")
    dependencies = control.get("dependency_ids")
    if not control_id or not isinstance(pressures, list) or not pressures:
        return rejected(control_id, "control", "control_contract_incomplete", "targets missing")
    if len(pressures) != len(set(pressures)):
        return rejected(control_id, "control", "control_targets_not_unique", "duplicate target")
    unknown_pressures = sorted(set(pressures) - pressure_to_risks.keys())
    if unknown_pressures:
        return rejected(
            control_id,
            "control",
            "control_target_pressure_unknown",
            f"unknown pressures: {unknown_pressures}",
        )
    if not isinstance(dependencies, list):
        return rejected(control_id, "control", "control_contract_incomplete", "dependencies missing")
    unknown_dependencies = sorted(set(dependencies) - dependency_ids)
    if unknown_dependencies:
        return rejected(
            control_id,
            "control",
            "control_dependency_unknown",
            f"unknown dependencies: {unknown_dependencies}",
        )
    if control.get("effectiveness_state") != "UNSEATED":
        return rejected(
            control_id,
            "control",
            "control_effectiveness_asserted_without_adapter",
            "Cycle 0007 maps control ancestry but does not establish effectiveness",
        )
    if not require_provenance(control.get("provenance")):
        return rejected(control_id, "control", "control_provenance_missing", "provenance incomplete")
    canonical = canonical_control(control)
    return {
        "control_id": control_id,
        "state": "ADMITTED",
        "target_pressure_ids": canonical["target_pressure_ids"],
        "target_risk_ids": sorted(
            risk_id for pressure in canonical["target_pressure_ids"] for risk_id in pressure_to_risks[pressure]
        ),
        "dependency_ids": canonical["dependency_ids"],
        "effectiveness_state": "UNSEATED",
        "control_digest": CORE.canonical_digest(canonical),
        "provenance": copy.deepcopy(control["provenance"]),
        "ancestry_edges": sorted(
            [f"dependency::{dependency}->control::{control_id}" for dependency in canonical["dependency_ids"]]
            + [f"control::{control_id}->pressure::{pressure}" for pressure in canonical["target_pressure_ids"]]
        ),
    }


def assess_independence_claim(
    claim: dict[str, Any], admitted_controls: dict[str, dict[str, Any]]
) -> dict[str, Any]:
    claim_id = claim.get("claim_id")
    control_ids = claim.get("control_ids")
    if not claim_id or not isinstance(control_ids, list) or len(set(control_ids)) < 2:
        return rejected(
            claim_id, "claim", "control_independence_claim_incomplete", "two distinct controls required"
        )
    unknown = sorted(set(control_ids) - admitted_controls.keys())
    if unknown:
        return rejected(
            claim_id,
            "claim",
            "control_independence_control_unknown",
            f"unknown or rejected controls: {unknown}",
        )
    if not require_provenance(claim.get("provenance")):
        return rejected(claim_id, "claim", "control_independence_provenance_missing", "provenance incomplete")
    dependency_sets = [set(admitted_controls[item]["dependency_ids"]) for item in control_ids]
    shared = sorted(set.intersection(*dependency_sets))
    declared = claim.get("declared_state")
    if declared == "INDEPENDENT" and shared:
        return rejected(
            claim_id,
            "claim",
            "control_independence_contradicted_by_shared_dependency",
            f"shared dependencies obstruct independence: {shared}",
        )
    if declared == "NOT_INDEPENDENT" and not shared:
        return rejected(
            claim_id,
            "claim",
            "control_nonindependence_claim_unwitnessed",
            "no shared declared dependency witnesses the claim",
        )
    if declared not in {"INDEPENDENT", "NOT_INDEPENDENT"}:
        return rejected(claim_id, "claim", "control_independence_state_unknown", "unknown state")
    return {
        "claim_id": claim_id,
        "state": "ADMITTED",
        "control_ids": sorted(control_ids),
        "declared_state": declared,
        "shared_dependency_ids": shared,
        "factorization_state": (
            "WITHHELD_SHARED_DEPENDENCY" if shared else "NOT_ESTABLISHED_BY_GRAPH_DISJOINTNESS_ALONE"
        ),
        "provenance": copy.deepcopy(claim["provenance"]),
    }


def assess_cause(
    cause: dict[str, Any],
    pressure_to_risks: dict[str, list[str]],
    admitted_controls: dict[str, dict[str, Any]],
    evidence_source_ids: set[str],
    dependency_ids: set[str],
) -> dict[str, Any]:
    cause_id = cause.get("cause_id")
    descendants = cause.get("descendant_pressure_ids")
    if not cause_id or not isinstance(descendants, list) or len(descendants) < 2:
        return rejected(
            cause_id,
            "cause",
            "common_cause_requires_multiple_descendants",
            "at least two descendant pressure declarations are required",
        )
    if len(descendants) != len(set(descendants)):
        return rejected(
            cause_id,
            "cause",
            "common_cause_descendants_not_unique",
            "repeating a descendant cannot construct a multi-descendant cause",
        )
    unknown_descendants = sorted(set(descendants) - pressure_to_risks.keys())
    if unknown_descendants:
        return rejected(
            cause_id,
            "cause",
            "common_cause_descendant_pressure_unknown",
            f"unknown pressure descendants: {unknown_descendants}",
        )
    control_ids = cause.get("affected_control_ids", [])
    unknown_controls = sorted(set(control_ids) - admitted_controls.keys())
    if unknown_controls:
        return rejected(
            cause_id,
            "cause",
            "common_cause_control_unknown",
            f"unknown or rejected controls: {unknown_controls}",
        )
    source_ids = cause.get("affected_evidence_source_ids", [])
    unknown_sources = sorted(set(source_ids) - evidence_source_ids)
    if unknown_sources:
        return rejected(
            cause_id,
            "cause",
            "common_cause_evidence_source_unknown",
            f"unknown evidence sources: {unknown_sources}",
        )
    shared_dependencies = cause.get("shared_dependency_ids", [])
    unknown_dependencies = sorted(set(shared_dependencies) - dependency_ids)
    if unknown_dependencies:
        return rejected(
            cause_id,
            "cause",
            "common_cause_dependency_unknown",
            f"unknown shared dependencies: {unknown_dependencies}",
        )
    for control_id in control_ids:
        if not set(admitted_controls[control_id]["dependency_ids"]) & set(shared_dependencies):
            return rejected(
                cause_id,
                "cause",
                "common_cause_control_not_linked_to_shared_dependency",
                f"control {control_id} lacks the cause's declared shared dependency",
            )
    if not isinstance(cause.get("activation_rule"), dict) or not cause["activation_rule"].get("kind"):
        return rejected(cause_id, "cause", "common_cause_activation_rule_missing", "activation rule absent")
    if not require_provenance(cause.get("provenance")):
        return rejected(cause_id, "cause", "common_cause_provenance_missing", "provenance incomplete")

    canonical = canonical_cause(cause)
    risk_ids = sorted(
        risk_id
        for pressure in canonical["descendant_pressure_ids"]
        for risk_id in pressure_to_risks[pressure]
    )
    ancestry_edges = []
    for pressure in canonical["descendant_pressure_ids"]:
        ancestry_edges.append(f"cause::{cause_id}->pressure::{pressure}")
        ancestry_edges.extend(
            f"pressure::{pressure}->risk::{risk_id}" for risk_id in pressure_to_risks[pressure]
        )
    ancestry_edges.extend(f"cause::{cause_id}->control::{item}" for item in canonical["affected_control_ids"])
    ancestry_edges.extend(
        f"cause::{cause_id}->evidence_source::{item}" for item in canonical["affected_evidence_source_ids"]
    )
    return {
        "cause_id": cause_id,
        "state": "ADMITTED",
        "cause_digest": CORE.canonical_digest(canonical),
        "descendant_pressure_ids": canonical["descendant_pressure_ids"],
        "descendant_risk_ids": risk_ids,
        "affected_control_ids": canonical["affected_control_ids"],
        "affected_evidence_source_ids": canonical["affected_evidence_source_ids"],
        "unaffected_evidence_source_ids": sorted(evidence_source_ids - set(source_ids)),
        "shared_dependency_ids": canonical["shared_dependency_ids"],
        "factorization_state": "WITHHELD_SHARED_ANCESTOR",
        "dependence_claim": "NOT_ESTABLISHED_BY_ANCESTRY_ALONE",
        "joint_likelihood": {
            "state": "UNSEATED_COMMON_CAUSE_JOINT_MODEL_REQUIRED",
            "prohibited_default": "product_of_marginal_likelihoods",
        },
        "provenance": copy.deepcopy(cause["provenance"]),
        "ancestry_edges": sorted(ancestry_edges),
    }


def derive_common_cause_catalog(
    pack: dict[str, Any],
    likelihood_registry: dict[str, Any],
    conflict_registry: dict[str, Any],
    common_cause_registry: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], dict[str, Any], dict[str, Any]]:
    structural, evidence_catalog, likelihood_catalog, reconciled = CYCLE5.derive_conflict_catalog(
        pack, likelihood_registry, conflict_registry
    )
    catalog = copy.deepcopy(reconciled)
    catalog["schema"] = "pie-derived-risk-catalog-v0.7"
    catalog["theorem_id"] = "common_cause_ancestry_and_obstruction_to_default_factorization_v0_1"

    pressure_to_risks: dict[str, list[str]] = {}
    for risk in catalog["risks"]:
        pressure_to_risks.setdefault(risk["pressure_id"], []).append(risk["risk_id"])
    for risk_ids in pressure_to_risks.values():
        risk_ids.sort()
    evidence_source_ids = {
        record["source"]["source_id"]
        for record in pack.get("evidence_records", [])
        if isinstance(record.get("source"), dict) and record["source"].get("source_id")
    }
    dependency_ids = {
        row.get("dependency_id") for row in common_cause_registry.get("shared_dependencies", [])
        if row.get("dependency_id")
    }
    controls = [
        assess_control(row, pressure_to_risks, dependency_ids)
        for row in common_cause_registry.get("controls", [])
    ]
    controls.sort(key=lambda row: str(row.get("control_id")))
    admitted_controls = {row["control_id"]: row for row in controls if row["state"] == "ADMITTED"}
    claims = [
        assess_independence_claim(row, admitted_controls)
        for row in common_cause_registry.get("control_independence_claims", [])
    ]
    claims.sort(key=lambda row: str(row.get("claim_id")))
    causes = [
        assess_cause(row, pressure_to_risks, admitted_controls, evidence_source_ids, dependency_ids)
        for row in common_cause_registry.get("causes", [])
    ]
    causes.sort(key=lambda row: str(row.get("cause_id")))

    admitted_causes = [row for row in causes if row["state"] == "ADMITTED"]
    cause_ids_by_risk: dict[str, list[str]] = {}
    for cause in admitted_causes:
        for risk_id in cause["descendant_risk_ids"]:
            cause_ids_by_risk.setdefault(risk_id, []).append(cause["cause_id"])
    for risk in catalog["risks"]:
        risk["common_cause_membership"] = sorted(cause_ids_by_risk.get(risk["risk_id"], []))

    dependency_rows = []
    for row in common_cause_registry.get("shared_dependencies", []):
        canonical = copy.deepcopy(row)
        dependency_rows.append(
            {
                "dependency_id": row.get("dependency_id"),
                "kind": row.get("kind"),
                "dependency_digest": CORE.canonical_digest(canonical),
                "provenance": copy.deepcopy(row.get("provenance")),
            }
        )
    dependency_rows.sort(key=lambda row: str(row.get("dependency_id")))
    catalog["common_cause_layer"] = {
        "registry_id": common_cause_registry.get("registry_id"),
        "registry_digest": CORE.canonical_digest(common_cause_registry),
        "completeness_claim": common_cause_registry.get("completeness_claim"),
        "shared_dependencies": dependency_rows,
        "control_assessments": controls,
        "control_independence_assessments": claims,
        "cause_assessments": causes,
        "global_factorization_state": (
            "WITHHELD_FOR_DECLARED_COMMON_CAUSE_BUNDLES" if admitted_causes else "NO_DECLARED_COMMON_CAUSE_BUNDLE"
        ),
    }
    for cause in admitted_causes:
        catalog["residue"].extend(
            [
                {
                    "code": "independence_debt_shared_ancestor",
                    "cause_id": cause["cause_id"],
                    "read": "shared ancestry blocks default factorization but does not alone prove dependence",
                },
                {
                    "code": "joint_likelihood_unseated_common_cause",
                    "cause_id": cause["cause_id"],
                },
                {
                    "code": "observation_blindness_common_cause",
                    "cause_id": cause["cause_id"],
                    "affected_evidence_source_ids": cause["affected_evidence_source_ids"],
                },
            ]
        )
    for control in controls:
        if control["state"] == "ADMITTED":
            catalog["residue"].append(
                {"code": "control_effectiveness_unseated", "control_id": control["control_id"]}
            )
    for row in controls + claims + causes:
        if row["state"] == "REJECTED":
            catalog["residue"].append(
                {
                    "code": row["residue_code"],
                    "read": row["read"],
                    "object_id": row.get("control_id") or row.get("claim_id") or row.get("cause_id"),
                }
            )
    return structural, evidence_catalog, likelihood_catalog, reconciled, catalog


def common_cause_signature(catalog: dict[str, Any]) -> dict[str, Any]:
    layer = catalog["common_cause_layer"]
    return {
        "controls": [
            {
                "control_id": row.get("control_id"),
                "state": row["state"],
                "target_pressure_ids": row.get("target_pressure_ids", []),
                "target_risk_ids": row.get("target_risk_ids", []),
                "dependency_ids": row.get("dependency_ids", []),
                "effectiveness_state": row.get("effectiveness_state"),
                "residue_code": row.get("residue_code"),
            }
            for row in layer["control_assessments"]
        ],
        "claims": [
            {
                "claim_id": row.get("claim_id"),
                "state": row["state"],
                "control_ids": row.get("control_ids", []),
                "declared_state": row.get("declared_state"),
                "shared_dependency_ids": row.get("shared_dependency_ids", []),
                "factorization_state": row.get("factorization_state"),
                "residue_code": row.get("residue_code"),
            }
            for row in layer["control_independence_assessments"]
        ],
        "causes": [
            {
                "cause_id": row.get("cause_id"),
                "state": row["state"],
                "descendant_pressure_ids": row.get("descendant_pressure_ids", []),
                "descendant_risk_ids": row.get("descendant_risk_ids", []),
                "affected_control_ids": row.get("affected_control_ids", []),
                "affected_evidence_source_ids": row.get("affected_evidence_source_ids", []),
                "unaffected_evidence_source_ids": row.get("unaffected_evidence_source_ids", []),
                "shared_dependency_ids": row.get("shared_dependency_ids", []),
                "factorization_state": row.get("factorization_state"),
                "dependence_claim": row.get("dependence_claim"),
                "joint_likelihood": row.get("joint_likelihood"),
                "residue_code": row.get("residue_code"),
            }
            for row in layer["cause_assessments"]
        ],
    }


def validate_common_cause_catalog(
    pack: dict[str, Any],
    structural: dict[str, Any],
    evidence_catalog: dict[str, Any],
    likelihood_catalog: dict[str, Any],
    reconciled: dict[str, Any],
    catalog: dict[str, Any],
    operator: type,
    control_name: str,
) -> dict[str, Any]:
    parent_receipt = CYCLE5.validate_conflict_catalog(
        pack,
        structural,
        evidence_catalog,
        likelihood_catalog,
        reconciled,
        operator,
        f"{control_name}__conflict_parent",
    )
    layer = catalog["common_cause_layer"]
    all_assessments = (
        layer["control_assessments"]
        + layer["control_independence_assessments"]
        + layer["cause_assessments"]
    )
    rejected_rows = [row for row in all_assessments if row["state"] == "REJECTED"]
    risk_identity_conserved = BASE.structural_signature(reconciled) == BASE.structural_signature(catalog)
    evidence_identity_conserved = BASE.evidence_signature(reconciled) == BASE.evidence_signature(catalog)
    likelihood_identity_conserved = CYCLE5.BASE.likelihood_signature(reconciled) == CYCLE5.BASE.likelihood_signature(catalog)
    reconciliation_identity_conserved = CYCLE5.reconciliation_signature(reconciled) == CYCLE5.reconciliation_signature(catalog)
    parent_accepted = parent_receipt["combined_closure_status"] in {"ACCEPTED", "ACCEPTED_WITH_RESIDUE"}
    status = (
        "ACCEPTED_WITH_RESIDUE"
        if parent_accepted
        and not rejected_rows
        and risk_identity_conserved
        and evidence_identity_conserved
        and likelihood_identity_conserved
        and reconciliation_identity_conserved
        else "REJECTED"
    )
    admitted_causes = [row for row in layer["cause_assessments"] if row["state"] == "ADMITTED"]
    ancestry_edges = sorted(
        edge
        for row in all_assessments
        if row["state"] == "ADMITTED"
        for edge in row.get("ancestry_edges", [])
    )
    residue_codes = sorted({row["code"] for row in catalog["residue"] if row.get("code")})
    closure = operator.runtime_closure_cycle(
        state_signature=layer.get("registry_id") or "NO_COMMON_CAUSE_REGISTRY",
        descendants=[risk["risk_id"] for risk in catalog["risks"]],
        lawful_route="declared_shared_ancestor_to_recoverable_common_cause_bundle",
        same_operation_classes=sorted({row.get("factorization_state") for row in admitted_causes}),
        real_separators=sorted({risk["consequence"]["end_state_id"] for risk in catalog["risks"]}),
        ancestry_edges=ancestry_edges,
        carried_residue=residue_codes,
        recovered_class=(f"common_cause_bundle({catalog['catalog_id']})" if status != "REJECTED" else "UNRESOLVED"),
        recovery_kind="shared_ancestry_with_non_erasing_descendant_conservation",
        primitive_fiber_active=False,
        executable_state=(catalog["catalog_id"] if status != "REJECTED" else "UNSEATED"),
        admitted_tools=(("risk_common_cause_registry_v0_1",) if status != "REJECTED" else ()),
        next_routes=(
            (
                "seat_feedback_cycle_routes",
                "seat_control_effectiveness_and_recovery_routes",
                "seat_common_cause_joint_likelihood_adapter",
                "replay_common_cause_across_domains",
            )
            if status != "REJECTED"
            else ("repair_common_cause_registry_before_reseat",)
        ),
    )
    return {
        "schema": "pie-risk-common-cause-validation-receipt-v0.1",
        "control_name": control_name,
        "combined_closure_status": status,
        "conflict_parent_closure_status": parent_receipt["combined_closure_status"],
        "risk_identity_conserved": risk_identity_conserved,
        "evidence_identity_conserved": evidence_identity_conserved,
        "likelihood_identity_conserved": likelihood_identity_conserved,
        "reconciliation_identity_conserved": reconciliation_identity_conserved,
        "common_cause_bundle_count": len(admitted_causes),
        "descendant_risk_count": len({risk_id for cause in admitted_causes for risk_id in cause["descendant_risk_ids"]}),
        "factorization_withheld_count": sum(row["factorization_state"] == "WITHHELD_SHARED_ANCESTOR" for row in admitted_causes),
        "unseated_joint_likelihood_count": sum(row["joint_likelihood"]["state"] == "UNSEATED_COMMON_CAUSE_JOINT_MODEL_REQUIRED" for row in admitted_causes),
        "rejected_assessment_count": len(rejected_rows),
        "rejected_assessment_codes": sorted({row["residue_code"] for row in rejected_rows}),
        "parent_conflict_receipt": parent_receipt,
        "runtime_cycle": asdict(closure),
    }


def build(
    pack: dict[str, Any],
    likelihood_registry: dict[str, Any],
    conflict_registry: dict[str, Any],
    common_registry: dict[str, Any],
    operator: type,
    control_name: str,
) -> tuple[dict[str, Any], dict[str, Any]]:
    structural, evidence, likelihood, reconciled, catalog = derive_common_cause_catalog(
        pack, likelihood_registry, conflict_registry, common_registry
    )
    receipt = validate_common_cause_catalog(
        pack, structural, evidence, likelihood, reconciled, catalog, operator, control_name
    )
    return catalog, receipt


def run(
    pack_path: Path,
    likelihood_registry_path: Path,
    conflict_registry_path: Path,
    common_cause_registry_path: Path,
    run_root: Path,
) -> dict[str, Any]:
    pack = CORE.read_json(pack_path)
    likelihood_registry = CORE.read_json(likelihood_registry_path)
    conflict_registry = CORE.read_json(conflict_registry_path)
    common_registry = CORE.read_json(common_cause_registry_path)
    CYCLE5.BASE.BASE.validate_v0_3_pack(pack)
    CYCLE5.BASE.validate_registry(likelihood_registry, pack)
    CYCLE5.validate_conflict_registry(conflict_registry, pack)
    validate_common_cause_registry(common_registry, pack)
    operator = CORE.load_pie_operator()

    clean_catalog, clean_receipt = build(
        pack, likelihood_registry, conflict_registry, common_registry, operator, "clean_common_cause"
    )
    clean_cause = next(
        row for row in clean_catalog["common_cause_layer"]["cause_assessments"] if row["state"] == "ADMITTED"
    )
    clean_claim = next(
        row
        for row in clean_catalog["common_cause_layer"]["control_independence_assessments"]
        if row["state"] == "ADMITTED"
    )

    deleted_registry = copy.deepcopy(common_registry)
    deleted_registry["registry_id"] = "common_cause_deleted_control"
    deleted_registry["causes"] = []
    deleted_catalog, deleted_receipt = build(
        pack, likelihood_registry, conflict_registry, deleted_registry, operator, "cause_deleted_non_erasure_control"
    )

    permuted_registry = copy.deepcopy(common_registry)
    cause = permuted_registry["causes"][0]
    for key in ("descendant_pressure_ids", "affected_control_ids", "affected_evidence_source_ids"):
        cause[key] = list(reversed(cause[key]))
    permuted_catalog, permuted_receipt = build(
        pack, likelihood_registry, conflict_registry, permuted_registry, operator, "common_cause_permutation_control"
    )

    unknown_registry = copy.deepcopy(common_registry)
    unknown_registry["causes"][0]["descendant_pressure_ids"][1] = "unknown_pressure"
    unknown_catalog, unknown_receipt = build(
        pack, likelihood_registry, conflict_registry, unknown_registry, operator, "unknown_descendant_negative_control"
    )

    duplicate_registry = copy.deepcopy(common_registry)
    duplicate_registry["causes"][0]["descendant_pressure_ids"] = [
        "authorization_route_revocation", "authorization_route_revocation"
    ]
    duplicate_catalog, duplicate_receipt = build(
        pack, likelihood_registry, conflict_registry, duplicate_registry, operator, "duplicate_descendant_negative_control"
    )

    false_independence_registry = copy.deepcopy(common_registry)
    false_independence_registry["control_independence_claims"][0]["declared_state"] = "INDEPENDENT"
    false_independence_catalog, false_independence_receipt = build(
        pack,
        likelihood_registry,
        conflict_registry,
        false_independence_registry,
        operator,
        "false_control_independence_negative_control",
    )

    clean_common_cause = (
        clean_receipt["combined_closure_status"] == "ACCEPTED_WITH_RESIDUE"
        and clean_receipt["common_cause_bundle_count"] == 1
        and clean_receipt["descendant_risk_count"] == 2
        and clean_cause["factorization_state"] == "WITHHELD_SHARED_ANCESTOR"
        and clean_cause["dependence_claim"] == "NOT_ESTABLISHED_BY_ANCESTRY_ALONE"
        and clean_cause["joint_likelihood"]["state"] == "UNSEATED_COMMON_CAUSE_JOINT_MODEL_REQUIRED"
    )
    shared_controls_nonindependent = (
        clean_claim["declared_state"] == "NOT_INDEPENDENT"
        and clean_claim["shared_dependency_ids"] == ["shared_control_plane"]
        and clean_claim["factorization_state"] == "WITHHELD_SHARED_DEPENDENCY"
    )
    independent_source_preserved = (
        "independent_access_adjudicator_c" in clean_cause["unaffected_evidence_source_ids"]
        and clean_receipt["evidence_identity_conserved"]
    )
    deletion_non_erasing = (
        deleted_receipt["common_cause_bundle_count"] == 0
        and BASE.structural_signature(clean_catalog) == BASE.structural_signature(deleted_catalog)
        and CYCLE5.reconciliation_signature(clean_catalog) == CYCLE5.reconciliation_signature(deleted_catalog)
    )
    permutation_invariance = (
        permuted_receipt["combined_closure_status"] == "ACCEPTED_WITH_RESIDUE"
        and common_cause_signature(clean_catalog) == common_cause_signature(permuted_catalog)
    )
    unknown_rejected = (
        unknown_receipt["combined_closure_status"] == "REJECTED"
        and "common_cause_descendant_pressure_unknown" in unknown_receipt["rejected_assessment_codes"]
        and unknown_receipt["conflict_parent_closure_status"] in {"ACCEPTED", "ACCEPTED_WITH_RESIDUE"}
    )
    duplicate_rejected = (
        duplicate_receipt["combined_closure_status"] == "REJECTED"
        and "common_cause_descendants_not_unique" in duplicate_receipt["rejected_assessment_codes"]
    )
    false_independence_rejected = (
        false_independence_receipt["combined_closure_status"] == "REJECTED"
        and "control_independence_contradicted_by_shared_dependency"
        in false_independence_receipt["rejected_assessment_codes"]
    )
    passed = all(
        [
            clean_common_cause,
            shared_controls_nonindependent,
            independent_source_preserved,
            deletion_non_erasing,
            permutation_invariance,
            unknown_rejected,
            duplicate_rejected,
            false_independence_rejected,
            clean_receipt["risk_identity_conserved"],
            clean_receipt["likelihood_identity_conserved"],
            clean_receipt["reconciliation_identity_conserved"],
        ]
    )

    CORE.write_json(run_root / "input" / "conflicting_evidence_pack.json", pack)
    CORE.write_json(run_root / "input" / "likelihood_adapter_registry.json", likelihood_registry)
    CORE.write_json(run_root / "input" / "evidence_conflict_registry.json", conflict_registry)
    CORE.write_json(run_root / "input" / "common_cause_registry.json", common_registry)
    CORE.write_json(run_root / "clean" / "common_cause_risk_catalog.json", clean_catalog)
    CORE.write_json(run_root / "clean" / "validation_receipt.json", clean_receipt)
    CORE.write_json(run_root / "controls" / "cause_deleted_catalog.json", deleted_catalog)
    CORE.write_json(run_root / "controls" / "cause_deleted_receipt.json", deleted_receipt)
    CORE.write_json(run_root / "controls" / "permuted_catalog.json", permuted_catalog)
    CORE.write_json(run_root / "controls" / "permuted_receipt.json", permuted_receipt)
    CORE.write_json(run_root / "corrupted" / "unknown_descendant_catalog.json", unknown_catalog)
    CORE.write_json(run_root / "corrupted" / "unknown_descendant_receipt.json", unknown_receipt)
    CORE.write_json(run_root / "corrupted" / "duplicate_descendant_catalog.json", duplicate_catalog)
    CORE.write_json(run_root / "corrupted" / "duplicate_descendant_receipt.json", duplicate_receipt)
    CORE.write_json(run_root / "corrupted" / "false_independence_catalog.json", false_independence_catalog)
    CORE.write_json(run_root / "corrupted" / "false_independence_receipt.json", false_independence_receipt)

    summary = {
        "schema": "pie-risk-analysis-cycle-summary-v0.7",
        "cycle_id": "risk_analysis_cycle_0007",
        "status": "PASS" if passed else "FAIL",
        "theorem_id": "common_cause_ancestry_and_obstruction_to_default_factorization_v0_1",
        "parent_theorem_id": "finite_set_operational_invariants_and_witnessed_risk_boundaries_v0_1",
        "clean_closure": clean_receipt["combined_closure_status"],
        "common_cause_bundle_seated": clean_common_cause,
        "default_factorization_withheld": clean_cause["factorization_state"] == "WITHHELD_SHARED_ANCESTOR",
        "dependence_not_overclaimed": clean_cause["dependence_claim"] == "NOT_ESTABLISHED_BY_ANCESTRY_ALONE",
        "joint_likelihood_unseated": clean_cause["joint_likelihood"]["state"] == "UNSEATED_COMMON_CAUSE_JOINT_MODEL_REQUIRED",
        "shared_controls_nonindependent": shared_controls_nonindependent,
        "independent_evidence_source_preserved": independent_source_preserved,
        "cause_deletion_non_erasing": deletion_non_erasing,
        "common_cause_permutation_invariance": permutation_invariance,
        "unknown_descendant_rejected": unknown_rejected,
        "duplicate_descendant_rejected": duplicate_rejected,
        "false_control_independence_rejected": false_independence_rejected,
        "promotion_state": "COMMON_CAUSE_ANCESTRY_SEATED_FACTORIZATION_WITHHELD",
        "next_routes": [
            "seat_feedback_cycle_routes",
            "seat_control_effectiveness_and_recovery_routes",
            "seat_common_cause_joint_likelihood_adapter",
            "replay_common_cause_across_domains",
        ],
    }
    CORE.write_json(run_root / "cycle_summary.json", summary)
    if not passed:
        raise RuntimeError("Cycle 0007 common-cause controls did not all pass")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pack", type=Path, default=DEFAULT_PACK)
    parser.add_argument("--likelihood-registry", type=Path, default=DEFAULT_LIKELIHOOD_REGISTRY)
    parser.add_argument("--conflict-registry", type=Path, default=DEFAULT_CONFLICT_REGISTRY)
    parser.add_argument("--common-cause-registry", type=Path, default=DEFAULT_COMMON_CAUSE_REGISTRY)
    parser.add_argument("--run-root", type=Path, default=DEFAULT_RUN_ROOT)
    arguments = parser.parse_args()
    try:
        summary = run(
            arguments.pack.resolve(),
            arguments.likelihood_registry.resolve(),
            arguments.conflict_registry.resolve(),
            arguments.common_cause_registry.resolve(),
            arguments.run_root.resolve(),
        )
    except Exception as error:
        print(f"risk analysis Cycle 0007 failed: {error}", file=sys.stderr)
        return 1
    print(f"status: {summary['status']}")
    print(f"clean closure: {summary['clean_closure']}")
    print(f"common cause bundle seated: {summary['common_cause_bundle_seated']}")
    print(f"default factorization withheld: {summary['default_factorization_withheld']}")
    print(f"false control independence rejected: {summary['false_control_independence_rejected']}")
    print(f"artifacts: {arguments.run_root.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
