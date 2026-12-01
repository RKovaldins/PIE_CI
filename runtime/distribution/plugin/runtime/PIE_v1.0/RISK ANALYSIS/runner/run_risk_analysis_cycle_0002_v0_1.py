from __future__ import annotations

import argparse
import copy
import importlib.util
import sys
from pathlib import Path
from typing import Any


LANE_ROOT = Path(__file__).resolve().parents[1]
BASE_RUNNER_PATH = LANE_ROOT / "runner" / "run_risk_analysis_cycle_0001_v0_1.py"
HOUSEHOLD_INPUT = LANE_ROOT / "examples" / "monthly_payment_viability" / "invariant_pack.json"
WATER_INPUT = LANE_ROOT / "examples" / "community_water_service" / "invariant_pack.json"
DEFAULT_RUN_ROOT = LANE_ROOT / "runs" / "cycle_0002"


def load_base_runner() -> Any:
    spec = importlib.util.spec_from_file_location("risk_analysis_cycle_0001_base", BASE_RUNNER_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load Cycle 0001 runner from {BASE_RUNNER_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


BASE = load_base_runner()


def normalize_v0_2_to_v0_1(pack: dict[str, Any]) -> dict[str, Any]:
    allowed = {
        "pack_id",
        "domain_binding",
        "operational_invariants",
        "admitted_pressures",
        "seed_risks",
        "risk_categories",
        "likelihood_models",
    }
    normalized = {key: copy.deepcopy(value) for key, value in pack.items() if key in allowed}
    normalized["schema"] = "pie-risk-operational-invariant-pack-v0.1"
    return normalized


def validate_v0_2_pack(pack: dict[str, Any]) -> None:
    if pack.get("schema") != "pie-risk-operational-invariant-pack-v0.2":
        raise ValueError("Cycle 0002 requires pie-risk-operational-invariant-pack-v0.2")
    normalized = normalize_v0_2_to_v0_1(pack)
    BASE.validate_pack(normalized)

    invariant_ids = {item["invariant_id"] for item in pack["operational_invariants"]}
    pressure_ids = {item["pressure_id"] for item in pack.get("admitted_pressures", [])}
    errors: list[str] = []
    dependency_ids: set[str] = set()
    for dependency in pack.get("dependency_links", []):
        dependency_id = dependency.get("dependency_id")
        support_id = dependency.get("support_invariant_id")
        target_id = dependency.get("target_invariant_id")
        if not dependency_id or not dependency.get("description"):
            errors.append("dependency requires dependency_id and description")
        if dependency_id in dependency_ids:
            errors.append(f"duplicate dependency_id: {dependency_id}")
        if dependency_id:
            dependency_ids.add(dependency_id)
        if support_id not in invariant_ids:
            errors.append(f"dependency {dependency_id} has unknown support invariant {support_id}")
        if target_id not in invariant_ids:
            errors.append(f"dependency {dependency_id} has unknown target invariant {target_id}")
        if support_id == target_id:
            errors.append(f"dependency {dependency_id} cannot use the same support and target invariant")

    compound_ids: set[str] = set()
    for compound in pack.get("compound_pressures", []):
        compound_id = compound.get("compound_id")
        members = compound.get("member_pressure_ids", [])
        affected = compound.get("affected_invariants", [])
        if not compound_id or not compound.get("description"):
            errors.append("compound pressure requires compound_id and description")
        if compound_id in compound_ids:
            errors.append(f"duplicate compound_id: {compound_id}")
        if compound_id:
            compound_ids.add(compound_id)
        if len(members) < 2:
            errors.append(f"compound pressure {compound_id} requires at least two members")
        for pressure_id in members:
            if pressure_id not in pressure_ids:
                errors.append(f"compound pressure {compound_id} references unknown pressure {pressure_id}")
        for invariant_id in affected:
            if invariant_id not in invariant_ids:
                errors.append(f"compound pressure {compound_id} references unknown invariant {invariant_id}")
        if compound.get("combination_rule") not in {"all", "any", "declared_joint_route"}:
            errors.append(f"compound pressure {compound_id} has unsupported combination rule")

    if errors:
        raise ValueError("; ".join(errors))


def add_open_seat_residue(
    catalog: dict[str, Any],
    risk: dict[str, Any],
    category_route: str,
) -> None:
    if category_route != "explicit_rule":
        risk["residue"].append("category_auto_derived")
        catalog["residue"].append({
            "code": "category_auto_derived",
            "risk_id": risk["risk_id"],
            "read": "category is a recoverable quotient proposal, not yet a domain-owner taxonomy",
        })
    if risk["likelihood"]["state"] == "UNSEATED":
        risk["residue"].append("likelihood_unseated")
        catalog["residue"].append({
            "code": "likelihood_unseated",
            "risk_id": risk["risk_id"],
            "read": "possible route is seated without inventing probability",
        })


def risk_body(
    invariant: dict[str, Any],
    pressure_id: str,
    pressure_kind: str,
    categories: list[dict[str, Any]],
    likelihood_models: list[dict[str, Any]],
    risk_id: str,
) -> tuple[dict[str, Any], str]:
    pseudo_pressure = {
        "pressure_id": pressure_id,
        "kind": pressure_kind,
        "target_metric": invariant["metric"],
        "affected_invariants": [invariant["invariant_id"]],
    }
    category_id, category_route = BASE.category_for(invariant, pseudo_pressure, categories)
    risk = {
        "risk_id": risk_id,
        "risk_kind": "operational_invariant_boundary_violation",
        "parent_invariant_id": invariant["invariant_id"],
        "parent_invariant_digest": BASE.canonical_digest(invariant),
        "pressure_id": pressure_id,
        "pressure_kind": pressure_kind,
        "protected_predicate": {
            "metric": invariant["metric"],
            "comparator": invariant["comparator"],
            "threshold": invariant["threshold"],
            "unit": invariant["unit"],
        },
        "violation_predicate": {
            "metric": invariant["metric"],
            "comparator": BASE.COMPLEMENT[invariant["comparator"]],
            "threshold": invariant["threshold"],
            "unit": invariant["unit"],
        },
        "horizon": invariant["horizon"],
        "consequence": invariant["consequence"],
        "observables": invariant["observables"],
        "category": {
            "category_id": category_id,
            "derivation_route": category_route,
        },
        "likelihood": BASE.likelihood_for(pressure_id, likelihood_models),
        "ancestry_edge": f"{invariant['invariant_id']}->{risk_id}",
        "residue": [],
    }
    return risk, category_route


def derive_extended_catalog(pack: dict[str, Any]) -> dict[str, Any]:
    validate_v0_2_pack(pack)
    normalized = normalize_v0_2_to_v0_1(pack)
    catalog = BASE.derive_catalog(normalized)
    catalog["schema"] = "pie-derived-risk-catalog-v0.2"
    catalog["source_pack_digest"] = BASE.canonical_digest(pack)
    catalog["theorem_id"] = "minimum_bedrock_for_universal_operational_risk_v0_1"
    catalog["route_inventory"] = {
        "direct": 0,
        "dependency": 0,
        "compound": 0,
        "explicit_seed": 0,
    }
    for risk in catalog["risks"]:
        route = "explicit_seed" if risk["risk_kind"] == "explicit_seed_risk" else "direct"
        risk["route_type"] = route
        catalog["route_inventory"][route] += 1

    invariant_by_id = {item["invariant_id"]: item for item in pack["operational_invariants"]}
    categories = pack.get("risk_categories", [])
    likelihood_models = pack.get("likelihood_models", [])

    for dependency in pack.get("dependency_links", []):
        support = invariant_by_id[dependency["support_invariant_id"]]
        target = invariant_by_id[dependency["target_invariant_id"]]
        risk_id = f"risk__{target['invariant_id']}__dependency__{dependency['dependency_id']}"
        pressure_id = f"dependency::{dependency['dependency_id']}"
        risk, category_route = risk_body(
            target,
            pressure_id,
            "dependency_support_loss",
            categories,
            likelihood_models,
            risk_id,
        )
        risk.update({
            "route_type": "dependency",
            "dependency_id": dependency["dependency_id"],
            "support_parent_invariant_id": support["invariant_id"],
            "support_parent_invariant_digest": BASE.canonical_digest(support),
            "support_ancestry_edge": f"{support['invariant_id']}->{risk_id}",
            "dependency_description": dependency["description"],
        })
        add_open_seat_residue(catalog, risk, category_route)
        catalog["risks"].append(risk)
        catalog["route_inventory"]["dependency"] += 1

    for compound in pack.get("compound_pressures", []):
        for invariant_id in compound["affected_invariants"]:
            invariant = invariant_by_id[invariant_id]
            risk_id = f"risk__{invariant_id}__compound__{compound['compound_id']}"
            pressure_id = f"compound::{compound['compound_id']}"
            risk, category_route = risk_body(
                invariant,
                pressure_id,
                f"compound_{compound['combination_rule']}",
                categories,
                likelihood_models,
                risk_id,
            )
            risk.update({
                "route_type": "compound",
                "compound_id": compound["compound_id"],
                "member_pressure_ids": list(compound["member_pressure_ids"]),
                "combination_rule": compound["combination_rule"],
                "compound_description": compound["description"],
            })
            add_open_seat_residue(catalog, risk, category_route)
            catalog["risks"].append(risk)
            catalog["route_inventory"]["compound"] += 1

    catalog["risks"].sort(key=lambda item: item["risk_id"])
    return catalog


def extension_fatal_residue(pack: dict[str, Any], catalog: dict[str, Any]) -> list[dict[str, Any]]:
    invariant_by_id = {item["invariant_id"]: item for item in pack["operational_invariants"]}
    pressure_ids = {item["pressure_id"] for item in pack.get("admitted_pressures", [])}
    fatal: list[dict[str, Any]] = []
    for risk in catalog.get("risks", []):
        if risk.get("route_type") == "dependency":
            support_id = risk.get("support_parent_invariant_id")
            if not support_id:
                fatal.append({"code": "support_parent_invariant_missing", "risk_id": risk["risk_id"]})
                continue
            support = invariant_by_id.get(support_id)
            if support is None:
                fatal.append({"code": "support_parent_invariant_unknown", "risk_id": risk["risk_id"]})
                continue
            if risk.get("support_parent_invariant_digest") != BASE.canonical_digest(support):
                fatal.append({"code": "support_parent_digest_mismatch", "risk_id": risk["risk_id"]})
            expected_edge = f"{support_id}->{risk['risk_id']}"
            if risk.get("support_ancestry_edge") != expected_edge:
                fatal.append({"code": "support_ancestry_edge_failure", "risk_id": risk["risk_id"]})
        if risk.get("route_type") == "compound":
            members = risk.get("member_pressure_ids", [])
            if len(members) < 2:
                fatal.append({"code": "compound_members_missing", "risk_id": risk["risk_id"]})
            for pressure_id in members:
                if pressure_id not in pressure_ids:
                    fatal.append({
                        "code": "compound_member_pressure_unknown",
                        "risk_id": risk["risk_id"],
                        "pressure_id": pressure_id,
                    })
    return fatal


def validate_extended_catalog(
    pack: dict[str, Any],
    catalog: dict[str, Any],
    operator: type,
    control_name: str,
) -> dict[str, Any]:
    normalized = normalize_v0_2_to_v0_1(pack)
    receipt = BASE.validate_catalog(normalized, catalog, operator, control_name)
    extension_fatal = extension_fatal_residue(pack, catalog)
    extra_ancestry_edges: list[str] = []
    recovered_support_parent_count = 0
    for risk in catalog.get("risks", []):
        if risk.get("route_type") == "dependency" and risk.get("support_ancestry_edge"):
            extra_ancestry_edges.append(risk["support_ancestry_edge"])
            recovered_support_parent_count += 1
        if risk.get("route_type") == "compound":
            extra_ancestry_edges.extend(
                f"pressure::{pressure_id}->{risk['risk_id']}"
                for pressure_id in risk.get("member_pressure_ids", [])
            )
    receipt["runtime_cycle"]["sort"]["ancestry_edges"] = sorted(set(
        list(receipt["runtime_cycle"]["sort"]["ancestry_edges"]) + extra_ancestry_edges
    ))
    receipt["recovered_target_parent_count"] = receipt["recovered_parent_count"]
    receipt["recovered_support_parent_count"] = recovered_support_parent_count
    receipt["recovered_parent_count"] += recovered_support_parent_count
    receipt["multi_parent_ancestry_edges"] = sorted(extra_ancestry_edges)
    if extension_fatal:
        receipt["fatal_residue"].extend(extension_fatal)
        receipt["closure_status"] = "REJECTED"
        receipt["carried_residue_codes"] = sorted(set(
            receipt["carried_residue_codes"] + [item["code"] for item in extension_fatal]
        ))
        receipt["runtime_cycle"]["recover"]["recovered_class"] = "UNRESOLVED"
        receipt["runtime_cycle"]["compile"]["executable_state"] = "UNSEATED"
        receipt["runtime_cycle"]["compile"]["admitted_tools"] = []
        receipt["runtime_cycle"]["compile"]["next_routes"] = [
            "repair_multi_parent_ancestry_before_reseat"
        ]
        receipt["runtime_cycle"]["sort"]["carried_residue"] = receipt["carried_residue_codes"]
    receipt["route_inventory"] = catalog.get("route_inventory", {})
    receipt["schema"] = "pie-risk-bedrock-validation-receipt-v0.2"
    return receipt


def identity_signature(catalog: dict[str, Any]) -> list[tuple[Any, ...]]:
    return sorted(
        (
            risk["risk_id"],
            risk.get("route_type"),
            risk.get("parent_invariant_id"),
            risk.get("support_parent_invariant_id"),
            tuple(risk.get("member_pressure_ids", [])),
            risk.get("pressure_id"),
        )
        for risk in catalog["risks"]
    )


def run(run_root: Path) -> dict[str, Any]:
    operator = BASE.load_pie_operator()

    household_pack = BASE.read_json(HOUSEHOLD_INPUT)
    BASE.validate_pack(household_pack)
    household_catalog = BASE.derive_catalog(household_pack)
    household_receipt = BASE.validate_catalog(
        household_pack,
        household_catalog,
        operator,
        "cycle_0001_household_replay",
    )

    water_pack = BASE.read_json(WATER_INPUT)
    water_catalog = derive_extended_catalog(water_pack)
    water_receipt = validate_extended_catalog(
        water_pack,
        water_catalog,
        operator,
        "cycle_0002_second_domain_projection",
    )

    refined_categories_pack = copy.deepcopy(water_pack)
    refined_categories_pack["risk_categories"] = [
        {
            "category_id": f"accepted_category__{invariant['scope']}",
            "match": {"invariant_id": invariant["invariant_id"]},
        }
        for invariant in water_pack["operational_invariants"]
    ]
    refined_categories_catalog = derive_extended_catalog(refined_categories_pack)
    category_non_erasure = (
        identity_signature(water_catalog) == identity_signature(refined_categories_catalog)
        and all(
            risk["category"]["derivation_route"] == "explicit_rule"
            for risk in refined_categories_catalog["risks"]
        )
    )

    expanded_household_pack = copy.deepcopy(household_pack)
    expanded_household_pack["admitted_pressures"].append({
        "pressure_id": "temporary_contract_loss",
        "kind": "negative_level_shift",
        "target_metric": "monthly_income",
        "affected_invariants": ["monthly_income_floor"],
        "description": "A second admitted route crosses the same income invariant boundary.",
    })
    expanded_household_catalog = BASE.derive_catalog(expanded_household_pack)
    original_ids = {risk["risk_id"] for risk in household_catalog["risks"]}
    expanded_ids = {risk["risk_id"] for risk in expanded_household_catalog["risks"]}
    pressure_expansion_monotonicity = original_ids < expanded_ids

    corrupted_catalog = copy.deepcopy(water_catalog)
    dependency_risk = next(
        risk for risk in corrupted_catalog["risks"] if risk.get("route_type") == "dependency"
    )
    dependency_risk.pop("support_parent_invariant_id", None)
    corrupted_receipt = validate_extended_catalog(
        water_pack,
        corrupted_catalog,
        operator,
        "dependency_parent_corruption_control",
    )
    dependency_negative_control = (
        corrupted_receipt["closure_status"] == "REJECTED"
        and any(
            item["code"] == "support_parent_invariant_missing"
            for item in corrupted_receipt["fatal_residue"]
        )
    )

    household_accepted = household_receipt["closure_status"] in {
        "ACCEPTED",
        "ACCEPTED_WITH_RESIDUE",
    }
    water_accepted = water_receipt["closure_status"] in {
        "ACCEPTED",
        "ACCEPTED_WITH_RESIDUE",
    }
    passed = all([
        household_accepted,
        water_accepted,
        category_non_erasure,
        pressure_expansion_monotonicity,
        dependency_negative_control,
    ])

    BASE.write_json(run_root / "household_replay" / "derived_risk_catalog.json", household_catalog)
    BASE.write_json(run_root / "household_replay" / "validation_receipt.json", household_receipt)
    BASE.write_json(run_root / "water_service" / "derived_risk_catalog.json", water_catalog)
    BASE.write_json(run_root / "water_service" / "validation_receipt.json", water_receipt)
    BASE.write_json(
        run_root / "controls" / "category_refinement_catalog.json",
        refined_categories_catalog,
    )
    BASE.write_json(
        run_root / "controls" / "pressure_expansion_catalog.json",
        expanded_household_catalog,
    )
    BASE.write_json(run_root / "controls" / "corrupted_dependency_catalog.json", corrupted_catalog)
    BASE.write_json(run_root / "controls" / "corrupted_dependency_receipt.json", corrupted_receipt)

    summary = {
        "schema": "pie-risk-analysis-cycle-summary-v0.2",
        "cycle_id": "risk_analysis_cycle_0002",
        "status": "PASS" if passed else "FAIL",
        "theorem_id": "minimum_bedrock_for_universal_operational_risk_v0_1",
        "parent_theorem_id": "risk_as_recoverable_operational_invariant_violation_v0_1",
        "domain_replays": {
            "monthly_payment_viability": household_receipt["closure_status"],
            "community_water_service": water_receipt["closure_status"],
        },
        "water_route_inventory": water_catalog["route_inventory"],
        "category_non_erasure": category_non_erasure,
        "pressure_expansion_monotonicity": pressure_expansion_monotonicity,
        "dependency_parent_corruption_rejected": dependency_negative_control,
        "corrupted_closure": corrupted_receipt["closure_status"],
        "promotion_state": "CROSS_DOMAIN_PORTABILITY_VALIDATED_FOR_TWO_EXECUTED_PACKS_GLOBAL_PROMOTION_OPEN",
        "next_routes": [
            "seat_observation_and_evidence_contract",
            "seat_likelihood_calibration_adapter",
            "test_non_numeric_and_multi_label_invariants",
            "expand_dependency_cycle_and_common_cause_controls",
        ],
    }
    BASE.write_json(run_root / "cycle_summary.json", summary)
    if not passed:
        raise RuntimeError("Cycle 0002 refinement controls did not all pass")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-root", type=Path, default=DEFAULT_RUN_ROOT)
    arguments = parser.parse_args()
    try:
        summary = run(arguments.run_root.resolve())
    except Exception as error:
        print(f"risk analysis Cycle 0002 failed: {error}", file=sys.stderr)
        return 1
    print(f"status: {summary['status']}")
    print(f"household replay: {summary['domain_replays']['monthly_payment_viability']}")
    print(f"water replay: {summary['domain_replays']['community_water_service']}")
    print(f"category non-erasure: {summary['category_non_erasure']}")
    print(f"pressure expansion monotonicity: {summary['pressure_expansion_monotonicity']}")
    print(f"dependency corruption rejected: {summary['dependency_parent_corruption_rejected']}")
    print(f"artifacts: {arguments.run_root.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
