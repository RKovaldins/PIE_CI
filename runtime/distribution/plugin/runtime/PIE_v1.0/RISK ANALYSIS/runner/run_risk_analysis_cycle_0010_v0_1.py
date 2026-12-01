from __future__ import annotations

import argparse
import copy
import importlib.util
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Any


LANE_ROOT = Path(__file__).resolve().parents[1]
BASE_RUNNER_PATH = LANE_ROOT / "runner" / "run_risk_analysis_cycle_0009_v0_1.py"
DEFAULT_RULES = LANE_ROOT / "forms" / "generic_risk_instance_form_rules_v0_1.json"
DEFAULT_PACKS = (
    LANE_ROOT / "examples" / "cbrn_hazmat_medical_mission" / "domain_instantiation.json",
    LANE_ROOT / "examples" / "eib_university_campus" / "domain_instantiation.json",
    LANE_ROOT / "examples" / "earth_observation_small_satellite" / "domain_instantiation.json",
)
DEFAULT_OWNER_DESCRIPTION = (
    LANE_ROOT / "runs" / "cycle_0008" / "clean" / "recovered_self_description.json"
)
DEFAULT_PARENT_SUMMARY = LANE_ROOT / "runs" / "cycle_0009" / "cycle_summary.json"
DEFAULT_RUN_ROOT = LANE_ROOT / "runs" / "cycle_0010"

REQUIRED_STAGES = {
    "EXACT_RISK_DERIVATION",
    "CURRENT_STATE_OBSERVATION",
    "LIKELIHOOD_CALIBRATION",
    "CONTROL_EFFECTIVENESS",
    "CONSEQUENCE_AND_PRIORITY",
    "DECISION_AUTHORIZATION",
    "MONITORING_AND_UPDATE",
}
REQUIRED_RULES = {
    "domain_field_rules": {
        "exact_domain_boundary",
        "competent_authority",
        "live_evidence_contract",
        "likelihood_measure_model",
        "consequence_comparison_scale",
        "decision_and_acceptance_rule",
        "monitoring_and_reanalysis_rule",
    },
    "invariant_field_rules": {
        "scope_boundary",
        "predicate_target",
        "measurement_semantics",
        "temporal_boundary",
        "consequence_definition",
        "observation_contract",
        "governing_authority",
    },
    "pressure_field_rules": {
        "activation_conditions",
        "route_parameters",
        "target_compatibility",
        "detection_evidence",
    },
    "control_field_rules": {
        "implementation_and_availability",
        "dependency_and_common_cause",
        "effectiveness_measure",
    },
    "common_cause_field_rules": {
        "activation_and_descendant_reach",
        "shared_dependency_and_blindness",
        "joint_likelihood_model",
    },
}


def load_base_runner() -> Any:
    spec = importlib.util.spec_from_file_location(
        "risk_analysis_cycle_0009_base", BASE_RUNNER_PATH
    )
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load Cycle 0009 runner from {BASE_RUNNER_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


BASE = load_base_runner()
CORE = BASE.CORE


def issue(code: str, read: str, object_id: str | None = None) -> dict[str, Any]:
    row = {"code": code, "read": read}
    if object_id is not None:
        row["object_id"] = object_id
    return row


def assess_rule_pack(rules: dict[str, Any]) -> list[dict[str, Any]]:
    errors: list[dict[str, Any]] = []
    if rules.get("schema") != "pie-risk-instance-form-rule-pack-v0.1":
        errors.append(issue("generic_form_schema_unknown", "unsupported generic form rule schema"))
    stages = [row.get("stage_id") for row in rules.get("analysis_stages", [])]
    missing_stages = sorted(REQUIRED_STAGES - set(stages))
    unknown_stages = sorted(set(stages) - REQUIRED_STAGES)
    if missing_stages:
        errors.append(issue("generic_form_required_stage_missing", f"missing stages: {missing_stages}"))
    if unknown_stages:
        errors.append(issue("generic_form_stage_unknown", f"unknown stages: {unknown_stages}"))
    if len(stages) != len(set(stages)):
        errors.append(issue("generic_form_stage_duplicated", "analysis stage duplicated"))
    for family, required in REQUIRED_RULES.items():
        rows = rules.get(family, [])
        ids = [row.get("field_id") for row in rows]
        missing = sorted(required - set(ids))
        unknown = sorted(set(ids) - required)
        if missing:
            errors.append(
                issue(
                    "generic_form_required_rule_missing",
                    f"{family} missing rules: {missing}",
                    family,
                )
            )
        if unknown:
            errors.append(issue("generic_form_rule_unknown", f"{family} unknown rules: {unknown}", family))
        if len(ids) != len(set(ids)):
            errors.append(issue("generic_form_rule_duplicated", f"{family} duplicates a rule", family))
        for row in rows:
            if row.get("required_by_stage") not in REQUIRED_STAGES:
                errors.append(issue("generic_form_rule_stage_unknown", "rule has an unknown stage", row.get("field_id")))
            if not row.get("response_type") or not (row.get("question") or row.get("question_template")):
                errors.append(issue("generic_form_rule_incomplete", "question or response type missing", row.get("field_id")))
    completion = rules.get("completion_rule", {})
    if set(completion.get("seated_requires", [])) != {
        "response",
        "accountable_authority",
        "provenance",
        "effective_date_or_version",
    }:
        errors.append(issue("generic_form_completion_rule_incomplete", "seated answer requirements changed"))
    return errors


def validate_clean_rule_pack(rules: dict[str, Any]) -> None:
    errors = assess_rule_pack(rules)
    if errors:
        raise ValueError("; ".join(row["read"] for row in errors))


def make_field(
    rule: dict[str, Any],
    seat_id: str,
    question: str,
    derived_from: list[str],
    structural_prefill: Any,
    state: str,
    source_input_ids: list[str] | None = None,
) -> dict[str, Any]:
    return {
        "seat_id": seat_id,
        "field_id": rule["field_id"],
        "required_by_stage": rule["required_by_stage"],
        "question": question,
        "response_type": rule["response_type"],
        "state": state,
        "structural_prefill": copy.deepcopy(structural_prefill),
        "source_input_ids": sorted(set(source_input_ids or [])),
        "derived_from": sorted(derived_from),
        "response": None,
        "accountable_authority": None,
        "provenance": None,
        "effective_date_or_version": None,
    }


def format_question(rule: dict[str, Any], key: str, value: str) -> str:
    template = rule.get("question_template") or rule.get("question") or ""
    return template.replace("{" + key + "}", value)


def derive_form(
    rules: dict[str, Any], pack: dict[str, Any], owner_description: dict[str, Any]
) -> dict[str, Any]:
    rule_errors = assess_rule_pack(rules)
    canonical = BASE.canonical_pack(pack)
    pack_errors = BASE.assess_pack(pack)
    domain_id = canonical.get("domain_binding", {}).get("domain_id", "unknown_domain")
    domain_fields: list[dict[str, Any]] = []
    for rule in sorted(rules.get("domain_field_rules", []), key=lambda row: str(row.get("field_id"))):
        field_id = rule["field_id"]
        if field_id == "exact_domain_boundary":
            prefill = {
                "domain_binding": canonical.get("domain_binding"),
                "declared_boundary": canonical.get("domain_boundary"),
            }
            state = "PARTIAL_REQUIRES_CONFIRMATION"
        elif field_id == "live_evidence_contract":
            prefill = canonical.get("evidence_policy")
            state = "REQUIRED_UNSEATED"
        elif field_id == "likelihood_measure_model":
            prefill = canonical.get("likelihood_policy")
            state = "REQUIRED_UNSEATED"
        else:
            prefill = None
            state = "REQUIRED_UNSEATED"
        domain_fields.append(
            make_field(
                rule,
                f"seat__domain__{field_id}",
                rule["question"],
                ["domain_binding", "domain_boundary"],
                prefill,
                state,
            )
        )

    invariant_cards: list[dict[str, Any]] = []
    for invariant in canonical.get("operational_invariants", []):
        invariant_id = invariant["invariant_id"]
        fields: list[dict[str, Any]] = []
        predicate = invariant.get("predicate", {})
        for rule in sorted(rules.get("invariant_field_rules", []), key=lambda row: str(row.get("field_id"))):
            field_id = rule["field_id"]
            if field_id == "scope_boundary":
                prefill = invariant.get("scope")
                state = "PARTIAL_REQUIRES_CONFIRMATION"
            elif field_id == "predicate_target":
                prefill = {
                    "operator": predicate.get("operator"),
                    "target": predicate.get("target"),
                    "target_input_id": predicate.get("target_input_id"),
                }
                state = (
                    "REQUIRED_UNSEATED"
                    if predicate.get("target_input_id")
                    else "PARTIAL_REQUIRES_CONFIRMATION"
                )
            elif field_id == "measurement_semantics":
                prefill = {
                    "value_type": predicate.get("value_type"),
                    "operator": predicate.get("operator"),
                }
                state = "PARTIAL_REQUIRES_CONFIRMATION"
            elif field_id == "temporal_boundary":
                prefill = invariant.get("horizon")
                state = "PARTIAL_REQUIRES_CONFIRMATION"
            elif field_id == "consequence_definition":
                prefill = invariant.get("consequence")
                state = "PARTIAL_REQUIRES_CONFIRMATION"
            elif field_id == "observation_contract":
                prefill = canonical.get("evidence_policy", {}).get("required_channels", [])
                state = "REQUIRED_UNSEATED"
            else:
                prefill = {"source_ids": invariant.get("source_ids", [])}
                state = "REQUIRED_UNSEATED"
            fields.append(
                make_field(
                    rule,
                    f"seat__invariant__{invariant_id}__{field_id}",
                    format_question(rule, "invariant_id", invariant_id),
                    [f"operational_invariants::{invariant_id}"],
                    prefill,
                    state,
                    invariant.get("input_ids", []),
                )
            )
        invariant_cards.append(
            {
                "invariant_id": invariant_id,
                "statement": invariant.get("statement"),
                "source_ids": invariant.get("source_ids", []),
                "declared_input_ids": invariant.get("input_ids", []),
                "fields": fields,
            }
        )

    pressure_cards: list[dict[str, Any]] = []
    for pressure in canonical.get("pressure_routes", []):
        pressure_id = pressure["pressure_id"]
        fields: list[dict[str, Any]] = []
        for rule in sorted(rules.get("pressure_field_rules", []), key=lambda row: str(row.get("field_id"))):
            field_id = rule["field_id"]
            if field_id == "activation_conditions":
                prefill = {"description": pressure.get("description"), "kind": pressure.get("kind")}
                state = "PARTIAL_REQUIRES_CONFIRMATION"
            elif field_id == "route_parameters":
                prefill = {
                    "routes": pressure.get("exposure_or_failure_routes", []),
                    "effects": pressure.get("health_or_mission_effects", []),
                }
                state = "PARTIAL_REQUIRES_CONFIRMATION"
            elif field_id == "target_compatibility":
                prefill = {"target_invariant_ids": pressure.get("target_invariant_ids", [])}
                state = "PARTIAL_REQUIRES_CONFIRMATION"
            else:
                prefill = {"source_ids": pressure.get("source_ids", [])}
                state = "REQUIRED_UNSEATED"
            source_inputs = sorted(
                {
                    input_id
                    for card in invariant_cards
                    if card["invariant_id"] in pressure.get("target_invariant_ids", [])
                    for input_id in card["declared_input_ids"]
                }
            )
            fields.append(
                make_field(
                    rule,
                    f"seat__pressure__{pressure_id}__{field_id}",
                    format_question(rule, "pressure_id", pressure_id),
                    [f"pressure_routes::{pressure_id}"],
                    prefill,
                    state,
                    source_inputs,
                )
            )
        pressure_cards.append(
            {
                "pressure_id": pressure_id,
                "description": pressure.get("description"),
                "target_invariant_ids": pressure.get("target_invariant_ids", []),
                "fields": fields,
            }
        )

    causes_by_pressure: dict[str, list[str]] = {}
    for cause in canonical.get("common_causes", []):
        for pressure_id in cause.get("descendant_pressure_ids", []):
            causes_by_pressure.setdefault(pressure_id, []).append(cause["cause_id"])
    control_cards: list[dict[str, Any]] = []
    for control in canonical.get("controls", []):
        control_id = control["control_id"]
        fields: list[dict[str, Any]] = []
        shared_causes = sorted(
            {
                cause_id
                for pressure_id in control.get("target_pressure_ids", [])
                for cause_id in causes_by_pressure.get(pressure_id, [])
            }
        )
        for rule in sorted(rules.get("control_field_rules", []), key=lambda row: str(row.get("field_id"))):
            field_id = rule["field_id"]
            if field_id == "implementation_and_availability":
                prefill = {
                    "target_pressure_ids": control.get("target_pressure_ids", []),
                    "declared_effectiveness_state": control.get("effectiveness_state"),
                }
            elif field_id == "dependency_and_common_cause":
                prefill = {"common_cause_ids_reaching_targets": shared_causes}
            else:
                prefill = None
            fields.append(
                make_field(
                    rule,
                    f"seat__control__{control_id}__{field_id}",
                    format_question(rule, "control_id", control_id),
                    [f"controls::{control_id}"],
                    prefill,
                    "REQUIRED_UNSEATED",
                )
            )
        control_cards.append(
            {
                "control_id": control_id,
                "target_pressure_ids": control.get("target_pressure_ids", []),
                "fields": fields,
            }
        )

    common_cause_cards: list[dict[str, Any]] = []
    for cause in canonical.get("common_causes", []):
        cause_id = cause["cause_id"]
        fields: list[dict[str, Any]] = []
        for rule in sorted(rules.get("common_cause_field_rules", []), key=lambda row: str(row.get("field_id"))):
            field_id = rule["field_id"]
            if field_id == "activation_and_descendant_reach":
                prefill = {"descendant_pressure_ids": cause.get("descendant_pressure_ids", [])}
                state = "PARTIAL_REQUIRES_CONFIRMATION"
            elif field_id == "joint_likelihood_model":
                prefill = {"declared_factorization_state": cause.get("factorization_state")}
                state = "REQUIRED_UNSEATED"
            else:
                prefill = None
                state = "REQUIRED_UNSEATED"
            fields.append(
                make_field(
                    rule,
                    f"seat__common_cause__{cause_id}__{field_id}",
                    format_question(rule, "cause_id", cause_id),
                    [f"common_causes::{cause_id}"],
                    prefill,
                    state,
                )
            )
        common_cause_cards.append(
            {
                "cause_id": cause_id,
                "descendant_pressure_ids": cause.get("descendant_pressure_ids", []),
                "fields": fields,
            }
        )

    input_references: dict[str, list[str]] = {}
    for invariant in canonical.get("operational_invariants", []):
        for input_id in invariant.get("input_ids", []):
            input_references.setdefault(input_id, []).append(invariant["invariant_id"])
    declared_input_cards = [
        {
            "seat_id": f"seat__declared_input__{item['input_id']}",
            "input_id": item["input_id"],
            "state": item.get("state"),
            "question": f"Supply and authorize: {item.get('description')}",
            "required_for": item.get("required_for", []),
            "referencing_invariant_ids": sorted(input_references.get(item["input_id"], [])),
            "response": None,
            "accountable_authority": None,
            "provenance": None,
            "effective_date_or_version": None,
        }
        for item in canonical.get("required_domain_inputs", [])
    ]

    all_fields = (
        domain_fields
        + [field for card in invariant_cards for field in card["fields"]]
        + [field for card in pressure_cards for field in card["fields"]]
        + [field for card in control_cards for field in card["fields"]]
        + [field for card in common_cause_cards for field in card["fields"]]
    )
    stage_order = {
        row["stage_id"]: row["order"] for row in rules.get("analysis_stages", []) if row.get("stage_id")
    }
    incomplete_stages = sorted(
        {field["required_by_stage"] for field in all_fields if field["state"] != "SEATED"},
        key=lambda stage: stage_order.get(stage, 999),
    )
    unreferenced_inputs = sorted(
        card["input_id"] for card in declared_input_cards if not card["referencing_invariant_ids"]
    )
    derived_form = {
        "schema": "pie-risk-instance-input-form-v0.1",
        "form_id": f"risk_instance_input_form__{canonical.get('pack_id')}",
        "source_pack_id": canonical.get("pack_id"),
        "source_pack_digest": CORE.canonical_digest(canonical),
        "rule_pack_id": rules.get("rule_pack_id"),
        "rule_pack_digest": CORE.canonical_digest(rules),
        "domain_binding": copy.deepcopy(canonical.get("domain_binding")),
        "owner_class_digest": owner_description.get("owner_class_digest"),
        "analysis_stages": sorted(
            copy.deepcopy(rules.get("analysis_stages", [])), key=lambda row: row.get("order", 999)
        ),
        "domain_fields": domain_fields,
        "declared_input_cards": declared_input_cards,
        "invariant_cards": invariant_cards,
        "pressure_cards": pressure_cards,
        "control_cards": control_cards,
        "common_cause_cards": common_cause_cards,
        "completion_rule": copy.deepcopy(rules.get("completion_rule")),
        "completion_summary": {
            "first_incomplete_stage": incomplete_stages[0] if incomplete_stages else None,
            "seated_field_count": sum(field["state"] == "SEATED" for field in all_fields),
            "unseated_field_count": sum(field["state"] == "REQUIRED_UNSEATED" for field in all_fields),
            "partial_field_count": sum(field["state"] == "PARTIAL_REQUIRES_CONFIRMATION" for field in all_fields),
            "declared_input_count": len(declared_input_cards),
            "invariant_card_count": len(invariant_cards),
            "pressure_card_count": len(pressure_cards),
            "control_card_count": len(control_cards),
            "common_cause_card_count": len(common_cause_cards),
            "unreferenced_declared_input_ids": unreferenced_inputs,
        },
        "fatal_residue": rule_errors + pack_errors,
        "carried_residue": [
            {"code": "form_ready_answers_not_supplied"},
            {"code": "later_analysis_depths_blocked_by_earlier_missing_seats"},
            {"code": "competent_domain_authority_required"},
        ],
    }
    return derived_form


def every_field(form: dict[str, Any]) -> list[dict[str, Any]]:
    return (
        form.get("domain_fields", [])
        + [field for card in form.get("invariant_cards", []) for field in card.get("fields", [])]
        + [field for card in form.get("pressure_cards", []) for field in card.get("fields", [])]
        + [field for card in form.get("control_cards", []) for field in card.get("fields", [])]
        + [field for card in form.get("common_cause_cards", []) for field in card.get("fields", [])]
        + form.get("declared_input_cards", [])
    )


def validate_form(
    form: dict[str, Any],
    rules: dict[str, Any],
    pack: dict[str, Any],
    owner_description: dict[str, Any],
    parent_summary: dict[str, Any],
    operator: type,
    control_name: str,
) -> dict[str, Any]:
    errors = copy.deepcopy(form.get("fatal_residue", []))
    canonical = BASE.canonical_pack(pack)
    expected = {
        "invariant_cards": {row["invariant_id"] for row in canonical.get("operational_invariants", [])},
        "pressure_cards": {row["pressure_id"] for row in canonical.get("pressure_routes", [])},
        "control_cards": {row["control_id"] for row in canonical.get("controls", [])},
        "common_cause_cards": {row["cause_id"] for row in canonical.get("common_causes", [])},
        "declared_input_cards": {row["input_id"] for row in canonical.get("required_domain_inputs", [])},
    }
    actual = {
        "invariant_cards": {row.get("invariant_id") for row in form.get("invariant_cards", [])},
        "pressure_cards": {row.get("pressure_id") for row in form.get("pressure_cards", [])},
        "control_cards": {row.get("control_id") for row in form.get("control_cards", [])},
        "common_cause_cards": {row.get("cause_id") for row in form.get("common_cause_cards", [])},
        "declared_input_cards": {row.get("input_id") for row in form.get("declared_input_cards", [])},
    }
    for family in expected:
        if expected[family] != actual[family]:
            errors.append(
                issue(
                    "domain_form_card_coverage_mismatch",
                    f"{family} expected {sorted(expected[family])}, got {sorted(actual[family])}",
                    family,
                )
            )
    rule_family_map = {
        "invariant_cards": "invariant_field_rules",
        "pressure_cards": "pressure_field_rules",
        "control_cards": "control_field_rules",
        "common_cause_cards": "common_cause_field_rules",
    }
    domain_rule_ids = {row["field_id"] for row in rules.get("domain_field_rules", [])}
    if {row.get("field_id") for row in form.get("domain_fields", [])} != domain_rule_ids:
        errors.append(issue("domain_form_field_coverage_mismatch", "domain field rules not fully projected"))
    for card_family, rule_family in rule_family_map.items():
        required_ids = {row["field_id"] for row in rules.get(rule_family, [])}
        for card in form.get(card_family, []):
            field_ids = {field.get("field_id") for field in card.get("fields", [])}
            if field_ids != required_ids:
                object_id = (
                    card.get("invariant_id")
                    or card.get("pressure_id")
                    or card.get("control_id")
                    or card.get("cause_id")
                )
                errors.append(issue("domain_form_field_coverage_mismatch", f"required {sorted(required_ids)}, got {sorted(field_ids)}", object_id))

    for field in every_field(form):
        state = field.get("state")
        response = field.get("response")
        if state == "SEATED":
            if response is None:
                errors.append(issue("seat_falsely_seated", "seat is marked SEATED without a response", field.get("seat_id")))
            if response is not None and (
                not field.get("accountable_authority")
                or not field.get("provenance")
                or not field.get("effective_date_or_version")
            ):
                errors.append(issue("seat_answer_provenance_missing", "seated response lacks authority, provenance, or version", field.get("seat_id")))
        elif response is not None:
            errors.append(issue("seat_response_state_mismatch", "unseated field contains a response", field.get("seat_id")))

    input_ids = {row["input_id"] for row in form.get("declared_input_cards", [])}
    referenced_inputs = {
        input_id
        for card in form.get("invariant_cards", [])
        for input_id in card.get("declared_input_ids", [])
    }
    if referenced_inputs - input_ids:
        errors.append(issue("declared_input_traceability_failure", f"missing input cards: {sorted(referenced_inputs - input_ids)}"))
    owner_conserved = form.get("owner_class_digest") == owner_description.get("owner_class_digest")
    parent_seated = (
        parent_summary.get("status") == "PASS"
        and parent_summary.get("owner_signature_conserved") is True
        and owner_description.get("state") == "RECOVERED"
    )
    if not owner_conserved:
        errors.append(issue("owner_signature_not_conserved", "form owner differs from universal interface"))
    if not parent_seated:
        errors.append(issue("domain_instantiation_parent_not_seated", "Cycle 0009 parent is not accepted"))
    fatal_codes = sorted({row["code"] for row in errors})
    status = "ACCEPTED_WITH_RESIDUE" if not fatal_codes else "REJECTED"
    ancestry_edges = sorted(
        [
            f"invariant::{card['invariant_id']}->form_card::invariant::{card['invariant_id']}"
            for card in form.get("invariant_cards", [])
        ]
        + [
            f"pressure::{card['pressure_id']}->form_card::pressure::{card['pressure_id']}"
            for card in form.get("pressure_cards", [])
        ]
        + [
            f"declared_input::{card['input_id']}->form_seat::{card['seat_id']}"
            for card in form.get("declared_input_cards", [])
        ]
    )
    closure = operator.runtime_closure_cycle(
        state_signature=form.get("form_id") or "NO_FORM",
        descendants=[field["seat_id"] for field in every_field(form)],
        lawful_route="typed_invariants_to_required_instance_input_seats",
        same_operation_classes=[row["stage_id"] for row in form.get("analysis_stages", [])],
        real_separators=[card["invariant_id"] for card in form.get("invariant_cards", [])],
        ancestry_edges=ancestry_edges,
        carried_residue=sorted(row["code"] for row in form.get("carried_residue", [])) + fatal_codes,
        recovered_class=(f"invariant_derived_input_form({form['domain_binding']['domain_id']})" if status != "REJECTED" else "UNRESOLVED"),
        recovery_kind="seat_obligation_recovery_from_invariant_and_pressure_types",
        primitive_fiber_active=False,
        executable_state=(form["form_id"] if status != "REJECTED" else "UNSEATED"),
        admitted_tools=(("generic_risk_instance_form_rules_v0_1",) if status != "REJECTED" else ()),
        next_routes=(
            (
                "collect_exact_risk_derivation_answers",
                "validate_answer_authority_and_provenance",
                "compile_seated_domain_instance",
                "advance_only_to_requested_analysis_depth",
            )
            if status != "REJECTED" else ("repair_form_or_domain_pack_before_reseat",)
        ),
    )
    return {
        "schema": "pie-risk-instance-input-form-validation-receipt-v0.1",
        "control_name": control_name,
        "domain_id": form.get("domain_binding", {}).get("domain_id"),
        "combined_closure_status": status,
        "owner_signature_conserved": owner_conserved,
        "parent_domain_instantiation_seated": parent_seated,
        "invariant_card_count": len(form.get("invariant_cards", [])),
        "pressure_card_count": len(form.get("pressure_cards", [])),
        "declared_input_card_count": len(form.get("declared_input_cards", [])),
        "total_seat_count": len(every_field(form)),
        "first_incomplete_stage": form.get("completion_summary", {}).get("first_incomplete_stage"),
        "fatal_residue_codes": fatal_codes,
        "runtime_cycle": asdict(closure),
    }


def form_signature(form: dict[str, Any]) -> dict[str, Any]:
    return {
        "domain_id": form["domain_binding"]["domain_id"],
        "owner_class_digest": form["owner_class_digest"],
        "analysis_stages": form["analysis_stages"],
        "domain_fields": form["domain_fields"],
        "declared_input_cards": form["declared_input_cards"],
        "invariant_cards": form["invariant_cards"],
        "pressure_cards": form["pressure_cards"],
        "control_cards": form["control_cards"],
        "common_cause_cards": form["common_cause_cards"],
        "completion_summary": form["completion_summary"],
        "fatal_codes": sorted(row["code"] for row in form["fatal_residue"]),
    }


def render_markdown(form: dict[str, Any]) -> str:
    domain = form["domain_binding"]
    lines = [
        f"# Instance Input Form — {domain['domain_label']}",
        "",
        f"Form ID: `{form['form_id']}`",
        "",
        f"First incomplete stage: `{form['completion_summary']['first_incomplete_stage']}`",
        "",
        "A field is complete only with an answer, accountable authority, provenance, and effective date or version.",
        "",
        "## Declared domain inputs",
        "",
        "| Input | What must be supplied | Referencing invariants |",
        "|---|---|---|",
    ]
    for card in form["declared_input_cards"]:
        refs = ", ".join(card["referencing_invariant_ids"]) or "global/domain-level"
        lines.append(f"| `{card['input_id']}` | {card['question']} | {refs} |")
    lines.extend(["", "## Domain-wide seats", ""])
    for field in form["domain_fields"]:
        lines.extend(
            [
                f"### {field['field_id']} — `{field['required_by_stage']}`",
                "",
                field["question"],
                "",
                "- Answer:",
                "- Accountable authority:",
                "- Provenance:",
                "- Effective date/version:",
                "",
            ]
        )
    lines.extend(["## Invariant cards", ""])
    for card in form["invariant_cards"]:
        lines.extend([f"### `{card['invariant_id']}`", "", card.get("statement") or "", ""])
        for field in card["fields"]:
            lines.extend(
                [
                    f"- **{field['field_id']}** (`{field['required_by_stage']}`, `{field['state']}`): {field['question']}",
                    "  - Answer:",
                    "  - Authority / provenance / version:",
                ]
            )
        lines.append("")
    lines.extend(["## Pressure-route cards", ""])
    for card in form["pressure_cards"]:
        lines.extend([f"### `{card['pressure_id']}`", "", card.get("description") or "", ""])
        for field in card["fields"]:
            lines.extend(
                [
                    f"- **{field['field_id']}** (`{field['required_by_stage']}`, `{field['state']}`): {field['question']}",
                    "  - Answer:",
                    "  - Authority / provenance / version:",
                ]
            )
        lines.append("")
    lines.extend(["## Control cards", ""])
    for card in form["control_cards"]:
        lines.extend([f"### `{card['control_id']}`", ""])
        for field in card["fields"]:
            lines.extend(
                [
                    f"- **{field['field_id']}** (`{field['required_by_stage']}`): {field['question']}",
                    "  - Answer:",
                    "  - Authority / provenance / version:",
                ]
            )
        lines.append("")
    lines.extend(["## Common-cause cards", ""])
    for card in form["common_cause_cards"]:
        lines.extend([f"### `{card['cause_id']}`", ""])
        for field in card["fields"]:
            lines.extend(
                [
                    f"- **{field['field_id']}** (`{field['required_by_stage']}`): {field['question']}",
                    "  - Answer:",
                    "  - Authority / provenance / version:",
                ]
            )
        lines.append("")
    return "\n".join(lines) + "\n"


def render_quick_start_markdown(form: dict[str, Any]) -> str:
    domain = form["domain_binding"]
    lines = [
        f"# Quick-Start Exact Instance Form — {domain['domain_label']}",
        "",
        "Complete these domain input packages first. Their answers flow into the detailed invariant and pressure seats in `INSTANCE_INPUT_FORM.md`.",
        "",
        "Each answer requires an accountable authority, provenance, and effective date or version.",
        "",
    ]
    for index, card in enumerate(form["declared_input_cards"], start=1):
        refs = ", ".join(card["referencing_invariant_ids"]) or "domain-wide analysis"
        lines.extend(
            [
                f"## {index}. `{card['input_id']}`",
                "",
                card["question"],
                "",
                f"Feeds: {refs}",
                "",
                "- Answer:",
                "- Accountable authority:",
                "- Source/provenance:",
                "- Effective date/version:",
                "- Attachments or record identifiers:",
                "",
            ]
        )
    lines.extend(
        [
            "## Gate",
            "",
            "After these packages are supplied, replay the detailed form. Any invariant-level scope, predicate, timing, consequence, observation, or authority seat that remains unresolved stays visible; later likelihood, control, priority, and decision stages remain blocked until their own seats are supplied.",
            "",
        ]
    )
    return "\n".join(lines)


def write_markdown(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def build(
    rules: dict[str, Any],
    pack: dict[str, Any],
    owner_description: dict[str, Any],
    parent_summary: dict[str, Any],
    operator: type,
    control_name: str,
) -> tuple[dict[str, Any], dict[str, Any]]:
    form = derive_form(rules, pack, owner_description)
    receipt = validate_form(
        form, rules, pack, owner_description, parent_summary, operator, control_name
    )
    return form, receipt


def run(
    rules_path: Path,
    pack_paths: tuple[Path, ...],
    owner_description_path: Path,
    parent_summary_path: Path,
    run_root: Path,
) -> dict[str, Any]:
    rules = CORE.read_json(rules_path)
    validate_clean_rule_pack(rules)
    packs = [CORE.read_json(path) for path in pack_paths]
    for pack in packs:
        BASE.validate_clean_pack(pack)
    owner_description = CORE.read_json(owner_description_path)
    parent_summary = CORE.read_json(parent_summary_path)
    operator = CORE.load_pie_operator()

    clean_results = [
        build(rules, pack, owner_description, parent_summary, operator, f"clean_form_{pack['domain_binding']['domain_id']}")
        for pack in packs
    ]
    clean_forms = [row[0] for row in clean_results]
    clean_receipts = [row[1] for row in clean_results]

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
            build(rules, permuted, owner_description, parent_summary, operator, f"permuted_form_{pack['domain_binding']['domain_id']}")
        )

    deleted_rule_pack = copy.deepcopy(rules)
    deleted_rule_pack["invariant_field_rules"] = [
        row for row in deleted_rule_pack["invariant_field_rules"] if row["field_id"] != "observation_contract"
    ]
    deleted_rule_form, deleted_rule_receipt = build(
        deleted_rule_pack,
        packs[0],
        owner_description,
        parent_summary,
        operator,
        "generic_rule_deletion_negative_control",
    )

    invariant_deleted_pack = copy.deepcopy(packs[0])
    deleted_invariant_id = "radiological_monitoring_and_dose_record_current"
    invariant_deleted_pack["operational_invariants"] = [
        row for row in invariant_deleted_pack["operational_invariants"] if row["invariant_id"] != deleted_invariant_id
    ]
    for pressure in invariant_deleted_pack["pressure_routes"]:
        pressure["target_invariant_ids"] = [
            item for item in pressure["target_invariant_ids"] if item != deleted_invariant_id
        ]
    invariant_deleted_form, invariant_deleted_receipt = build(
        rules,
        invariant_deleted_pack,
        owner_description,
        parent_summary,
        operator,
        "invariant_deletion_visibility_control",
    )

    false_seat_form = copy.deepcopy(clean_forms[0])
    false_seat_form["domain_fields"][0]["state"] = "SEATED"
    false_seat_receipt = validate_form(
        false_seat_form,
        rules,
        packs[0],
        owner_description,
        parent_summary,
        operator,
        "false_seat_negative_control",
    )

    unproven_answer_form = copy.deepcopy(clean_forms[1])
    answer_field = unproven_answer_form["domain_fields"][0]
    answer_field["state"] = "SEATED"
    answer_field["response"] = {"answer": "unproven example"}
    answer_field["accountable_authority"] = "unknown"
    answer_field["provenance"] = None
    answer_field["effective_date_or_version"] = "v0"
    unproven_answer_receipt = validate_form(
        unproven_answer_form,
        rules,
        packs[1],
        owner_description,
        parent_summary,
        operator,
        "answer_without_provenance_negative_control",
    )

    three_forms_ready = all(
        receipt["combined_closure_status"] == "ACCEPTED_WITH_RESIDUE"
        and receipt["first_incomplete_stage"] == "EXACT_RISK_DERIVATION"
        for receipt in clean_receipts
    )
    coverage_complete = all(
        receipt["invariant_card_count"] == len(pack["operational_invariants"])
        and receipt["pressure_card_count"] == len(pack["pressure_routes"])
        and receipt["declared_input_card_count"] == len(pack["required_domain_inputs"])
        for pack, receipt in zip(packs, clean_receipts)
    )
    input_traceability = all(
        not form["completion_summary"]["unreferenced_declared_input_ids"] for form in clean_forms
    )
    permutation_invariance = all(
        receipt["combined_closure_status"] == "ACCEPTED_WITH_RESIDUE"
        and form_signature(clean_form) == form_signature(permuted_form)
        for clean_form, (permuted_form, receipt) in zip(clean_forms, permuted_results)
    )
    rule_deletion_rejected = (
        deleted_rule_receipt["combined_closure_status"] == "REJECTED"
        and "generic_form_required_rule_missing" in deleted_rule_receipt["fatal_residue_codes"]
    )
    invariant_deletion_visible = (
        invariant_deleted_receipt["combined_closure_status"] == "ACCEPTED_WITH_RESIDUE"
        and invariant_deleted_receipt["invariant_card_count"] == clean_receipts[0]["invariant_card_count"] - 1
        and deleted_invariant_id
        not in {card["invariant_id"] for card in invariant_deleted_form["invariant_cards"]}
        and CORE.canonical_digest(form_signature(invariant_deleted_form))
        != CORE.canonical_digest(form_signature(clean_forms[0]))
    )
    false_seat_rejected = (
        false_seat_receipt["combined_closure_status"] == "REJECTED"
        and "seat_falsely_seated" in false_seat_receipt["fatal_residue_codes"]
    )
    unproven_answer_rejected = (
        unproven_answer_receipt["combined_closure_status"] == "REJECTED"
        and "seat_answer_provenance_missing" in unproven_answer_receipt["fatal_residue_codes"]
    )
    passed = all(
        [
            three_forms_ready,
            coverage_complete,
            input_traceability,
            permutation_invariance,
            rule_deletion_rejected,
            invariant_deletion_visible,
            false_seat_rejected,
            unproven_answer_rejected,
        ]
    )

    CORE.write_json(run_root / "input" / "generic_form_rules.json", rules)
    for pack, form, receipt in zip(packs, clean_forms, clean_receipts):
        domain_id = pack["domain_binding"]["domain_id"]
        CORE.write_json(run_root / "clean" / domain_id / "instance_input_form.json", form)
        CORE.write_json(run_root / "clean" / domain_id / "validation_receipt.json", receipt)
        write_markdown(run_root / "clean" / domain_id / "INSTANCE_INPUT_FORM.md", render_markdown(form))
        write_markdown(
            run_root / "clean" / domain_id / "QUICK_START_INPUT_FORM.md",
            render_quick_start_markdown(form),
        )
    for pack, (form, receipt) in zip(packs, permuted_results):
        domain_id = pack["domain_binding"]["domain_id"]
        CORE.write_json(run_root / "controls" / domain_id / "permuted_form.json", form)
        CORE.write_json(run_root / "controls" / domain_id / "permuted_receipt.json", receipt)
    CORE.write_json(run_root / "corrupted" / "generic_rule_deleted_form.json", deleted_rule_form)
    CORE.write_json(run_root / "corrupted" / "generic_rule_deleted_receipt.json", deleted_rule_receipt)
    CORE.write_json(run_root / "controls" / "invariant_deleted_form.json", invariant_deleted_form)
    CORE.write_json(run_root / "controls" / "invariant_deleted_receipt.json", invariant_deleted_receipt)
    CORE.write_json(run_root / "corrupted" / "false_seat_form.json", false_seat_form)
    CORE.write_json(run_root / "corrupted" / "false_seat_receipt.json", false_seat_receipt)
    CORE.write_json(run_root / "corrupted" / "unproven_answer_form.json", unproven_answer_form)
    CORE.write_json(run_root / "corrupted" / "unproven_answer_receipt.json", unproven_answer_receipt)

    domain_reads = {
        form["domain_binding"]["domain_id"]: {
            "closure": receipt["combined_closure_status"],
            "first_incomplete_stage": receipt["first_incomplete_stage"],
            "total_seat_count": receipt["total_seat_count"],
            "declared_input_count": receipt["declared_input_card_count"],
            "invariant_card_count": receipt["invariant_card_count"],
            "pressure_card_count": receipt["pressure_card_count"],
        }
        for form, receipt in zip(clean_forms, clean_receipts)
    }
    summary = {
        "schema": "pie-risk-analysis-cycle-summary-v0.10",
        "cycle_id": "risk_analysis_cycle_0010",
        "status": "PASS" if passed else "FAIL",
        "theorem_id": "missing_seats_as_derived_input_obligations_of_operational_invariants_v0_1",
        "parent_theorem_id": "domain_instantiation_as_operator_conserving_risk_projection_v0_1",
        "domain_reads": domain_reads,
        "three_domain_forms_ready": three_forms_ready,
        "card_coverage_complete": coverage_complete,
        "declared_input_traceability": input_traceability,
        "form_permutation_invariance": permutation_invariance,
        "generic_rule_deletion_rejected": rule_deletion_rejected,
        "invariant_deletion_visible": invariant_deletion_visible,
        "false_seat_rejected": false_seat_rejected,
        "unproven_answer_rejected": unproven_answer_rejected,
        "promotion_state": "GENERIC_INVARIANT_DERIVED_INPUT_FORM_SEATED_THREE_DOMAIN_FORMS_READY",
        "next_routes": [
            "select_domain_and_requested_analysis_depth",
            "collect_exact_risk_derivation_answers_first",
            "validate_authority_provenance_and_version",
            "compile_answered_form_into_exact_domain_instance",
        ],
    }
    CORE.write_json(run_root / "cycle_summary.json", summary)
    if not passed:
        raise RuntimeError("Cycle 0010 invariant-derived input-form controls did not all pass")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--rules", type=Path, default=DEFAULT_RULES)
    parser.add_argument("--packs", type=Path, nargs="*", default=list(DEFAULT_PACKS))
    parser.add_argument("--owner-description", type=Path, default=DEFAULT_OWNER_DESCRIPTION)
    parser.add_argument("--parent-summary", type=Path, default=DEFAULT_PARENT_SUMMARY)
    parser.add_argument("--run-root", type=Path, default=DEFAULT_RUN_ROOT)
    arguments = parser.parse_args()
    try:
        summary = run(
            arguments.rules.resolve(),
            tuple(path.resolve() for path in arguments.packs),
            arguments.owner_description.resolve(),
            arguments.parent_summary.resolve(),
            arguments.run_root.resolve(),
        )
    except Exception as error:
        print(f"risk analysis Cycle 0010 failed: {error}", file=sys.stderr)
        return 1
    print(f"status: {summary['status']}")
    print(f"three domain forms ready: {summary['three_domain_forms_ready']}")
    print(f"card coverage complete: {summary['card_coverage_complete']}")
    print(f"generic rule deletion rejected: {summary['generic_rule_deletion_rejected']}")
    for domain_id, read in summary["domain_reads"].items():
        print(f"{domain_id}: {read['total_seat_count']} seats, first gate {read['first_incomplete_stage']}")
    print(f"artifacts: {arguments.run_root.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
