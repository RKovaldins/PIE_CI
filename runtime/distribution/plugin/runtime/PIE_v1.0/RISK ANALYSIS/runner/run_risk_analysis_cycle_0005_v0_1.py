from __future__ import annotations

import argparse
import copy
import importlib.util
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Any


LANE_ROOT = Path(__file__).resolve().parents[1]
BASE_RUNNER_PATH = LANE_ROOT / "runner" / "run_risk_analysis_cycle_0004_v0_1.py"
DEFAULT_PACK = (
    LANE_ROOT / "examples" / "controlled_access_service" / "conflicting_evidence_pack.json"
)
DEFAULT_LIKELIHOOD_REGISTRY = (
    LANE_ROOT
    / "examples"
    / "controlled_access_service"
    / "likelihood_adapter_registry.json"
)
DEFAULT_CONFLICT_REGISTRY = (
    LANE_ROOT
    / "examples"
    / "controlled_access_service"
    / "evidence_conflict_registry.json"
)
DEFAULT_RUN_ROOT = LANE_ROOT / "runs" / "cycle_0005"


def load_base_runner() -> Any:
    spec = importlib.util.spec_from_file_location("risk_analysis_cycle_0004_base", BASE_RUNNER_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load Cycle 0004 runner from {BASE_RUNNER_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


BASE = load_base_runner()
CORE = BASE.CORE


def validate_conflict_registry(registry: dict[str, Any], pack: dict[str, Any]) -> None:
    if registry.get("schema") != "pie-risk-evidence-conflict-registry-v0.1":
        raise ValueError("unsupported evidence conflict registry schema")
    if not registry.get("registry_id"):
        raise ValueError("conflict registry_id is required")
    if registry.get("domain_id") != pack["domain_binding"]["domain_id"]:
        raise ValueError("conflict registry domain_id does not match the risk pack")
    if registry.get("completeness_claim") != "DECLARED_CONFLICTS_ONLY":
        raise ValueError("conflict completeness must remain DECLARED_CONFLICTS_ONLY")
    if not registry.get("routes"):
        raise ValueError("at least one conflict route is required for the clean Cycle 0005 replay")
    route_ids: set[str] = set()
    conflict_ids: set[str] = set()
    for route in registry["routes"]:
        route_id = route.get("route_id")
        conflict_id = route.get("conflict_id")
        if not route_id or not conflict_id:
            raise ValueError("every conflict route requires route_id and conflict_id")
        if route_id in route_ids:
            raise ValueError(f"duplicate conflict route_id: {route_id}")
        if conflict_id in conflict_ids:
            raise ValueError(f"duplicate conflict_id: {conflict_id}")
        route_ids.add(route_id)
        conflict_ids.add(conflict_id)


def reject(route: dict[str, Any], code: str, read: str) -> dict[str, Any]:
    return {
        "route_id": route.get("route_id"),
        "conflict_id": route.get("conflict_id"),
        "invariant_id": route.get("invariant_id"),
        "resolution_kind": route.get("resolution_kind"),
        "state": "REJECTED",
        "residue_code": code,
        "read": read,
        "route_digest": CORE.canonical_digest(route),
    }


def assess_conflict_route(
    route: dict[str, Any],
    pack: dict[str, Any],
    evidence_catalog: dict[str, Any],
    risk_by_invariant: dict[str, list[dict[str, Any]]],
) -> dict[str, Any]:
    required = {
        "route_id",
        "conflict_id",
        "invariant_id",
        "resolution_kind",
        "conflict_evidence_ids",
        "adjudicator_evidence_id",
        "decision_rule",
        "scope",
        "provenance",
    }
    missing = sorted(required - route.keys())
    if missing:
        return reject(route, "conflict_route_fields_missing", f"missing fields: {missing}")
    if route["resolution_kind"] != "independent_adjudication":
        return reject(
            route,
            "conflict_resolution_route_unknown",
            "unknown reconciliation routes are rejected rather than inferred",
        )
    if route["decision_rule"] != "adjudicator_predicate_read":
        return reject(
            route,
            "conflict_decision_rule_unknown",
            "Cycle 0005 admits only the explicit adjudicator predicate read",
        )

    invariant_by_id = {
        invariant["invariant_id"]: invariant for invariant in pack["operational_invariants"]
    }
    invariant = invariant_by_id.get(route["invariant_id"])
    if invariant is None:
        return reject(route, "conflict_invariant_unknown", "parent invariant is not admitted")
    raw_states = {
        row["invariant_id"]: row["state"]
        for row in evidence_catalog["evidence_assessment"]["invariant_states"]
    }
    if raw_states.get(route["invariant_id"]) != "CONFLICTING_CURRENT_EVIDENCE":
        return reject(
            route,
            "raw_evidence_conflict_absent",
            "the claimed parent invariant is not in raw current conflict",
        )
    if route["scope"] != invariant["scope"]:
        return reject(route, "conflict_scope_mismatch", "route scope does not match invariant scope")

    assessment_by_id = {
        row["evidence_id"]: row for row in evidence_catalog["evidence_assessment"]["records"]
    }
    record_by_id = {record["evidence_id"]: record for record in pack["evidence_records"]}
    member_ids = route["conflict_evidence_ids"]
    if not isinstance(member_ids, list) or len(member_ids) < 2 or len(set(member_ids)) != len(member_ids):
        return reject(
            route,
            "conflict_member_set_invalid",
            "at least two unique conflict evidence ids are required",
        )
    members: list[dict[str, Any]] = []
    for evidence_id in member_ids:
        row = assessment_by_id.get(evidence_id)
        if row is None or row["state"] not in {"ADMITTED_HOLD", "ADMITTED_BREACH"}:
            return reject(
                route,
                "conflict_member_not_current_admitted",
                f"conflict member is not fresh admitted evidence: {evidence_id}",
            )
        if row["invariant_id"] != route["invariant_id"]:
            return reject(
                route,
                "conflict_member_invariant_mismatch",
                f"conflict member targets another invariant: {evidence_id}",
            )
        members.append(row)
    if {row["state"] for row in members} != {"ADMITTED_HOLD", "ADMITTED_BREACH"}:
        return reject(
            route,
            "conflict_members_do_not_demonstrate_disagreement",
            "named members must contain both hold and breach orientations",
        )

    adjudicator_id = route["adjudicator_evidence_id"]
    if adjudicator_id in member_ids:
        return reject(
            route,
            "adjudicator_not_independent",
            "a conflict member cannot adjudicate its own disagreement",
        )
    adjudicator = assessment_by_id.get(adjudicator_id)
    if adjudicator is None or adjudicator["state"] not in {"ADMITTED_HOLD", "ADMITTED_BREACH"}:
        return reject(
            route,
            "adjudicator_not_current_admitted",
            "adjudicator must be fresh admitted evidence",
        )
    if adjudicator["invariant_id"] != route["invariant_id"]:
        return reject(
            route,
            "adjudicator_invariant_mismatch",
            "adjudicator and conflict must target the same invariant",
        )

    member_source_ids = {
        record_by_id[evidence_id]["source"]["source_id"] for evidence_id in member_ids
    }
    adjudicator_source_id = record_by_id[adjudicator_id]["source"]["source_id"]
    if adjudicator_source_id in member_source_ids:
        return reject(
            route,
            "adjudicator_source_not_independent",
            "adjudicator source overlaps a conflict-member source",
        )

    provenance = route.get("provenance")
    if (
        not isinstance(provenance, dict)
        or not isinstance(provenance.get("source_ids"), list)
        or not provenance.get("source_ids")
        or not provenance.get("method_id")
        or not isinstance(provenance.get("assumptions"), list)
    ):
        return reject(
            route,
            "conflict_route_provenance_missing",
            "route source ids, method id, and assumptions are required",
        )

    target_risk_ids = sorted(
        risk["risk_id"] for risk in risk_by_invariant.get(route["invariant_id"], [])
    )
    resolution_state = (
        "SCOPED_RESOLVED_HOLD"
        if adjudicator["state"] == "ADMITTED_HOLD"
        else "SCOPED_RESOLVED_BREACH"
    )
    ancestry_edges = [
        f"evidence::{evidence_id}->conflict::{route['conflict_id']}"
        for evidence_id in sorted(member_ids)
    ]
    ancestry_edges.extend(
        [
            f"evidence::{adjudicator_id}->resolution::{route['route_id']}",
            f"conflict::{route['conflict_id']}->resolution::{route['route_id']}",
            *(
                f"resolution::{route['route_id']}->risk::{risk_id}"
                for risk_id in target_risk_ids
            ),
        ]
    )
    return {
        "route_id": route["route_id"],
        "conflict_id": route["conflict_id"],
        "invariant_id": route["invariant_id"],
        "resolution_kind": route["resolution_kind"],
        "state": "ADMITTED",
        "raw_state": "CONFLICTING_CURRENT_EVIDENCE",
        "resolution_state": resolution_state,
        "conflict_evidence_ids": sorted(member_ids),
        "adjudicator_evidence_id": adjudicator_id,
        "adjudicator_source_id": adjudicator_source_id,
        "member_source_ids": sorted(member_source_ids),
        "target_risk_ids": target_risk_ids,
        "route_digest": CORE.canonical_digest(route),
        "provenance": copy.deepcopy(provenance),
        "ancestry_edges": sorted(ancestry_edges),
        "read": "scoped independent adjudication added without erasing raw disagreement",
    }


def derive_conflict_catalog(
    pack: dict[str, Any],
    likelihood_registry: dict[str, Any],
    conflict_registry: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], dict[str, Any]]:
    structural, evidence_catalog, likelihood_catalog = BASE.derive_likelihood_catalog(
        pack, likelihood_registry
    )
    reconciled = copy.deepcopy(likelihood_catalog)
    reconciled["schema"] = "pie-derived-risk-catalog-v0.5"
    reconciled["theorem_id"] = (
        "recoverable_reconciliation_of_conflicting_operational_evidence_v0_1"
    )

    risk_by_invariant: dict[str, list[dict[str, Any]]] = {}
    for risk in reconciled["risks"]:
        risk_by_invariant.setdefault(risk["parent_invariant_id"], []).append(risk)
    assessments = [
        assess_conflict_route(route, pack, evidence_catalog, risk_by_invariant)
        for route in conflict_registry.get("routes", [])
    ]
    assessments.sort(key=lambda row: str(row.get("route_id")))
    admitted_by_invariant = {
        row["invariant_id"]: row for row in assessments if row["state"] == "ADMITTED"
    }
    raw_states = {
        row["invariant_id"]: row["state"]
        for row in evidence_catalog["evidence_assessment"]["invariant_states"]
    }

    final_states: list[dict[str, Any]] = []
    for invariant in pack["operational_invariants"]:
        invariant_id = invariant["invariant_id"]
        raw_state = raw_states[invariant_id]
        route = admitted_by_invariant.get(invariant_id)
        if route is not None:
            final_state = route["resolution_state"]
            route_id = route["route_id"]
        elif raw_state == "CONFLICTING_CURRENT_EVIDENCE":
            final_state = "UNRESOLVED_CONFLICT"
            route_id = None
        else:
            final_state = "NO_RECONCILIATION_REQUIRED"
            route_id = None
        final_states.append(
            {
                "invariant_id": invariant_id,
                "raw_state": raw_state,
                "final_state": final_state,
                "route_id": route_id,
            }
        )
    final_by_invariant = {row["invariant_id"]: row for row in final_states}
    for risk in reconciled["risks"]:
        risk["evidence_reconciliation"] = copy.deepcopy(
            final_by_invariant[risk["parent_invariant_id"]]
        )

    rejected = [row for row in assessments if row["state"] == "REJECTED"]
    raw_conflict_ids = sorted(
        invariant_id
        for invariant_id, state in raw_states.items()
        if state == "CONFLICTING_CURRENT_EVIDENCE"
    )
    for invariant_id in raw_conflict_ids:
        reconciled["residue"].append(
            {
                "code": "raw_evidence_conflict_preserved",
                "invariant_id": invariant_id,
                "read": "fresh admitted evidence contains both hold and breach orientations",
            }
        )
    for row in final_states:
        if row["final_state"] == "UNRESOLVED_CONFLICT":
            reconciled["residue"].append(
                {
                    "code": "evidence_conflict_unresolved",
                    "invariant_id": row["invariant_id"],
                    "read": "no admitted reconciliation route selects a scoped readout",
                }
            )
        elif row["final_state"].startswith("SCOPED_RESOLVED_"):
            reconciled["residue"].append(
                {
                    "code": "conflict_resolution_domain_bound",
                    "invariant_id": row["invariant_id"],
                    "read": "resolution is valid only under the declared route and independence assumptions",
                }
            )
    for row in rejected:
        reconciled["residue"].append(
            {
                "code": row["residue_code"],
                "route_id": row.get("route_id"),
                "read": row["read"],
            }
        )
    reconciled["evidence_reconciliation_layer"] = {
        "registry_id": conflict_registry.get("registry_id"),
        "registry_digest": CORE.canonical_digest(conflict_registry),
        "completeness_claim": conflict_registry.get("completeness_claim"),
        "raw_conflict_invariant_ids": raw_conflict_ids,
        "route_assessments": assessments,
        "invariant_states": sorted(final_states, key=lambda row: row["invariant_id"]),
    }
    return structural, evidence_catalog, likelihood_catalog, reconciled


def reconciliation_signature(catalog: dict[str, Any]) -> dict[str, Any]:
    layer = catalog["evidence_reconciliation_layer"]
    return {
        "route_assessments": sorted(
            (
                {
                    "route_id": row.get("route_id"),
                    "state": row["state"],
                    "residue_code": row.get("residue_code"),
                    "resolution_state": row.get("resolution_state"),
                    "conflict_evidence_ids": row.get("conflict_evidence_ids", []),
                    "adjudicator_evidence_id": row.get("adjudicator_evidence_id"),
                    "ancestry_edges": row.get("ancestry_edges", []),
                }
                for row in layer["route_assessments"]
            ),
            key=lambda row: str(row["route_id"]),
        ),
        "invariant_states": layer["invariant_states"],
    }


def validate_conflict_catalog(
    pack: dict[str, Any],
    structural: dict[str, Any],
    evidence_catalog: dict[str, Any],
    likelihood_catalog: dict[str, Any],
    reconciled: dict[str, Any],
    operator: type,
    control_name: str,
) -> dict[str, Any]:
    parent_receipt = BASE.validate_likelihood_catalog(
        pack,
        structural,
        evidence_catalog,
        likelihood_catalog,
        operator,
        f"{control_name}__likelihood_parent",
    )
    assessments = reconciled["evidence_reconciliation_layer"]["route_assessments"]
    rejected = [row for row in assessments if row["state"] == "REJECTED"]
    risk_identity_conserved = BASE.BASE.structural_signature(likelihood_catalog) == BASE.BASE.structural_signature(
        reconciled
    )
    evidence_identity_conserved = BASE.BASE.evidence_signature(likelihood_catalog) == BASE.BASE.evidence_signature(
        reconciled
    )
    likelihood_identity_conserved = BASE.likelihood_signature(likelihood_catalog) == BASE.likelihood_signature(
        reconciled
    )
    raw_evidence_digests_preserved = sorted(
        row["record_digest"] for row in evidence_catalog["evidence_assessment"]["records"]
    ) == sorted(
        row["record_digest"] for row in reconciled["evidence_assessment"]["records"]
    )
    parent_accepted = parent_receipt["combined_closure_status"] in {
        "ACCEPTED",
        "ACCEPTED_WITH_RESIDUE",
    }
    if (
        not parent_accepted
        or rejected
        or not risk_identity_conserved
        or not evidence_identity_conserved
        or not likelihood_identity_conserved
        or not raw_evidence_digests_preserved
    ):
        status = "REJECTED"
    else:
        status = "ACCEPTED_WITH_RESIDUE"

    final_states = reconciled["evidence_reconciliation_layer"]["invariant_states"]
    ancestry_edges = sorted(
        edge
        for row in assessments
        if row["state"] == "ADMITTED"
        for edge in row["ancestry_edges"]
    )
    residue_codes = sorted(
        {row["code"] for row in reconciled["residue"] if row.get("code")}
    )
    closure = operator.runtime_closure_cycle(
        state_signature=reconciled["evidence_reconciliation_layer"].get("registry_id") or "NO_ROUTE",
        descendants=[risk["risk_id"] for risk in reconciled["risks"]],
        lawful_route="raw_evidence_conflict_to_scoped_recoverable_reconciliation",
        same_operation_classes=sorted({row["final_state"] for row in final_states}),
        real_separators=sorted(
            {risk["consequence"]["end_state_id"] for risk in reconciled["risks"]}
        ),
        ancestry_edges=ancestry_edges,
        carried_residue=residue_codes,
        recovered_class=(
            f"evidence_conflict_readout({reconciled['catalog_id']})"
            if status != "REJECTED"
            else "UNRESOLVED"
        ),
        recovery_kind="independent_adjudication_with_raw_conflict_conservation",
        primitive_fiber_active=False,
        executable_state=(reconciled["catalog_id"] if status != "REJECTED" else "UNSEATED"),
        admitted_tools=("risk_evidence_conflict_registry_v0_1",) if status != "REJECTED" else (),
        next_routes=(
            (
                "expand_set_valued_and_multi_label_invariants",
                "seat_common_cause_feedback_and_control_routes",
                "expand_conflict_routes_beyond_independent_adjudication",
            )
            if status != "REJECTED"
            else ("repair_conflict_route_before_reseat",)
        ),
    )
    return {
        "schema": "pie-risk-evidence-conflict-validation-receipt-v0.1",
        "control_name": control_name,
        "combined_closure_status": status,
        "likelihood_parent_closure_status": parent_receipt["combined_closure_status"],
        "risk_identity_conserved": risk_identity_conserved,
        "evidence_identity_conserved": evidence_identity_conserved,
        "likelihood_identity_conserved": likelihood_identity_conserved,
        "raw_evidence_digests_preserved": raw_evidence_digests_preserved,
        "raw_conflict_count": len(reconciled["evidence_reconciliation_layer"]["raw_conflict_invariant_ids"]),
        "resolved_conflict_count": sum(
            row["final_state"].startswith("SCOPED_RESOLVED_") for row in final_states
        ),
        "unresolved_conflict_count": sum(
            row["final_state"] == "UNRESOLVED_CONFLICT" for row in final_states
        ),
        "rejected_route_count": len(rejected),
        "rejected_route_codes": sorted({row["residue_code"] for row in rejected}),
        "invariant_states": {
            row["invariant_id"]: {
                "raw_state": row["raw_state"],
                "final_state": row["final_state"],
            }
            for row in final_states
        },
        "parent_likelihood_receipt": parent_receipt,
        "runtime_cycle": asdict(closure),
    }


def run(
    pack_path: Path,
    likelihood_registry_path: Path,
    conflict_registry_path: Path,
    run_root: Path,
) -> dict[str, Any]:
    pack = CORE.read_json(pack_path)
    likelihood_registry = CORE.read_json(likelihood_registry_path)
    conflict_registry = CORE.read_json(conflict_registry_path)
    BASE.BASE.validate_v0_3_pack(pack)
    BASE.validate_registry(likelihood_registry, pack)
    validate_conflict_registry(conflict_registry, pack)
    operator = CORE.load_pie_operator()

    structural, evidence_catalog, likelihood_catalog, reconciled = derive_conflict_catalog(
        pack, likelihood_registry, conflict_registry
    )
    clean_receipt = validate_conflict_catalog(
        pack,
        structural,
        evidence_catalog,
        likelihood_catalog,
        reconciled,
        operator,
        "clean_independent_adjudication",
    )

    empty_registry = copy.deepcopy(conflict_registry)
    empty_registry["registry_id"] = "no_declared_conflict_route_control"
    empty_registry["routes"] = []
    e_structural, e_evidence, e_likelihood, unresolved_catalog = derive_conflict_catalog(
        pack, likelihood_registry, empty_registry
    )
    unresolved_receipt = validate_conflict_catalog(
        pack,
        e_structural,
        e_evidence,
        e_likelihood,
        unresolved_catalog,
        operator,
        "no_route_unresolved_control",
    )

    permuted_registry = copy.deepcopy(conflict_registry)
    permuted_registry["routes"][0]["conflict_evidence_ids"] = list(
        reversed(permuted_registry["routes"][0]["conflict_evidence_ids"])
    )
    _, _, _, permuted_catalog = derive_conflict_catalog(
        pack, likelihood_registry, permuted_registry
    )
    permutation_invariance = reconciliation_signature(reconciled) == reconciliation_signature(
        permuted_catalog
    )

    self_registry = copy.deepcopy(conflict_registry)
    self_registry["routes"][0]["adjudicator_evidence_id"] = (
        "authorization_observer_a_hold"
    )
    s_structural, s_evidence, s_likelihood, self_catalog = derive_conflict_catalog(
        pack, likelihood_registry, self_registry
    )
    self_receipt = validate_conflict_catalog(
        pack,
        s_structural,
        s_evidence,
        s_likelihood,
        self_catalog,
        operator,
        "member_as_adjudicator_negative_control",
    )

    one_sided_registry = copy.deepcopy(conflict_registry)
    one_sided_registry["routes"][0]["conflict_evidence_ids"] = [
        "authorization_observer_a_hold",
        "authorization_adjudicator_c_hold",
    ]
    one_sided_registry["routes"][0]["adjudicator_evidence_id"] = (
        "authorization_observer_b_breach"
    )
    o_structural, o_evidence, o_likelihood, one_sided_catalog = derive_conflict_catalog(
        pack, likelihood_registry, one_sided_registry
    )
    one_sided_receipt = validate_conflict_catalog(
        pack,
        o_structural,
        o_evidence,
        o_likelihood,
        one_sided_catalog,
        operator,
        "one_sided_members_negative_control",
    )

    unknown_registry = copy.deepcopy(conflict_registry)
    unknown_registry["routes"][0]["resolution_kind"] = "automatic_majority_vote"
    u_structural, u_evidence, u_likelihood, unknown_catalog = derive_conflict_catalog(
        pack, likelihood_registry, unknown_registry
    )
    unknown_receipt = validate_conflict_catalog(
        pack,
        u_structural,
        u_evidence,
        u_likelihood,
        unknown_catalog,
        operator,
        "unknown_conflict_route_negative_control",
    )

    authorization_state = clean_receipt["invariant_states"]["authorized_access_enabled"]
    clean_resolution = (
        authorization_state["raw_state"] == "CONFLICTING_CURRENT_EVIDENCE"
        and authorization_state["final_state"] == "SCOPED_RESOLVED_HOLD"
        and clean_receipt["resolved_conflict_count"] == 1
    )
    unresolved_default = (
        unresolved_receipt["combined_closure_status"] == "ACCEPTED_WITH_RESIDUE"
        and unresolved_receipt["unresolved_conflict_count"] == 1
        and unresolved_receipt["invariant_states"]["authorized_access_enabled"]["final_state"]
        == "UNRESOLVED_CONFLICT"
    )
    member_as_adjudicator_rejected = (
        self_receipt["combined_closure_status"] == "REJECTED"
        and "adjudicator_not_independent" in self_receipt["rejected_route_codes"]
        and self_receipt["likelihood_parent_closure_status"]
        in {"ACCEPTED", "ACCEPTED_WITH_RESIDUE"}
    )
    one_sided_rejected = (
        one_sided_receipt["combined_closure_status"] == "REJECTED"
        and "conflict_members_do_not_demonstrate_disagreement"
        in one_sided_receipt["rejected_route_codes"]
    )
    unknown_route_rejected = (
        unknown_receipt["combined_closure_status"] == "REJECTED"
        and "conflict_resolution_route_unknown" in unknown_receipt["rejected_route_codes"]
    )
    passed = all(
        [
            clean_receipt["combined_closure_status"]
            in {"ACCEPTED", "ACCEPTED_WITH_RESIDUE"},
            clean_receipt["risk_identity_conserved"],
            clean_receipt["evidence_identity_conserved"],
            clean_receipt["likelihood_identity_conserved"],
            clean_receipt["raw_evidence_digests_preserved"],
            clean_resolution,
            unresolved_default,
            permutation_invariance,
            member_as_adjudicator_rejected,
            one_sided_rejected,
            unknown_route_rejected,
        ]
    )

    CORE.write_json(run_root / "input" / "conflicting_evidence_pack.json", pack)
    CORE.write_json(run_root / "input" / "evidence_conflict_registry.json", conflict_registry)
    CORE.write_json(run_root / "clean" / "reconciled_risk_catalog.json", reconciled)
    CORE.write_json(run_root / "clean" / "validation_receipt.json", clean_receipt)
    CORE.write_json(run_root / "controls" / "unresolved_conflict_catalog.json", unresolved_catalog)
    CORE.write_json(run_root / "controls" / "unresolved_conflict_receipt.json", unresolved_receipt)
    CORE.write_json(run_root / "controls" / "permuted_member_catalog.json", permuted_catalog)
    CORE.write_json(run_root / "corrupted" / "member_as_adjudicator_catalog.json", self_catalog)
    CORE.write_json(run_root / "corrupted" / "member_as_adjudicator_receipt.json", self_receipt)
    CORE.write_json(run_root / "corrupted" / "one_sided_member_catalog.json", one_sided_catalog)
    CORE.write_json(run_root / "corrupted" / "one_sided_member_receipt.json", one_sided_receipt)
    CORE.write_json(run_root / "corrupted" / "unknown_route_catalog.json", unknown_catalog)
    CORE.write_json(run_root / "corrupted" / "unknown_route_receipt.json", unknown_receipt)

    summary = {
        "schema": "pie-risk-analysis-cycle-summary-v0.5",
        "cycle_id": "risk_analysis_cycle_0005",
        "status": "PASS" if passed else "FAIL",
        "theorem_id": "recoverable_reconciliation_of_conflicting_operational_evidence_v0_1",
        "parent_theorem_id": "likelihood_as_typed_non_erasing_calibration_family_v0_1",
        "clean_closure": clean_receipt["combined_closure_status"],
        "raw_conflict_preserved": authorization_state["raw_state"]
        == "CONFLICTING_CURRENT_EVIDENCE",
        "independent_adjudication_resolved": clean_resolution,
        "unresolved_without_route": unresolved_default,
        "risk_identity_conserved": clean_receipt["risk_identity_conserved"],
        "evidence_identity_conserved": clean_receipt["evidence_identity_conserved"],
        "likelihood_identity_conserved": clean_receipt["likelihood_identity_conserved"],
        "conflict_member_permutation_invariance": permutation_invariance,
        "member_as_adjudicator_rejected": member_as_adjudicator_rejected,
        "one_sided_members_rejected": one_sided_rejected,
        "unknown_resolution_route_rejected": unknown_route_rejected,
        "promotion_state": "CONFLICT_RECONCILIATION_SEATED_RAW_DISAGREEMENT_PRESERVED",
        "next_routes": [
            "expand_set_valued_and_multi_label_invariant_predicates",
            "seat_common_cause_feedback_and_control_routes",
            "expand_conflict_routes_beyond_independent_adjudication",
            "replay_likelihood_and_conflict_across_independent_domains",
        ],
    }
    CORE.write_json(run_root / "cycle_summary.json", summary)
    if not passed:
        raise RuntimeError("Cycle 0005 conflict reconciliation controls did not all pass")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pack", type=Path, default=DEFAULT_PACK)
    parser.add_argument(
        "--likelihood-registry", type=Path, default=DEFAULT_LIKELIHOOD_REGISTRY
    )
    parser.add_argument("--conflict-registry", type=Path, default=DEFAULT_CONFLICT_REGISTRY)
    parser.add_argument("--run-root", type=Path, default=DEFAULT_RUN_ROOT)
    arguments = parser.parse_args()
    try:
        summary = run(
            arguments.pack.resolve(),
            arguments.likelihood_registry.resolve(),
            arguments.conflict_registry.resolve(),
            arguments.run_root.resolve(),
        )
    except Exception as error:
        print(f"risk analysis Cycle 0005 failed: {error}", file=sys.stderr)
        return 1
    print(f"status: {summary['status']}")
    print(f"clean closure: {summary['clean_closure']}")
    print(f"raw conflict preserved: {summary['raw_conflict_preserved']}")
    print(f"independent adjudication resolved: {summary['independent_adjudication_resolved']}")
    print(f"unresolved without route: {summary['unresolved_without_route']}")
    print(f"member as adjudicator rejected: {summary['member_as_adjudicator_rejected']}")
    print(f"artifacts: {arguments.run_root.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
