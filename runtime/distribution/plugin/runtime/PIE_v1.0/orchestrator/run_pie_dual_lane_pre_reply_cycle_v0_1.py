from __future__ import annotations

import importlib.util
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable


PIE_ROOT = Path(__file__).resolve().parents[1]
OPERATOR_PATH = PIE_ROOT / "operators" / "pie_main_operator_v1_11.py"
I_THETAW_MORPHISM_PATH = (
    PIE_ROOT
    / "EPOCH 13"
    / "lanes"
    / "lane_a_self_obstruction_resolution_v0_1"
    / "runner"
    / "run_lane_a_i_thetaw_readout_morphism_cycle_0013_v0_1.py"
)
RUN_DIR = PIE_ROOT / "runs" / "pie_dual_lane_pre_reply_cycle_v0_1"
MATCHED_HESSIAN_WITNESS = (
    PIE_ROOT
    / "EPOCH 13"
    / "lanes"
    / "lane_b_interactive_derivation_v0_1"
    / "exports"
    / "LANE_B_CYCLE_19_MATCHED_SECOND_ORDER_RESPONSE_v0_1.json"
)


def load_operator():
    spec = importlib.util.spec_from_file_location(OPERATOR_PATH.stem, OPERATOR_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load operator from {OPERATOR_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module.PIEMainOperatorV21


def load_i_thetaw_morphism():
    spec = importlib.util.spec_from_file_location(I_THETAW_MORPHISM_PATH.stem, I_THETAW_MORPHISM_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load I_thetaW morphism from {I_THETAW_MORPHISM_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


OPERATOR = load_operator()
I_THETAW_MORPHISM = load_i_thetaw_morphism()


def clean(value: Any) -> str:
    return " ".join(str(value or "").split()).strip()


def unique(values: list[str]) -> list[str]:
    return list(dict.fromkeys(clean(value) for value in values if clean(value)))


def closure_score(closure: str) -> int:
    read = clean(closure).upper()
    if read == "ACCEPTED":
        return 4
    if "ACCEPTED_WITH_RESIDUE" in read:
        return 3
    if "OPEN_CARRIED" in read:
        return 2
    if "REJECTED" in read or "REFUSED" in read:
        return 0
    return 1


def scalar_congruence(row: list[float], matrix: list[list[float]]) -> float:
    return sum(
        row[i] * matrix[i][j] * row[j]
        for i in range(len(row))
        for j in range(len(row))
    )


def lane_a_intrinsic_hessian() -> dict[str, Any]:
    return {
        "schema": "pie_lane_a_intrinsic_hessian_v0_1",
        "arity": 1,
        "owner": "lane_a_cyclic_minimal_pre_collision",
        "status": "SEATED_DEGENERATE_POINT_HESSIAN",
        "definition": "H_A^(1) is the intrinsic second variation of the selected minimal-return class",
        "selection_law": "minimal admitted zero-residue route",
        "lane_b_dependency": False,
        "support": ["lane_a_selected_minimal_route"],
        "feature_names": ["candidate_class_contrast"],
        "hessian": 0.0,
        "frobenius_norm": 0.0,
        "null_directions": ["candidate_class_contrast"],
        "matched_cross_lane_response": "OPEN_TRANSPORT_REQUIRED",
    }


def lane_b_intrinsic_hessian(survivors: list[dict[str, Any]]) -> dict[str, Any]:
    """Arity-1 Hessian of Lane B's own unanchored survivor measure."""
    support = list(survivors)
    candidate_ids = [clean(row.get("node_id")) for row in support]
    action_classes = sorted(unique([row.get("action_class", "") for row in support]))
    feature_names = ["depth", "closure_score", "residue_count"]
    feature_names.extend(f"candidate::{candidate_id}" for candidate_id in candidate_ids)
    feature_names.extend(f"action::{action_class}" for action_class in action_classes)
    if not support:
        return {
            "schema": "pie_lane_b_intrinsic_hessian_v0_1",
            "arity": 1,
            "owner": "lane_b_open_dag_pre_collision",
            "status": "OPEN_EMPTY_SUPPORT",
            "lane_a_dependency": False,
            "support": [],
            "feature_names": feature_names,
            "probabilities": [],
            "covariance": [],
            "matched_cross_lane_response": "OPEN_READOUT_MORPHISM_REQUIRED",
        }

    probability = 1.0 / len(support)
    vectors = []
    for row in support:
        vector = [
            float(row.get("depth") or 0),
            float(closure_score(clean(row.get("closure")))),
            float(len(row.get("carried_residue") or [])),
        ]
        vector.extend(1.0 if clean(row.get("node_id")) == candidate_id else 0.0 for candidate_id in candidate_ids)
        vector.extend(1.0 if clean(row.get("action_class")) == action_class else 0.0 for action_class in action_classes)
        vectors.append(vector)
    means = [sum(probability * vector[index] for vector in vectors) for index in range(len(feature_names))]
    covariance = [
        [
            sum(
                probability * (vector[row_index] - means[row_index]) * (vector[column_index] - means[column_index])
                for vector in vectors
            )
            for column_index in range(len(feature_names))
        ]
        for row_index in range(len(feature_names))
    ]
    diagonal = [covariance[index][index] for index in range(len(feature_names))]
    return {
        "schema": "pie_lane_b_intrinsic_hessian_v0_1",
        "arity": 1,
        "owner": "lane_b_open_dag_pre_collision",
        "status": "SEATED_INTRINSIC_HESSIAN" if len(support) > 1 else "SEATED_DEGENERATE_SINGLETON_HESSIAN",
        "definition": "H_B^(1)(0) = d^2 log Z_B(lambda)/d lambda^2 = Cov_pB(x)",
        "partition_family": "Z_B(lambda) = sum_i q_i exp(lambda dot x_i), evaluated at lambda=0",
        "selection_law": "uniform maximum-entropy measure over admitted Lane B survivor classes",
        "lane_a_dependency": False,
        "anchor": None,
        "support": [clean(row.get("node_id")) for row in support],
        "probabilities": [probability for _ in support],
        "entropy_nats": math.log(len(support)),
        "feature_names": feature_names,
        "feature_vectors": vectors,
        "means": means,
        "covariance": covariance,
        "diagonal_variance": diagonal,
        "frobenius_norm": math.sqrt(sum(value * value for row in covariance for value in row)),
        "null_directions": [feature_names[index] for index, value in enumerate(diagonal) if abs(value) <= 1e-15],
        "matched_cross_lane_response": "OPEN_READOUT_MORPHISM_REQUIRED",
    }

def lane_a_descriptor(loop_payload: dict[str, Any], contract: Any) -> dict[str, Any]:
    cycle = loop_payload.get("demand_theory_cycle") or loop_payload.get("final_theory_cycle") or {}
    actions = unique([row.get("next_action_class", "") for row in loop_payload.get("passes", [])])
    actuations = list(loop_payload.get("actuation_receipts") or [])
    findings = unique([clean((row.get("execution") or {}).get("finding")) for row in actuations])
    closures = unique([clean((row.get("execution") or {}).get("closure")) for row in actuations])
    return {
        "lane_id": "lane_a_cyclic_minimal",
        "topology": "cyclic_return",
        "selection_law": "minimal admitted zero-residue route",
        "carrier_block": {
            "rank": contract.lane_a.rank,
            "selected": contract.lane_a.selected,
            "interface": contract.lane_a.interface,
            "reservoir": contract.lane_a.reservoir,
            "matrix": contract.lane_a.matrix,
            "spectrum": contract.lane_a.spectrum,
        },
        "known_laws": list(contract.lane_a_laws),
        "action_classes": actions,
        "findings": findings,
        "closure_classes": closures,
        "cycle": cycle,
        "stop_reason": clean(loop_payload.get("stop_reason")),
        "pass_count": len(loop_payload.get("passes") or []),
        "intrinsic_hessian": lane_a_intrinsic_hessian(),
        "fingerprint": json.dumps(cycle, sort_keys=True, ensure_ascii=False),
    }


def admitted_action_classes(failure: dict[str, Any], action_map: dict[str, str]) -> list[str]:
    classes = list(failure.get("obstruction_classes") or [])
    actions = [action_map.get(clean(obstruction), "") for obstruction in classes]
    actions.append(clean(failure.get("next_action_class")))
    return unique(actions)


def run_lane_b(
    *,
    prompt: str,
    root_demand: str,
    compiler_payload: dict[str, Any],
    snapshot: dict[str, Any],
    carrier_binding: dict[str, Any],
    helpers: dict[str, Callable[..., Any]],
    action_map: dict[str, str],
    contract: Any,
    max_depth: int = 2,
    max_nodes: int = 12,
) -> dict[str, Any]:
    frontier = [{"node_id": "b0", "parent_id": None, "depth": 0, "demand": root_demand, "demand_prose": prompt, "exploration_weight": 1.0}]
    nodes: list[dict[str, Any]] = []
    leaves: list[dict[str, Any]] = []
    depth_mass: dict[int, float] = {}

    while frontier and len(nodes) < max_nodes:
        node = frontier.pop(0)
        translation = helpers["translate"](node["demand_prose"])
        harness = helpers["harness"](node["demand"])
        failure = harness.get("failure_reintegrate_receipt") or {}
        actions = admitted_action_classes(failure, action_map)
        if not actions:
            actions = ["carry_external_pressure"]
        branch_weight = float(node["exploration_weight"]) / len(actions)
        depth_mass[node["depth"]] = depth_mass.get(node["depth"], 0.0) + float(node["exploration_weight"])
        children: list[dict[str, Any]] = []

        for branch_index, action_class in enumerate(actions):
            actuation = helpers["bridge"](action_class, translation, carrier_binding)
            follow_on = helpers["follow_on"](
                action_class=action_class,
                actuation_receipt=actuation,
                translation_receipt=translation,
            )
            primary = clean(failure.get("primary_obstruction"))
            focus = helpers["infer_focus"](primary, node["demand"], snapshot, compiler_payload)
            cycle = helpers["build_cycle"](
                prompt=node["demand"],
                translation=translation,
                harness=harness,
                compiler_payload=compiler_payload,
                actuation=actuation,
                active_follow_on=follow_on,
                carrier_binding=carrier_binding,
                triad_focus=focus,
            )
            execution = actuation.get("execution") or {}
            child_id = f"{node['node_id']}.{branch_index + 1}"
            receipt = {
                "node_id": child_id,
                "parent_id": node["node_id"],
                "depth": node["depth"] + 1,
                "exploration_weight": branch_weight,
                "action_class": action_class,
                "primary_obstruction": primary,
                "routed_surface": clean(actuation.get("routed_surface")),
                "primitive": clean(execution.get("primitive")),
                "finding": clean(execution.get("finding")),
                "closure": clean(execution.get("closure")),
                "carried_residue": list(execution.get("carried_residue") or []),
                "cycle": cycle,
                "fingerprint": json.dumps(cycle, sort_keys=True, ensure_ascii=False),
            }
            nodes.append(receipt)
            children.append(receipt)

            if receipt["depth"] < max_depth and len(nodes) + len(frontier) < max_nodes:
                prompt_seed = clean((failure.get("compiled_next_pressure") or {}).get("prompt_seed"))
                next_demand = helpers["next_demand"](prompt_seed, cycle, actuation, follow_on)
                if next_demand and next_demand != node["demand"]:
                    frontier.append({
                        "node_id": child_id,
                        "parent_id": node["node_id"],
                        "depth": receipt["depth"],
                        "demand": next_demand,
                        "demand_prose": prompt_seed or next_demand,
                        "exploration_weight": branch_weight,
                    })

        if not children or node["depth"] + 1 >= max_depth:
            leaves.extend(children)

    if not leaves:
        leaves = nodes[-1:] if nodes else []
    best_score = max((closure_score(row.get("closure", "")) for row in leaves), default=0)
    survivors = [row for row in leaves if closure_score(row.get("closure", "")) == best_score]
    action_count = len(unique([row.get("action_class", "") for row in nodes]))
    entropy = math.log(action_count) if action_count > 1 else 0.0
    normalized_entropy = entropy / math.log(action_count) if action_count > 1 else 0.0
    intrinsic_hessian = lane_b_intrinsic_hessian(survivors)
    open_law_slots = [
        "lane_b_additional_transition_laws",
        "lane_b_additional_stop_laws",
        "lane_b_recovery_or_nonrecovery_laws",
    ]
    return {
        "lane_id": "lane_b_open_dag_pre_collision",
        "topology": "acyclic_derivation_dag",
        "selection_law": "uniform maximum-entropy measure over admitted survivor classes; exploration scheduling remains separate",
        "carrier_block": {
            "rank": contract.lane_b.rank,
            "selected": contract.lane_b.selected,
            "interface": contract.lane_b.interface,
            "reservoir": contract.lane_b.reservoir,
            "matrix": contract.lane_b.matrix,
            "spectrum": contract.lane_b.spectrum,
        },
        "known_laws": [
            "acyclic derivation DAG",
            "unanchored categorical measure over admitted survivors",
            "intrinsic arity-1 Hessian equals covariance under local exponential-family perturbations",
        ],
        "declared_successor_law_candidates": list(contract.lane_b_laws[1:]),
        "open_law_slots": open_law_slots,
        "node_count": len(nodes),
        "leaf_count": len(leaves),
        "survivor_count": len(survivors),
        "nodes": nodes,
        "survivors": survivors,
        "action_classes": unique([row.get("action_class", "") for row in nodes]),
        "findings": unique([row.get("finding", "") for row in survivors]),
        "closure_classes": unique([row.get("closure", "") for row in survivors]),
        "exploration_entropy": entropy,
        "normalized_exploration_entropy": normalized_entropy,
        "exploration_weight_total_by_depth": {str(depth): round(weight, 12) for depth, weight in sorted(depth_mass.items())},
        "intrinsic_measure": {
            "support": intrinsic_hessian["support"],
            "probabilities": intrinsic_hessian["probabilities"],
            "entropy_nats": intrinsic_hessian.get("entropy_nats", 0.0),
            "selection_law": intrinsic_hessian.get("selection_law"),
        },
        "intrinsic_hessian": intrinsic_hessian,
        "maxent_status": "INTRINSIC_UNANCHORED_MEASURE_SEATED",
        "martingale_status": "REMOVED_ILLEGAL_CROSS_LANE_ANCHOR",
        "post_collision_compilation_used": False,
        "fingerprint": json.dumps([row.get("fingerprint") for row in nodes], sort_keys=True, ensure_ascii=False),
    }


def separator_input(lane_a: dict[str, Any], lane_b: dict[str, Any]) -> dict[str, Any]:
    return {
        "translation_form": {
            "declared_input_cards": [
                {"input_id": lane_a["lane_id"], "authority_state": lane_a["topology"], "role_votes": {"carrier": 1, "distinction": 1, "recovery": 1}},
                {"input_id": lane_b["lane_id"], "authority_state": lane_b["topology"], "role_votes": {"carrier": 1, "distinction": 1, "recovery": 1}},
            ],
            "domain_fields": [
                {"field_id": "separator_generation_kernel", "state": "SEATED"},
                {"field_id": "lane_b_additional_laws", "state": "REQUIRED_UNSEATED"},
            ],
        }
    }


def shared_interface_candidate(
    lane_a: dict[str, Any],
    lane_b: dict[str, Any],
    contract: Any,
    readout_morphism: dict[str, Any],
) -> dict[str, Any]:
    int_a = int((lane_a.get("carrier_block") or {}).get("interface") or 0)
    int_b = int((lane_b.get("carrier_block") or {}).get("interface") or 0)
    beta_a = 1.0 / int_a if int_a else None
    beta_b = 1.0 / int_b if int_b else None
    int_exact = bool(int_a) and int_a == int_b
    beta_exact = beta_a is not None and beta_b is not None and abs(beta_a - beta_b) <= 1e-15
    return {
        "status": (
            "FULL_THREE_OF_THREE_EXACT"
            if int_exact and beta_exact and readout_morphism.get("I_thetaW_equal") is True
            else "PARTIAL_TWO_OF_THREE_EXACT"
            if int_exact and beta_exact
            else "INTERFACE_MISMATCH"
        ),
        "INT": {"lane_a": int_a, "lane_b": int_b, "equal": int_exact},
        "beta": {"lane_a": beta_a, "lane_b": beta_b, "equal": beta_exact},
        "I_thetaW": {
            "lane_a": (readout_morphism.get("lane_a") or {}).get("value"),
            "lane_b": (readout_morphism.get("lane_b") or {}).get("value"),
            "equal": readout_morphism.get("I_thetaW_equal") is True,
            "status": "EXECUTED_EXACT_SHARED_FACE" if readout_morphism.get("I_thetaW_equal") is True else "READOUT_FACE_SEPARATED",
        },
        "declared_fields": ["INT", "beta", "I_thetaW"],
        "source": "independent unary reads of each carrier block through the receipted Lane A I_thetaW morphism",
    }


def constrained_maxent(values: list[float], target: float) -> dict[str, Any]:
    if len(values) < 2:
        raise ValueError("constrained MaxEnt requires at least two candidate values")
    spread = max(values) - min(values)
    if spread <= 0:
        raise ValueError("constrained MaxEnt requires nonzero observable spread")
    if target < min(values) or target > max(values):
        raise ValueError("martingale target lies outside the candidate observable hull")

    def mean_at(lambda_t: float) -> tuple[float, list[float]]:
        exponents = [-lambda_t * (value - target) / spread for value in values]
        shift = max(exponents)
        weights = [math.exp(exponent - shift) for exponent in exponents]
        total = sum(weights)
        probabilities = [weight / total for weight in weights]
        return sum(probability * value for probability, value in zip(probabilities, values)), probabilities

    lo, hi = -500.0, 500.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        mean, _ = mean_at(mid)
        if mean > target:
            lo = mid
        else:
            hi = mid
    lambda_star = 0.5 * (lo + hi)
    mean, probabilities = mean_at(lambda_star)
    entropy = -sum(probability * math.log(probability) for probability in probabilities if probability > 0)
    return {
        "lambda_star": lambda_star,
        "probabilities": probabilities,
        "mean": mean,
        "target": target,
        "martingale_residual": mean - target,
        "entropy_nats": entropy,
        "entropy_uniform_nats": math.log(len(values)),
        "spread_normalization": spread,
        "numerical_stabilization": "log-sum-exp shift before exponentiation",
    }


def cross_lane_compare(
    lane_a: dict[str, Any],
    lane_b: dict[str, Any],
    separator: dict[str, Any],
    contract: Any,
    readout_morphism: dict[str, Any],
) -> dict[str, Any]:
    shared_actions = sorted(set(lane_a.get("action_classes") or []) & set(lane_b.get("action_classes") or []))
    lane_a_only = sorted(set(lane_a.get("action_classes") or []) - set(lane_b.get("action_classes") or []))
    lane_b_only = sorted(set(lane_b.get("action_classes") or []) - set(lane_a.get("action_classes") or []))
    shared_closures = sorted(set(lane_a.get("closure_classes") or []) & set(lane_b.get("closure_classes") or []))
    same_fingerprint = lane_a.get("fingerprint") == lane_b.get("fingerprint")
    separator_selected = clean(separator.get("selected_operator"))
    if same_fingerprint:
        status = "PRE_COLLISION_SHARED_FIXED_POINT"
    elif separator_selected:
        status = "PRE_COLLISION_LANES_SEPARATED_WITH_RESIDUE"
    else:
        status = "PRE_COLLISION_LAWFUL_FIBER_CARRIED"
    return {
        "stage": "PRE_COLLISION_COMPARE",
        "status": status,
        "interface_candidate": shared_interface_candidate(lane_a, lane_b, contract, readout_morphism),
        "readout_morphism": readout_morphism,
        "shared_interface_laws": list(contract.shared_interface_laws),
        "shared_action_classes": shared_actions,
        "lane_a_only_action_classes": lane_a_only,
        "lane_b_only_action_classes": lane_b_only,
        "shared_closure_classes": shared_closures,
        "same_fingerprint": same_fingerprint,
        "separator_operator": separator_selected,
        "separator_closure": clean(separator.get("closure")),
        "carried_residue": unique(
            list(separator.get("carried_residue") or [])
            + list(lane_b.get("open_law_slots") or [])
            + list(readout_morphism.get("carried_residue") or [])
        ),
    }


def matched_second_order_response(
    lane_a: dict[str, Any],
    lane_b: dict[str, Any],
    comparison: dict[str, Any],
) -> dict[str, Any]:
    interface = comparison.get("interface_candidate") or {}
    shared_readout = interface.get("I_thetaW") or {}
    lane_a_hessian = lane_a.get("intrinsic_hessian") or {}
    lane_b_hessian = lane_b.get("intrinsic_hessian") or {}
    support = list(lane_b_hessian.get("support") or [])
    feature_names = list(lane_b_hessian.get("feature_names") or [])
    covariance = list(lane_b_hessian.get("covariance") or [])
    carried: list[str] = []

    declared_observable = {
        "observable_id": "I_thetaW",
        "source": "pre_collision_compare.interface_candidate.I_thetaW",
        "lane_a": shared_readout.get("lane_a"),
        "lane_b": shared_readout.get("lane_b"),
        "equal": shared_readout.get("equal") is True,
        "declaration_status": (
            "DECLARED_FROM_EXECUTED_SHARED_READOUT"
            if shared_readout.get("equal") is True
            else "OPEN_SHARED_READOUT_REQUIRED"
        ),
    }
    if shared_readout.get("equal") is not True:
        carried.append("declared_observable_shared_readout_open")
    if len(support) < 2:
        carried.append("lane_b_intrinsic_hessian_requires_two_survivor_classes")
    if not covariance or len(covariance) != len(feature_names):
        carried.append("lane_b_intrinsic_hessian_matrix_shape_open")

    candidate_indices: list[int] = []
    for candidate_id in support[:2]:
        feature = f"candidate::{candidate_id}"
        if feature in feature_names:
            candidate_indices.append(feature_names.index(feature))
    if len(candidate_indices) != 2:
        carried.append("lane_b_candidate_contrast_coordinates_open")

    if carried:
        return {
            "schema": "pie_matched_second_order_response_v0_1",
            "status": "OPEN_MATCHED_SECOND_ORDER_RESPONSE",
            "executed": False,
            "matched_chart": False,
            "declared_observable": declared_observable,
            "lane_local_second_order": {
                "lane_a": lane_a_hessian,
                "lane_b": lane_b_hessian,
            },
            "carried_residue": carried,
            "ancestor_witness": str(MATCHED_HESSIAN_WITNESS),
        }

    lane_b_transport = [0.0] * len(feature_names)
    lane_b_transport[candidate_indices[0]] = 1.0 / math.sqrt(2.0)
    lane_b_transport[candidate_indices[1]] = -1.0 / math.sqrt(2.0)
    lane_a_response = float(lane_a_hessian.get("hessian") or 0.0)
    lane_b_response = scalar_congruence(lane_b_transport, covariance)
    gap = lane_b_response - lane_a_response
    second_order_equal = abs(gap) <= 1e-15
    chart = {
        "chart_id": "shared_candidate_class_contrast_v0_1",
        "dimension": 1,
        "coordinate": "candidate_class_contrast",
        "normalization": "unit Euclidean contrast",
        "transport_maps": {
            "T_A": [[1.0]],
            "T_B": [lane_b_transport],
        },
        "lane_a_source": lane_a_hessian,
        "lane_b_source": lane_b_hessian,
        "verdict": "MATCHED_ONE_DIMENSIONAL_PERTURBATION_CHART_SEATED_WITH_RESIDUE",
    }
    return {
        "schema": "pie_matched_second_order_response_v0_1",
        "status": "MATCHED_SECOND_ORDER_RESPONSE_EXECUTED",
        "executed": True,
        "matched_chart": True,
        "declared_observable": declared_observable,
        "chart": chart,
        "transported_responses": {
            "tilde_H_A": [[lane_a_response]],
            "tilde_H_B": [[lane_b_response]],
            "difference_B_minus_A": [[gap]],
            "frobenius_gap": abs(gap),
        },
        "second_order_equal": second_order_equal,
        "classification": (
            "EXACT_SHARED_READOUT_SHARED_INTRINSIC_CURVATURE"
            if second_order_equal
            else "EXACT_SHARED_READOUT_DISTINCT_INTRINSIC_CURVATURE"
        ),
        "lane_local_second_order": {
            "lane_a": lane_a_hessian,
            "lane_b": lane_b_hessian,
        },
        "carried_residue": [
            "lane_a_point_and_lane_b_finite_measure_remain_intrinsically_distinct",
            "shared_readout_does_not_imply_shared_intrinsic_curvature",
        ],
        "ancestor_witness": str(MATCHED_HESSIAN_WITNESS),
    }


def hessian_collision(
    lane_a: dict[str, Any],
    lane_b: dict[str, Any],
    comparison: dict[str, Any],
) -> dict[str, Any]:
    interface = comparison.get("interface_candidate") or {}
    readout_morphism = comparison.get("readout_morphism") or {}
    matched_response = comparison.get("matched_second_order_response") or {}
    observable = matched_response.get("declared_observable") or lane_b.get("collision_observable") or {}
    target = lane_a.get("collision_target", readout_morphism.get("lane_a_target"))
    values = observable.get("values") if isinstance(observable, dict) else None
    if not values:
        values = readout_morphism.get("candidate_values")
    requirements = {
        "independent_parents": lane_a.get("fingerprint") != lane_b.get("fingerprint"),
        "INT_equal": bool((interface.get("INT") or {}).get("equal")),
        "beta_equal": bool((interface.get("beta") or {}).get("equal")),
        "I_thetaW_equal": (interface.get("I_thetaW") or {}).get("equal") is True,
        "declared_observable": bool(clean(observable.get("observable_id") if isinstance(observable, dict) else "")),
        "candidate_values": isinstance(values, list) and len(values) >= 2,
        "lane_a_target": isinstance(target, (int, float)),
        "matched_second_order_response": bool(
            matched_response.get("executed") is True
            and matched_response.get("matched_chart") is True
        ),
    }
    admitted = all(requirements.values())
    if admitted:
        status = "HESSIAN_COMPARE_ADMITTED"
    elif not requirements["declared_observable"]:
        status = "HESSIAN_COLLISION_OPEN_DECLARED_OBSERVABLE_REQUIRED"
    elif not requirements["I_thetaW_equal"]:
        status = "HESSIAN_COLLISION_OPEN_INTERFACE_MORPHISM_REQUIRED"
    else:
        status = "HESSIAN_COLLISION_OPEN_MATCHED_PERTURBATIONS_REQUIRED"
    return {
        "stage": "HESSIAN_COLLISION",
        "status": status,
        "requirements": requirements,
        "compare_admission": "ADMITTED" if admitted else "OPEN_WITH_TYPED_RESIDUE",
        "interface": interface,
        "lane_local_second_order": matched_response.get("lane_local_second_order") or {
            "lane_a": lane_a.get("intrinsic_hessian") or {},
            "lane_b": lane_b.get("intrinsic_hessian") or {},
        },
        "matched_second_order_response": matched_response,
        "second_order_equal": matched_response.get("second_order_equal"),
        "collision_classification": matched_response.get("classification"),
        "deletion_controls": {
            "drop_maxent": "PENDING_POST_COLLISION_SUCCESSOR",
            "drop_martingale": "PENDING_POST_COLLISION_SUCCESSOR",
            "drop_interface_tie": "FAIL_COMPARE_ADMISSION" if requirements["INT_equal"] else "ALREADY_FAILED",
        },
        "specialized_prior_witness": {
            "runner": str(PIE_ROOT / "lane_q_observer_recovery_v0_1" / "run_lane_q_inverted_primitive_generator_v0_1.py"),
            "handoff": str(PIE_ROOT / "lane_q_observer_recovery_v0_1" / "LANE_B_EXECUTABLE_FORMS_HANDOFF_v0_1.md"),
            "role": "prior specialized witness; not silently installed as the generic chat law",
        },
        "carried_residue": unique(
            list(comparison.get("carried_residue") or [])
            + list(matched_response.get("carried_residue") or [])
            + [name for name, satisfied in requirements.items() if not satisfied]
        ),
    }


def compile_lane_b_successor(
    lane_a: dict[str, Any],
    lane_b: dict[str, Any],
    collision: dict[str, Any],
) -> dict[str, Any]:
    if collision.get("compare_admission") != "ADMITTED":
        return {
            "stage": "POST_COLLISION_COMPILE",
            "status": "NOT_COMPILED_COLLISION_OPEN",
            "parent_lane_a": lane_a.get("lane_id"),
            "parent_lane_b": lane_b.get("lane_id"),
            "carried_residue": list(collision.get("carried_residue") or []),
        }

    return {
        "stage": "POST_COLLISION_COMPILE",
        "status": "NOT_COMPILED_COLLISION_UPDATE_LAW_REQUIRED",
        "parent_lane_a": lane_a.get("lane_id"),
        "parent_lane_b": lane_b.get("lane_id"),
        "intrinsic_measure_preserved": lane_b.get("intrinsic_measure") or {},
        "intrinsic_hessian_preserved": lane_b.get("intrinsic_hessian") or {},
        "carried_residue": ["collision_to_lane_b_update_law"],
        "parent_receipts_preserved": True,
    }

def coherence_read(
    prompt: str,
    lane_a: dict[str, Any],
    lane_b: dict[str, Any],
    comparison: dict[str, Any],
    hessian: dict[str, Any] | None = None,
    compiled_successor: dict[str, Any] | None = None,
) -> dict[str, Any]:
    hessian = hessian or {}
    compiled_successor = compiled_successor or {}
    lane_a_laws = set(lane_a.get("known_laws") or [])
    lane_b_laws = set(lane_b.get("known_laws") or [])
    interface = comparison.get("interface_candidate") or {}
    stage_boundary_preserved = (
        lane_b.get("lane_id") == "lane_b_open_dag_pre_collision"
        and lane_b.get("post_collision_compilation_used") is False
        and compiled_successor.get("status") in {
            "NOT_COMPILED_COLLISION_OPEN",
            "NOT_COMPILED_COLLISION_UPDATE_LAW_REQUIRED",
        }
    )
    admission = clean(hessian.get("compare_admission"))
    coordinates = {
        "demand_preserved": 1.0 if clean(prompt) else 0.0,
        "two_lanes_spawned": 1.0 if lane_a and lane_b else 0.0,
        "lane_independence": 1.0 if lane_a.get("fingerprint") != lane_b.get("fingerprint") else 0.0,
        "lane_a_return_live": 1.0 if lane_a.get("topology") == "cyclic_return" and "cycle with return after carry" in lane_a_laws else 0.0,
        "lane_b_nonreturn_live": 1.0 if lane_b.get("topology") == "acyclic_derivation_dag" and "acyclic derivation DAG" in lane_b_laws else 0.0,
        "lane_b_open_laws_carried": 1.0 if lane_b.get("open_law_slots") else 0.0,
        "stage_boundary_preserved": 1.0 if stage_boundary_preserved else 0.0,
        "shared_interface_candidate_carried": 1.0 if (interface.get("INT") or {}).get("equal") and (interface.get("beta") or {}).get("equal") else 0.0,
        "hessian_admission_honest": 1.0 if admission in {"ADMITTED", "OPEN_WITH_TYPED_RESIDUE"} else 0.0,
        "separator_executed": 1.0 if comparison.get("separator_operator") else 0.0,
        "residue_honesty": 1.0 if hessian.get("carried_residue") else 0.0,
        "response_material_available": 1.0 if lane_a.get("findings") or lane_b.get("findings") else 0.0,
    }
    score = sum(coordinates.values()) / len(coordinates)
    return {
        "score": round(score, 6),
        "coordinates": coordinates,
        "limit": "coherence is bounded by the admitted language/operator pack; open collision requirements remain typed residue rather than imported laws",
    }


def response_material(
    lane_a: dict[str, Any],
    lane_b: dict[str, Any],
    comparison: dict[str, Any],
    hessian: dict[str, Any],
    compiled_successor: dict[str, Any],
) -> dict[str, Any]:
    lane_a_findings = unique(list(lane_a.get("findings") or []))
    lane_b_findings = unique(list(lane_b.get("findings") or []))
    return {
        "lane_a_findings": lane_a_findings,
        "lane_b_findings": lane_b_findings,
        "shared_findings": sorted(set(lane_a_findings) & set(lane_b_findings)),
        "separator_operator": clean(comparison.get("separator_operator")),
        "pre_collision_status": clean(comparison.get("status")),
        "hessian_status": clean(hessian.get("status")),
        "successor_status": clean(compiled_successor.get("status")),
        "carried_residue": unique(list(hessian.get("carried_residue") or [])),
    }

def run_dual_lane_cycle(
    *,
    turn_id: str,
    prompt: str,
    snapshot: dict[str, Any],
    compiler_payload: dict[str, Any],
    carrier_binding: dict[str, Any],
    lane_a_payload: dict[str, Any],
    helpers: dict[str, Callable[..., Any]],
    action_map: dict[str, str],
) -> dict[str, Any]:
    contract = OPERATOR.conjugate_operational_lanes(11)
    lane_a = lane_a_descriptor(lane_a_payload, contract)
    root_demand = clean((lane_a_payload.get("passes") or [{}])[0].get("demand")) or prompt
    lane_b = run_lane_b(
        prompt=prompt,
        root_demand=root_demand,
        compiler_payload=compiler_payload,
        snapshot=snapshot,
        carrier_binding=carrier_binding,
        helpers=helpers,
        action_map=action_map,
        contract=contract,
    )
    separator = helpers["separator_generator"](separator_input(lane_a, lane_b), "separator_generation")
    readout_morphism = I_THETAW_MORPHISM.execute_pair(
        lane_a.get("carrier_block") or {},
        lane_b.get("carrier_block") or {},
        lane_a_id=clean(lane_a.get("lane_id")),
        lane_b_id=clean(lane_b.get("lane_id")),
    )
    comparison = cross_lane_compare(lane_a, lane_b, separator, contract, readout_morphism)
    matched_response = matched_second_order_response(lane_a, lane_b, comparison)
    comparison["declared_observable"] = matched_response.get("declared_observable") or {}
    comparison["matched_second_order_response"] = matched_response
    hessian = hessian_collision(lane_a, lane_b, comparison)
    compiled_successor = compile_lane_b_successor(lane_a, lane_b, hessian)
    coherence = coherence_read(prompt, lane_a, lane_b, comparison, hessian, compiled_successor)
    material = response_material(lane_a, lane_b, comparison, hessian, compiled_successor)
    receipt = {
        "schema": "pie_dual_lane_pre_reply_cycle_v0_1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "turn_id": turn_id,
        "operator_core_version": OPERATOR.core_version,
        "default_lane_count": 2,
        "lane_a": lane_a,
        "lane_b": lane_b,
        "separator_generation": separator,
        "I_thetaW_readout_morphism": readout_morphism,
        "stage_order": [
            "lane_a_independent",
            "lane_a_local_hessian",
            "lane_b_independent",
            "lane_b_local_hessian",
            "pre_collision_compare",
            "matched_second_order_transport",
            "hessian_collision",
            "conditional_successor_compile",
            "response_material_export",
        ],
        "pre_collision_compare": comparison,
        "collision": comparison,
        "matched_second_order_response": matched_response,
        "hessian_collision": hessian,
        "compiled_successor": compiled_successor,
        "coherence": coherence,
        "response_material": material,
        "receipt_role": contract.receipt_role,
        "verdict": "DUAL_LANE_PRE_REPLY_HESSIAN_GATED",
    }
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    path = RUN_DIR / f"{turn_id}_dual_lane_pre_reply_receipt_v0_1.json"
    path.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    receipt["receipt_path"] = str(path)
    return receipt


