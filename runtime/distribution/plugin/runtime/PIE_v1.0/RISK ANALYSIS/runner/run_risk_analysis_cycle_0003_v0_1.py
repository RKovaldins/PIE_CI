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
BASE_RUNNER_PATH = LANE_ROOT / "runner" / "run_risk_analysis_cycle_0002_v0_1.py"
DEFAULT_INPUT = LANE_ROOT / "examples" / "controlled_access_service" / "invariant_pack.json"
DEFAULT_RUN_ROOT = LANE_ROOT / "runs" / "cycle_0003"


def load_base_runner() -> Any:
    spec = importlib.util.spec_from_file_location("risk_analysis_cycle_0002_base", BASE_RUNNER_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load Cycle 0002 runner from {BASE_RUNNER_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


BASE = load_base_runner()


def normalize_v0_3_to_v0_2(pack: dict[str, Any]) -> dict[str, Any]:
    allowed = {
        "pack_id",
        "domain_binding",
        "operational_invariants",
        "admitted_pressures",
        "dependency_links",
        "compound_pressures",
        "seed_risks",
        "risk_categories",
        "likelihood_models",
    }
    normalized = {key: copy.deepcopy(value) for key, value in pack.items() if key in allowed}
    normalized["schema"] = "pie-risk-operational-invariant-pack-v0.2"
    return normalized


def parse_timestamp(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("timestamp must include a timezone")
    return parsed


def validate_v0_3_pack(pack: dict[str, Any]) -> None:
    if pack.get("schema") != "pie-risk-operational-invariant-pack-v0.3":
        raise ValueError("Cycle 0003 requires pie-risk-operational-invariant-pack-v0.3")
    BASE.validate_v0_2_pack(normalize_v0_3_to_v0_2(pack))

    contract = pack.get("evidence_contract", {})
    if "assessment_time" not in contract or "default_max_age_seconds" not in contract:
        raise ValueError("evidence_contract requires assessment_time and default_max_age_seconds")
    parse_timestamp(contract["assessment_time"])
    max_age = contract["default_max_age_seconds"]
    if not isinstance(max_age, int) or isinstance(max_age, bool) or max_age < 0:
        raise ValueError("default_max_age_seconds must be a nonnegative integer")

    evidence_ids: set[str] = set()
    for record in pack.get("evidence_records", []):
        evidence_id = record.get("evidence_id")
        if not evidence_id:
            raise ValueError("every evidence record requires evidence_id")
        if evidence_id in evidence_ids:
            raise ValueError(f"duplicate evidence_id: {evidence_id}")
        evidence_ids.add(evidence_id)


def same_value_type(value: Any, threshold: Any) -> bool:
    if isinstance(threshold, bool):
        return isinstance(value, bool)
    if isinstance(threshold, (int, float)) and not isinstance(threshold, bool):
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    return isinstance(value, type(threshold))


def predicate_holds(value: Any, comparator: str, threshold: Any) -> bool:
    if not same_value_type(value, threshold):
        raise TypeError("observed value and invariant threshold have incompatible types")
    if comparator == "==":
        return value == threshold
    if comparator == "!=":
        return value != threshold
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise TypeError("ordered comparators require numeric values")
    if comparator == ">=":
        return value >= threshold
    if comparator == ">":
        return value > threshold
    if comparator == "<=":
        return value <= threshold
    if comparator == "<":
        return value < threshold
    raise ValueError(f"unsupported comparator: {comparator}")


def rejected_record(record: dict[str, Any], code: str, read: str) -> dict[str, Any]:
    return {
        "evidence_id": record.get("evidence_id"),
        "invariant_id": record.get("invariant_id"),
        "state": f"REJECTED_{code.upper()}",
        "residue_code": code,
        "read": read,
        "record_digest": BASE.BASE.canonical_digest(record),
    }


def assess_record(
    record: dict[str, Any],
    invariant_by_id: dict[str, dict[str, Any]],
    assessment_time: datetime,
    max_age_seconds: int,
) -> dict[str, Any]:
    required = {
        "evidence_id",
        "invariant_id",
        "observable_id",
        "observed_at",
        "value",
        "unit",
        "observation_scope",
        "source",
    }
    missing = sorted(required - record.keys())
    if missing:
        return rejected_record(record, "evidence_fields_missing", f"missing fields: {missing}")

    invariant = invariant_by_id.get(record["invariant_id"])
    if invariant is None:
        return rejected_record(record, "evidence_parent_unknown", "parent invariant is not admitted")
    if record["observable_id"] not in invariant["observables"]:
        return rejected_record(
            record,
            "evidence_observable_not_admitted",
            "observable is not declared by the parent invariant",
        )
    if record["observation_scope"] != invariant["scope"]:
        return rejected_record(record, "evidence_scope_mismatch", "observation scope does not match")
    if record["unit"] != invariant["unit"]:
        return rejected_record(record, "evidence_unit_mismatch", "observation unit does not match")

    source = record.get("source")
    source_required = {
        "source_id",
        "original_record_id",
        "capture_method",
        "transformation_chain",
    }
    if not isinstance(source, dict) or any(
        key not in source or source[key] in (None, "") for key in source_required
    ):
        return rejected_record(
            record,
            "evidence_provenance_missing",
            "source identity, original record, capture method, and transformation chain are required",
        )
    if not isinstance(source["transformation_chain"], list):
        return rejected_record(
            record,
            "evidence_provenance_malformed",
            "transformation_chain must be an ordered list",
        )

    try:
        observed_at = parse_timestamp(record["observed_at"])
    except (TypeError, ValueError) as error:
        return rejected_record(record, "evidence_time_malformed", str(error))
    age_seconds = (assessment_time - observed_at).total_seconds()
    if age_seconds < 0:
        return rejected_record(record, "evidence_future_dated", "observation occurs after assessment")

    try:
        protected_holds = predicate_holds(
            record["value"], invariant["comparator"], invariant["threshold"]
        )
    except (TypeError, ValueError) as error:
        return rejected_record(record, "evidence_value_type_mismatch", str(error))

    base = {
        "evidence_id": record["evidence_id"],
        "invariant_id": record["invariant_id"],
        "observable_id": record["observable_id"],
        "observed_at": record["observed_at"],
        "age_seconds": age_seconds,
        "record_digest": BASE.BASE.canonical_digest(record),
        "provenance_edge": (
            f"source::{source['source_id']}::{source['original_record_id']}"
            f"->evidence::{record['evidence_id']}"
        ),
    }
    if age_seconds > max_age_seconds:
        return {
            **base,
            "state": "WITHHELD_STALE",
            "residue_code": "evidence_stale",
            "historical_predicate_read": "HOLD" if protected_holds else "BREACH",
            "read": "typed historical evidence is withheld from current-state authority",
        }
    return {
        **base,
        "state": "ADMITTED_HOLD" if protected_holds else "ADMITTED_BREACH",
        "residue_code": None,
        "read": "fresh typed observation admitted against the oriented invariant boundary",
    }


def aggregate_evidence(
    pack: dict[str, Any], assessments: list[dict[str, Any]]
) -> dict[str, dict[str, Any]]:
    aggregates: dict[str, dict[str, Any]] = {}
    for invariant in pack["operational_invariants"]:
        invariant_id = invariant["invariant_id"]
        rows = [row for row in assessments if row.get("invariant_id") == invariant_id]
        current = [row for row in rows if row["state"] in {"ADMITTED_HOLD", "ADMITTED_BREACH"}]
        states = {row["state"] for row in current}
        if states == {"ADMITTED_HOLD", "ADMITTED_BREACH"}:
            state = "CONFLICTING_CURRENT_EVIDENCE"
        elif states == {"ADMITTED_BREACH"}:
            state = "BREACH_OBSERVED"
        elif states == {"ADMITTED_HOLD"}:
            state = "HOLD_OBSERVED"
        else:
            state = "NO_CURRENT_ADMISSIBLE_EVIDENCE"
        aggregates[invariant_id] = {
            "invariant_id": invariant_id,
            "state": state,
            "current_evidence_ids": sorted(row["evidence_id"] for row in current),
            "withheld_or_rejected_evidence_ids": sorted(
                row.get("evidence_id") for row in rows if row not in current
            ),
        }
    return aggregates


def structural_signature(catalog: dict[str, Any]) -> list[dict[str, Any]]:
    keys = (
        "risk_id",
        "risk_kind",
        "parent_invariant_id",
        "parent_invariant_digest",
        "pressure_id",
        "pressure_kind",
        "protected_predicate",
        "violation_predicate",
        "consequence",
        "ancestry_edge",
    )
    return sorted(
        ({key: copy.deepcopy(risk.get(key)) for key in keys} for risk in catalog["risks"]),
        key=lambda item: item["risk_id"],
    )


def evidence_signature(catalog: dict[str, Any]) -> list[dict[str, Any]]:
    return sorted(
        (
            {
                "risk_id": risk["risk_id"],
                "state": risk["evidence_readout"]["state"],
                "current_evidence_ids": risk["evidence_readout"]["current_evidence_ids"],
                "withheld_or_rejected_evidence_ids": risk["evidence_readout"][
                    "withheld_or_rejected_evidence_ids"
                ],
            }
            for risk in catalog["risks"]
        ),
        key=lambda item: item["risk_id"],
    )


def derive_evidence_catalog(pack: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    normalized = normalize_v0_3_to_v0_2(pack)
    structural = BASE.derive_extended_catalog(normalized)
    annotated = copy.deepcopy(structural)
    annotated["schema"] = "pie-derived-risk-catalog-v0.3"
    annotated["theorem_id"] = "evidence_as_non_creative_risk_readout_v0_1"
    annotated["source_pack_id"] = pack["pack_id"]
    annotated["source_pack_digest"] = BASE.BASE.canonical_digest(pack)

    invariant_by_id = {
        invariant["invariant_id"]: invariant for invariant in pack["operational_invariants"]
    }
    contract = pack["evidence_contract"]
    assessment_time = parse_timestamp(contract["assessment_time"])
    assessments = [
        assess_record(
            record,
            invariant_by_id,
            assessment_time,
            contract["default_max_age_seconds"],
        )
        for record in pack.get("evidence_records", [])
    ]
    assessments.sort(key=lambda item: str(item.get("evidence_id")))
    aggregates = aggregate_evidence(pack, assessments)

    for risk in annotated["risks"]:
        readout = copy.deepcopy(aggregates[risk["parent_invariant_id"]])
        readout["structural_risk_identity_unchanged"] = True
        risk["evidence_readout"] = readout

    annotated["evidence_assessment"] = {
        "assessment_time": contract["assessment_time"],
        "default_max_age_seconds": contract["default_max_age_seconds"],
        "records": assessments,
        "invariant_states": [aggregates[key] for key in sorted(aggregates)],
    }
    for row in assessments:
        if row.get("residue_code"):
            annotated["residue"].append(
                {
                    "code": row["residue_code"],
                    "evidence_id": row.get("evidence_id"),
                    "read": row["read"],
                }
            )
    return structural, annotated


def validate_evidence_catalog(
    pack: dict[str, Any],
    structural: dict[str, Any],
    annotated: dict[str, Any],
    operator: type,
    control_name: str,
) -> dict[str, Any]:
    normalized = normalize_v0_3_to_v0_2(pack)
    structural_receipt = BASE.validate_extended_catalog(
        normalized, structural, operator, f"{control_name}__structural"
    )
    assessments = annotated["evidence_assessment"]["records"]
    rejected = [row for row in assessments if row["state"].startswith("REJECTED_")]
    carried_codes = sorted(
        {
            row["residue_code"]
            for row in assessments
            if row.get("residue_code") is not None
        }
    )
    identity_conserved = structural_signature(structural) == structural_signature(annotated)
    likelihood_non_invention = all(
        risk["likelihood"]["state"] == "UNSEATED" for risk in annotated["risks"]
    )

    structural_accepted = structural_receipt["closure_status"] in {
        "ACCEPTED",
        "ACCEPTED_WITH_RESIDUE",
    }
    if not structural_accepted or rejected or not identity_conserved:
        combined_status = "REJECTED"
    elif carried_codes or structural_receipt["closure_status"] == "ACCEPTED_WITH_RESIDUE":
        combined_status = "ACCEPTED_WITH_RESIDUE"
    else:
        combined_status = "ACCEPTED"

    ancestry_edges = sorted(
        row["provenance_edge"] for row in assessments if row.get("provenance_edge")
    )
    closure = operator.runtime_closure_cycle(
        state_signature=pack["pack_id"],
        descendants=[risk["risk_id"] for risk in annotated["risks"]],
        lawful_route="risk_structure_to_typed_evidence_readout",
        same_operation_classes=sorted(
            {risk["evidence_readout"]["state"] for risk in annotated["risks"]}
        ),
        real_separators=sorted(
            {risk["consequence"]["end_state_id"] for risk in annotated["risks"]}
        ),
        ancestry_edges=ancestry_edges,
        carried_residue=sorted(
            set(structural_receipt["carried_residue_codes"] + carried_codes)
        ),
        recovered_class=(
            f"typed_evidence_readout({pack['pack_id']})"
            if combined_status != "REJECTED"
            else "UNRESOLVED"
        ),
        recovery_kind="observation_recovery_from_evidence_receipt",
        primitive_fiber_active=False,
        executable_state=(annotated["catalog_id"] if combined_status != "REJECTED" else "UNSEATED"),
        admitted_tools=("risk_evidence_admission_v0_1",) if combined_status != "REJECTED" else (),
        next_routes=(
            (
                "seat_likelihood_calibration_adapter",
                "test_conflicting_evidence_reconciliation",
                "expand_set_valued_invariant_predicates",
            )
            if combined_status != "REJECTED"
            else ("repair_evidence_provenance_or_typing_before_reseat",)
        ),
    )
    return {
        "schema": "pie-risk-evidence-validation-receipt-v0.1",
        "control_name": control_name,
        "combined_closure_status": combined_status,
        "structural_closure_status": structural_receipt["closure_status"],
        "risk_identity_conserved": identity_conserved,
        "likelihood_non_invention": likelihood_non_invention,
        "admitted_evidence_count": sum(
            row["state"].startswith("ADMITTED_") for row in assessments
        ),
        "withheld_evidence_count": sum(
            row["state"].startswith("WITHHELD_") for row in assessments
        ),
        "rejected_evidence_count": len(rejected),
        "rejected_evidence_codes": sorted(
            {row["residue_code"] for row in rejected}
        ),
        "carried_evidence_residue_codes": carried_codes,
        "evidence_states": {
            row["evidence_id"]: row["state"] for row in assessments
        },
        "invariant_states": {
            row["invariant_id"]: row["state"]
            for row in annotated["evidence_assessment"]["invariant_states"]
        },
        "structural_receipt": structural_receipt,
        "runtime_cycle": asdict(closure),
    }


def run(input_path: Path, run_root: Path) -> dict[str, Any]:
    pack = BASE.BASE.read_json(input_path)
    validate_v0_3_pack(pack)
    operator = BASE.BASE.load_pie_operator()

    structural, annotated = derive_evidence_catalog(pack)
    clean_receipt = validate_evidence_catalog(
        pack, structural, annotated, operator, "clean_evidence_readout"
    )

    permuted_pack = copy.deepcopy(pack)
    permuted_pack["evidence_records"] = list(reversed(permuted_pack["evidence_records"]))
    permuted_structural, permuted_catalog = derive_evidence_catalog(permuted_pack)
    permutation_invariance = (
        structural_signature(structural) == structural_signature(permuted_structural)
        and evidence_signature(annotated) == evidence_signature(permuted_catalog)
    )

    corrupted_pack = copy.deepcopy(pack)
    corrupted_pack["evidence_records"][0]["source"].pop("source_id")
    corrupted_structural, corrupted_catalog = derive_evidence_catalog(corrupted_pack)
    corrupted_receipt = validate_evidence_catalog(
        corrupted_pack,
        corrupted_structural,
        corrupted_catalog,
        operator,
        "missing_provenance_negative_control",
    )

    evidence_states = clean_receipt["evidence_states"]
    invariant_states = clean_receipt["invariant_states"]
    nonnumeric_admission = (
        evidence_states.get("fresh_authorization_hold") == "ADMITTED_HOLD"
        and evidence_states.get("fresh_mode_breach") == "ADMITTED_BREACH"
    )
    stale_non_authority = (
        evidence_states.get("stale_authorization_breach") == "WITHHELD_STALE"
        and invariant_states.get("authorized_access_enabled") == "HOLD_OBSERVED"
    )
    provenance_corruption_rejected = (
        corrupted_receipt["combined_closure_status"] == "REJECTED"
        and "evidence_provenance_missing" in corrupted_receipt["rejected_evidence_codes"]
        and corrupted_receipt["structural_closure_status"]
        in {"ACCEPTED", "ACCEPTED_WITH_RESIDUE"}
    )
    passed = all(
        [
            clean_receipt["combined_closure_status"]
            in {"ACCEPTED", "ACCEPTED_WITH_RESIDUE"},
            clean_receipt["risk_identity_conserved"],
            clean_receipt["likelihood_non_invention"],
            nonnumeric_admission,
            stale_non_authority,
            permutation_invariance,
            provenance_corruption_rejected,
        ]
    )

    BASE.BASE.write_json(run_root / "input" / "invariant_pack.json", pack)
    BASE.BASE.write_json(run_root / "clean" / "structural_risk_catalog.json", structural)
    BASE.BASE.write_json(run_root / "clean" / "evidence_annotated_catalog.json", annotated)
    BASE.BASE.write_json(run_root / "clean" / "validation_receipt.json", clean_receipt)
    BASE.BASE.write_json(
        run_root / "controls" / "permuted_evidence_catalog.json", permuted_catalog
    )
    BASE.BASE.write_json(
        run_root / "corrupted" / "missing_provenance_pack.json", corrupted_pack
    )
    BASE.BASE.write_json(
        run_root / "corrupted" / "missing_provenance_catalog.json", corrupted_catalog
    )
    BASE.BASE.write_json(
        run_root / "corrupted" / "missing_provenance_receipt.json", corrupted_receipt
    )

    summary = {
        "schema": "pie-risk-analysis-cycle-summary-v0.3",
        "cycle_id": "risk_analysis_cycle_0003",
        "status": "PASS" if passed else "FAIL",
        "theorem_id": "evidence_as_non_creative_risk_readout_v0_1",
        "parent_theorem_id": "minimum_bedrock_for_universal_operational_risk_v0_1",
        "clean_closure": clean_receipt["combined_closure_status"],
        "risk_count": len(annotated["risks"]),
        "risk_identity_conserved": clean_receipt["risk_identity_conserved"],
        "nonnumeric_evidence_admission": nonnumeric_admission,
        "stale_breach_withheld": stale_non_authority,
        "evidence_permutation_invariance": permutation_invariance,
        "provenance_corruption_rejected": provenance_corruption_rejected,
        "corrupted_structural_catalog_preserved": (
            corrupted_receipt["structural_closure_status"]
            in {"ACCEPTED", "ACCEPTED_WITH_RESIDUE"}
        ),
        "likelihood_non_invention": clean_receipt["likelihood_non_invention"],
        "promotion_state": "EVIDENCE_READOUT_SEATED_LIKELIHOOD_ADAPTER_OPEN",
        "next_routes": [
            "seat_likelihood_calibration_adapter",
            "test_conflicting_evidence_reconciliation",
            "expand_set_valued_and_multi_label_invariant_predicates",
            "expand_common_cause_and_feedback_cycle_controls",
        ],
    }
    BASE.BASE.write_json(run_root / "cycle_summary.json", summary)
    if not passed:
        raise RuntimeError("Cycle 0003 evidence controls did not all pass")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--run-root", type=Path, default=DEFAULT_RUN_ROOT)
    arguments = parser.parse_args()
    try:
        summary = run(arguments.input.resolve(), arguments.run_root.resolve())
    except Exception as error:
        print(f"risk analysis Cycle 0003 failed: {error}", file=sys.stderr)
        return 1
    print(f"status: {summary['status']}")
    print(f"clean closure: {summary['clean_closure']}")
    print(f"risk identity conserved: {summary['risk_identity_conserved']}")
    print(f"stale breach withheld: {summary['stale_breach_withheld']}")
    print(f"provenance corruption rejected: {summary['provenance_corruption_rejected']}")
    print(f"artifacts: {arguments.run_root.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
