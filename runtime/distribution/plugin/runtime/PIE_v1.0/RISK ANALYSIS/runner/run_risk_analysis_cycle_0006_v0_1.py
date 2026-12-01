from __future__ import annotations

import argparse
import copy
import importlib.util
import sys
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Any


LANE_ROOT = Path(__file__).resolve().parents[1]
BASE_RUNNER_PATH = LANE_ROOT / "runner" / "run_risk_analysis_cycle_0005_v0_1.py"
DEFAULT_INPUT = LANE_ROOT / "examples" / "multi_label_service" / "invariant_pack.json"
SCALAR_REPLAY_INPUT = (
    LANE_ROOT / "examples" / "controlled_access_service" / "invariant_pack.json"
)
DEFAULT_RUN_ROOT = LANE_ROOT / "runs" / "cycle_0006"

SET_COMPLEMENT = {
    "contains_all": "missing_any",
    "contains_any": "disjoint_from",
    "subset_of": "contains_outside",
}


def load_base_runner() -> Any:
    spec = importlib.util.spec_from_file_location("risk_analysis_cycle_0005_base", BASE_RUNNER_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load Cycle 0005 runner from {BASE_RUNNER_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


BASE = load_base_runner()
CORE = BASE.CORE
CYCLE3 = BASE.BASE.BASE
CYCLE2 = CYCLE3.BASE


def parse_timestamp(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("timestamp must include a timezone")
    return parsed


def canonical_invariant(invariant: dict[str, Any]) -> dict[str, Any]:
    canonical = copy.deepcopy(invariant)
    if "predicate" in canonical:
        canonical["predicate"]["target_labels"] = sorted(
            set(canonical["predicate"]["target_labels"])
        )
    return canonical


def protected_predicate(invariant: dict[str, Any]) -> dict[str, Any]:
    if "predicate" not in invariant:
        return {
            "metric": invariant["metric"],
            "comparator": invariant["comparator"],
            "threshold": invariant["threshold"],
            "unit": invariant["unit"],
        }
    predicate = invariant["predicate"]
    return {
        "kind": "finite_set_relation",
        "metric": invariant["metric"],
        "value_type": "set[string]",
        "operator": predicate["operator"],
        "target_labels": sorted(predicate["target_labels"]),
        "unit": invariant["unit"],
    }


def violation_predicate(invariant: dict[str, Any]) -> dict[str, Any]:
    protected = protected_predicate(invariant)
    if "predicate" not in invariant:
        protected["comparator"] = CORE.COMPLEMENT[invariant["comparator"]]
        return protected
    protected["operator"] = SET_COMPLEMENT[invariant["predicate"]["operator"]]
    return protected


def validate_pack(pack: dict[str, Any]) -> None:
    errors: list[str] = []
    if pack.get("schema") != "pie-risk-operational-invariant-pack-v0.6":
        errors.append("Cycle 0006 requires pie-risk-operational-invariant-pack-v0.6")
    if not pack.get("pack_id"):
        errors.append("pack_id is required")
    domain = pack.get("domain_binding", {})
    if not domain.get("domain_id") or not domain.get("domain_label"):
        errors.append("domain_binding requires domain_id and domain_label")
    invariants = pack.get("operational_invariants", [])
    if not invariants:
        errors.append("at least one operational invariant is required")
    invariant_ids: set[str] = set()
    for invariant in invariants:
        common = {
            "invariant_id",
            "statement",
            "scope",
            "metric",
            "unit",
            "horizon",
            "consequence",
            "observables",
        }
        missing = sorted(common - invariant.keys())
        if missing:
            errors.append(f"invariant missing fields: {missing}")
            continue
        invariant_id = invariant["invariant_id"]
        if invariant_id in invariant_ids:
            errors.append(f"duplicate invariant_id: {invariant_id}")
        invariant_ids.add(invariant_id)
        has_scalar = "comparator" in invariant or "threshold" in invariant
        has_set = "predicate" in invariant
        if has_scalar == has_set:
            errors.append(f"invariant {invariant_id} requires exactly one predicate form")
        elif has_scalar:
            if "comparator" not in invariant or "threshold" not in invariant:
                errors.append(f"scalar invariant {invariant_id} requires comparator and threshold")
            elif invariant["comparator"] not in CORE.COMPLEMENT:
                errors.append(f"unsupported scalar comparator: {invariant['comparator']}")
        else:
            predicate = invariant["predicate"]
            labels = predicate.get("target_labels")
            if predicate.get("value_type") != "set[string]":
                errors.append(f"set invariant {invariant_id} requires set[string]")
            if predicate.get("operator") not in SET_COMPLEMENT:
                errors.append(f"set invariant {invariant_id} has unsupported operator")
            if (
                not isinstance(labels, list)
                or not labels
                or any(not isinstance(label, str) for label in labels)
                or len(labels) != len(set(labels))
            ):
                errors.append(f"set invariant {invariant_id} requires unique string target labels")
        if not invariant.get("observables"):
            errors.append(f"invariant {invariant_id} has no observables")
    if not pack.get("admitted_pressures"):
        errors.append("at least one admitted pressure is required")
    pressure_ids: set[str] = set()
    for pressure in pack.get("admitted_pressures", []):
        pressure_id = pressure.get("pressure_id")
        if not pressure_id or not pressure.get("kind") or not pressure.get("target_metric"):
            errors.append("pressure requires pressure_id, kind, and target_metric")
            continue
        if pressure_id in pressure_ids:
            errors.append(f"duplicate pressure_id: {pressure_id}")
        pressure_ids.add(pressure_id)
        for invariant_id in pressure.get("affected_invariants", []):
            if invariant_id not in invariant_ids:
                errors.append(f"pressure {pressure_id} references unknown invariant {invariant_id}")
    contract = pack.get("evidence_contract", {})
    try:
        parse_timestamp(contract["assessment_time"])
    except (KeyError, TypeError, ValueError):
        errors.append("evidence_contract requires a timezone-bearing assessment_time")
    max_age = contract.get("default_max_age_seconds")
    if not isinstance(max_age, int) or isinstance(max_age, bool) or max_age < 0:
        errors.append("default_max_age_seconds must be a nonnegative integer")
    if errors:
        raise ValueError("; ".join(errors))


def make_risk(
    invariant: dict[str, Any],
    pressure_id: str,
    pressure_kind: str,
    risk_id: str,
    route_type: str,
    categories: list[dict[str, Any]],
    likelihood_models: list[dict[str, Any]],
) -> tuple[dict[str, Any], str]:
    pseudo_pressure = {
        "pressure_id": pressure_id,
        "kind": pressure_kind,
        "target_metric": invariant["metric"],
        "affected_invariants": [invariant["invariant_id"]],
    }
    category_id, category_route = CORE.category_for(invariant, pseudo_pressure, categories)
    canonical_parent = canonical_invariant(invariant)
    likelihood = CORE.likelihood_for(pressure_id, likelihood_models)
    residue: list[str] = []
    if category_route != "explicit_rule":
        residue.append("category_auto_derived")
    if likelihood["state"] == "UNSEATED":
        residue.append("likelihood_unseated")
    return (
        {
            "risk_id": risk_id,
            "risk_kind": "operational_invariant_boundary_violation",
            "route_type": route_type,
            "parent_invariant_id": invariant["invariant_id"],
            "parent_invariant_digest": CORE.canonical_digest(canonical_parent),
            "pressure_id": pressure_id,
            "pressure_kind": pressure_kind,
            "protected_predicate": protected_predicate(canonical_parent),
            "violation_predicate": violation_predicate(canonical_parent),
            "horizon": invariant["horizon"],
            "consequence": invariant["consequence"],
            "observables": invariant["observables"],
            "category": {"category_id": category_id, "derivation_route": category_route},
            "likelihood": likelihood,
            "ancestry_edge": f"{invariant['invariant_id']}->{risk_id}",
            "residue": residue,
        },
        category_route,
    )


def derive_catalog(pack: dict[str, Any]) -> dict[str, Any]:
    categories = pack.get("risk_categories", [])
    likelihood_models = pack.get("likelihood_models", [])
    invariant_by_id = {
        invariant["invariant_id"]: invariant for invariant in pack["operational_invariants"]
    }
    risks: list[dict[str, Any]] = []
    residue: list[dict[str, Any]] = []
    route_inventory = {"direct": 0, "dependency": 0, "compound": 0, "explicit_seed": 0}

    for invariant in pack["operational_invariants"]:
        for pressure in pack.get("admitted_pressures", []):
            if not (
                invariant["invariant_id"] in pressure.get("affected_invariants", [])
                or invariant["metric"] == pressure["target_metric"]
            ):
                continue
            risk_id = f"risk__{invariant['invariant_id']}__{pressure['pressure_id']}"
            risk, category_route = make_risk(
                invariant,
                pressure["pressure_id"],
                pressure["kind"],
                risk_id,
                "direct",
                categories,
                likelihood_models,
            )
            risks.append(risk)
            route_inventory["direct"] += 1
            if category_route != "explicit_rule":
                residue.append({"code": "category_auto_derived", "risk_id": risk_id})
            if risk["likelihood"]["state"] == "UNSEATED":
                residue.append({"code": "likelihood_unseated", "risk_id": risk_id})

    for dependency in pack.get("dependency_links", []):
        target = invariant_by_id[dependency["target_invariant_id"]]
        support = invariant_by_id[dependency["support_invariant_id"]]
        risk_id = f"risk__{target['invariant_id']}__dependency__{dependency['dependency_id']}"
        risk, _ = make_risk(
            target,
            f"dependency::{dependency['dependency_id']}",
            "dependency_support_loss",
            risk_id,
            "dependency",
            categories,
            likelihood_models,
        )
        risk.update(
            {
                "dependency_id": dependency["dependency_id"],
                "support_parent_invariant_id": support["invariant_id"],
                "support_parent_invariant_digest": CORE.canonical_digest(canonical_invariant(support)),
                "support_ancestry_edge": f"{support['invariant_id']}->{risk_id}",
            }
        )
        risks.append(risk)
        route_inventory["dependency"] += 1

    for compound in pack.get("compound_pressures", []):
        for invariant_id in compound["affected_invariants"]:
            invariant = invariant_by_id[invariant_id]
            risk_id = f"risk__{invariant_id}__compound__{compound['compound_id']}"
            risk, _ = make_risk(
                invariant,
                f"compound::{compound['compound_id']}",
                f"compound_{compound['combination_rule']}",
                risk_id,
                "compound",
                categories,
                likelihood_models,
            )
            risk.update(
                {
                    "compound_id": compound["compound_id"],
                    "member_pressure_ids": sorted(compound["member_pressure_ids"]),
                    "combination_rule": compound["combination_rule"],
                }
            )
            risks.append(risk)
            route_inventory["compound"] += 1

    residue.append(
        {
            "code": "pressure_coverage_not_claimed_complete",
            "read": "catalog completeness remains relative to admitted pressures",
        }
    )
    return {
        "schema": "pie-derived-risk-catalog-v0.6",
        "catalog_id": f"risk_catalog__{pack['pack_id']}",
        "source_pack_id": pack["pack_id"],
        "source_pack_digest": CORE.canonical_digest(pack),
        "domain_binding": pack["domain_binding"],
        "theorem_id": "finite_set_operational_invariants_and_witnessed_risk_boundaries_v0_1",
        "route_inventory": route_inventory,
        "risks": sorted(risks, key=lambda risk: risk["risk_id"]),
        "residue": residue,
    }


def evaluate_predicate(invariant: dict[str, Any], value: Any) -> tuple[bool, dict[str, Any]]:
    if "predicate" not in invariant:
        holds = CYCLE3.predicate_holds(value, invariant["comparator"], invariant["threshold"])
        return holds, {"observed_value": value}
    if not isinstance(value, list) or any(not isinstance(label, str) for label in value):
        raise TypeError("set[string] evidence requires an array containing only strings")
    observed = set(value)
    target = set(invariant["predicate"]["target_labels"])
    operator = invariant["predicate"]["operator"]
    if operator == "contains_all":
        missing = sorted(target - observed)
        return not missing, {"missing_labels": missing}
    if operator == "contains_any":
        matching = sorted(target & observed)
        return bool(matching), {
            "matching_labels": matching,
            "admitted_alternatives": sorted(target),
        }
    outside = sorted(observed - target)
    return not outside, {"outside_labels": outside}


def rejected_evidence(record: dict[str, Any], code: str, read: str) -> dict[str, Any]:
    return {
        "evidence_id": record.get("evidence_id"),
        "invariant_id": record.get("invariant_id"),
        "state": "REJECTED",
        "residue_code": code,
        "read": read,
        "record_digest": CORE.canonical_digest(record),
    }


def assess_evidence(pack: dict[str, Any]) -> list[dict[str, Any]]:
    invariant_by_id = {
        invariant["invariant_id"]: invariant for invariant in pack["operational_invariants"]
    }
    contract = pack["evidence_contract"]
    assessment_time = parse_timestamp(contract["assessment_time"])
    rows: list[dict[str, Any]] = []
    required_source = {"source_id", "original_record_id", "capture_method", "transformation_chain"}
    for record in pack.get("evidence_records", []):
        invariant = invariant_by_id.get(record.get("invariant_id"))
        if invariant is None:
            rows.append(rejected_evidence(record, "evidence_parent_unknown", "unknown invariant"))
            continue
        if record.get("observable_id") not in invariant["observables"]:
            rows.append(rejected_evidence(record, "evidence_observable_not_admitted", "unknown observable"))
            continue
        if record.get("unit") != invariant["unit"] or record.get("observation_scope") != invariant["scope"]:
            rows.append(rejected_evidence(record, "evidence_type_or_scope_mismatch", "unit or scope mismatch"))
            continue
        source = record.get("source")
        if not isinstance(source, dict) or any(key not in source for key in required_source):
            rows.append(rejected_evidence(record, "evidence_provenance_missing", "source contract incomplete"))
            continue
        try:
            observed_at = parse_timestamp(record["observed_at"])
            age_seconds = (assessment_time - observed_at).total_seconds()
            if age_seconds < 0:
                raise ValueError("future-dated evidence")
            holds, witness = evaluate_predicate(invariant, record.get("value"))
        except (KeyError, TypeError, ValueError) as error:
            rows.append(rejected_evidence(record, "evidence_value_or_time_invalid", str(error)))
            continue
        base = {
            "evidence_id": record["evidence_id"],
            "invariant_id": invariant["invariant_id"],
            "record_digest": CORE.canonical_digest(record),
            "canonical_observed_value": (
                sorted(set(record["value"])) if "predicate" in invariant else record["value"]
            ),
            "predicate_witness": witness,
            "age_seconds": age_seconds,
            "provenance_edge": (
                f"source::{source['source_id']}::{source['original_record_id']}"
                f"->evidence::{record['evidence_id']}"
            ),
        }
        if age_seconds > contract["default_max_age_seconds"]:
            rows.append({**base, "state": "WITHHELD_STALE", "residue_code": "evidence_stale"})
        else:
            rows.append(
                {
                    **base,
                    "state": "ADMITTED_HOLD" if holds else "ADMITTED_BREACH",
                    "residue_code": None,
                }
            )
    return sorted(rows, key=lambda row: str(row.get("evidence_id")))


def derive_evidence_catalog(pack: dict[str, Any]) -> dict[str, Any]:
    catalog = derive_catalog(pack)
    assessments = assess_evidence(pack)
    states: dict[str, dict[str, Any]] = {}
    for invariant in pack["operational_invariants"]:
        invariant_id = invariant["invariant_id"]
        current = [
            row
            for row in assessments
            if row.get("invariant_id") == invariant_id
            and row["state"] in {"ADMITTED_HOLD", "ADMITTED_BREACH"}
        ]
        orientations = {row["state"] for row in current}
        if orientations == {"ADMITTED_HOLD", "ADMITTED_BREACH"}:
            state = "CONFLICTING_CURRENT_EVIDENCE"
        elif orientations == {"ADMITTED_BREACH"}:
            state = "BREACH_OBSERVED"
        elif orientations == {"ADMITTED_HOLD"}:
            state = "HOLD_OBSERVED"
        else:
            state = "NO_CURRENT_ADMISSIBLE_EVIDENCE"
        states[invariant_id] = {
            "invariant_id": invariant_id,
            "state": state,
            "current_evidence_ids": sorted(row["evidence_id"] for row in current),
        }
    for risk in catalog["risks"]:
        risk["evidence_readout"] = copy.deepcopy(states[risk["parent_invariant_id"]])
    for row in assessments:
        if row.get("residue_code"):
            catalog["residue"].append(
                {"code": row["residue_code"], "evidence_id": row.get("evidence_id")}
            )
    catalog["evidence_assessment"] = {
        "assessment_time": pack["evidence_contract"]["assessment_time"],
        "records": assessments,
        "invariant_states": [states[key] for key in sorted(states)],
    }
    return catalog


def structural_signature(catalog: dict[str, Any]) -> list[dict[str, Any]]:
    keys = (
        "risk_id",
        "parent_invariant_id",
        "parent_invariant_digest",
        "pressure_id",
        "protected_predicate",
        "violation_predicate",
        "consequence",
        "ancestry_edge",
    )
    return sorted(
        ({key: copy.deepcopy(risk.get(key)) for key in keys} for risk in catalog["risks"]),
        key=lambda row: row["risk_id"],
    )


def evidence_signature(catalog: dict[str, Any]) -> list[dict[str, Any]]:
    return sorted(
        (
            {
                "evidence_id": row.get("evidence_id"),
                "state": row["state"],
                "canonical_observed_value": row.get("canonical_observed_value"),
                "predicate_witness": row.get("predicate_witness"),
                "residue_code": row.get("residue_code"),
            }
            for row in catalog["evidence_assessment"]["records"]
        ),
        key=lambda row: str(row["evidence_id"]),
    )


def validate_catalog(
    pack: dict[str, Any], catalog: dict[str, Any], operator: type, control_name: str
) -> dict[str, Any]:
    invariant_by_id = {
        invariant["invariant_id"]: invariant for invariant in pack["operational_invariants"]
    }
    fatal: list[dict[str, Any]] = []
    ancestry_edges: list[str] = []
    for risk in catalog.get("risks", []):
        invariant = invariant_by_id.get(risk.get("parent_invariant_id"))
        if invariant is None:
            fatal.append({"code": "parent_invariant_missing", "risk_id": risk.get("risk_id")})
            continue
        if risk.get("parent_invariant_digest") != CORE.canonical_digest(canonical_invariant(invariant)):
            fatal.append({"code": "parent_invariant_digest_mismatch", "risk_id": risk["risk_id"]})
        if risk.get("protected_predicate") != protected_predicate(canonical_invariant(invariant)):
            fatal.append({"code": "protected_predicate_mismatch", "risk_id": risk["risk_id"]})
        if risk.get("violation_predicate") != violation_predicate(canonical_invariant(invariant)):
            fatal.append({"code": "predicate_complement_failure", "risk_id": risk["risk_id"]})
        expected_edge = f"{invariant['invariant_id']}->{risk['risk_id']}"
        if risk.get("ancestry_edge") != expected_edge:
            fatal.append({"code": "ancestry_edge_failure", "risk_id": risk["risk_id"]})
        else:
            ancestry_edges.append(expected_edge)
    rejected_evidence = [
        row
        for row in catalog.get("evidence_assessment", {}).get("records", [])
        if row["state"] == "REJECTED"
    ]
    if rejected_evidence:
        fatal.extend(
            {"code": row["residue_code"], "evidence_id": row.get("evidence_id")}
            for row in rejected_evidence
        )
    status = "REJECTED" if fatal else "ACCEPTED_WITH_RESIDUE"
    residue_codes = sorted(
        {row["code"] for row in catalog.get("residue", []) if row.get("code")}
        | {row["code"] for row in fatal}
    )
    closure = operator.runtime_closure_cycle(
        state_signature=pack["pack_id"],
        descendants=[risk["risk_id"] for risk in catalog.get("risks", [])],
        lawful_route="scalar_or_finite_set_invariant_to_witnessed_risk_boundary",
        same_operation_classes=sorted(
            {
                risk["protected_predicate"].get(
                    "operator", risk["protected_predicate"].get("comparator")
                )
                for risk in catalog.get("risks", [])
            }
        ),
        real_separators=sorted(
            {risk["consequence"]["end_state_id"] for risk in catalog.get("risks", [])}
        ),
        ancestry_edges=sorted(ancestry_edges),
        carried_residue=residue_codes,
        recovered_class=(
            f"generalized_operational_invariant_family({pack['pack_id']})"
            if status != "REJECTED"
            else "UNRESOLVED"
        ),
        recovery_kind="canonical_parent_predicate_and_evidence_witness_recovery",
        primitive_fiber_active=False,
        executable_state=(catalog["catalog_id"] if status != "REJECTED" else "UNSEATED"),
        admitted_tools=("risk_generalized_predicate_engine_v0_1",) if status != "REJECTED" else (),
        next_routes=(
            (
                "seat_common_cause_feedback_and_control_routes",
                "expand_weighted_and_cardinality_predicates",
                "replay_generalized_predicates_across_domains",
            )
            if status != "REJECTED"
            else ("repair_predicate_or_evidence_typing_before_reseat",)
        ),
    )
    return {
        "schema": "pie-risk-generalized-predicate-validation-receipt-v0.1",
        "control_name": control_name,
        "closure_status": status,
        "risk_count": len(catalog.get("risks", [])),
        "fatal_residue": fatal,
        "residue_codes": residue_codes,
        "evidence_states": {
            row["evidence_id"]: row["state"]
            for row in catalog.get("evidence_assessment", {}).get("records", [])
        },
        "runtime_cycle": asdict(closure),
    }


def run(input_path: Path, run_root: Path) -> dict[str, Any]:
    pack = CORE.read_json(input_path)
    validate_pack(pack)
    operator = CORE.load_pie_operator()
    clean_catalog = derive_evidence_catalog(pack)
    clean_receipt = validate_catalog(pack, clean_catalog, operator, "clean_set_predicate_replay")

    permuted_pack = copy.deepcopy(pack)
    for invariant in permuted_pack["operational_invariants"]:
        invariant["predicate"]["target_labels"] = list(
            reversed(invariant["predicate"]["target_labels"])
        )
    for record in permuted_pack["evidence_records"]:
        record["value"] = list(reversed(record["value"]))
    permuted_catalog = derive_evidence_catalog(permuted_pack)
    label_permutation_invariance = (
        structural_signature(clean_catalog) == structural_signature(permuted_catalog)
        and evidence_signature(clean_catalog) == evidence_signature(permuted_catalog)
    )

    corrupted_catalog = copy.deepcopy(clean_catalog)
    corrupted_catalog["risks"][0]["violation_predicate"]["operator"] = "disjoint_from"
    corrupted_receipt = validate_catalog(
        pack, corrupted_catalog, operator, "corrupted_complement_negative_control"
    )

    nonstring_pack = copy.deepcopy(pack)
    nonstring_pack["evidence_records"][0]["value"].append(7)
    nonstring_catalog = derive_evidence_catalog(nonstring_pack)
    nonstring_receipt = validate_catalog(
        nonstring_pack, nonstring_catalog, operator, "non_string_label_negative_control"
    )

    scalar_pack = CORE.read_json(SCALAR_REPLAY_INPUT)
    scalar_generalized = derive_catalog(scalar_pack)
    scalar_v02 = CYCLE3.normalize_v0_3_to_v0_2(scalar_pack)
    scalar_parent = CYCLE2.derive_extended_catalog(scalar_v02)
    scalar_backward_compatibility = structural_signature(scalar_generalized) == structural_signature(
        scalar_parent
    )

    records = {
        row["evidence_id"]: row for row in clean_catalog["evidence_assessment"]["records"]
    }
    witness_recovery = (
        records["channel_labels_missing_text"]["predicate_witness"]["missing_labels"]
        == ["text"]
        and records["outside_region_active"]["predicate_witness"]["outside_labels"]
        == ["external"]
        and records["backup_route_available"]["predicate_witness"]["matching_labels"]
        == ["backup"]
    )
    complement_corruption_rejected = (
        corrupted_receipt["closure_status"] == "REJECTED"
        and any(
            row["code"] == "predicate_complement_failure"
            for row in corrupted_receipt["fatal_residue"]
        )
    )
    nonstring_rejected = (
        nonstring_receipt["closure_status"] == "REJECTED"
        and any(
            row["code"] == "evidence_value_or_time_invalid"
            for row in nonstring_receipt["fatal_residue"]
        )
    )
    three_relations = {
        risk["protected_predicate"].get("operator") for risk in clean_catalog["risks"]
    } == {"contains_all", "contains_any", "subset_of"}
    passed = all(
        [
            clean_receipt["closure_status"] in {"ACCEPTED", "ACCEPTED_WITH_RESIDUE"},
            three_relations,
            witness_recovery,
            label_permutation_invariance,
            complement_corruption_rejected,
            nonstring_rejected,
            scalar_backward_compatibility,
        ]
    )

    CORE.write_json(run_root / "input" / "invariant_pack.json", pack)
    CORE.write_json(run_root / "clean" / "generalized_risk_catalog.json", clean_catalog)
    CORE.write_json(run_root / "clean" / "validation_receipt.json", clean_receipt)
    CORE.write_json(run_root / "controls" / "permuted_label_catalog.json", permuted_catalog)
    CORE.write_json(run_root / "controls" / "scalar_replay_catalog.json", scalar_generalized)
    CORE.write_json(run_root / "corrupted" / "complement_catalog.json", corrupted_catalog)
    CORE.write_json(run_root / "corrupted" / "complement_receipt.json", corrupted_receipt)
    CORE.write_json(run_root / "corrupted" / "non_string_evidence_catalog.json", nonstring_catalog)
    CORE.write_json(run_root / "corrupted" / "non_string_evidence_receipt.json", nonstring_receipt)

    summary = {
        "schema": "pie-risk-analysis-cycle-summary-v0.6",
        "cycle_id": "risk_analysis_cycle_0006",
        "status": "PASS" if passed else "FAIL",
        "theorem_id": "finite_set_operational_invariants_and_witnessed_risk_boundaries_v0_1",
        "parent_theorem_id": "recoverable_reconciliation_of_conflicting_operational_evidence_v0_1",
        "clean_closure": clean_receipt["closure_status"],
        "three_set_relations_seated": three_relations,
        "explicit_witness_recovery": witness_recovery,
        "label_permutation_invariance": label_permutation_invariance,
        "complement_corruption_rejected": complement_corruption_rejected,
        "non_string_observation_rejected": nonstring_rejected,
        "scalar_backward_compatibility": scalar_backward_compatibility,
        "promotion_state": "FINITE_SET_PREDICATE_FAMILY_SEATED_SCALAR_CORE_PRESERVED",
        "next_routes": [
            "seat_common_cause_feedback_and_control_routes",
            "expand_weighted_and_cardinality_predicates",
            "replay_generalized_predicates_across_independent_domains",
            "expand_conflict_and_likelihood_adapters_to_set_valued_evidence",
        ],
    }
    CORE.write_json(run_root / "cycle_summary.json", summary)
    if not passed:
        raise RuntimeError("Cycle 0006 generalized predicate controls did not all pass")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--run-root", type=Path, default=DEFAULT_RUN_ROOT)
    arguments = parser.parse_args()
    try:
        summary = run(arguments.input.resolve(), arguments.run_root.resolve())
    except Exception as error:
        print(f"risk analysis Cycle 0006 failed: {error}", file=sys.stderr)
        return 1
    print(f"status: {summary['status']}")
    print(f"clean closure: {summary['clean_closure']}")
    print(f"three set relations seated: {summary['three_set_relations_seated']}")
    print(f"explicit witness recovery: {summary['explicit_witness_recovery']}")
    print(f"label permutation invariance: {summary['label_permutation_invariance']}")
    print(f"scalar backward compatibility: {summary['scalar_backward_compatibility']}")
    print(f"artifacts: {arguments.run_root.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
