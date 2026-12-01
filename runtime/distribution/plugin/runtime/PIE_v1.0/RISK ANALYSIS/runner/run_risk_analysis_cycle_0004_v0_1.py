from __future__ import annotations

import argparse
import copy
import importlib.util
import sys
from dataclasses import asdict
from itertools import combinations
from pathlib import Path
from typing import Any


LANE_ROOT = Path(__file__).resolve().parents[1]
BASE_RUNNER_PATH = LANE_ROOT / "runner" / "run_risk_analysis_cycle_0003_v0_1.py"
DEFAULT_PACK = LANE_ROOT / "examples" / "controlled_access_service" / "invariant_pack.json"
DEFAULT_REGISTRY = (
    LANE_ROOT
    / "examples"
    / "controlled_access_service"
    / "likelihood_adapter_registry.json"
)
DEFAULT_RUN_ROOT = LANE_ROOT / "runs" / "cycle_0004"

ALLOWED_KINDS = {
    "empirical_rate",
    "declared_probability_model",
    "scenario_weight",
    "ordinal_class",
}


def load_base_runner() -> Any:
    spec = importlib.util.spec_from_file_location("risk_analysis_cycle_0003_base", BASE_RUNNER_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load Cycle 0003 runner from {BASE_RUNNER_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


BASE = load_base_runner()
CORE = BASE.BASE.BASE


def validate_registry(registry: dict[str, Any], pack: dict[str, Any]) -> None:
    if registry.get("schema") != "pie-risk-likelihood-adapter-registry-v0.1":
        raise ValueError("unsupported likelihood adapter registry schema")
    if not registry.get("registry_id"):
        raise ValueError("registry_id is required")
    if registry.get("domain_id") != pack["domain_binding"]["domain_id"]:
        raise ValueError("likelihood registry domain_id does not match the risk pack")
    if registry.get("completeness_claim") != "ADMITTED_ADAPTERS_ONLY":
        raise ValueError("registry completeness must remain ADMITTED_ADAPTERS_ONLY")
    if not registry.get("adapters"):
        raise ValueError("at least one likelihood adapter is required")
    adapter_ids: set[str] = set()
    for adapter in registry["adapters"]:
        adapter_id = adapter.get("adapter_id")
        if not adapter_id:
            raise ValueError("every adapter requires adapter_id")
        if adapter_id in adapter_ids:
            raise ValueError(f"duplicate adapter_id: {adapter_id}")
        adapter_ids.add(adapter_id)


def reject(adapter: dict[str, Any], code: str, read: str) -> dict[str, Any]:
    return {
        "adapter_id": adapter.get("adapter_id"),
        "target_pressure_id": adapter.get("target_pressure_id"),
        "model_kind": adapter.get("model_kind"),
        "state": "REJECTED",
        "residue_code": code,
        "read": read,
        "adapter_digest": CORE.canonical_digest(adapter),
    }


def positive_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0


def nonnegative_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and value >= 0


def assess_adapter(
    adapter: dict[str, Any], risk_by_pressure: dict[str, list[dict[str, Any]]]
) -> dict[str, Any]:
    required = {
        "adapter_id",
        "target_pressure_id",
        "model_kind",
        "scope",
        "horizon",
        "parameters",
        "provenance",
    }
    missing = sorted(required - adapter.keys())
    if missing:
        return reject(adapter, "likelihood_adapter_fields_missing", f"missing fields: {missing}")

    kind = adapter["model_kind"]
    if kind not in ALLOWED_KINDS:
        return reject(
            adapter,
            "likelihood_route_unknown",
            "unknown likelihood routes are rejected rather than inferred or optimized",
        )
    target_risks = risk_by_pressure.get(adapter["target_pressure_id"], [])
    if not target_risks:
        return reject(
            adapter,
            "likelihood_target_pressure_unknown",
            "target pressure does not recover any risk in the admitted catalog",
        )

    scope = adapter.get("scope")
    if not isinstance(scope, dict) or not scope.get("population") or not scope.get("conditions"):
        return reject(adapter, "likelihood_scope_missing", "population and conditions are required")
    horizon = adapter.get("horizon")
    if (
        not isinstance(horizon, dict)
        or not positive_number(horizon.get("value"))
        or not horizon.get("unit")
    ):
        return reject(adapter, "likelihood_horizon_invalid", "positive typed horizon is required")
    provenance = adapter.get("provenance")
    if (
        not isinstance(provenance, dict)
        or not isinstance(provenance.get("source_ids"), list)
        or not provenance.get("source_ids")
        or not provenance.get("method_id")
        or not isinstance(provenance.get("assumptions"), list)
    ):
        return reject(
            adapter,
            "likelihood_provenance_missing",
            "source ids, method id, and assumption list are required",
        )

    parameters = adapter.get("parameters", {})
    output: dict[str, Any]
    if kind == "empirical_rate":
        event_count = parameters.get("event_count")
        exposure = parameters.get("exposure")
        if not nonnegative_number(event_count):
            return reject(
                adapter,
                "empirical_event_count_invalid",
                "empirical event count must be nonnegative",
            )
        if (
            not isinstance(exposure, dict)
            or not positive_number(exposure.get("value"))
            or not exposure.get("unit")
        ):
            return reject(
                adapter,
                "empirical_exposure_invalid",
                "empirical rate requires positive typed exposure",
            )
        output = {
            "measure_class": "empirical_rate",
            "value": event_count / exposure["value"],
            "unit": f"event_per_{exposure['unit']}",
            "event_count": event_count,
            "exposure": copy.deepcopy(exposure),
            "semantics": "observed_event_rate_not_horizon_probability",
        }
    elif kind == "declared_probability_model":
        probability = parameters.get("probability")
        if not nonnegative_number(probability) or probability > 1:
            return reject(
                adapter,
                "declared_probability_invalid",
                "declared model probability must lie in [0, 1]",
            )
        if not parameters.get("conditioning_statement") or not parameters.get(
            "model_validation_state"
        ):
            return reject(
                adapter,
                "declared_probability_context_missing",
                "conditioning and model validation state are required",
            )
        output = {
            "measure_class": "declared_probability",
            "value": probability,
            "unit": "probability",
            "conditioning_statement": parameters["conditioning_statement"],
            "model_validation_state": parameters["model_validation_state"],
            "semantics": "model_output_under_declared_conditions",
        }
    elif kind == "scenario_weight":
        weight = parameters.get("weight")
        if not nonnegative_number(weight) or weight > 1:
            return reject(adapter, "scenario_weight_invalid", "scenario weight must lie in [0, 1]")
        if (
            not parameters.get("scenario_set_id")
            or not parameters.get("scenario_id")
            or parameters.get("semantics") != "planning_weight_not_frequency"
        ):
            return reject(
                adapter,
                "scenario_contract_missing",
                "scenario set, scenario id, and planning-only semantics are required",
            )
        output = {
            "measure_class": "scenario_weight",
            "value": weight,
            "unit": "planning_weight",
            "scenario_set_id": parameters["scenario_set_id"],
            "scenario_id": parameters["scenario_id"],
            "semantics": "planning_weight_not_frequency",
        }
    else:
        labels = parameters.get("ordered_labels")
        label = parameters.get("label")
        if (
            not parameters.get("scale_id")
            or not isinstance(labels, list)
            or len(labels) < 2
            or len(set(labels)) != len(labels)
            or label not in labels
        ):
            return reject(
                adapter,
                "ordinal_scale_invalid",
                "ordinal route requires a unique ordered scale and a member label",
            )
        output = {
            "measure_class": "ordinal_class",
            "label": label,
            "scale_id": parameters["scale_id"],
            "ordered_labels": copy.deepcopy(labels),
            "semantics": "ordered_label_without_numeric_spacing",
        }

    risk_ids = sorted(risk["risk_id"] for risk in target_risks)
    measure_unit = output.get("unit", output.get("scale_id"))
    comparison_contract = {
        "measure_class": output["measure_class"],
        "scope": scope,
        "horizon": horizon,
        "measure_unit": measure_unit,
    }
    return {
        "adapter_id": adapter["adapter_id"],
        "target_pressure_id": adapter["target_pressure_id"],
        "target_risk_ids": risk_ids,
        "model_kind": kind,
        "state": "ADMITTED",
        "measure_output": output,
        "scope": copy.deepcopy(scope),
        "horizon": copy.deepcopy(horizon),
        "provenance": copy.deepcopy(provenance),
        "adapter_digest": CORE.canonical_digest(adapter),
        "comparison_key": CORE.canonical_digest(comparison_contract),
        "ancestry_edges": [f"adapter::{adapter['adapter_id']}->risk::{risk_id}" for risk_id in risk_ids],
        "provenance_edges": [
            f"source::{source_id}->adapter::{adapter['adapter_id']}"
            for source_id in sorted(provenance["source_ids"])
        ],
    }


def build_comparisons(assessments: list[dict[str, Any]]) -> list[dict[str, Any]]:
    admitted = [row for row in assessments if row["state"] == "ADMITTED"]
    comparisons: list[dict[str, Any]] = []
    for left, right in combinations(admitted, 2):
        comparable = left["comparison_key"] == right["comparison_key"]
        comparisons.append(
            {
                "left_adapter_id": left["adapter_id"],
                "right_adapter_id": right["adapter_id"],
                "status": "COMPARABLE" if comparable else "WITHHELD_NONCOMPARABLE",
                "reason": (
                    "measure class, scope, horizon, and unit agree"
                    if comparable
                    else "measure class, scope, horizon, or unit differs"
                ),
            }
        )
    return comparisons


def derive_likelihood_catalog(
    pack: dict[str, Any], registry: dict[str, Any]
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    structural, evidence_catalog = BASE.derive_evidence_catalog(pack)
    likelihood_catalog = copy.deepcopy(evidence_catalog)
    likelihood_catalog["schema"] = "pie-derived-risk-catalog-v0.4"
    likelihood_catalog["theorem_id"] = "likelihood_as_typed_non_erasing_calibration_family_v0_1"

    risk_by_pressure: dict[str, list[dict[str, Any]]] = {}
    for risk in likelihood_catalog["risks"]:
        risk_by_pressure.setdefault(risk["pressure_id"], []).append(risk)
    assessments = [assess_adapter(adapter, risk_by_pressure) for adapter in registry.get("adapters", [])]
    assessments.sort(key=lambda item: str(item.get("adapter_id")))
    comparisons = build_comparisons(assessments)

    admitted_by_risk: dict[str, list[dict[str, Any]]] = {}
    for row in assessments:
        if row["state"] != "ADMITTED":
            continue
        for risk_id in row["target_risk_ids"]:
            admitted_by_risk.setdefault(risk_id, []).append(row)

    seated_risk_ids: set[str] = set()
    for risk in likelihood_catalog["risks"]:
        rows = sorted(admitted_by_risk.get(risk["risk_id"], []), key=lambda item: item["adapter_id"])
        if rows:
            seated_risk_ids.add(risk["risk_id"])
            risk["likelihood"] = {
                "state": "TYPED_ADAPTERS_SEATED",
                "adapter_ids": [row["adapter_id"] for row in rows],
                "measure_classes": sorted({row["measure_output"]["measure_class"] for row in rows}),
                "readouts": [
                    {
                        "adapter_id": row["adapter_id"],
                        "measure_output": copy.deepcopy(row["measure_output"]),
                        "scope": copy.deepcopy(row["scope"]),
                        "horizon": copy.deepcopy(row["horizon"]),
                    }
                    for row in rows
                ],
                "aggregation_state": "WITHHELD_NO_CROSS_MEASURE_AGGREGATOR",
            }
            risk["residue"] = [code for code in risk["residue"] if code != "likelihood_unseated"]

    likelihood_catalog["residue"] = [
        row
        for row in likelihood_catalog["residue"]
        if not (
            row.get("code") == "likelihood_unseated"
            and row.get("risk_id") in seated_risk_ids
        )
    ]
    rejected = [row for row in assessments if row["state"] == "REJECTED"]
    for row in rejected:
        likelihood_catalog["residue"].append(
            {
                "code": row["residue_code"],
                "adapter_id": row.get("adapter_id"),
                "read": row["read"],
            }
        )
    if any(row["status"] == "WITHHELD_NONCOMPARABLE" for row in comparisons):
        likelihood_catalog["residue"].append(
            {
                "code": "cross_measure_comparison_withheld",
                "read": "unlike likelihood measures remain visible without forced ranking",
            }
        )
    likelihood_catalog["residue"].append(
        {
            "code": "calibration_validity_domain_bound",
            "read": "adapter admission does not prove validity outside declared scope and horizon",
        }
    )
    likelihood_catalog["likelihood_layer"] = {
        "registry_id": registry.get("registry_id"),
        "registry_digest": CORE.canonical_digest(registry),
        "completeness_claim": registry.get("completeness_claim"),
        "adapter_assessments": assessments,
        "comparisons": comparisons,
        "global_ranking": "WITHHELD",
    }
    return structural, evidence_catalog, likelihood_catalog


def likelihood_signature(catalog: dict[str, Any]) -> list[dict[str, Any]]:
    return sorted(
        (
            {
                "adapter_id": row.get("adapter_id"),
                "state": row["state"],
                "residue_code": row.get("residue_code"),
                "measure_output": row.get("measure_output"),
                "target_risk_ids": row.get("target_risk_ids", []),
            }
            for row in catalog["likelihood_layer"]["adapter_assessments"]
        ),
        key=lambda item: str(item["adapter_id"]),
    )


def validate_likelihood_catalog(
    pack: dict[str, Any],
    structural: dict[str, Any],
    evidence_catalog: dict[str, Any],
    likelihood_catalog: dict[str, Any],
    operator: type,
    control_name: str,
) -> dict[str, Any]:
    evidence_receipt = BASE.validate_evidence_catalog(
        pack,
        structural,
        evidence_catalog,
        operator,
        f"{control_name}__evidence_parent",
    )
    assessments = likelihood_catalog["likelihood_layer"]["adapter_assessments"]
    rejected = [row for row in assessments if row["state"] == "REJECTED"]
    risk_identity_conserved = BASE.structural_signature(evidence_catalog) == BASE.structural_signature(
        likelihood_catalog
    )
    evidence_identity_conserved = BASE.evidence_signature(evidence_catalog) == BASE.evidence_signature(
        likelihood_catalog
    )
    parent_accepted = evidence_receipt["combined_closure_status"] in {
        "ACCEPTED",
        "ACCEPTED_WITH_RESIDUE",
    }
    if not parent_accepted or rejected or not risk_identity_conserved or not evidence_identity_conserved:
        status = "REJECTED"
    else:
        status = "ACCEPTED_WITH_RESIDUE"

    ancestry_edges = sorted(
        edge
        for row in assessments
        if row["state"] == "ADMITTED"
        for edge in row["ancestry_edges"] + row["provenance_edges"]
    )
    residue_codes = sorted(
        {row["code"] for row in likelihood_catalog["residue"] if row.get("code")}
    )
    closure = operator.runtime_closure_cycle(
        state_signature=likelihood_catalog["likelihood_layer"].get("registry_id") or "UNSEATED",
        descendants=[risk["risk_id"] for risk in likelihood_catalog["risks"]],
        lawful_route="declared_likelihood_adapter_to_typed_measure_readout",
        same_operation_classes=sorted(
            {
                row["measure_output"]["measure_class"]
                for row in assessments
                if row["state"] == "ADMITTED"
            }
        ),
        real_separators=sorted(
            {risk["consequence"]["end_state_id"] for risk in likelihood_catalog["risks"]}
        ),
        ancestry_edges=ancestry_edges,
        carried_residue=residue_codes,
        recovered_class=(
            f"typed_likelihood_family({likelihood_catalog['catalog_id']})"
            if status != "REJECTED"
            else "UNRESOLVED"
        ),
        recovery_kind="likelihood_adapter_recovery_with_measure_fidelity",
        primitive_fiber_active=False,
        executable_state=(likelihood_catalog["catalog_id"] if status != "REJECTED" else "UNSEATED"),
        admitted_tools=("risk_likelihood_adapter_registry_v0_1",) if status != "REJECTED" else (),
        next_routes=(
            (
                "seat_conflicting_evidence_reconciliation",
                "expand_set_valued_and_multi_label_invariants",
                "seat_common_cause_feedback_and_control_routes",
            )
            if status != "REJECTED"
            else ("repair_likelihood_adapter_before_reseat",)
        ),
    )
    return {
        "schema": "pie-risk-likelihood-validation-receipt-v0.1",
        "control_name": control_name,
        "combined_closure_status": status,
        "evidence_parent_closure_status": evidence_receipt["combined_closure_status"],
        "risk_identity_conserved": risk_identity_conserved,
        "evidence_identity_conserved": evidence_identity_conserved,
        "admitted_adapter_count": sum(row["state"] == "ADMITTED" for row in assessments),
        "rejected_adapter_count": len(rejected),
        "rejected_adapter_codes": sorted({row["residue_code"] for row in rejected}),
        "measure_classes": sorted(
            {
                row["measure_output"]["measure_class"]
                for row in assessments
                if row["state"] == "ADMITTED"
            }
        ),
        "withheld_comparison_count": sum(
            row["status"] == "WITHHELD_NONCOMPARABLE"
            for row in likelihood_catalog["likelihood_layer"]["comparisons"]
        ),
        "global_ranking": likelihood_catalog["likelihood_layer"]["global_ranking"],
        "parent_evidence_receipt": evidence_receipt,
        "runtime_cycle": asdict(closure),
    }


def run(pack_path: Path, registry_path: Path, run_root: Path) -> dict[str, Any]:
    pack = CORE.read_json(pack_path)
    registry = CORE.read_json(registry_path)
    BASE.validate_v0_3_pack(pack)
    validate_registry(registry, pack)
    operator = CORE.load_pie_operator()

    structural, evidence_catalog, likelihood_catalog = derive_likelihood_catalog(pack, registry)
    clean_receipt = validate_likelihood_catalog(
        pack,
        structural,
        evidence_catalog,
        likelihood_catalog,
        operator,
        "clean_likelihood_registry",
    )

    permuted_registry = copy.deepcopy(registry)
    permuted_registry["adapters"] = list(reversed(permuted_registry["adapters"]))
    _, _, permuted_catalog = derive_likelihood_catalog(pack, permuted_registry)
    permutation_invariance = likelihood_signature(likelihood_catalog) == likelihood_signature(
        permuted_catalog
    )

    zero_exposure_registry = copy.deepcopy(registry)
    zero_adapter = next(
        row for row in zero_exposure_registry["adapters"] if row["model_kind"] == "empirical_rate"
    )
    zero_adapter["parameters"]["exposure"]["value"] = 0
    zero_structural, zero_evidence, zero_catalog = derive_likelihood_catalog(
        pack, zero_exposure_registry
    )
    zero_receipt = validate_likelihood_catalog(
        pack,
        zero_structural,
        zero_evidence,
        zero_catalog,
        operator,
        "zero_exposure_negative_control",
    )

    unknown_route_registry = copy.deepcopy(registry)
    unknown_route_registry["adapters"][0]["model_kind"] = "undeclared_composite_score"
    unknown_structural, unknown_evidence, unknown_catalog = derive_likelihood_catalog(
        pack, unknown_route_registry
    )
    unknown_receipt = validate_likelihood_catalog(
        pack,
        unknown_structural,
        unknown_evidence,
        unknown_catalog,
        operator,
        "unknown_route_negative_control",
    )

    assessments = likelihood_catalog["likelihood_layer"]["adapter_assessments"]
    by_id = {row["adapter_id"]: row for row in assessments}
    route_classes = {
        row["measure_output"]["measure_class"]
        for row in assessments
        if row["state"] == "ADMITTED"
    }
    four_routes_seated = route_classes == {
        "empirical_rate",
        "declared_probability",
        "scenario_weight",
        "ordinal_class",
    }
    empirical_rate_correct = (
        by_id["authorization_empirical_rate"]["measure_output"]["value"] == 0.002
        and by_id["authorization_empirical_rate"]["measure_output"]["semantics"]
        == "observed_event_rate_not_horizon_probability"
    )
    ordinal_non_numeric = (
        "value" not in by_id["mode_transition_ordinal_class"]["measure_output"]
        and by_id["mode_transition_ordinal_class"]["measure_output"]["label"] == "unlikely"
    )
    cross_measure_ranking_withheld = (
        clean_receipt["global_ranking"] == "WITHHELD"
        and clean_receipt["withheld_comparison_count"]
        == len(likelihood_catalog["likelihood_layer"]["comparisons"])
    )
    zero_exposure_rejected = (
        zero_receipt["combined_closure_status"] == "REJECTED"
        and "empirical_exposure_invalid" in zero_receipt["rejected_adapter_codes"]
        and zero_receipt["evidence_parent_closure_status"]
        in {"ACCEPTED", "ACCEPTED_WITH_RESIDUE"}
    )
    unknown_route_rejected = (
        unknown_receipt["combined_closure_status"] == "REJECTED"
        and "likelihood_route_unknown" in unknown_receipt["rejected_adapter_codes"]
        and unknown_receipt["evidence_parent_closure_status"]
        in {"ACCEPTED", "ACCEPTED_WITH_RESIDUE"}
    )
    passed = all(
        [
            clean_receipt["combined_closure_status"]
            in {"ACCEPTED", "ACCEPTED_WITH_RESIDUE"},
            clean_receipt["risk_identity_conserved"],
            clean_receipt["evidence_identity_conserved"],
            four_routes_seated,
            empirical_rate_correct,
            ordinal_non_numeric,
            cross_measure_ranking_withheld,
            permutation_invariance,
            zero_exposure_rejected,
            unknown_route_rejected,
        ]
    )

    CORE.write_json(run_root / "input" / "likelihood_adapter_registry.json", registry)
    CORE.write_json(run_root / "clean" / "likelihood_annotated_catalog.json", likelihood_catalog)
    CORE.write_json(run_root / "clean" / "validation_receipt.json", clean_receipt)
    CORE.write_json(run_root / "controls" / "permuted_likelihood_catalog.json", permuted_catalog)
    CORE.write_json(run_root / "corrupted" / "zero_exposure_registry.json", zero_exposure_registry)
    CORE.write_json(run_root / "corrupted" / "zero_exposure_catalog.json", zero_catalog)
    CORE.write_json(run_root / "corrupted" / "zero_exposure_receipt.json", zero_receipt)
    CORE.write_json(run_root / "corrupted" / "unknown_route_registry.json", unknown_route_registry)
    CORE.write_json(run_root / "corrupted" / "unknown_route_catalog.json", unknown_catalog)
    CORE.write_json(run_root / "corrupted" / "unknown_route_receipt.json", unknown_receipt)

    summary = {
        "schema": "pie-risk-analysis-cycle-summary-v0.4",
        "cycle_id": "risk_analysis_cycle_0004",
        "status": "PASS" if passed else "FAIL",
        "theorem_id": "likelihood_as_typed_non_erasing_calibration_family_v0_1",
        "parent_theorem_id": "evidence_as_non_creative_risk_readout_v0_1",
        "clean_closure": clean_receipt["combined_closure_status"],
        "risk_identity_conserved": clean_receipt["risk_identity_conserved"],
        "evidence_identity_conserved": clean_receipt["evidence_identity_conserved"],
        "four_measure_classes_seated": four_routes_seated,
        "empirical_rate_correct": empirical_rate_correct,
        "ordinal_non_numeric": ordinal_non_numeric,
        "cross_measure_ranking_withheld": cross_measure_ranking_withheld,
        "adapter_permutation_invariance": permutation_invariance,
        "zero_exposure_rejected": zero_exposure_rejected,
        "unknown_route_rejected": unknown_route_rejected,
        "promotion_state": "LIKELIHOOD_ADAPTER_FAMILY_SEATED_CROSS_MEASURE_AGGREGATION_WITHHELD",
        "next_routes": [
            "seat_conflicting_evidence_reconciliation",
            "expand_set_valued_and_multi_label_invariant_predicates",
            "seat_common_cause_feedback_and_control_routes",
            "expand_likelihood_validation_across_independent_domains",
        ],
    }
    CORE.write_json(run_root / "cycle_summary.json", summary)
    if not passed:
        raise RuntimeError("Cycle 0004 likelihood adapter controls did not all pass")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pack", type=Path, default=DEFAULT_PACK)
    parser.add_argument("--registry", type=Path, default=DEFAULT_REGISTRY)
    parser.add_argument("--run-root", type=Path, default=DEFAULT_RUN_ROOT)
    arguments = parser.parse_args()
    try:
        summary = run(
            arguments.pack.resolve(),
            arguments.registry.resolve(),
            arguments.run_root.resolve(),
        )
    except Exception as error:
        print(f"risk analysis Cycle 0004 failed: {error}", file=sys.stderr)
        return 1
    print(f"status: {summary['status']}")
    print(f"clean closure: {summary['clean_closure']}")
    print(f"four measure classes seated: {summary['four_measure_classes_seated']}")
    print(f"cross-measure ranking withheld: {summary['cross_measure_ranking_withheld']}")
    print(f"zero exposure rejected: {summary['zero_exposure_rejected']}")
    print(f"unknown route rejected: {summary['unknown_route_rejected']}")
    print(f"artifacts: {arguments.run_root.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
