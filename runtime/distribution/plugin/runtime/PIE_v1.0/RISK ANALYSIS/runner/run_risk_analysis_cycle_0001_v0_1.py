from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import json
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Any


LANE_ROOT = Path(__file__).resolve().parents[1]
WORKSPACE_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_INPUT = LANE_ROOT / "examples" / "monthly_payment_viability" / "invariant_pack.json"
DEFAULT_RUN_ROOT = LANE_ROOT / "runs" / "cycle_0001"
OPERATOR_PATH = WORKSPACE_ROOT / "operators" / "pie_main_operator_v1_8.py"

COMPLEMENT = {
    ">=": "<",
    ">": "<=",
    "<=": ">",
    "<": ">=",
    "==": "!=",
    "!=": "==",
}

BENIGN_RESIDUE = {
    "category_auto_derived",
    "likelihood_unseated",
    "pressure_coverage_not_claimed_complete",
}


def read_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8-sig") as handle:
        return json.load(handle)


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, sort_keys=True)
        handle.write("\n")


def canonical_digest(payload: Any) -> str:
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def load_pie_operator() -> type:
    spec = importlib.util.spec_from_file_location("pie_risk_operator_v1_8", OPERATOR_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load PIE operator from {OPERATOR_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module.PIEMainOperatorV18


def validate_pack(pack: dict[str, Any]) -> None:
    errors: list[str] = []
    if pack.get("schema") != "pie-risk-operational-invariant-pack-v0.1":
        errors.append("unsupported schema")
    if not pack.get("pack_id"):
        errors.append("pack_id is required")
    domain = pack.get("domain_binding", {})
    if not domain.get("domain_id") or not domain.get("domain_label"):
        errors.append("domain_binding requires domain_id and domain_label")
    invariants = pack.get("operational_invariants", [])
    if not invariants:
        errors.append("at least one operational invariant is required")
    if not pack.get("admitted_pressures") and not pack.get("seed_risks"):
        errors.append("at least one admitted pressure or seed risk is required")

    invariant_ids: set[str] = set()
    for invariant in invariants:
        required = {
            "invariant_id",
            "statement",
            "scope",
            "metric",
            "comparator",
            "threshold",
            "unit",
            "horizon",
            "consequence",
            "observables",
        }
        missing = sorted(required - invariant.keys())
        if missing:
            errors.append(f"invariant missing fields: {missing}")
            continue
        invariant_id = invariant["invariant_id"]
        if invariant_id in invariant_ids:
            errors.append(f"duplicate invariant_id: {invariant_id}")
        invariant_ids.add(invariant_id)
        if invariant["comparator"] not in COMPLEMENT:
            errors.append(f"unsupported comparator for {invariant_id}: {invariant['comparator']}")
        if not invariant.get("observables"):
            errors.append(f"invariant {invariant_id} has no observables")
        consequence = invariant.get("consequence", {})
        for field in ("end_state_id", "description", "severity_ordinal"):
            if field not in consequence:
                errors.append(f"invariant {invariant_id} consequence missing {field}")

    pressure_ids: set[str] = set()
    for pressure in pack.get("admitted_pressures", []):
        for field in ("pressure_id", "kind", "target_metric"):
            if not pressure.get(field):
                errors.append(f"pressure missing {field}")
        pressure_id = pressure.get("pressure_id")
        if pressure_id in pressure_ids:
            errors.append(f"duplicate pressure_id: {pressure_id}")
        if pressure_id:
            pressure_ids.add(pressure_id)
        for invariant_id in pressure.get("affected_invariants", []):
            if invariant_id not in invariant_ids:
                errors.append(f"pressure {pressure_id} references unknown invariant {invariant_id}")

    if errors:
        raise ValueError("; ".join(errors))


def compatible(invariant: dict[str, Any], pressure: dict[str, Any]) -> bool:
    named = pressure.get("affected_invariants", [])
    return invariant["invariant_id"] in named or invariant["metric"] == pressure["target_metric"]


def category_for(
    invariant: dict[str, Any],
    pressure: dict[str, Any],
    categories: list[dict[str, Any]],
) -> tuple[str, str]:
    for category in categories:
        match = category.get("match", {})
        checks = {
            "invariant_id": invariant["invariant_id"],
            "metric": invariant["metric"],
            "scope": invariant["scope"],
            "pressure_kind": pressure["kind"],
            "end_state_id": invariant["consequence"]["end_state_id"],
        }
        if all(checks.get(key) == value for key, value in match.items()):
            return category["category_id"], "explicit_rule"
    category_id = f"{invariant['scope']}__{invariant['consequence']['end_state_id']}"
    return category_id, "derived_from_scope_and_consequence"


def likelihood_for(pressure_id: str, models: list[dict[str, Any]]) -> dict[str, Any]:
    for model in models:
        if model.get("target_pressure_id") == pressure_id:
            return {
                "state": "SEATED_MODEL",
                "model_id": model["model_id"],
                "model_kind": model["model_kind"],
                "provenance": model["provenance"],
            }
    return {
        "state": "UNSEATED",
        "read": "possible risk is derived, but no probability measure or calibration model is admitted",
    }


def derive_catalog(pack: dict[str, Any]) -> dict[str, Any]:
    categories = pack.get("risk_categories", [])
    likelihood_models = pack.get("likelihood_models", [])
    risks: list[dict[str, Any]] = []
    residue: list[dict[str, Any]] = []

    for invariant in pack["operational_invariants"]:
        matching_pressures = [
            pressure
            for pressure in pack.get("admitted_pressures", [])
            if compatible(invariant, pressure)
        ]
        for pressure in matching_pressures:
            category_id, category_route = category_for(invariant, pressure, categories)
            likelihood = likelihood_for(pressure["pressure_id"], likelihood_models)
            risk_id = f"risk__{invariant['invariant_id']}__{pressure['pressure_id']}"
            risk_residue: list[str] = []
            if category_route != "explicit_rule":
                risk_residue.append("category_auto_derived")
                residue.append({
                    "code": "category_auto_derived",
                    "risk_id": risk_id,
                    "read": "category is a recoverable quotient proposal, not yet a domain-owner taxonomy",
                })
            if likelihood["state"] == "UNSEATED":
                risk_residue.append("likelihood_unseated")
                residue.append({
                    "code": "likelihood_unseated",
                    "risk_id": risk_id,
                    "read": "risk possibility is seated without inventing a probability",
                })
            risks.append({
                "risk_id": risk_id,
                "risk_kind": "operational_invariant_boundary_violation",
                "parent_invariant_id": invariant["invariant_id"],
                "parent_invariant_digest": canonical_digest(invariant),
                "pressure_id": pressure["pressure_id"],
                "pressure_kind": pressure["kind"],
                "protected_predicate": {
                    "metric": invariant["metric"],
                    "comparator": invariant["comparator"],
                    "threshold": invariant["threshold"],
                    "unit": invariant["unit"],
                },
                "violation_predicate": {
                    "metric": invariant["metric"],
                    "comparator": COMPLEMENT[invariant["comparator"]],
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
                "likelihood": likelihood,
                "ancestry_edge": f"{invariant['invariant_id']}->{risk_id}",
                "residue": risk_residue,
            })

    for seed in pack.get("seed_risks", []):
        invariant = next(
            (item for item in pack["operational_invariants"] if item["invariant_id"] == seed["parent_invariant_id"]),
            None,
        )
        if invariant is None:
            residue.append({
                "code": "seed_parent_invariant_missing",
                "seed_risk_id": seed.get("seed_risk_id"),
            })
            continue
        risk_id = f"risk__seed__{seed['seed_risk_id']}"
        risks.append({
            "risk_id": risk_id,
            "risk_kind": "explicit_seed_risk",
            "parent_invariant_id": invariant["invariant_id"],
            "parent_invariant_digest": canonical_digest(invariant),
            "pressure_id": seed["pressure_id"],
            "pressure_kind": seed.get("pressure_kind", "explicit_seed"),
            "protected_predicate": {
                "metric": invariant["metric"],
                "comparator": invariant["comparator"],
                "threshold": invariant["threshold"],
                "unit": invariant["unit"],
            },
            "violation_predicate": {
                "metric": invariant["metric"],
                "comparator": COMPLEMENT[invariant["comparator"]],
                "threshold": invariant["threshold"],
                "unit": invariant["unit"],
            },
            "horizon": invariant["horizon"],
            "consequence": invariant["consequence"],
            "observables": invariant["observables"],
            "category": {
                "category_id": seed.get(
                    "category_id",
                    f"{invariant['scope']}__{invariant['consequence']['end_state_id']}",
                ),
                "derivation_route": "explicit_seed",
            },
            "likelihood": seed.get("likelihood", {"state": "UNSEATED"}),
            "ancestry_edge": f"{invariant['invariant_id']}->{risk_id}",
            "residue": list(seed.get("residue", [])),
        })

    residue.append({
        "code": "pressure_coverage_not_claimed_complete",
        "read": "the catalog is complete only relative to the admitted pressure family",
    })
    return {
        "schema": "pie-derived-risk-catalog-v0.1",
        "catalog_id": f"risk_catalog__{pack['pack_id']}",
        "source_pack_id": pack["pack_id"],
        "source_pack_digest": canonical_digest(pack),
        "domain_binding": pack["domain_binding"],
        "theorem_id": "risk_as_recoverable_operational_invariant_violation_v0_1",
        "relative_completeness_domain": {
            "invariant_ids": [item["invariant_id"] for item in pack["operational_invariants"]],
            "pressure_ids": [item["pressure_id"] for item in pack.get("admitted_pressures", [])],
            "claim": "complete_only_if_admitted_pressure_family_covers_all_admitted_reachable_violation_routes",
        },
        "risks": risks,
        "residue": residue,
    }


def structural_signature(catalog: dict[str, Any]) -> list[dict[str, Any]]:
    return sorted(
        (
            {
                "risk_id": risk["risk_id"],
                "risk_kind": risk["risk_kind"],
                "pressure_kind": risk["pressure_kind"],
                "protected_comparator": risk["protected_predicate"]["comparator"],
                "violation_comparator": risk["violation_predicate"]["comparator"],
                "category_route": risk["category"]["derivation_route"],
            }
            for risk in catalog["risks"]
        ),
        key=lambda item: item["risk_id"],
    )


def validate_catalog(
    pack: dict[str, Any],
    catalog: dict[str, Any],
    operator: type,
    control_name: str,
) -> dict[str, Any]:
    invariant_by_id = {item["invariant_id"]: item for item in pack["operational_invariants"]}
    fatal_residue: list[dict[str, Any]] = []
    ancestry_edges: list[str] = []

    for risk in catalog.get("risks", []):
        parent_id = risk.get("parent_invariant_id")
        if not parent_id:
            fatal_residue.append({"code": "parent_invariant_missing", "risk_id": risk.get("risk_id")})
            continue
        invariant = invariant_by_id.get(parent_id)
        if invariant is None:
            fatal_residue.append({"code": "parent_invariant_unknown", "risk_id": risk.get("risk_id")})
            continue
        if risk.get("parent_invariant_digest") != canonical_digest(invariant):
            fatal_residue.append({"code": "parent_invariant_digest_mismatch", "risk_id": risk.get("risk_id")})
        expected_complement = COMPLEMENT[invariant["comparator"]]
        if risk.get("violation_predicate", {}).get("comparator") != expected_complement:
            fatal_residue.append({"code": "predicate_complement_failure", "risk_id": risk.get("risk_id")})
        expected_edge = f"{parent_id}->{risk.get('risk_id')}"
        if risk.get("ancestry_edge") != expected_edge:
            fatal_residue.append({"code": "ancestry_edge_failure", "risk_id": risk.get("risk_id")})
        else:
            ancestry_edges.append(expected_edge)

    if not catalog.get("risks"):
        fatal_residue.append({"code": "empty_risk_catalog"})

    carried = list(catalog.get("residue", [])) + fatal_residue
    residue_codes = sorted({item["code"] for item in carried})
    nonfatal_only = set(residue_codes).issubset(BENIGN_RESIDUE)
    if fatal_residue:
        closure_status = "REJECTED"
    elif carried and nonfatal_only:
        closure_status = "ACCEPTED_WITH_RESIDUE"
    elif carried:
        closure_status = "REJECTED"
    else:
        closure_status = "ACCEPTED"

    accepted = closure_status in {"ACCEPTED", "ACCEPTED_WITH_RESIDUE"}
    categories = sorted({risk["category"]["category_id"] for risk in catalog.get("risks", [])})
    separators = sorted({risk["consequence"]["end_state_id"] for risk in catalog.get("risks", [])})
    closure = operator.runtime_closure_cycle(
        state_signature=pack["pack_id"],
        descendants=[risk["risk_id"] for risk in catalog.get("risks", [])],
        lawful_route="operational_invariant_to_risk_projection",
        same_operation_classes=categories,
        real_separators=separators,
        ancestry_edges=ancestry_edges,
        carried_residue=residue_codes,
        recovered_class=(
            f"operational_invariant_family({pack['pack_id']})" if accepted else "UNRESOLVED"
        ),
        recovery_kind="exact_parent_invariant_recovery_from_risk_receipts",
        primitive_fiber_active=False,
        executable_state=(catalog["catalog_id"] if accepted else "UNSEATED"),
        admitted_tools=("risk_invariant_derivation_v0_1",) if accepted else (),
        next_routes=(
            ("calibrate_likelihood", "monitor_invariant_boundaries", "expand_pressure_cover")
            if accepted
            else ("repair_ancestry_or_predicate_before_reseat",)
        ),
    )
    return {
        "schema": "pie-risk-theorem-validation-receipt-v0.1",
        "control_name": control_name,
        "closure_status": closure_status,
        "theorem_id": catalog.get("theorem_id"),
        "source_pack_id": pack["pack_id"],
        "catalog_id": catalog.get("catalog_id"),
        "risk_count": len(catalog.get("risks", [])),
        "recovered_parent_count": len(ancestry_edges),
        "fatal_residue": fatal_residue,
        "carried_residue_codes": residue_codes,
        "runtime_cycle": asdict(closure),
    }


def run(input_path: Path, run_root: Path) -> dict[str, Any]:
    pack = read_json(input_path)
    validate_pack(pack)
    operator = load_pie_operator()

    clean_catalog = derive_catalog(pack)
    clean_receipt = validate_catalog(pack, clean_catalog, operator, "clean_projection")

    relabeled_pack = copy.deepcopy(pack)
    relabeled_pack["domain_binding"]["domain_id"] = "structure_preserving_relabel_control"
    relabeled_pack["domain_binding"]["domain_label"] = "renamed domain"
    relabeled_catalog = derive_catalog(relabeled_pack)
    domain_neutrality = structural_signature(clean_catalog) == structural_signature(relabeled_catalog)

    corrupted_catalog = copy.deepcopy(clean_catalog)
    if not corrupted_catalog["risks"]:
        raise RuntimeError("negative control requires at least one derived risk")
    corrupted_catalog["risks"][0].pop("parent_invariant_id", None)
    corrupted_receipt = validate_catalog(pack, corrupted_catalog, operator, "missing_parent_negative_control")

    clean_accepted = clean_receipt["closure_status"] in {"ACCEPTED", "ACCEPTED_WITH_RESIDUE"}
    negative_rejected = corrupted_receipt["closure_status"] == "REJECTED"
    negative_code_present = any(
        item["code"] == "parent_invariant_missing"
        for item in corrupted_receipt["fatal_residue"]
    )
    passed = clean_accepted and negative_rejected and negative_code_present and domain_neutrality

    write_json(run_root / "input" / "invariant_pack.json", pack)
    write_json(run_root / "clean" / "derived_risk_catalog.json", clean_catalog)
    write_json(run_root / "clean" / "theorem_validation_receipt.json", clean_receipt)
    write_json(run_root / "controls" / "domain_relabel_catalog.json", relabeled_catalog)
    write_json(run_root / "corrupted" / "derived_risk_catalog.json", corrupted_catalog)
    write_json(run_root / "corrupted" / "theorem_validation_receipt.json", corrupted_receipt)

    summary = {
        "schema": "pie-risk-analysis-cycle-summary-v0.1",
        "cycle_id": "risk_analysis_cycle_0001",
        "status": "PASS" if passed else "FAIL",
        "theorem_id": "risk_as_recoverable_operational_invariant_violation_v0_1",
        "pack_id": pack["pack_id"],
        "clean_closure": clean_receipt["closure_status"],
        "clean_risk_count": clean_receipt["risk_count"],
        "clean_residue": clean_receipt["carried_residue_codes"],
        "domain_relabel_invariance": domain_neutrality,
        "corrupted_closure": corrupted_receipt["closure_status"],
        "corrupted_fatal_residue": [item["code"] for item in corrupted_receipt["fatal_residue"]],
        "relative_completeness_boundary": "declared_invariants_x_admitted_pressure_compatibility_only",
        "next_routes": [
            "calibrate_likelihood",
            "add_dependency_and_compound_pressure_generation",
            "test_second_domain_binding",
            "promote_theorem_only_after_cross_domain_replay",
        ],
    }
    write_json(run_root / "cycle_summary.json", summary)
    if not passed:
        raise RuntimeError("Cycle 0001 did not satisfy its clean, relabel, and corruption controls")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--run-root", type=Path, default=DEFAULT_RUN_ROOT)
    arguments = parser.parse_args()
    try:
        summary = run(arguments.input.resolve(), arguments.run_root.resolve())
    except Exception as error:
        print(f"risk analysis Cycle 0001 failed: {error}", file=sys.stderr)
        return 1
    print(f"status: {summary['status']}")
    print(f"clean closure: {summary['clean_closure']}")
    print(f"risk count: {summary['clean_risk_count']}")
    print(f"domain relabel invariance: {summary['domain_relabel_invariance']}")
    print(f"corrupted closure: {summary['corrupted_closure']}")
    print(f"artifacts: {arguments.run_root.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
