from __future__ import annotations

import importlib.util
import json
import sys
import copy
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
OPERATOR_PATH = PIE_ROOT / "operators" / "pie_main_operator_v1_12.py"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


OPERATOR = load_module(OPERATOR_PATH, "pie_three_state_runtime_operator_v0_1")

STATE_ROLE_BY_TAU = {-1: "UNRESOLVED", 0: "INTERFACE", 1: "SELECTED"}
STATE_BLOCKS = {
    "UNRESOLVED": "Q X Q",
    "INTERFACE": "I_X = Pi X Q + Q X Pi",
    "SELECTED": "Pi X Pi",
}
STATE_MEANINGS = {
    "UNRESOLVED": "unresolved admissible reservoir field",
    "INTERFACE": "generated distinction at the active cut",
    "SELECTED": "identified and selected mechanism",
}
TRANSITION_LAW = {
    "GenerateSeparator": {"source": "UNRESOLVED", "target": "INTERFACE"},
    "SortIdentify": {"source": "INTERFACE", "target": "SELECTED"},
    "PullbackInstantiate": {"source": "SELECTED", "target": "UNRESOLVED"},
}


def canonical_state_classes() -> dict[str, dict[str, Any]]:
    primitive = OPERATOR.PIEMainOperatorV22.self_projection_primitive(11)
    by_role: dict[str, dict[str, Any]] = {}
    for face in primitive.role_faces:
        role = STATE_ROLE_BY_TAU[face.tau]
        by_role[role] = {
            "role": role,
            "tau": face.tau,
            "projector_block": STATE_BLOCKS[role],
            "primitive_face": face.block,
            "primitive_operator": face.operator,
            "primitive_read": face.direct_read,
            "runtime_meaning": STATE_MEANINGS[role],
        }
    return by_role


def default_session_state() -> dict[str, Any]:
    return {
        "schema": "pie-three-state-runtime-session-v0.1",
        "generation": 0,
        "current_state": None,
        "last_turn_id": None,
        "last_status": "THREE_STATE_RUNTIME_UNSTARTED",
        "latest_receipt_path": None,
        "lineage_tail": [],
        "derivation_world": {
            "schema": "pie-persistent-spatial-derivation-world-v0.1",
            "objects": {},
            "relations": [],
            "intervention_count": 0,
        },
    }


def rehydrate(value: dict[str, Any] | None) -> dict[str, Any]:
    state = default_session_state()
    if isinstance(value, dict):
        state.update(value)
    state["generation"] = int(state.get("generation") or 0)
    state["lineage_tail"] = list(state.get("lineage_tail") or [])[-12:]
    world = state.get("derivation_world") or {}
    state["derivation_world"] = {
        "schema": "pie-persistent-spatial-derivation-world-v0.1",
        "objects": dict(world.get("objects") or {}),
        "relations": list(world.get("relations") or [])[-256:],
        "intervention_count": int(world.get("intervention_count") or 0),
    }
    return state


def record_world_state(world: dict[str, Any], state: dict[str, Any]) -> None:
    objects = world.setdefault("objects", {})
    objects[state["state_id"]] = {
        "kind": "derivation_state",
        "role": state["role"],
        "generation": state["generation"],
        "turn_id": state["turn_id"],
        "request_aperture_id": state["request_aperture_id"],
        "parent_state_id": state.get("parent_state_id"),
    }
    if len(objects) > 256:
        for object_id in list(objects)[:-256]:
            del objects[object_id]


def record_world_transition(world: dict[str, Any], transition: dict[str, Any]) -> None:
    world.setdefault("relations", []).append({
        "kind": "operator_intervention",
        "motion": transition["motion"],
        "source_state_id": transition["source_state_id"],
        "target_state_id": transition["target_state_id"],
        "operator": (transition.get("operator_receipt") or {}).get("routed_surface"),
        "action_class": (transition.get("operator_receipt") or {}).get("action_class"),
    })
    world["relations"] = world["relations"][-256:]
    world["intervention_count"] = int(world.get("intervention_count") or 0) + 1


def record_local_realizations(
    runtime: dict[str, Any],
    follow_on_receipt: dict[str, Any],
    *,
    source: dict[str, Any] | None = None,
) -> int:
    instances = list(follow_on_receipt.get("local_seat_instances") or [])
    if not instances:
        return 0
    world = runtime["derivation_world"]
    current_state_id = (runtime.get("current_state") or {}).get("state_id")
    recorded = 0
    for instance in instances:
        field_id = str(instance.get("field_id") or "untyped_field")
        object_id = (
            f"{runtime['turn_id']}::{runtime['request_aperture_id']}::"
            f"local::{field_id}::{world['intervention_count'] + recorded + 1}"
        )
        world["objects"][object_id] = {
            "kind": "local_operator_realization",
            "field_id": field_id,
            "state": instance.get("state"),
            "realization_state": instance.get("realization_state"),
            "operation": (instance.get("response") or {}).get("operation"),
            "operator": (instance.get("response") or {}).get("operator"),
            "request_aperture_id": runtime["request_aperture_id"],
        }
        world["relations"].append({
            "kind": "direct_derivation_object_intervention",
            "source_state_id": current_state_id,
            "target_object_id": object_id,
            "field_id": field_id,
            "source": source,
        })
        recorded += 1
    world["relations"] = world["relations"][-256:]
    world["intervention_count"] = int(world.get("intervention_count") or 0) + recorded
    return recorded


def begin_question_runtime(
    *,
    turn_id: str,
    request_aperture: dict[str, Any],
    previous_runtime: dict[str, Any] | None = None,
) -> dict[str, Any]:
    previous = rehydrate(previous_runtime)
    previous_state = previous.get("current_state") or {}
    aperture_id = str(request_aperture.get("aperture_id") or "")
    closure_subject = str(request_aperture.get("closure_subject") or aperture_id)
    generation = int(previous.get("generation") or 0)
    initial = _state(
        turn_id=turn_id,
        aperture_id=aperture_id,
        closure_subject=closure_subject,
        role="UNRESOLVED",
        generation=generation,
        ordinal=0,
        parent_state_id=previous_state.get("state_id"),
        entered_by="question_instantiation",
        source_transition=None,
    )
    derivation_world = copy.deepcopy(previous["derivation_world"])
    record_world_state(derivation_world, initial)
    return {
        "schema": "pie-three-state-runtime-v0.1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "turn_id": turn_id,
        "status": "THREE_STATE_RUNTIME_ACTIVE",
        "owner": "PIEMainOperatorV22.self_projection_primitive",
        "primitive_parent": "P_local_cut",
        "request_aperture_id": aperture_id,
        "closure_subject": closure_subject,
        "state_law": "S_n^- --GenerateSeparator--> S_n^0 --SortIdentify--> S_n^+ --PullbackInstantiate--> S_(n+1)^-",
        "canonical_states": canonical_state_classes(),
        "canonical_transitions": TRANSITION_LAW,
        "previous_terminal_state": previous_state or None,
        "previous_lineage_tail": list(previous.get("lineage_tail") or []),
        "entry_alignment": {
            "previous_role": previous_state.get("role"),
            "local_initial_role": "UNRESOLVED",
            "classification": "QUESTION_LOCAL_SYSTEM_INSTANTIATED",
        },
        "states": [initial],
        "transitions": [],
        "motion_sequence": [],
        "state_sequence": ["UNRESOLVED"],
        "generation": generation,
        "current_state": initial,
        "oscillation_complete": False,
        "alignment_residue": [],
        "hessian_pressure": None,
        "close_admission": None,
        "question_instantiation": True,
        "derivation_world": derivation_world,
        "boundary": {
            "existing_operators_unchanged": True,
            "hessian_is_state_pressure_not_state": True,
            "close_is_admission_not_state": True,
            "unrecognized_trace_operators": [],
        },
    }


def current_role(runtime: dict[str, Any]) -> str:
    return str((runtime.get("current_state") or {}).get("role") or "UNRESOLVED")


def select_action_class(runtime: dict[str, Any], proposed_action_class: str) -> str:
    role = current_role(runtime)
    proposed = str(proposed_action_class or "")
    if role == "UNRESOLVED":
        return "separator_generation"
    if role == "INTERFACE":
        return proposed if proposed in {"separator_search", "seat_recovery"} else "separator_search"
    return proposed


def _operator_summary(operator_receipt: dict[str, Any]) -> dict[str, Any]:
    execution = operator_receipt.get("execution") or operator_receipt
    return {
        "schema": operator_receipt.get("schema"),
        "action_class": operator_receipt.get("action_class"),
        "routed_surface": operator_receipt.get("routed_surface"),
        "primitive": execution.get("primitive"),
        "executed": execution.get("executed"),
        "finding": execution.get("finding"),
        "closure": execution.get("closure"),
        "carried_residue": list(execution.get("carried_residue") or []),
        "verdict": operator_receipt.get("verdict"),
    }


def apply_motion(
    runtime: dict[str, Any],
    motion: str,
    operator_receipt: dict[str, Any],
    *,
    source: dict[str, Any] | None = None,
) -> bool:
    law = TRANSITION_LAW[motion]
    current = runtime["current_state"]
    summary = _operator_summary(operator_receipt)
    if current["role"] != law["source"]:
        runtime["alignment_residue"].append({
            "motion": motion,
            "expected_source": law["source"],
            "actual_source": current["role"],
            "cause": "active_motion_source_mismatch",
            "source": source,
        })
        return False
    if summary.get("executed") is False:
        runtime["alignment_residue"].append({
            "motion": motion,
            "expected_source": law["source"],
            "actual_source": current["role"],
            "cause": "operator_refused_no_state_transition",
            "operator": summary,
            "source": source,
        })
        return False

    target_generation = current["generation"] + (1 if motion == "PullbackInstantiate" else 0)
    ordinal = len(runtime["states"])
    target = _state(
        turn_id=runtime["turn_id"],
        aperture_id=runtime["request_aperture_id"],
        closure_subject=runtime["closure_subject"],
        role=law["target"],
        generation=target_generation,
        ordinal=ordinal,
        parent_state_id=current["state_id"],
        entered_by=motion,
        source_transition=source,
    )
    transition = {
        "schema": "pie-three-state-runtime-transition-v0.1",
        "ordinal": len(runtime["transitions"]) + 1,
        "motion": motion,
        "source_state_id": current["state_id"],
        "target_state_id": target["state_id"],
        "source_role": current["role"],
        "canonical_source_role": law["source"],
        "target_role": law["target"],
        "source_aligned": True,
        "operator_receipt": summary,
        "source": source,
    }
    if motion == "PullbackInstantiate":
        transition["parent_projection"] = {
            "law": "Pi_n K_(n+1) = K_n",
            "parent_selected_state_id": current["state_id"],
            "child_unresolved_state_id": target["state_id"],
            "generation_advanced": True,
        }
    runtime["transitions"].append(transition)
    runtime["states"].append(target)
    record_world_state(runtime["derivation_world"], target)
    record_world_transition(runtime["derivation_world"], transition)
    runtime["motion_sequence"].append(motion)
    runtime["state_sequence"].append(target["role"])
    runtime["generation"] = target_generation
    runtime["current_state"] = target
    runtime["oscillation_complete"] = _contains_full_cycle(runtime["motion_sequence"])
    runtime["status"] = (
        "THREE_STATE_RUNTIME_FULL_OSCILLATION"
        if runtime["oscillation_complete"]
        else "THREE_STATE_RUNTIME_ACTIVE"
    )
    return True


def apply_actuation(
    runtime: dict[str, Any],
    actuation_receipt: dict[str, Any],
    *,
    source: dict[str, Any] | None = None,
) -> bool:
    action_class = str(actuation_receipt.get("action_class") or "")
    routed_surface = str(actuation_receipt.get("routed_surface") or "")
    role = current_role(runtime)
    if role == "UNRESOLVED" and action_class == "separator_generation":
        return apply_motion(runtime, "GenerateSeparator", actuation_receipt, source=source)
    if role == "INTERFACE" and routed_surface == "Sort_2":
        return apply_motion(runtime, "SortIdentify", actuation_receipt, source=source)
    return False


def apply_pullback(
    runtime: dict[str, Any],
    pullback_receipt: dict[str, Any],
    *,
    source: dict[str, Any] | None = None,
) -> bool:
    admitted = pullback_receipt.get("verdict") == "POST_COLLISION_TEMPORAL_PULL_UP_ACCEPTED"
    compiled = (pullback_receipt.get("compiled_successor") or {}).get("successor_compiled")
    receipt = {
        "schema": pullback_receipt.get("schema"),
        "action_class": "pullback_instantiate",
        "routed_surface": "TemporalPullback -> PrimitiveValidity -> CoreMechanismPullUp",
        "primitive": "TemporalPullback -> PrimitiveValidity -> CoreMechanismPullUp",
        "executed": bool(admitted and compiled),
        "finding": (pullback_receipt.get("compiled_successor") or {}).get("status"),
        "closure": "ACCEPTED_WITH_RESIDUE" if admitted and compiled else "OPEN_CARRIED",
        "carried_residue": list((pullback_receipt.get("compiled_successor") or {}).get("carried_residue") or []),
        "verdict": pullback_receipt.get("verdict"),
    }
    return apply_motion(runtime, "PullbackInstantiate", receipt, source=source)


def finalize_active_runtime(
    runtime: dict[str, Any],
    derivation_trace: dict[str, Any],
) -> dict[str, Any]:
    hessian_pressure = _hessian_pressure(derivation_trace)
    close_admission = _close_admission(derivation_trace)
    runtime["hessian_pressure"] = hessian_pressure
    runtime["close_admission"] = close_admission
    runtime["current_state"]["close_admission"] = close_admission
    for transition in reversed(runtime["transitions"]):
        if transition["motion"] == "SortIdentify":
            transition["hessian_pressure"] = hessian_pressure
            break
    if runtime["oscillation_complete"]:
        runtime["status"] = "THREE_STATE_RUNTIME_FULL_OSCILLATION"
    elif runtime["transitions"]:
        runtime["status"] = "THREE_STATE_RUNTIME_PARTIAL_OSCILLATION"
    else:
        runtime["status"] = "THREE_STATE_RUNTIME_HELD"
    return runtime


def motion_for_operator(operator: str) -> str | None:
    normalized = str(operator or "").strip()
    if normalized == "primitive_generator_separator_path":
        return "GenerateSeparator"
    if normalized == "runtime_sort_phase":
        return "SortIdentify"
    compact = normalized.lower().replace("_", "").replace(" ", "")
    if "coremechanismpullup" in compact:
        return "PullbackInstantiate"
    return None


def _state(
    *,
    turn_id: str,
    aperture_id: str,
    closure_subject: str,
    role: str,
    generation: int,
    ordinal: int,
    parent_state_id: str | None,
    entered_by: str,
    source_transition: dict[str, Any] | None,
) -> dict[str, Any]:
    descriptor = canonical_state_classes()[role]
    state_id = f"{turn_id}::{aperture_id or 'unseated_aperture'}::g{generation}::{ordinal:02d}::{role.lower()}"
    return {
        "schema": "pie-three-state-runtime-state-v0.1",
        "state_id": state_id,
        "turn_id": turn_id,
        "request_aperture_id": aperture_id,
        "closure_subject": closure_subject,
        "generation": generation,
        "ordinal": ordinal,
        "role": role,
        "tau": descriptor["tau"],
        "projector_block": descriptor["projector_block"],
        "primitive_face": descriptor["primitive_face"],
        "primitive_operator": descriptor["primitive_operator"],
        "runtime_meaning": descriptor["runtime_meaning"],
        "parent_state_id": parent_state_id,
        "entered_by": entered_by,
        "source_transition": source_transition,
    }


def _hessian_pressure(derivation_trace: dict[str, Any]) -> dict[str, Any]:
    collision = derivation_trace.get("dual_lane_collision") or {}
    hessian = collision.get("hessian_collision") or {}
    response = collision.get("matched_second_order_response") or hessian.get("matched_second_order_response") or {}
    return {
        "role": "pressure between INTERFACE and SELECTED; not a fourth state",
        "status": hessian.get("status") or collision.get("verdict"),
        "compare_admission": hessian.get("compare_admission"),
        "classification": response.get("classification"),
        "frobenius_gap": response.get("frobenius_gap")
        or (response.get("transported_responses") or {}).get("frobenius_gap"),
    }


def _close_admission(derivation_trace: dict[str, Any]) -> dict[str, Any]:
    terminal = derivation_trace.get("terminal") or {}
    route = terminal.get("surviving_route") or {}
    return {
        "role": "records or admits the current state; not a fourth state",
        "classification": terminal.get("classification"),
        "stop_condition": terminal.get("stop_condition"),
        "closure": route.get("closure"),
        "minimal_open_hole": terminal.get("minimal_open_hole"),
    }


def _contains_full_cycle(motions: list[str]) -> bool:
    target = ["GenerateSeparator", "SortIdentify", "PullbackInstantiate"]
    cursor = 0
    for motion in motions:
        if motion == target[cursor]:
            cursor += 1
            if cursor == len(target):
                return True
    return False


def build_runtime_receipt(
    *,
    turn_id: str,
    request_aperture: dict[str, Any],
    derivation_trace: dict[str, Any],
    previous_runtime: dict[str, Any] | None = None,
) -> dict[str, Any]:
    previous = rehydrate(previous_runtime)
    previous_state = previous.get("current_state") or {}
    aperture_id = str(request_aperture.get("aperture_id") or "")
    closure_subject = str(request_aperture.get("closure_subject") or aperture_id)
    terminal = derivation_trace.get("terminal") or {}
    raw_transitions = list(terminal.get("resolved_obstruction_transitions") or [])
    recognized: list[tuple[str, dict[str, Any]]] = []
    for raw in raw_transitions:
        motion = motion_for_operator(str(raw.get("operator") or ""))
        if motion:
            recognized.append((motion, raw))

    generation = int(previous.get("generation") or 0)
    if recognized:
        initial_role = TRANSITION_LAW[recognized[0][0]]["source"]
        entry = "first_executed_motion_source"
    elif previous_state.get("role") in canonical_state_classes():
        initial_role = str(previous_state["role"])
        entry = "held_from_previous_runtime_state"
    else:
        initial_role = "UNRESOLVED"
        entry = "tick_zero_unresolved_seed"

    previous_state_id = previous_state.get("state_id")
    initial_state = _state(
        turn_id=turn_id,
        aperture_id=aperture_id,
        closure_subject=closure_subject,
        role=initial_role,
        generation=generation,
        ordinal=0,
        parent_state_id=previous_state_id,
        entered_by=entry,
        source_transition=None,
    )
    states = [initial_state]
    transitions: list[dict[str, Any]] = []
    current = initial_state
    alignment_residue: list[dict[str, Any]] = []
    hessian_pressure = _hessian_pressure(derivation_trace)

    for ordinal, (motion, raw) in enumerate(recognized, start=1):
        law = TRANSITION_LAW[motion]
        source_aligned = current["role"] == law["source"]
        if not source_aligned:
            alignment_residue.append({
                "motion": motion,
                "expected_source": law["source"],
                "actual_source": current["role"],
                "cause": "trace_motion_did_not_begin_on_its_canonical_state",
            })
        target_generation = current["generation"] + (1 if motion == "PullbackInstantiate" else 0)
        target = _state(
            turn_id=turn_id,
            aperture_id=aperture_id,
            closure_subject=closure_subject,
            role=law["target"],
            generation=target_generation,
            ordinal=ordinal,
            parent_state_id=current["state_id"],
            entered_by=motion,
            source_transition=raw,
        )
        transition = {
            "schema": "pie-three-state-runtime-transition-v0.1",
            "ordinal": ordinal,
            "motion": motion,
            "source_state_id": current["state_id"],
            "target_state_id": target["state_id"],
            "source_role": current["role"],
            "canonical_source_role": law["source"],
            "target_role": law["target"],
            "source_aligned": source_aligned,
            "executed_operator": raw.get("operator"),
            "from_obstruction": raw.get("from"),
            "to_obstruction": raw.get("to"),
            "follow_on": raw.get("follow_on"),
        }
        if motion == "SortIdentify":
            transition["hessian_pressure"] = hessian_pressure
        if motion == "PullbackInstantiate":
            transition["parent_projection"] = {
                "law": "Pi_n K_(n+1) = K_n",
                "parent_selected_state_id": current["state_id"],
                "child_unresolved_state_id": target["state_id"],
                "generation_advanced": True,
            }
        transitions.append(transition)
        states.append(target)
        current = target

    motions = [item["motion"] for item in transitions]
    if _contains_full_cycle(motions):
        status = "THREE_STATE_RUNTIME_FULL_OSCILLATION"
    elif motions:
        status = "THREE_STATE_RUNTIME_PARTIAL_OSCILLATION"
    else:
        status = "THREE_STATE_RUNTIME_HELD"

    close_admission = _close_admission(derivation_trace)
    current["close_admission"] = close_admission
    return {
        "schema": "pie-three-state-runtime-v0.1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "turn_id": turn_id,
        "status": status,
        "owner": "PIEMainOperatorV22.self_projection_primitive",
        "primitive_parent": "P_local_cut",
        "request_aperture_id": aperture_id,
        "closure_subject": closure_subject,
        "state_law": "S_n^- --GenerateSeparator--> S_n^0 --SortIdentify--> S_n^+ --PullbackInstantiate--> S_(n+1)^-",
        "canonical_states": canonical_state_classes(),
        "canonical_transitions": TRANSITION_LAW,
        "previous_terminal_state": previous_state or None,
        "previous_lineage_tail": list(previous.get("lineage_tail") or []),
        "entry_alignment": {
            "previous_role": previous_state.get("role"),
            "local_initial_role": initial_role,
            "classification": (
                "CONTINUOUS_ROLE_ALIGNMENT"
                if previous_state.get("role") == initial_role
                else "REQUEST_LOCAL_APERTURE_ENTRY"
            ),
        },
        "states": states,
        "transitions": transitions,
        "motion_sequence": motions,
        "state_sequence": [state["role"] for state in states],
        "generation": current["generation"],
        "current_state": current,
        "oscillation_complete": _contains_full_cycle(motions),
        "alignment_residue": alignment_residue,
        "hessian_pressure": hessian_pressure,
        "close_admission": close_admission,
        "boundary": {
            "existing_operators_unchanged": True,
            "hessian_is_state_pressure_not_state": True,
            "close_is_admission_not_state": True,
            "unrecognized_trace_operators": [
                raw.get("operator")
                for raw in raw_transitions
                if motion_for_operator(str(raw.get("operator") or "")) is None
            ],
        },
    }


def write_runtime_receipt(receipt: dict[str, Any], output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / f"{receipt['turn_id']}_THREE_STATE_RUNTIME_v0_1.json"
    receipt["receipt_path"] = str(path)
    path.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def session_state(receipt: dict[str, Any]) -> dict[str, Any]:
    current = receipt.get("current_state") or None
    prior_tail = list(receipt.get("previous_lineage_tail") or [])
    lineage_tail = [
        {
            "state_id": state.get("state_id"),
            "role": state.get("role"),
            "generation": state.get("generation"),
            "turn_id": state.get("turn_id"),
        }
        for state in receipt.get("states", [])
    ]
    return {
        "schema": "pie-three-state-runtime-session-v0.1",
        "generation": int(receipt.get("generation") or 0),
        "current_state": current,
        "last_turn_id": receipt.get("turn_id"),
        "last_status": receipt.get("status"),
        "latest_receipt_path": receipt.get("receipt_path"),
        "lineage_tail": (prior_tail + lineage_tail)[-12:],
        "derivation_world": copy.deepcopy(receipt.get("derivation_world") or default_session_state()["derivation_world"]),
    }
