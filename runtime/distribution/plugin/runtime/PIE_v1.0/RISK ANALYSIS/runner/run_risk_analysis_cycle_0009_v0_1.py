from __future__ import annotations

import argparse
import copy
import importlib.util
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Any


LANE_ROOT = Path(__file__).resolve().parents[1]
BASE_RUNNER_PATH = LANE_ROOT / "runner" / "run_risk_analysis_cycle_0008_v0_1.py"
DEFAULT_PACKS = (
    LANE_ROOT / "examples" / "cbrn_hazmat_medical_mission" / "domain_instantiation.json",
    LANE_ROOT / "examples" / "eib_university_campus" / "domain_instantiation.json",
    LANE_ROOT / "examples" / "earth_observation_small_satellite" / "domain_instantiation.json",
)
DEFAULT_OWNER_DESCRIPTION = (
    LANE_ROOT / "runs" / "cycle_0008" / "clean" / "recovered_self_description.json"
)
DEFAULT_OWNER_SUMMARY = LANE_ROOT / "runs" / "cycle_0008" / "cycle_summary.json"
DEFAULT_RUN_ROOT = LANE_ROOT / "runs" / "cycle_0009"

COMPLEMENT = {
    "==": "!=",
    "<=": ">",
    ">=": "<",
    "within": "outside",
    "contains_all": "missing_any",
}


def load_base_runner() -> Any:
    spec = importlib.util.spec_from_file_location(
        "risk_analysis_cycle_0008_base", BASE_RUNNER_PATH
    )
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load Cycle 0008 runner from {BASE_RUNNER_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


BASE = load_base_runner()
CORE = BASE.CORE


def unique_values(rows: list[dict[str, Any]], key: str) -> bool:
    values = [row.get(key) for row in rows]
    return bool(values) and all(values) and len(values) == len(set(values))


def validate_clean_pack(pack: dict[str, Any]) -> None:
    errors: list[str] = []
    if pack.get("schema") != "pie-risk-domain-instantiation-pack-v0.9":
        errors.append("unsupported domain instantiation schema")
    if not pack.get("pack_id"):
        errors.append("pack_id is required")
    domain = pack.get("domain_binding", {})
    if not all(domain.get(key) for key in ("domain_id", "domain_label", "mission_type")):
        errors.append("domain binding is incomplete")
    keyed_families = (
        ("source_register", "source_id"),
        ("required_domain_inputs", "input_id"),
        ("operational_invariants", "invariant_id"),
        ("pressure_routes", "pressure_id"),
        ("controls", "control_id"),
        ("common_causes", "cause_id"),
    )
    for family, key in keyed_families:
        rows = pack.get(family, [])
        if family not in {"controls", "common_causes"} and not rows:
            errors.append(f"{family} must not be empty")
        if rows and not unique_values(rows, key):
            errors.append(f"{family} requires unique {key}")
    if any(row.get("state") != "REQUIRED_UNSEATED" for row in pack.get("required_domain_inputs", [])):
        errors.append("clean domain inputs must remain REQUIRED_UNSEATED")
    if pack.get("likelihood_policy", {}).get("global_ranking") != "WITHHELD":
        errors.append("cross-risk global ranking must remain WITHHELD")
    if errors:
        raise ValueError("; ".join(errors))


def fatal(code: str, read: str, object_id: str | None = None) -> dict[str, Any]:
    row = {"code": code, "read": read}
    if object_id is not None:
        row["object_id"] = object_id
    return row


def canonical_pack(pack: dict[str, Any]) -> dict[str, Any]:
    value = copy.deepcopy(pack)
    keyed_families = (
        ("source_register", "source_id"),
        ("required_domain_inputs", "input_id"),
        ("operational_invariants", "invariant_id"),
        ("pressure_routes", "pressure_id"),
        ("controls", "control_id"),
        ("common_causes", "cause_id"),
    )
    for family, key in keyed_families:
        value[family] = sorted(value.get(family, []), key=lambda row: str(row.get(key)))
    for invariant in value.get("operational_invariants", []):
        invariant["source_ids"] = sorted(set(invariant.get("source_ids", [])))
        invariant["input_ids"] = sorted(set(invariant.get("input_ids", [])))
        target = invariant.get("predicate", {}).get("target")
        if isinstance(target, list):
            invariant["predicate"]["target"] = sorted(set(target))
    for pressure in value.get("pressure_routes", []):
        for key in (
            "target_invariant_ids",
            "exposure_or_failure_routes",
            "health_or_mission_effects",
            "source_ids",
        ):
            pressure[key] = sorted(set(pressure.get(key, [])))
    for control in value.get("controls", []):
        control["target_pressure_ids"] = sorted(set(control.get("target_pressure_ids", [])))
    for cause in value.get("common_causes", []):
        cause["descendant_pressure_ids"] = sorted(set(cause.get("descendant_pressure_ids", [])))
    return value


def assess_pack(pack: dict[str, Any]) -> list[dict[str, Any]]:
    errors: list[dict[str, Any]] = []
    if pack.get("schema") != "pie-risk-domain-instantiation-pack-v0.9":
        errors.append(fatal("domain_pack_schema_unknown", "unsupported pack schema"))
    if not pack.get("pack_id") or not pack.get("domain_binding", {}).get("domain_id"):
        errors.append(fatal("domain_binding_incomplete", "pack or domain identity missing"))

    families = (
        ("source_register", "source_id"),
        ("required_domain_inputs", "input_id"),
        ("operational_invariants", "invariant_id"),
        ("pressure_routes", "pressure_id"),
        ("controls", "control_id"),
        ("common_causes", "cause_id"),
    )
    for family, key in families:
        rows = pack.get(family, [])
        values = [row.get(key) for row in rows]
        if any(not item for item in values):
            errors.append(fatal("domain_object_identity_missing", f"{family} has a missing {key}"))
        if len(values) != len(set(values)):
            errors.append(fatal("domain_object_identity_duplicated", f"{family} has duplicate {key}"))

    source_ids = {row.get("source_id") for row in pack.get("source_register", []) if row.get("source_id")}
    input_ids = {row.get("input_id") for row in pack.get("required_domain_inputs", []) if row.get("input_id")}
    invariant_ids = {row.get("invariant_id") for row in pack.get("operational_invariants", []) if row.get("invariant_id")}
    pressure_ids = {row.get("pressure_id") for row in pack.get("pressure_routes", []) if row.get("pressure_id")}

    for source in pack.get("source_register", []):
        if not all(source.get(key) for key in ("authority", "title", "url", "scope")):
            errors.append(fatal("source_register_entry_incomplete", "source metadata incomplete", source.get("source_id")))
        elif not str(source["url"]).startswith("https://"):
            errors.append(fatal("source_url_not_https", "source URL is not an HTTPS authority route", source.get("source_id")))
    for item in pack.get("required_domain_inputs", []):
        if item.get("state") != "REQUIRED_UNSEATED":
            errors.append(
                fatal(
                    "domain_input_falsely_seated",
                    "a domain-specific input cannot be seated without value, authority, and provenance",
                    item.get("input_id"),
                )
            )
        if not item.get("description") or not item.get("required_for"):
            errors.append(fatal("domain_input_contract_incomplete", "input purpose missing", item.get("input_id")))

    for invariant in pack.get("operational_invariants", []):
        invariant_id = invariant.get("invariant_id")
        predicate = invariant.get("predicate", {})
        if predicate.get("operator") not in COMPLEMENT:
            errors.append(fatal("invariant_predicate_operator_unknown", "unsupported operator", invariant_id))
        if not invariant.get("statement") or not invariant.get("scope") or not invariant.get("consequence", {}).get("end_state_id"):
            errors.append(fatal("invariant_contract_incomplete", "statement, scope, or consequence missing", invariant_id))
        unknown_sources = sorted(set(invariant.get("source_ids", [])) - source_ids)
        if unknown_sources:
            errors.append(fatal("provenance_source_unknown", f"unknown sources: {unknown_sources}", invariant_id))
        unknown_inputs = sorted(set(invariant.get("input_ids", [])) - input_ids)
        if unknown_inputs:
            errors.append(fatal("domain_input_reference_unknown", f"unknown inputs: {unknown_inputs}", invariant_id))
        target_input = predicate.get("target_input_id")
        if target_input and target_input not in invariant.get("input_ids", []):
            errors.append(fatal("predicate_target_input_not_declared", f"target input {target_input} is not carried", invariant_id))

    for pressure in pack.get("pressure_routes", []):
        pressure_id = pressure.get("pressure_id")
        targets = pressure.get("target_invariant_ids")
        if not isinstance(targets, list) or not targets:
            errors.append(fatal("pressure_target_missing", "pressure has no invariant target", pressure_id))
            targets = []
        if len(targets) != len(set(targets)):
            errors.append(fatal("pressure_targets_not_unique", "pressure repeats an invariant target", pressure_id))
        unknown_targets = sorted(set(targets) - invariant_ids)
        if unknown_targets:
            errors.append(fatal("pressure_target_invariant_unknown", f"unknown invariants: {unknown_targets}", pressure_id))
        unknown_sources = sorted(set(pressure.get("source_ids", [])) - source_ids)
        if unknown_sources:
            errors.append(fatal("provenance_source_unknown", f"unknown sources: {unknown_sources}", pressure_id))
        if pressure.get("kind") not in {"direct", "dependency", "compound", "common_cause_descendant"}:
            errors.append(fatal("pressure_kind_unknown", "unsupported pressure kind", pressure_id))
        if not pressure.get("exposure_or_failure_routes"):
            errors.append(fatal("pressure_route_readout_missing", "exposure or failure routes absent", pressure_id))

    for control in pack.get("controls", []):
        control_id = control.get("control_id")
        unknown_pressures = sorted(set(control.get("target_pressure_ids", [])) - pressure_ids)
        if unknown_pressures:
            errors.append(fatal("control_target_pressure_unknown", f"unknown pressures: {unknown_pressures}", control_id))
        if control.get("effectiveness_state") != "UNSEATED":
            errors.append(fatal("control_effectiveness_overclaim", "control effectiveness lacks a domain adapter", control_id))

    for cause in pack.get("common_causes", []):
        cause_id = cause.get("cause_id")
        descendants = cause.get("descendant_pressure_ids")
        if not isinstance(descendants, list) or len(descendants) < 2:
            errors.append(fatal("common_cause_requires_multiple_descendants", "two pressures required", cause_id))
            descendants = []
        if len(descendants) != len(set(descendants)):
            errors.append(fatal("common_cause_descendants_not_unique", "duplicate pressure descendant", cause_id))
        unknown = sorted(set(descendants) - pressure_ids)
        if unknown:
            errors.append(fatal("common_cause_descendant_pressure_unknown", f"unknown pressures: {unknown}", cause_id))
        if cause.get("factorization_state") != "WITHHELD_SHARED_ANCESTOR":
            errors.append(fatal("common_cause_factorization_overclaim", "shared ancestry requires factorization debt", cause_id))

    if pack.get("likelihood_policy", {}).get("global_ranking") != "WITHHELD":
        errors.append(fatal("global_ranking_overclaim", "cross-risk ranking needs an admitted domain adapter"))
    if not str(pack.get("likelihood_policy", {}).get("state", "")).startswith("UNSEATED"):
        errors.append(fatal("likelihood_policy_overclaim", "design-time pack cannot invent likelihood"))
    if not str(pack.get("evidence_policy", {}).get("state", "")).startswith("DESIGN_TIME"):
        errors.append(fatal("evidence_policy_overclaim", "design-time pack cannot invent live evidence"))
    if not pack.get("domain_boundary", {}).get("completeness"):
        errors.append(fatal("domain_completeness_boundary_missing", "relative completeness not declared"))
    return errors


def derive_catalog(pack: dict[str, Any], owner_description: dict[str, Any]) -> dict[str, Any]:
    canonical = canonical_pack(pack)
    errors = assess_pack(pack)
    invariants = {row["invariant_id"]: row for row in canonical.get("operational_invariants", []) if row.get("invariant_id")}
    risks: list[dict[str, Any]] = []
    route_inventory = {"direct": 0, "dependency": 0, "compound": 0, "common_cause_descendant": 0}
    pressure_to_risks: dict[str, list[str]] = {}
    for pressure in canonical.get("pressure_routes", []):
        pressure_id = pressure.get("pressure_id")
        if pressure.get("kind") in route_inventory:
            route_inventory[pressure["kind"]] += 1
        for invariant_id in pressure.get("target_invariant_ids", []):
            invariant = invariants.get(invariant_id)
            if invariant is None:
                continue
            risk_id = f"risk__{invariant_id}__{pressure_id}"
            predicate = copy.deepcopy(invariant["predicate"])
            violation = copy.deepcopy(predicate)
            violation["operator"] = COMPLEMENT.get(predicate.get("operator"), "UNRESOLVED_COMPLEMENT")
            risk = {
                "risk_id": risk_id,
                "risk_kind": "domain_bound_operational_invariant_boundary_violation",
                "domain_id": canonical["domain_binding"]["domain_id"],
                "parent_invariant_id": invariant_id,
                "parent_invariant_digest": CORE.canonical_digest(invariant),
                "pressure_id": pressure_id,
                "pressure_kind": pressure.get("kind"),
                "protected_predicate": predicate,
                "violation_predicate": violation,
                "consequence": copy.deepcopy(invariant["consequence"]),
                "exposure_or_failure_routes": copy.deepcopy(pressure.get("exposure_or_failure_routes", [])),
                "health_or_mission_effects": copy.deepcopy(pressure.get("health_or_mission_effects", [])),
                "source_ids": sorted(set(invariant.get("source_ids", [])) | set(pressure.get("source_ids", []))),
                "required_input_ids": sorted(invariant.get("input_ids", [])),
                "ancestry_edges": [
                    f"invariant::{invariant_id}->risk::{risk_id}",
                    f"pressure::{pressure_id}->risk::{risk_id}",
                ],
                "likelihood_state": "UNSEATED_DOMAIN_ADAPTER_REQUIRED",
                "evidence_state": "NO_LIVE_DOMAIN_EVIDENCE",
            }
            risks.append(risk)
            pressure_to_risks.setdefault(str(pressure_id), []).append(risk_id)
    risks.sort(key=lambda row: row["risk_id"])
    for values in pressure_to_risks.values():
        values.sort()

    control_assessments = []
    for control in canonical.get("controls", []):
        control_assessments.append(
            {
                "control_id": control["control_id"],
                "effectiveness_state": control.get("effectiveness_state"),
                "target_pressure_ids": control.get("target_pressure_ids", []),
                "target_risk_ids": sorted(
                    risk_id
                    for pressure_id in control.get("target_pressure_ids", [])
                    for risk_id in pressure_to_risks.get(pressure_id, [])
                ),
            }
        )
    common_cause_bundles = []
    for cause in canonical.get("common_causes", []):
        common_cause_bundles.append(
            {
                "cause_id": cause["cause_id"],
                "descendant_pressure_ids": cause.get("descendant_pressure_ids", []),
                "descendant_risk_ids": sorted(
                    risk_id
                    for pressure_id in cause.get("descendant_pressure_ids", [])
                    for risk_id in pressure_to_risks.get(pressure_id, [])
                ),
                "factorization_state": cause.get("factorization_state"),
                "joint_likelihood_state": "UNSEATED_COMMON_CAUSE_JOINT_MODEL_REQUIRED",
            }
        )

    targeted_invariants = {risk["parent_invariant_id"] for risk in risks}
    uncovered = sorted(set(invariants) - targeted_invariants)
    carried_residue = [
        {"code": "domain_inputs_unseated", "count": len(canonical.get("required_domain_inputs", []))},
        {"code": "live_evidence_unseated"},
        {"code": "likelihood_and_global_ranking_withheld"},
        {"code": "control_effectiveness_unseated"},
        {"code": "pressure_and_causal_completeness_relative_to_declared_pack"},
    ]
    if uncovered:
        carried_residue.append({"code": "invariant_pressure_coverage_open", "invariant_ids": uncovered})
    return {
        "schema": "pie-domain-instantiated-risk-catalog-v0.9",
        "catalog_id": f"risk_catalog__{canonical.get('pack_id')}",
        "source_pack_id": canonical.get("pack_id"),
        "source_pack_digest": CORE.canonical_digest(canonical),
        "domain_binding": copy.deepcopy(canonical.get("domain_binding")),
        "theorem_id": "domain_instantiation_as_operator_conserving_risk_projection_v0_1",
        "owner_theorem_id": owner_description.get("theorem_id"),
        "owner_class_digest": owner_description.get("owner_class_digest"),
        "runtime_operator": copy.deepcopy(owner_description.get("recovered_owner_projection", {})),
        "route_inventory": route_inventory,
        "source_count": len(canonical.get("source_register", [])),
        "required_input_count": len(canonical.get("required_domain_inputs", [])),
        "invariant_count": len(canonical.get("operational_invariants", [])),
        "pressure_count": len(canonical.get("pressure_routes", [])),
        "risks": risks,
        "control_assessments": control_assessments,
        "common_cause_bundles": common_cause_bundles,
        "evidence_policy": copy.deepcopy(canonical.get("evidence_policy")),
        "likelihood_policy": copy.deepcopy(canonical.get("likelihood_policy")),
        "domain_boundary": copy.deepcopy(canonical.get("domain_boundary")),
        "uncovered_invariant_ids": uncovered,
        "fatal_residue": errors,
        "carried_residue": carried_residue,
    }


def catalog_signature(catalog: dict[str, Any]) -> dict[str, Any]:
    return {
        "domain_id": catalog["domain_binding"]["domain_id"],
        "owner_class_digest": catalog["owner_class_digest"],
        "route_inventory": catalog["route_inventory"],
        "risks": [
            {
                "risk_id": risk["risk_id"],
                "parent_invariant_id": risk["parent_invariant_id"],
                "parent_invariant_digest": risk["parent_invariant_digest"],
                "pressure_id": risk["pressure_id"],
                "pressure_kind": risk["pressure_kind"],
                "protected_predicate": risk["protected_predicate"],
                "violation_predicate": risk["violation_predicate"],
                "consequence": risk["consequence"],
                "exposure_or_failure_routes": risk["exposure_or_failure_routes"],
                "health_or_mission_effects": risk["health_or_mission_effects"],
                "source_ids": risk["source_ids"],
                "required_input_ids": risk["required_input_ids"],
            }
            for risk in catalog["risks"]
        ],
        "controls": catalog["control_assessments"],
        "common_causes": catalog["common_cause_bundles"],
        "fatal_codes": sorted(row["code"] for row in catalog["fatal_residue"]),
    }


def validate_catalog(
    pack: dict[str, Any],
    catalog: dict[str, Any],
    owner_description: dict[str, Any],
    owner_summary: dict[str, Any],
    operator: type,
    control_name: str,
) -> dict[str, Any]:
    fatal_codes = sorted({row["code"] for row in catalog["fatal_residue"]})
    owner_seated = (
        owner_summary.get("status") == "PASS"
        and owner_summary.get("self_description_fixed_point") is True
        and owner_description.get("state") == "RECOVERED"
        and owner_description.get("self_description_fixed_point") is True
    )
    owner_conserved = catalog.get("owner_class_digest") == owner_description.get("owner_class_digest")
    ancestry_recoverable = all(
        risk["parent_invariant_digest"]
        and len(risk["ancestry_edges"]) == 2
        and risk["violation_predicate"]["operator"] != "UNRESOLVED_COMPLEMENT"
        for risk in catalog["risks"]
    )
    domain_facts_preserved = all(
        risk["domain_id"] == pack.get("domain_binding", {}).get("domain_id") for risk in catalog["risks"]
    )
    status = (
        "ACCEPTED_WITH_RESIDUE"
        if not fatal_codes
        and owner_seated
        and owner_conserved
        and ancestry_recoverable
        and domain_facts_preserved
        and bool(catalog["risks"])
        else "REJECTED"
    )
    ancestry_edges = sorted(
        edge for risk in catalog["risks"] for edge in risk["ancestry_edges"]
    )
    ancestry_edges.extend(
        sorted(
            f"cause::{cause['cause_id']}->risk::{risk_id}"
            for cause in catalog["common_cause_bundles"]
            for risk_id in cause["descendant_risk_ids"]
        )
    )
    carried_codes = sorted(row["code"] for row in catalog["carried_residue"])
    closure = operator.runtime_closure_cycle(
        state_signature=catalog.get("source_pack_id") or "NO_DOMAIN_PACK",
        descendants=[risk["risk_id"] for risk in catalog["risks"]],
        lawful_route="universal_risk_analysis_interface_to_domain_bound_risk_catalog",
        same_operation_classes=sorted(key for key, count in catalog["route_inventory"].items() if count),
        real_separators=sorted({risk["consequence"]["end_state_id"] for risk in catalog["risks"]}),
        ancestry_edges=ancestry_edges,
        carried_residue=carried_codes + fatal_codes,
        recovered_class=(f"domain_risk_instantiation({catalog['domain_binding']['domain_id']})" if status != "REJECTED" else "UNRESOLVED"),
        recovery_kind="operator_conserving_domain_projection_with_typed_input_debt",
        primitive_fiber_active=False,
        executable_state=(catalog["catalog_id"] if status != "REJECTED" else "UNSEATED"),
        admitted_tools=(("risk_domain_instantiation_pack_v0_9",) if status != "REJECTED" else ()),
        next_routes=(
            (
                "seat_required_domain_inputs",
                "collect_live_domain_evidence",
                "calibrate_domain_likelihood_and_control_effectiveness",
                "replay_common_causes_and_feedback_cycles",
            )
            if status != "REJECTED" else ("repair_domain_pack_before_reseat",)
        ),
    )
    return {
        "schema": "pie-domain-instantiation-validation-receipt-v0.9",
        "control_name": control_name,
        "domain_id": catalog.get("domain_binding", {}).get("domain_id"),
        "combined_closure_status": status,
        "owner_self_description_seated": owner_seated,
        "owner_signature_conserved": owner_conserved,
        "domain_facts_preserved": domain_facts_preserved,
        "risk_ancestry_recoverable": ancestry_recoverable,
        "risk_count": len(catalog["risks"]),
        "invariant_count": catalog["invariant_count"],
        "pressure_count": catalog["pressure_count"],
        "required_input_count": catalog["required_input_count"],
        "common_cause_count": len(catalog["common_cause_bundles"]),
        "uncovered_invariant_ids": catalog["uncovered_invariant_ids"],
        "fatal_residue_codes": fatal_codes,
        "carried_residue_codes": carried_codes,
        "runtime_cycle": asdict(closure),
    }


def build(
    pack: dict[str, Any],
    owner_description: dict[str, Any],
    owner_summary: dict[str, Any],
    operator: type,
    control_name: str,
) -> tuple[dict[str, Any], dict[str, Any]]:
    catalog = derive_catalog(pack, owner_description)
    receipt = validate_catalog(pack, catalog, owner_description, owner_summary, operator, control_name)
    return catalog, receipt


def run(
    pack_paths: tuple[Path, ...],
    owner_description_path: Path,
    owner_summary_path: Path,
    run_root: Path,
) -> dict[str, Any]:
    packs = [CORE.read_json(path) for path in pack_paths]
    for pack in packs:
        validate_clean_pack(pack)
    if len({pack["domain_binding"]["domain_id"] for pack in packs}) != len(packs):
        raise ValueError("domain ids must be distinct")
    owner_description = CORE.read_json(owner_description_path)
    owner_summary = CORE.read_json(owner_summary_path)
    operator = CORE.load_pie_operator()

    clean_results = [
        build(pack, owner_description, owner_summary, operator, f"clean_{pack['domain_binding']['domain_id']}")
        for pack in packs
    ]
    clean_catalogs = [item[0] for item in clean_results]
    clean_receipts = [item[1] for item in clean_results]

    permuted_results = []
    for pack in packs:
        permuted = copy.deepcopy(pack)
        for family in (
            "source_register",
            "required_domain_inputs",
            "operational_invariants",
            "pressure_routes",
            "controls",
            "common_causes",
        ):
            permuted[family] = list(reversed(permuted[family]))
        permuted_results.append(
            build(permuted, owner_description, owner_summary, operator, f"permuted_{pack['domain_binding']['domain_id']}")
        )

    unknown_target_pack = copy.deepcopy(packs[0])
    unknown_target_pack["pressure_routes"][0]["target_invariant_ids"][0] = "unknown_invariant"
    unknown_catalog, unknown_receipt = build(
        unknown_target_pack, owner_description, owner_summary, operator, "unknown_invariant_target_negative_control"
    )

    missing_source_pack = copy.deepcopy(packs[1])
    removed_source_id = missing_source_pack["source_register"][0]["source_id"]
    missing_source_pack["source_register"] = [
        row for row in missing_source_pack["source_register"] if row["source_id"] != removed_source_id
    ]
    missing_source_catalog, missing_source_receipt = build(
        missing_source_pack, owner_description, owner_summary, operator, "missing_source_negative_control"
    )

    false_input_pack = copy.deepcopy(packs[2])
    false_input_pack["required_domain_inputs"][0]["state"] = "SEATED"
    false_input_catalog, false_input_receipt = build(
        false_input_pack, owner_description, owner_summary, operator, "false_input_seating_negative_control"
    )

    ranking_pack = copy.deepcopy(packs[1])
    ranking_pack["likelihood_policy"]["global_ranking"] = "AUTHORIZED"
    ranking_catalog, ranking_receipt = build(
        ranking_pack, owner_description, owner_summary, operator, "global_ranking_overclaim_negative_control"
    )

    three_domains_close = all(
        receipt["combined_closure_status"] == "ACCEPTED_WITH_RESIDUE" for receipt in clean_receipts
    )
    owner_signature_conserved = (
        len({catalog["owner_class_digest"] for catalog in clean_catalogs}) == 1
        and clean_catalogs[0]["owner_class_digest"] == owner_description["owner_class_digest"]
        and all(receipt["owner_signature_conserved"] for receipt in clean_receipts)
    )
    profiles = {
        (
            catalog["invariant_count"],
            catalog["pressure_count"],
            len(catalog["risks"]),
            tuple(sorted(catalog["route_inventory"].items())),
            len(catalog["common_cause_bundles"]),
        )
        for catalog in clean_catalogs
    }
    domain_profile_separation = len(profiles) == 3 and len(
        {catalog["domain_binding"]["domain_id"] for catalog in clean_catalogs}
    ) == 3
    representation_invariance = all(
        receipt["combined_closure_status"] == "ACCEPTED_WITH_RESIDUE"
        and catalog_signature(clean_catalog) == catalog_signature(permuted_catalog)
        for clean_catalog, (permuted_catalog, receipt) in zip(clean_catalogs, permuted_results)
    )
    unknown_target_rejected = (
        unknown_receipt["combined_closure_status"] == "REJECTED"
        and "pressure_target_invariant_unknown" in unknown_receipt["fatal_residue_codes"]
    )
    missing_source_rejected = (
        missing_source_receipt["combined_closure_status"] == "REJECTED"
        and "provenance_source_unknown" in missing_source_receipt["fatal_residue_codes"]
    )
    false_input_rejected = (
        false_input_receipt["combined_closure_status"] == "REJECTED"
        and "domain_input_falsely_seated" in false_input_receipt["fatal_residue_codes"]
    )
    ranking_overclaim_rejected = (
        ranking_receipt["combined_closure_status"] == "REJECTED"
        and "global_ranking_overclaim" in ranking_receipt["fatal_residue_codes"]
    )
    passed = all(
        [
            three_domains_close,
            owner_signature_conserved,
            domain_profile_separation,
            representation_invariance,
            unknown_target_rejected,
            missing_source_rejected,
            false_input_rejected,
            ranking_overclaim_rejected,
        ]
    )

    for pack, catalog, receipt in zip(packs, clean_catalogs, clean_receipts):
        domain_id = pack["domain_binding"]["domain_id"]
        CORE.write_json(run_root / "input" / f"{domain_id}.json", pack)
        CORE.write_json(run_root / "clean" / domain_id / "risk_catalog.json", catalog)
        CORE.write_json(run_root / "clean" / domain_id / "validation_receipt.json", receipt)
    for pack, (catalog, receipt) in zip(packs, permuted_results):
        domain_id = pack["domain_binding"]["domain_id"]
        CORE.write_json(run_root / "controls" / domain_id / "permuted_catalog.json", catalog)
        CORE.write_json(run_root / "controls" / domain_id / "permuted_receipt.json", receipt)
    CORE.write_json(run_root / "corrupted" / "unknown_invariant_target_catalog.json", unknown_catalog)
    CORE.write_json(run_root / "corrupted" / "unknown_invariant_target_receipt.json", unknown_receipt)
    CORE.write_json(run_root / "corrupted" / "missing_source_catalog.json", missing_source_catalog)
    CORE.write_json(run_root / "corrupted" / "missing_source_receipt.json", missing_source_receipt)
    CORE.write_json(run_root / "corrupted" / "false_input_seating_catalog.json", false_input_catalog)
    CORE.write_json(run_root / "corrupted" / "false_input_seating_receipt.json", false_input_receipt)
    CORE.write_json(run_root / "corrupted" / "ranking_overclaim_catalog.json", ranking_catalog)
    CORE.write_json(run_root / "corrupted" / "ranking_overclaim_receipt.json", ranking_receipt)

    domain_reads = {
        catalog["domain_binding"]["domain_id"]: {
            "closure": receipt["combined_closure_status"],
            "invariant_count": catalog["invariant_count"],
            "pressure_count": catalog["pressure_count"],
            "risk_count": len(catalog["risks"]),
            "common_cause_count": len(catalog["common_cause_bundles"]),
            "required_input_count": catalog["required_input_count"],
        }
        for catalog, receipt in zip(clean_catalogs, clean_receipts)
    }
    summary = {
        "schema": "pie-risk-analysis-cycle-summary-v0.9",
        "cycle_id": "risk_analysis_cycle_0009",
        "status": "PASS" if passed else "FAIL",
        "theorem_id": "domain_instantiation_as_operator_conserving_risk_projection_v0_1",
        "parent_theorem_id": "universal_risk_analysis_as_recoverable_runtime_closure_v0_1",
        "domain_reads": domain_reads,
        "three_domains_close": three_domains_close,
        "owner_signature_conserved": owner_signature_conserved,
        "domain_profile_separation": domain_profile_separation,
        "domain_representation_invariance": representation_invariance,
        "unknown_invariant_target_rejected": unknown_target_rejected,
        "missing_source_rejected": missing_source_rejected,
        "false_input_seating_rejected": false_input_rejected,
        "global_ranking_overclaim_rejected": ranking_overclaim_rejected,
        "promotion_state": "THREE_DOMAIN_INSTANTIATION_SEATED_OPERATOR_CONSERVED_INPUT_DEBT_EXPLICIT",
        "next_routes": [
            "seat_cbrn_mission_specific_inputs_with_medical_and_incident_command_authority",
            "seat_eib_campus_contract_location_design_and_project_baseline",
            "seat_satellite_mission_budgets_orbit_and_verification_baseline",
            "compare_domain_obstruction_profiles_without_cross_domain_ranking",
        ],
    }
    CORE.write_json(run_root / "cycle_summary.json", summary)
    if not passed:
        raise RuntimeError("Cycle 0009 domain-instantiation controls did not all pass")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--packs", type=Path, nargs="*", default=list(DEFAULT_PACKS))
    parser.add_argument("--owner-description", type=Path, default=DEFAULT_OWNER_DESCRIPTION)
    parser.add_argument("--owner-summary", type=Path, default=DEFAULT_OWNER_SUMMARY)
    parser.add_argument("--run-root", type=Path, default=DEFAULT_RUN_ROOT)
    arguments = parser.parse_args()
    try:
        summary = run(
            tuple(path.resolve() for path in arguments.packs),
            arguments.owner_description.resolve(),
            arguments.owner_summary.resolve(),
            arguments.run_root.resolve(),
        )
    except Exception as error:
        print(f"risk analysis Cycle 0009 failed: {error}", file=sys.stderr)
        return 1
    print(f"status: {summary['status']}")
    print(f"three domains close: {summary['three_domains_close']}")
    print(f"owner signature conserved: {summary['owner_signature_conserved']}")
    print(f"domain profiles separated: {summary['domain_profile_separation']}")
    for domain_id, read in summary["domain_reads"].items():
        print(f"{domain_id}: {read['closure']}, {read['risk_count']} risks")
    print(f"artifacts: {arguments.run_root.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
