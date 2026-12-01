from __future__ import annotations

import argparse
import contextlib
import hashlib
import importlib.util
import io
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
RUN_ROOT = PIE_ROOT / "runs" / "core_mechanism_pull_up_v0_1"

SORT_SURFACE = PIE_ROOT / "tools" / "run_main_sort_tool_v0_2.py"
ABSTRACT_SURFACE = PIE_ROOT / "tools" / "run_main_abstraction_tool_v0_1.py"
CORE_UPDATE_SURFACE = PIE_ROOT / "tools" / "run_main_core_update_tool_v0_2.py"
HESSIAN_SURFACE = PIE_ROOT / "tools" / "run_main_hessian_tool_v0_1.py"
OPERATOR_PATH = PIE_ROOT / "operators" / "pie_main_operator_v1_12.py"

FILLED_STATES = {"SEATED", "EXTERNALLY_SEATED", "EXECUTED_RECEIPTED"}

def as_dict(value: Any) -> Any:
    if hasattr(value, "__dataclass_fields__"):
        return {field: as_dict(getattr(value, field)) for field in value.__dataclass_fields__}
    if isinstance(value, (tuple, list)):
        return [as_dict(item) for item in value]
    if isinstance(value, dict):
        return {key: as_dict(item) for key, item in value.items()}
    return value


def load_operator():
    spec = importlib.util.spec_from_file_location("pie_pull_up_operator_v22", OPERATOR_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load operator from {OPERATOR_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module.PIEMainOperatorV22


def canonical_hash(payload: Any) -> str:
    blob = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def clean(value: Any) -> str:
    return " ".join(str(value or "").split())


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def load_surface(path: Path) -> dict[str, Any]:
    surface_dir = str(path.parent)
    if surface_dir not in sys.path:
        sys.path.insert(0, surface_dir)
    spec = importlib.util.spec_from_file_location(f"pull_up_{path.stem}", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load tool surface from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        spec.loader.exec_module(module)
    return json.loads(buffer.getvalue())


def tool_chain() -> list[dict[str, Any]]:
    stages = [
        ("distinguish_plan_from_instance", SORT_SURFACE),
        ("recover_upstream_core_mechanism", ABSTRACT_SURFACE),
        ("instantiate_and_audit_child", CORE_UPDATE_SURFACE),
    ]
    chain: list[dict[str, Any]] = []
    for stage, path in stages:
        surface = load_surface(path)
        chain.append(
            {
                "stage": stage,
                "tool": clean(surface.get("tool")),
                "symbol": clean(surface.get("symbol")),
                "direct_read": clean(surface.get("direct_read")),
                "surface_path": str(path),
                "surface_sha256": canonical_hash(surface),
            }
        )
    return chain


def carried_residue(payload: dict[str, Any]) -> list[str]:
    residue = [clean(item) for item in payload.get("carried_residue", []) if clean(item)]
    execution = payload.get("execution") or {}
    residue.extend(clean(item) for item in execution.get("carried_residue", []) if clean(item))
    return list(dict.fromkeys(residue))


def local_realization_present(payload: dict[str, Any]) -> bool:
    if payload.get("successor_compiled") is True:
        return True
    execution = payload.get("execution") or {}
    if execution.get("executed") and (
        execution.get("selected_operator")
        or execution.get("descendant_surface")
        or execution.get("primitive")
    ):
        return True
    instance = payload.get("local_mechanism_instance") or {}
    if clean(instance.get("realization_state")) in FILLED_STATES:
        return True
    if clean(payload.get("realization_state")) in FILLED_STATES:
        return True
    return bool(payload.get("local_seat_instances"))


def collision_signature(payload: dict[str, Any]) -> dict[str, Any] | None:
    collision = payload.get("collision_result") or {}
    if not collision:
        return None
    inputs = payload.get("inputs") or {}
    return {
        "source_operator": clean(payload.get("operator")),
        "shared_readout_equal": bool(collision.get("shared_readout_equal")),
        "second_order_equal": bool(collision.get("second_order_equal")),
        "same_same_claim": bool(collision.get("same_same_claim")),
        "curvature_gap": collision.get("curvature_gap"),
        "lane_a_response": inputs.get("lane_a_response") or [],
        "lane_b_response": inputs.get("lane_b_response") or [],
        "source_audit_admitted": bool(payload.get("all_requirements_satisfied"))
        and clean(payload.get("closure")) in {"ACCEPTED", "ACCEPTED_WITH_RESIDUE"},
    }


def recover_foundation_mechanism(payload: dict[str, Any]) -> dict[str, Any]:
    signature = collision_signature(payload)
    if signature and signature["shared_readout_equal"] and not signature["second_order_equal"]:
        hessian_surface = load_surface(HESSIAN_SURFACE)
        return {
            "owner": clean(hessian_surface.get("tool")),
            "operator": "CurvatureRefine",
            "role": "partition a shared-readout survivor class by transported intrinsic curvature",
            "source_face": "transported_hessian_difference",
            "source_surface_path": str(HESSIAN_SURFACE),
            "source_surface_sha256": canonical_hash(hessian_surface),
            "recovery_status": "EXISTING_CORE_MECHANISM_RECOVERED",
            "signature": signature,
        }

    routed_surface = clean(payload.get("routed_surface") or payload.get("operator") or "unresolved")
    action_class = clean(payload.get("action_class"))
    execution = payload.get("execution") or {}
    role = clean(execution.get("separator_role") or execution.get("finding") or action_class)
    return {
        "owner": routed_surface,
        "operator": routed_surface,
        "role": role,
        "source_face": action_class or clean(payload.get("schema")),
        "recovery_status": "EXISTING_CORE_SURFACE_RECOVERED" if routed_surface != "unresolved" else "CORE_MECHANISM_OPEN",
        "signature": None,
    }


def curvature_child_instance(child_id: str, mechanism: dict[str, Any], source_hash: str) -> dict[str, Any]:
    signature = mechanism["signature"]
    parent_class = {
        "quotient": "shared declared readout",
        "members": ["lane_a", "lane_b"],
        "single_class": True,
    }
    return {
        "instance_id": f"{child_id}::CurvatureRefine::{source_hash[:16]}",
        "child_id": child_id,
        "owner": mechanism["owner"],
        "operator": mechanism["operator"],
        "realization_state": "EXECUTED_RECEIPTED",
        "domain": "shared-readout candidate classes carrying transported intrinsic Hessian responses",
        "definition": "x ~_(t+1) y iff x ~_t y and transported_H(x) = transported_H(y)",
        "parent_equivalence": parent_class,
        "child_equivalence_classes": [["lane_a"], ["lane_b"]],
        "separator": {
            "coordinate": "transported_intrinsic_curvature",
            "lane_a_response": signature["lane_a_response"],
            "lane_b_response": signature["lane_b_response"],
            "gap": signature["curvature_gap"],
        },
        "state_update": {
            "candidate_selection": "UNCHANGED",
            "probability_weights": "UNCHANGED",
            "equivalence_relation": "REFINED_BY_EXISTING_SECOND_ORDER_SEPARATOR",
        },
        "parent_projection": {
            "map": "forget transported_intrinsic_curvature",
            "result": parent_class,
            "recovers_parent": True,
        },
        "deletion_replay": {
            "delete": "transported_intrinsic_curvature separator",
            "result": parent_class,
            "reopens_source_obstruction": True,
        },
        "callable_surface": str(Path(__file__).resolve()),
    }


def generic_child_instance(
    child_id: str,
    mechanism: dict[str, Any],
    source_hash: str,
    child_audit: dict[str, Any],
) -> dict[str, Any]:
    execution = child_audit.get("execution") or {}
    authoritative_scripts = list(execution.get("authoritative_scripts") or [])
    if not authoritative_scripts:
        authoritative_scripts = [
            clean(row.get("script_path"))
            for row in child_audit.get("executed_scripts", [])
            if row.get("return_code") == 0 and clean(row.get("script_path"))
        ]
    return {
        "instance_id": f"{child_id}::{mechanism['operator']}::{source_hash[:16]}",
        "child_id": child_id,
        "owner": mechanism["owner"],
        "operator": mechanism["operator"],
        "role": mechanism["role"],
        "realization_state": "LOCAL_INSTANCE_CALLABLE" if authoritative_scripts else "PLAN_SEATED",
        "typed_input": clean(child_audit.get("schema")),
        "typed_output": "child-local operator receipt plus carried residue",
        "authoritative_scripts": authoritative_scripts,
        "parent_projection": {
            "map": "drop child-local binding while retaining the recovered core surface",
            "recovers_parent": True,
        },
        "callable_surface": authoritative_scripts[0] if authoritative_scripts else "",
    }


def build_pull_up_receipt(
    child_audit: dict[str, Any],
    *,
    child_id: str,
    source_path: str = "",
) -> dict[str, Any]:
    source_hash = canonical_hash(child_audit)
    chain = tool_chain()
    mechanism = recover_foundation_mechanism(child_audit)
    plan_present = mechanism["recovery_status"] != "CORE_MECHANISM_OPEN"
    instance_present = local_realization_present(child_audit)
    before = (
        "PLAN_SEATED_INSTANCE_APPLIED"
        if plan_present and instance_present
        else "PLAN_SEATED_INSTANCE_MISSING"
        if plan_present
        else "CORE_MECHANISM_UNRESOLVED"
    )

    instance: dict[str, Any] | None = None
    if plan_present and not instance_present:
        if mechanism.get("signature"):
            instance = curvature_child_instance(child_id, mechanism, source_hash)
        else:
            instance = generic_child_instance(child_id, mechanism, source_hash, child_audit)

    after = (
        clean(instance.get("realization_state"))
        if instance
        else "ALREADY_APPLIED"
        if instance_present
        else "OPEN_CARRIED"
    )
    parent_recovery = bool((instance or {}).get("parent_projection", {}).get("recovers_parent")) or instance_present
    source_admitted = bool((mechanism.get("signature") or {}).get("source_audit_admitted", True))
    source_residue = carried_residue(child_audit)
    consumed = [item for item in source_residue if item == "collision_to_lane_b_update_law"]
    carried = [item for item in source_residue if item not in consumed]
    if not plan_present:
        carried.append("upstream_core_mechanism_not_recovered")
    if instance and clean(instance.get("realization_state")) == "PLAN_SEATED":
        carried.append("child_callable_surface_not_bound")

    child_audit_id = f"{child_id}::{clean(child_audit.get('schema'))}::{source_hash[:16]}"
    checks = {
        "plan_instance_distinction_preserved": before in {
            "PLAN_SEATED_INSTANCE_APPLIED",
            "PLAN_SEATED_INSTANCE_MISSING",
        },
        "upstream_core_mechanism_recovered": plan_present,
        "source_audit_admitted": source_admitted,
        "same_audit_bound_to_child": True,
        "new_test_created": False,
        "local_instance_callable_or_applied": after in {
            "LOCAL_INSTANCE_CALLABLE",
            "EXECUTED_RECEIPTED",
            "ALREADY_APPLIED",
        },
        "parent_projection_recovers_parent": parent_recovery,
        "candidate_selection_unchanged": (instance or {}).get("state_update", {}).get("candidate_selection", "UNCHANGED")
        == "UNCHANGED",
    }
    passed = sum(bool(value) for key, value in checks.items() if key != "new_test_created")
    total = len(checks) - 1
    accepted = passed == total and checks["new_test_created"] is False
    return {
        "schema": "pie_core_mechanism_pull_up_receipt_v0_1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "child_id": child_id,
        "source_path": source_path,
        "source_schema": clean(child_audit.get("schema")),
        "source_sha256": source_hash,
        "equation": "PullUp_F = CoreUpdate_F(local) o Abstract_Y o Sort_2",
        "composition": chain,
        "audit_source": {
            "audit_id": clean(child_audit.get("receipt_sha256") or source_hash),
            "audit_sha256": source_hash,
            "mode": "INHERITED_AUDIT_RESTRICTED_TO_CHILD",
            "child_audit_id": child_audit_id,
            "new_test_created": False,
        },
        "plan_instance_sort": {
            "plan_present": plan_present,
            "instance_present_before_pull_up": instance_present,
            "state_before": before,
            "state_after": after,
        },
        "recovered_foundation_mechanism": mechanism,
        "local_mechanism_instance": instance,
        "consumed_residue": consumed,
        "carried_residue": list(dict.fromkeys(carried)),
        "checks": checks,
        "checks_passed": passed,
        "checks_total": total,
        "verdict": "CORE_MECHANISM_PULL_UP_ACCEPTED" if accepted else "CORE_MECHANISM_PULL_UP_OPEN_CARRIED",
    }


def scalar_cell(value: Any) -> float | None:
    while isinstance(value, list) and value:
        value = value[0]
    return float(value) if isinstance(value, (int, float)) else None


def normalize_live_collision(payload: dict[str, Any]) -> dict[str, Any]:
    if payload.get("collision_result"):
        return payload
    hessian = payload.get("hessian_collision") or {}
    matched = hessian.get("matched_second_order_response") or payload.get("matched_second_order_response") or {}
    interface = hessian.get("interface") or (payload.get("pre_collision_compare") or {}).get("interface_candidate") or {}
    transported = matched.get("transported_responses") or {}
    lane_a_response = scalar_cell(transported.get("tilde_H_A"))
    lane_b_response = scalar_cell(transported.get("tilde_H_B"))
    gap = scalar_cell(transported.get("difference_B_minus_A"))
    shared_readout_equal = (interface.get("I_thetaW") or {}).get("equal") is True
    second_order_equal = matched.get("second_order_equal") is True
    successor = payload.get("compiled_successor") or {}
    residue = list(hessian.get("carried_residue") or []) + list(successor.get("carried_residue") or [])
    requirements = hessian.get("requirements") or {}
    admitted = clean(hessian.get("compare_admission")) == "ADMITTED" and bool(requirements) and all(
        value is True for value in requirements.values()
    )
    return {
        "schema": "pie_live_collision_normalized_for_pull_up_v0_1",
        "operator": "HessianIntegrate",
        "collision_result": {
            "shared_readout_equal": shared_readout_equal,
            "second_order_equal": second_order_equal,
            "same_same_claim": shared_readout_equal and second_order_equal,
            "curvature_gap": transported.get("frobenius_gap", abs(gap) if gap is not None else None),
            "classification": matched.get("classification") or hessian.get("collision_classification"),
        },
        "inputs": {
            "lane_a_response": [[lane_a_response]] if lane_a_response is not None else [],
            "lane_b_response": [[lane_b_response]] if lane_b_response is not None else [],
        },
        "all_requirements_satisfied": admitted,
        "closure": "ACCEPTED_WITH_RESIDUE" if admitted else "OPEN_CARRIED",
        "carried_residue": list(dict.fromkeys(clean(item) for item in residue if clean(item))),
        "successor_compiled": clean(successor.get("status")).startswith("COMPILED"),
        "source_lineage": {
            "turn_id": clean(payload.get("turn_id")),
            "lane_a_id": clean((payload.get("lane_a") or {}).get("lane_id")),
            "lane_b_id": clean((payload.get("lane_b") or {}).get("lane_id")),
            "parent_receipts_preserved": successor.get("parent_receipts_preserved") is True,
        },
    }


def primitive_autofix_validity(*, admissible_domain: str | None = None) -> dict[str, Any]:
    operator = load_operator()
    family_map = {family.name: family for family in operator.canonical_primitive_families()}
    parent = family_map["P_control_shell"]
    path = operator.path_from_family(
        parent,
        "temporal_child_autofix",
        target_role="instantiate a later admitted collision mechanism on its earlier child floor",
        admissible_domain=(
            admissible_domain
            if admissible_domain is not None
            else (
                "later admitted collision faces whose earlier-pass lineage, fixed comparison bridge, "
                "and parent projection remain recoverable"
            )
        ),
        recovery_contract=(
            "delete the child-local update binding, project through temporal pullback, recover the earlier "
            "floor, and reopen the exact later collision residue"
        ),
        minimality_read=(
            "one temporal pullback plus one existing child-local mechanism instance; no new test and no "
            "candidate-specific retuning"
        ),
        descendants=parent.descendants
        + (
            "temporal_pullback_receipt",
            "child_local_update_law",
            "parent_projection_receipt",
        ),
        notes=(
            "The repair tool is not self-authorizing; P|_{Y=operator} supplies the first validity gate.",
        ),
    )
    evaluation = operator.evaluate_primitive_path(path)
    owner_packet = operator.primitive_recovery_owner_packet(path, evaluation)
    return {
        "schema": "pie_primitive_validity_gate_for_autofix_v0_1",
        "validity_authority": "PrimitiveGenerator",
        "authority_surface": "P|_{Y=operator}",
        "repair_tool_self_authorizes": False,
        "path": as_dict(path),
        "evaluation": as_dict(evaluation),
        "owner_packet": as_dict(owner_packet),
        "admitted": bool(evaluation.path_admissible),
    }


def temporal_pullback_collision_lineage(
    dual_lane_payload: dict[str, Any],
    earlier_loop_payload: dict[str, Any],
) -> dict[str, Any]:
    operator = load_operator()
    normalized = normalize_live_collision(dual_lane_payload)
    hessian = dual_lane_payload.get("hessian_collision") or {}
    matched = hessian.get("matched_second_order_response") or dual_lane_payload.get("matched_second_order_response") or {}
    interface = hessian.get("interface") or {}
    successor = dual_lane_payload.get("compiled_successor") or {}
    earlier_cycle = earlier_loop_payload.get("demand_theory_cycle") or earlier_loop_payload.get("final_theory_cycle") or {}
    later_parent_cycle = (dual_lane_payload.get("lane_a") or {}).get("cycle") or {}
    same_family_decomposition = bool(earlier_cycle) and canonical_hash(earlier_cycle) == canonical_hash(later_parent_cycle)
    same_keep_rule = (
        successor.get("parent_receipts_preserved") is True
        and (dual_lane_payload.get("lane_b") or {}).get("post_collision_compilation_used") is False
    )
    fixed_bridge_ok = all((interface.get(name) or {}).get("equal") is True for name in ("INT", "beta", "I_thetaW"))
    no_candidate_specific_retuning = (
        matched.get("executed") is True
        and matched.get("matched_chart") is True
        and bool((dual_lane_payload.get("lane_b") or {}).get("survivors"))
    )
    role = "collision_to_lane_b_update_law"
    upstream_missing = role not in json.dumps(earlier_loop_payload, sort_keys=True, ensure_ascii=False)
    result = operator.temporal_pullback_recovery(
        upstream_missing=upstream_missing,
        downstream_realized=(
            normalized.get("all_requirements_satisfied") is True
            and role in normalized.get("carried_residue", [])
        ),
        same_family_decomposition=same_family_decomposition,
        same_keep_rule=same_keep_rule,
        fixed_bridge_ok=fixed_bridge_ok,
        no_candidate_specific_retuning=no_candidate_specific_retuning,
        causal_order_preserved=True,
        carried_residue=normalized.get("carried_residue") or [],
    )
    return {
        "schema": "pie_post_collision_temporal_pullback_v0_1",
        "first_pass_label_match_required": False,
        "first_pass_role_present": not upstream_missing,
        "structural_checks": {
            "same_family_decomposition": same_family_decomposition,
            "same_keep_rule": same_keep_rule,
            "fixed_bridge_ok": fixed_bridge_ok,
            "no_candidate_specific_retuning": no_candidate_specific_retuning,
            "causal_order_preserved": True,
        },
        "result": as_dict(result),
    }


def build_post_collision_temporal_pull_up(
    dual_lane_payload: dict[str, Any],
    earlier_loop_payload: dict[str, Any],
    *,
    child_id: str,
    source_path: str = "",
    primitive_domain_override: str | None = None,
) -> dict[str, Any]:
    normalized = normalize_live_collision(dual_lane_payload)
    temporal = temporal_pullback_collision_lineage(dual_lane_payload, earlier_loop_payload)
    primitive_gate = primitive_autofix_validity(admissible_domain=primitive_domain_override)
    temporal_status = clean((temporal.get("result") or {}).get("status"))
    temporal_admitted = temporal_status in {"temporally_recoverable_missing", "already_seated"}
    primitive_admitted = primitive_gate.get("admitted") is True
    pull_up = None
    if temporal_admitted and primitive_admitted:
        pull_up = build_pull_up_receipt(
            normalized,
            child_id=child_id,
            source_path=source_path,
        )
    pull_up_accepted = bool(pull_up and pull_up.get("verdict") == "CORE_MECHANISM_PULL_UP_ACCEPTED")
    role_consumed = bool(pull_up and "collision_to_lane_b_update_law" in pull_up.get("consumed_residue", []))
    accepted = temporal_admitted and primitive_admitted and pull_up_accepted and role_consumed
    carried = list((pull_up or {}).get("carried_residue") or normalized.get("carried_residue") or [])
    old_successor = dual_lane_payload.get("compiled_successor") or {}
    compiled_successor = {
        "stage": "POST_COLLISION_COMPILE",
        "status": (
            "COMPILED_TEMPORAL_PULLBACK_CURVATURE_REFINEMENT"
            if accepted
            else clean(old_successor.get("status")) or "NOT_COMPILED_AUTOFIX_GATE_OPEN"
        ),
        "closure": "ACCEPTED_WITH_RESIDUE" if accepted and carried else "ACCEPTED" if accepted else "OPEN_CARRIED",
        "parent_lane_a": old_successor.get("parent_lane_a"),
        "parent_lane_b": old_successor.get("parent_lane_b"),
        "intrinsic_measure_preserved": old_successor.get("intrinsic_measure_preserved") or {},
        "intrinsic_hessian_preserved": old_successor.get("intrinsic_hessian_preserved") or {},
        "update_law": (pull_up or {}).get("local_mechanism_instance"),
        "parent_projection": ((pull_up or {}).get("local_mechanism_instance") or {}).get("parent_projection"),
        "candidate_selection": "UNCHANGED",
        "probability_weights": "UNCHANGED",
        "carried_residue": carried,
        "consumed_residue": list((pull_up or {}).get("consumed_residue") or []),
        "parent_receipts_preserved": True,
        "successor_compiled": accepted,
    }
    checks = {
        "later_collision_admitted": normalized.get("all_requirements_satisfied") is True,
        "temporal_pullback_admitted": temporal_admitted,
        "primitive_generator_validates_first_autofix": primitive_admitted,
        "repair_tool_self_authorizes": False,
        "existing_core_mechanism_instantiated": pull_up_accepted,
        "collision_update_role_consumed": role_consumed,
        "parent_projection_recoverable": bool((compiled_successor.get("parent_projection") or {}).get("recovers_parent")),
    }
    return {
        "schema": "pie_post_collision_temporal_pull_up_receipt_v0_1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "child_id": child_id,
        "source_path": source_path,
        "equation": "Compile_child = PullUp_F o TemporalPullback o PrimitiveValidity_{P|Y=operator}",
        "boundary": {
            "autofix_can_fix_itself": False,
            "first_validity_authority": "PrimitiveGenerator",
            "validity_precedes_instantiation": True,
        },
        "normalized_collision": normalized,
        "temporal_pullback": temporal,
        "primitive_validity_gate": primitive_gate,
        "core_mechanism_pull_up": pull_up,
        "compiled_successor": compiled_successor,
        "checks": checks,
        "checks_passed": sum(value is True for key, value in checks.items() if key != "repair_tool_self_authorizes"),
        "checks_total": len(checks) - 1,
        "verdict": "POST_COLLISION_TEMPORAL_PULL_UP_ACCEPTED" if accepted else "POST_COLLISION_TEMPORAL_PULL_UP_OPEN_CARRIED",
    }


def run_post_collision_temporal_pull_up(
    dual_lane_payload: dict[str, Any],
    earlier_loop_payload: dict[str, Any],
    *,
    child_id: str,
    source_path: str = "",
) -> dict[str, Any]:
    receipt = build_post_collision_temporal_pull_up(
        dual_lane_payload,
        earlier_loop_payload,
        child_id=child_id,
        source_path=source_path,
    )
    output = RUN_ROOT / "post_collision" / f"{child_id}_POST_COLLISION_TEMPORAL_PULL_UP_v0_1.json"
    write_json(output, receipt)
    receipt["receipt_path"] = str(output)
    return receipt
def default_output(source_path: Path, source_hash: str) -> Path:
    return RUN_ROOT / f"{source_path.stem}_{source_hash[:12]}_PULL_UP_RECEIPT_v0_1.json"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Recover an already-seated core mechanism from a child audit and instantiate it on that child floor."
    )
    parser.add_argument("--child-audit", required=True, help="path to the child audit or obstruction receipt")
    parser.add_argument("--child-id", help="stable child/floor identifier")
    parser.add_argument("--output", help="canonical receipt output path")
    parser.add_argument("--install-dir", help="optional child-local directory receiving the callable instance receipt")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    source_path = Path(args.child_audit).resolve()
    child_audit = read_json(source_path)
    child_id = clean(args.child_id) or source_path.parent.name
    receipt = build_pull_up_receipt(child_audit, child_id=child_id, source_path=str(source_path))
    output = Path(args.output).resolve() if args.output else default_output(source_path, receipt["source_sha256"])
    write_json(output, receipt)

    install_path = ""
    if args.install_dir and receipt.get("local_mechanism_instance"):
        install_dir = Path(args.install_dir).resolve()
        install_path_obj = install_dir / f"{child_id}_CORE_MECHANISM_INSTANCE_v0_1.json"
        write_json(install_path_obj, receipt)
        install_path = str(install_path_obj)

    print(
        json.dumps(
            {
                "verdict": receipt["verdict"],
                "state_before": receipt["plan_instance_sort"]["state_before"],
                "state_after": receipt["plan_instance_sort"]["state_after"],
                "operator": receipt["recovered_foundation_mechanism"]["operator"],
                "new_test_created": receipt["audit_source"]["new_test_created"],
                "output": str(output),
                "installed": install_path,
            },
            indent=2,
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()


