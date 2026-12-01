from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
TRACE_DIR = PIE_ROOT / "runs" / "tamagotchi_chat_loop_v0_1" / "derivations"


def clean(value: Any) -> str:
    return "" if value is None else str(value).strip()


def unique(values: list[Any]) -> list[Any]:
    result: list[Any] = []
    seen: set[str] = set()
    for value in values:
        marker = json.dumps(value, sort_keys=True, ensure_ascii=False, default=str)
        if marker not in seen:
            seen.add(marker)
            result.append(value)
    return result


def json_hash(payload: Any) -> str:
    blob = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def admitted_clause_packet(translation: dict[str, Any]) -> dict[str, Any]:
    form = translation.get("translation_form") or {}
    return {
        "declared_input_cards": list(form.get("declared_input_cards") or []),
        "invariant_cards": list(form.get("invariant_cards") or []),
        "pressure_cards": list(form.get("pressure_cards") or []),
        "control_cards": list(form.get("control_cards") or []),
        "common_cause_cards": list(form.get("common_cause_cards") or []),
        "domain_fields": list(form.get("domain_fields") or []),
        "analysis_stages": list(form.get("analysis_stages") or []),
        "completion_summary": form.get("completion_summary") or {},
    }


def status_records(payload: Any, path: str = "$") -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    if isinstance(payload, dict):
        status_key = next((key for key in ("verdict", "status", "closure") if key in payload), None)
        if status_key:
            status = clean(payload.get(status_key))
            if any(token in status.upper() for token in ("REJECT", "FAIL", "BLOCK")):
                records.append({
                    "path": path,
                    "status_key": status_key,
                    "status": status,
                    "reason": payload.get("reason") or payload.get("finding") or payload.get("active_delta") or payload.get("direct_read"),
                    "raw": payload,
                })
        for key, value in payload.items():
            records.extend(status_records(value, f"{path}.{key}"))
    elif isinstance(payload, list):
        for index, value in enumerate(payload):
            records.extend(status_records(value, f"{path}[{index}]"))
    return records


def pass_operator_sequence(
    index: int,
    translation: dict[str, Any],
    harness: dict[str, Any],
    actuation: dict[str, Any],
    follow_on: dict[str, Any],
    theory_cycle: dict[str, Any],
) -> list[dict[str, Any]]:
    failure = harness.get("failure_reintegrate_receipt") or {}
    execution = actuation.get("execution") or {}
    sequence = [
        {"ordinal": 1, "stage": "translate", "operator": "TRANSLATOR.build_receipt", "receipt_schema": translation.get("schema"), "verdict": translation.get("verdict")},
        {"ordinal": 2, "stage": "govern", "operator": "HARNESS.build_receipt", "receipt_schema": harness.get("schema"), "verdict": harness.get("verdict")},
        {"ordinal": 3, "stage": "reintegrate", "operator": "FailureReintegrate", "primary_obstruction": failure.get("primary_obstruction"), "selected_action_class": failure.get("next_action_class")},
        {"ordinal": 4, "stage": "actuate", "operator": actuation.get("routed_surface"), "primitive": execution.get("primitive"), "verdict": actuation.get("verdict"), "closure": execution.get("closure")},
        {"ordinal": 5, "stage": "active_follow_on", "operator": "ACTIVE.run_follow_on", "scripts": list(follow_on.get("scripts_selected") or []), "verdict": follow_on.get("verdict")},
        {"ordinal": 6, "stage": "project_close", "operator": theory_cycle.get("stage_chain"), "project": theory_cycle.get("project") or {}, "close": theory_cycle.get("close") or {}},
    ]
    return [{"pass": index, **row} for row in sequence]


def role_state(
    translation: dict[str, Any],
    harness: dict[str, Any],
    actuation: dict[str, Any],
) -> dict[str, Any]:
    form = translation.get("translation_form") or {}
    execution = actuation.get("execution") or {}
    failure = harness.get("failure_reintegrate_receipt") or {}
    fields = list(form.get("domain_fields") or [])
    seated = [
        field
        for field in fields
        if clean(field.get("state")).upper() in {"SEATED", "EXTERNALLY_SEATED"}
    ]
    unseated = list(execution.get("unseated_fields") or [])
    unseated.extend((harness.get("theorem_1_guard") or {}).get("unseated_domain_fields") or [])
    seated_ids = {clean(field.get("field_id")) for field in seated}
    unseated = [field_id for field_id in unique(unseated) if clean(field_id) not in seated_ids]
    return {
        "seated_domain_fields": seated,
        "unseated_roles": unseated,
        "forced_roles": list((failure.get("compiled_next_pressure") or {}).get("forced_roles") or []),
        "primary_obstruction": failure.get("primary_obstruction"),
        "next_action_class": failure.get("next_action_class"),
    }


def dependency_descendant_index(
    actuations: list[dict[str, Any]],
    dual_lane: dict[str, Any],
) -> dict[str, Any]:
    ancestry_edges: list[Any] = []
    for actuation in actuations:
        ancestry_edges.extend((actuation.get("sort") or {}).get("ancestry_edges") or [])
    lane_b = dual_lane.get("lane_b") or {}
    lane_b_edges = [
        {"parent_id": node.get("parent_id"), "node_id": node.get("node_id")}
        for node in lane_b.get("nodes") or []
        if node.get("node_id")
    ]
    return {
        "operator_ancestry_edges": unique(ancestry_edges),
        "lane_b_descendant_edges": lane_b_edges,
        "lane_b_survivors": list(lane_b.get("survivors") or []),
    }


def _route_face_state(
    cycle: dict[str, Any],
    harness: dict[str, Any],
    actuation: dict[str, Any],
    open_requirements: list[str],
) -> dict[str, Any]:
    project = cycle.get("project") or {}
    close = cycle.get("close") or {}
    failure = harness.get("failure_reintegrate_receipt") or {}
    execution = actuation.get("execution") or {}
    unseated_roles = list(execution.get("unseated_fields") or [])
    unseated_roles.extend((harness.get("theorem_1_guard") or {}).get("unseated_domain_fields") or [])
    translation = harness.get("translation_receipt") or {}
    fields = list((translation.get("translation_form") or {}).get("domain_fields") or [])
    seated_ids = {
        clean(field.get("field_id"))
        for field in fields
        if clean(field.get("state")).upper() in {"SEATED", "EXTERNALLY_SEATED"}
    }
    unseated_roles = [role for role in unique(unseated_roles) if clean(role) not in seated_ids]
    project_closure = clean(project.get("closure"))
    governor = clean(close.get("governor_stage") or harness.get("governor_stage"))
    if governor == "BLOCKED":
        classification = "BLOCKED_WITH_EXACT_CAUSE"
    elif project_closure.startswith("OPEN") or unseated_roles or open_requirements:
        classification = "PRECISELY_LOCATED_OPEN_HOLE"
    elif project_closure in {"ACCEPTED", "CLOSED", "CLOSED_EXACT"}:
        classification = "COMPLETED_DERIVATION"
    else:
        classification = "UNRESOLVED_TERMINAL_CLASS"
    hole = None
    if classification != "COMPLETED_DERIVATION":
        hole = {
            "shape": failure.get("primary_obstruction") or close.get("primary_obstruction") or "unresolved_terminal_class",
            "first_missing_role": unseated_roles[0] if unseated_roles else None,
            "unseated_roles": unseated_roles,
            "open_collision_requirements": open_requirements,
            "next_action_class": failure.get("next_action_class"),
            "selected_surface": actuation.get("routed_surface"),
            "selected_primitive": execution.get("primitive"),
            "project_closure": project_closure,
            "governor_stage": governor,
        }
    return {
        "classification": classification,
        "project": project,
        "project_closure": project_closure,
        "minimal_open_hole": hole,
    }


def terminal_state(loop_payload: dict[str, Any], dual_lane: dict[str, Any]) -> dict[str, Any]:
    hessian = dual_lane.get("hessian_collision") or {}
    successor = dual_lane.get("compiled_successor") or {}
    requirements = hessian.get("requirements") or {}
    open_requirements = [key for key, value in requirements.items() if value is not True]
    incoming = _route_face_state(
        loop_payload.get("demand_theory_cycle") or {},
        loop_payload.get("demand_harness_receipt") or {},
        loop_payload.get("demand_actuation_receipt") or {},
        open_requirements,
    )
    final = _route_face_state(
        loop_payload.get("final_theory_cycle") or {},
        loop_payload.get("final_harness_receipt") or {},
        loop_payload.get("final_actuation_receipt") or {},
        open_requirements,
    )
    if (
        clean(hessian.get("compare_admission")) == "ADMITTED"
        and clean(successor.get("status")) == "NOT_COMPILED_COLLISION_UPDATE_LAW_REQUIRED"
        and (
            clean((final.get("minimal_open_hole") or {}).get("selected_surface")) == "CompareRecoverably"
            or clean((final.get("minimal_open_hole") or {}).get("shape")) == "metric_residue"
        )
    ):
        prior_hole = final.get("minimal_open_hole") or {}
        final["classification"] = "PRECISELY_LOCATED_OPEN_HOLE"
        final["minimal_open_hole"] = {
            "shape": "successor_update_law",
            "first_missing_role": "collision_to_lane_b_update_law",
            "unseated_roles": ["collision_to_lane_b_update_law"],
            "open_collision_requirements": [],
            "next_action_class": "operator_compile_audit",
            "selected_surface": "CoreUpdate",
            "selected_primitive": "collision_to_lane_b_update_law",
            "project_closure": "OPEN_CARRIED",
            "governor_stage": clean(prior_hole.get("governor_stage")),
        }
    successor_status = clean(successor.get("status"))
    if (
        clean(hessian.get("compare_admission")) == "ADMITTED"
        and successor_status.startswith("COMPILED_TEMPORAL_PULLBACK")
        and successor.get("successor_compiled") is True
    ):
        final["classification"] = "COMPLETED_DERIVATION"
        final["project_closure"] = clean(successor.get("closure")) or "ACCEPTED_WITH_RESIDUE"
        final["minimal_open_hole"] = None
    transitions = []
    passes = list(loop_payload.get("passes") or [])
    for index in range(len(passes) - 1):
        current = passes[index]
        following = passes[index + 1]
        if current.get("primary_obstruction") != following.get("primary_obstruction"):
            transitions.append({
                "pass": index + 1,
                "from": current.get("primary_obstruction"),
                "operator": current.get("actuation_primitive"),
                "follow_on": current.get("active_follow_on_verdict"),
                "to": following.get("primary_obstruction"),
            })
    if successor_status.startswith("COMPILED_TEMPORAL_PULLBACK"):
        transitions.append({
            "pass": "post_collision_temporal_pullback",
            "from": "collision_to_lane_b_update_law",
            "operator": "TemporalPullback -> PrimitiveValidity -> CoreMechanismPullUp",
            "follow_on": successor_status,
            "to": "child_local_curvature_refinement_compiled",
        })
    final_project = final["project"]
    return {
        "classification": final["classification"],
        "stop_condition": loop_payload.get("stop_reason"),
        "incoming_open_hole": incoming["minimal_open_hole"],
        "resolved_obstruction_transitions": transitions,
        "surviving_route": {
            "finding": final_project.get("finding"),
            "closure": final["project_closure"],
            "lane_b_survivors": list((dual_lane.get("lane_b") or {}).get("survivors") or []),
            "hessian_status": hessian.get("status"),
            "successor_status": successor.get("status"),
        },
        "numerical_realization": successor.get("numerical_realization") or successor.get("candidate_values"),
        "minimal_open_hole": final["minimal_open_hole"],
    }

def build_trace(
    *,
    turn_id: str,
    input_text: str,
    snapshot: dict[str, Any],
    compiler_payload: dict[str, Any],
    triad_focus: dict[str, Any],
    loop_payload: dict[str, Any],
    dual_lane_payload: dict[str, Any],
    actions: list[dict[str, Any]],
    carrier: dict[str, Any],
    aperture: dict[str, Any],
    pressure_record: dict[str, Any],
    pre_reply_memory: dict[str, Any],
    native_response: str,
) -> dict[str, Any]:
    passes = list(loop_payload.get("passes") or [])
    translations = list(loop_payload.get("translation_receipts") or [])
    harnesses = list(loop_payload.get("harness_receipts") or [])
    actuations = list(loop_payload.get("actuation_receipts") or [])
    follow_ons = list(loop_payload.get("active_follow_on_receipts") or [])
    cycles = list(loop_payload.get("theory_cycle_passes") or [])
    pass_count = len(passes)
    trace_passes = []
    all_rejections: list[dict[str, Any]] = []
    for offset in range(pass_count):
        translation = translations[offset]
        harness = harnesses[offset]
        actuation = actuations[offset]
        follow_on = follow_ons[offset]
        cycle = cycles[offset]
        raw_receipts = {
            "translation": translation,
            "harness": harness,
            "actuation": actuation,
            "active_follow_on": follow_on,
            "theory_cycle": cycle,
        }
        rejections = status_records(raw_receipts, f"$.passes[{offset}].raw_receipts")
        all_rejections.extend(rejections)
        trace_passes.append({
            "index": offset + 1,
            "demand": passes[offset].get("demand"),
            "admitted_clauses": admitted_clause_packet(translation),
            "role_state": role_state(translation, harness, actuation),
            "operator_sequence": pass_operator_sequence(offset + 1, translation, harness, actuation, follow_on, cycle),
            "explicit_rejections": rejections,
            "raw_receipts": raw_receipts,
            "raw_receipts_hash": json_hash(raw_receipts),
        })
    terminal = terminal_state(loop_payload, dual_lane_payload)
    stream_lengths = {
        "passes": len(passes),
        "translations": len(translations),
        "harnesses": len(harnesses),
        "actuations": len(actuations),
        "active_follow_ons": len(follow_ons),
        "theory_cycles": len(cycles),
    }
    streams_complete = pass_count > 0 and len(set(stream_lengths.values())) == 1
    return {
        "schema": "pie_lossless_derivation_trace_v0_1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "turn_id": turn_id,
        "contract": {
            "raw_receipts_are_unmodified": True,
            "derived_indexes_do_not_replace_raw_receipts": True,
            "only_explicit_rejections_are_called_rejections": True,
            "open_requirements_are_carried_as_holes": True,
        },
        "input": {"text": input_text, "surface_snapshot": snapshot, "triad_focus": triad_focus, "compiler": compiler_payload},
        "stage_order": [
            "translate", "govern", "failure_reintegrate", "actuate", "active_follow_on",
            "invariants", "generic_engine", "variation", "field_equation", "dynamics",
            "expand", "select", "project", "close", "lane_a", "lane_b",
            "separator_generation", "pre_collision_compare", "hessian_collision",
            "conditional_successor_compile", "native_response",
        ],
        "passes": trace_passes,
        "explicit_rejections": unique(all_rejections),
        "dependency_and_descendant_index": dependency_descendant_index(actuations, dual_lane_payload),
        "dual_lane_collision": dual_lane_payload,
        "surface_actions": actions,
        "carrier_state": carrier,
        "aperture_state": aperture,
        "pressure_record": pressure_record,
        "pre_reply_memory": pre_reply_memory,
        "terminal": terminal,
        "native_response": native_response,
        "completeness": {
            "stream_lengths": stream_lengths,
            "all_pass_streams_present": streams_complete,
            "input_preserved": clean(input_text) == clean((loop_payload.get("demand_translation_receipt") or {}).get("source_text")),
            "full_dual_lane_receipt_present": bool(dual_lane_payload),
            "terminal_classified": bool(terminal.get("classification")),
            "exact_failure_or_hole_present_when_open": terminal.get("classification") == "COMPLETED_DERIVATION" or bool(terminal.get("minimal_open_hole")),
            "verdict": "LOSSLESS_ROUTE_EXPORTED" if streams_complete else "RECEIPT_STREAM_LENGTH_MISMATCH",
        },
    }


def write_trace(trace: dict[str, Any]) -> tuple[Path, str]:
    TRACE_DIR.mkdir(parents=True, exist_ok=True)
    path = TRACE_DIR / f"{clean(trace.get('turn_id'))}_PIE_DERIVATION_TRACE_v0_1.json"
    blob = json.dumps(trace, indent=2, ensure_ascii=False, default=str) + "\n"
    path.write_text(blob, encoding="utf-8")
    return path, hashlib.sha256(path.read_bytes()).hexdigest()


def display_summary(trace: dict[str, Any], path: Path, trace_hash: str) -> dict[str, Any]:
    route = []
    for pass_trace in trace.get("passes") or []:
        route.append({
            "pass": pass_trace.get("index"),
            "operators": [clean(row.get("operator") or row.get("stage")) for row in pass_trace.get("operator_sequence") or []],
            "project": ((pass_trace.get("raw_receipts") or {}).get("theory_cycle") or {}).get("project") or {},
        })
    return {
        "schema": "pie_derivation_trace_display_v0_1",
        "terminal_classification": (trace.get("terminal") or {}).get("classification"),
        "stop_condition": (trace.get("terminal") or {}).get("stop_condition"),
        "pass_count": len(trace.get("passes") or []),
        "route": route,
        "incoming_open_hole": (trace.get("terminal") or {}).get("incoming_open_hole"),
        "resolved_obstruction_transitions": (trace.get("terminal") or {}).get("resolved_obstruction_transitions") or [],
        "exact_failure_or_hole": (trace.get("terminal") or {}).get("minimal_open_hole"),
        "surviving_route": (trace.get("terminal") or {}).get("surviving_route"),
        "completeness": trace.get("completeness") or {},
        "receipt_path": str(path),
        "receipt_sha256": trace_hash,
    }


