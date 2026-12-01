from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]

INTAKE_SCRIPT = PIE_ROOT / "tools" / "run_external_random_paper_intake_v0_1.py"
ANCESTOR_FORMALIZER_SCRIPT = PIE_ROOT / "tools" / "run_runtime_ancestor_candidate_formalizer_v0_1.py"
SINGULAR_ROUTE_SCRIPT = PIE_ROOT / "tools" / "run_runtime_singular_route_discovery_v0_1.py"
CORE_UPDATE_COMPILE_SCRIPT = PIE_ROOT / "tools" / "compile_description_action_law_core_update_package_v0_1.py"
CORE_UPDATE_AUDIT_SCRIPT = PIE_ROOT / "tools" / "run_description_action_law_core_update_audit_v0_1.py"
JOINT_BREAK_SCRIPT = PIE_ROOT / "tools" / "run_joint_dimensional_closure_break_v0_1.py"
IDENTITY_BOUNDARY_SCRIPT = PIE_ROOT / "tools" / "run_identity_boundary_check_v0_2.py"
COMPARE_SCRIPT = PIE_ROOT / "tools" / "run_cross_lane_comparator_apparatus_v0_1.py"
HESSIAN_SCRIPT = PIE_ROOT / "tools" / "run_cross_lane_hessian_upgrade_v0_1.py"
PULLBACK_SCRIPT = PIE_ROOT / "tools" / "run_epoch_6_temporal_pullback_core_update_v0_1.py"
TRIGGER_PULLBACK_SCRIPT = PIE_ROOT / "tools" / "run_epoch_9_trigger_pullback_core_update_v0_1.py"
APERTURE_UPDATE_SEQUENCE_SCRIPT = PIE_ROOT / "orchestrator" / "run_aperture_interface_core_update_sequence_v0_1.py"
APERTURE_PROMOTION_SCRIPT = PIE_ROOT / "orchestrator" / "run_aperture_interface_core_promotion_v0_1.py"
LANE_A_SEAT_INSTANTIATOR = (
    PIE_ROOT
    / "EPOCH 13"
    / "lanes"
    / "lane_a_self_obstruction_resolution_v0_1"
    / "runner"
    / "run_lane_a_self_obstruction_cycle_0012_v0_1.py"
)
CORE_MECHANISM_PULL_UP = PIE_ROOT / "tools" / "run_core_mechanism_pull_up_v0_1.py"
CORE_MECHANISM_PULL_UP_RUN_DIR = PIE_ROOT / "runs" / "core_mechanism_pull_up_v0_1" / "live"
REALITY_METRIC_CONSTANTS_BRIDGE = PIE_ROOT / "tools" / "run_reality_metric_constants_bridge_v0_1.py"

ACTION_SCRIPT_OVERRIDES: dict[str, list[Path]] = {
    # These two classes already execute locally on Sort_2. Do not jump outward
    # into intake/ancestor scripts unless a later admitted separator/owner seat
    # explicitly requests it; otherwise the read layer is contaminated by a
    # second mechanism after the ring already answered the question.
    "operator_derivation": [SINGULAR_ROUTE_SCRIPT, ANCESTOR_FORMALIZER_SCRIPT, INTAKE_SCRIPT],
    "operator_compile_audit": [CORE_UPDATE_COMPILE_SCRIPT, CORE_UPDATE_AUDIT_SCRIPT],
    "invariant_family_audit": [JOINT_BREAK_SCRIPT, IDENTITY_BOUNDARY_SCRIPT],
    "metric_repair": [COMPARE_SCRIPT],
    "observation_contract_repair": [COMPARE_SCRIPT],
    "bridge_recovery": [PULLBACK_SCRIPT, TRIGGER_PULLBACK_SCRIPT],
    "ledger_recovery": [TRIGGER_PULLBACK_SCRIPT],
    "witness_search": [HESSIAN_SCRIPT],
    "zero_event_residue_test": [HESSIAN_SCRIPT],
}

KNOWN_OUTPUTS: dict[str, list[Path]] = {
    str(INTAKE_SCRIPT.resolve()): [
        PIE_ROOT / "runs" / "external_random_paper_intake_v0_1" / "seat" / "EXTERNAL_RANDOM_PAPER_INTAKE_RECEIPT_v0_1.json",
        PIE_ROOT / "runs" / "external_random_paper_intake_v0_1" / "compare" / "external_random_paper_warped_brane_compare_v0_1.json",
    ],
    str(ANCESTOR_FORMALIZER_SCRIPT.resolve()): [
        PIE_ROOT / "runs" / "runtime_ancestor_candidate_formalizer_v0_1" / "runtime_ancestor_candidate_formalizer_v0_1.json",
    ],
    str(SINGULAR_ROUTE_SCRIPT.resolve()): [
        PIE_ROOT / "runs" / "runtime_singular_route_discovery_v0_1" / "runtime_singular_route_discovery_v0_1.json",
    ],
    str(CORE_UPDATE_COMPILE_SCRIPT.resolve()): [
        PIE_ROOT / "runs" / "description_action_law_core_update_package_v0_1" / "description_action_law_core_update_package_v0_1.json",
    ],
    str(CORE_UPDATE_AUDIT_SCRIPT.resolve()): [
        PIE_ROOT / "runs" / "description_action_law_core_update_audit_v0_1" / "description_action_law_core_update_audit_v0_1.json",
    ],
    str(JOINT_BREAK_SCRIPT.resolve()): [
        PIE_ROOT / "runs" / "joint_dimensional_closure_break_v0_1" / "joint_dimensional_closure_break_v0_1.json",
    ],
    str(IDENTITY_BOUNDARY_SCRIPT.resolve()): [
        PIE_ROOT / "runs" / "cycle_1_identity_boundary_check_v0_2" / "cycle_1_identity_boundary_check_v0_2.json",
    ],
    str(APERTURE_UPDATE_SEQUENCE_SCRIPT.resolve()): [
        PIE_ROOT / "runs" / "aperture_interface_core_update_sequence_v0_1" / "aperture_owner_external_seat_core_update_audit_v0_1.json",
        PIE_ROOT / "runs" / "aperture_interface_core_update_sequence_v0_1" / "interface_measurement_registry_core_update_audit_v0_1.json",
        PIE_ROOT / "runs" / "aperture_interface_core_update_sequence_v0_1" / "aperture_interface_core_update_sequence_v0_1.json",
    ],
    str(APERTURE_PROMOTION_SCRIPT.resolve()): [
        PIE_ROOT / "runs" / "aperture_interface_core_promotion_v0_1" / "external_authority_seat_v0_1.json",
        PIE_ROOT / "runs" / "aperture_interface_core_promotion_v0_1" / "interface_measurement_registry_v0_1.json",
        PIE_ROOT / "runs" / "aperture_interface_core_promotion_v0_1" / "aperture_interface_core_promotion_v0_1.json",
    ],
}


def clean_text(value: Any) -> str:
    return " ".join(str(value or "").split())


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def digest_payload(*parts: str) -> str:
    blob = "||".join(parts).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


def unique_paths(paths: list[Path]) -> list[Path]:
    ordered: list[Path] = []
    seen: set[str] = set()
    for path in paths:
        resolved = str(path.resolve())
        if resolved not in seen:
            ordered.append(path)
            seen.add(resolved)
    return ordered


def summarize_output_payload(payload: dict[str, Any]) -> str:
    if payload.get("schema") == "external_random_paper_intake_receipt_v0_1":
        ancestors = payload.get("top_cluster_ancestors", [])
        top = ",".join(str(item) for item in ancestors[:3]) or "none"
        return (
            f"status={clean_text(payload.get('status'))}; "
            f"promotion={clean_text(payload.get('promotion_status'))}; "
            f"clusters={payload.get('cluster_count')}; "
            f"top_cluster_ancestors={top}"
        )
    if payload.get("schema") == "external_random_paper_warped_brane_compare_v0_1":
        return (
            f"cluster_ancestors={len(payload.get('cluster_ancestors', []))}; "
            f"paper_count={len(payload.get('per_paper', {}))}"
        )
    if payload.get("schema") == "runtime_ancestor_candidate_formalizer_v0_1":
        return (
            f"common_parent_name={clean_text(payload.get('common_parent_name'))}; "
            f"operator={clean_text(payload.get('operator_symbol'))}"
        )
    if payload.get("schema") == "runtime_singular_route_discovery_v0_1":
        return (
            f"route_count={payload.get('route_count')}; "
            f"surviving_route={clean_text(payload.get('surviving_route'))}"
        )
    if payload.get("schema") == "joint_dimensional_closure_break_v0_1":
        return f"verdict={clean_text(payload.get('verdict'))}; cases={len(payload.get('cases', []))}"
    if payload.get("schema") == "pie_identity_boundary_check_v0_2":
        return f"verdict={clean_text(payload.get('verdict'))}; predicates={len(payload.get('predicates', {}))}"
    return clean_text(payload.get("verdict") or payload.get("status") or payload.get("summary") or "output recorded")


def extract_named_output(script_path: Path) -> list[dict[str, Any]]:
    payloads: list[dict[str, Any]] = []
    for output_path in KNOWN_OUTPUTS.get(str(script_path.resolve()), []):
        if output_path.exists():
            payload = read_json(output_path)
            payloads.append(
                {
                    "path": str(output_path),
                    "schema": clean_text(payload.get("schema")),
                    "status": clean_text(
                        payload.get("status")
                        or payload.get("promotion_status")
                        or payload.get("verdict")
                        or payload.get("closure")
                    ),
                    "summary": summarize_output_payload(payload),
                }
            )
    return payloads


def derive_scripts(action_class: str, actuation_receipt: dict[str, Any]) -> list[Path]:
    execution = actuation_receipt.get("execution", {})
    paths = [Path(item) for item in execution.get("authoritative_scripts", []) if str(item).endswith(".py")]

    if action_class in {"operator_refinement", "operator_rebinding"}:
        # CoreMechanismPullUp is invoked in-process below because its CLI needs
        # the current child receipt. Running the bare script would only produce
        # an argument error and falsely count that as an attempted repair.
        return []

    if action_class in ACTION_SCRIPT_OVERRIDES:
        paths = ACTION_SCRIPT_OVERRIDES[action_class] + paths
    if action_class == "seat_recovery":
        missing = {clean_text(item) for item in execution.get("unseated_fields", [])}
        if "competent_authority" in missing:
            paths = [APERTURE_UPDATE_SEQUENCE_SCRIPT, APERTURE_PROMOTION_SCRIPT] + paths

    existing = [path for path in unique_paths(paths) if path.exists()]
    return existing


def run_script(script_path: Path) -> dict[str, Any]:
    completed = subprocess.run(
        [sys.executable, str(script_path)],
        cwd=str(PIE_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    stdout_tail = "\n".join(completed.stdout.splitlines()[-8:])
    stderr_tail = "\n".join(completed.stderr.splitlines()[-8:])
    outputs = extract_named_output(script_path)
    return {
        "script_path": str(script_path),
        "return_code": completed.returncode,
        "status": "EXECUTED" if completed.returncode == 0 else "FAILED",
        "stdout_tail": stdout_tail,
        "stderr_tail": stderr_tail,
        "named_outputs": outputs,
    }


def summarize_runs(results: list[dict[str, Any]]) -> str:
    if not results:
        return "No downstream tool executed."
    segments: list[str] = []
    for result in results[:4]:
        script_name = Path(result["script_path"]).name
        if result["named_outputs"]:
            first = result["named_outputs"][0]
            segments.append(f"{script_name}:{first['summary']}")
        else:
            segments.append(f"{script_name}:{result['status']}")
    return " | ".join(segments)


def canonical_script_result_read(results: list[dict[str, Any]]) -> str:
    return "|".join(
        f"{clean_text(row.get('script_path'))}:{row.get('return_code')}"
        for row in results
    )


def bind_core_mechanism_to_child(
    *,
    action_class: str,
    actuation_receipt: dict[str, Any],
    translation_receipt: dict[str, Any],
    script_results: list[dict[str, Any]],
    local_instances: list[dict[str, Any]],
) -> dict[str, Any]:
    spec = importlib.util.spec_from_file_location(
        "pie_core_mechanism_pull_up_v0_1",
        CORE_MECHANISM_PULL_UP,
    )
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load core-mechanism pull-up tool from {CORE_MECHANISM_PULL_UP}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)

    child_packet = dict(actuation_receipt)
    child_packet["translation_schema"] = clean_text(translation_receipt.get("schema"))
    child_packet["executed_scripts"] = script_results
    child_packet["local_seat_instances"] = local_instances
    child_digest = digest_payload(
        action_class,
        clean_text(actuation_receipt.get("generated_at")),
        clean_text(translation_receipt.get("generated_at")),
        canonical_script_result_read(script_results),
    )
    child_id = f"active_follow_on_{child_digest[:16]}"
    receipt = module.build_pull_up_receipt(
        child_packet,
        child_id=child_id,
        source_path="live::pie_active_instantiation",
    )
    output_path = (
        CORE_MECHANISM_PULL_UP_RUN_DIR
        / f"{child_id}_{receipt['source_sha256'][:12]}_PULL_UP_RECEIPT_v0_1.json"
    )
    module.write_json(output_path, receipt)
    receipt["receipt_path"] = str(output_path)
    return receipt


def refinement_local_instances(
    *,
    action_class: str,
    translation_receipt: dict[str, Any],
    pull_up_receipt: dict[str, Any],
) -> list[dict[str, Any]]:
    target = {
        "operator_refinement": "UNDER_SPECIFIED",
        "operator_rebinding": "MISBOUND",
    }.get(action_class)
    if target is None or pull_up_receipt.get("verdict") != "CORE_MECHANISM_PULL_UP_ACCEPTED":
        return []

    mechanism = pull_up_receipt.get("local_mechanism_instance") or {}
    fields = (translation_receipt.get("translation_form") or {}).get("domain_fields") or []
    instances: list[dict[str, Any]] = []
    for row in fields:
        diagnostic = (row.get("realization_diagnostic") or {}).get("class")
        if diagnostic != target or not row.get("requested", True):
            continue
        field_id = clean_text(row.get("field_id"))
        instances.append(
            {
                "field_id": field_id,
                "state": "SEATED",
                "realization_state": "LOCAL_INSTANCE_CALLABLE",
                "response": {
                    "operation": "REFINE" if target == "UNDER_SPECIFIED" else "REBIND",
                    "operator": mechanism.get("operator") or "CoreMechanismPullUp",
                    "role": mechanism.get("role") or field_id,
                    "same_seat": True,
                    "preserves_old_domain": True,
                },
                "capability_exists": True,
                "binding_active": True,
                "authority_scope": "request-relative child realization",
                "accountable_authority": "CoreMechanismPullUp inherited child audit",
                "provenance": [pull_up_receipt.get("receipt_path") or pull_up_receipt.get("source_path")],
                "effective_date_or_version": pull_up_receipt.get("source_sha256"),
                "derived_from": [
                    "realization_diagnostic::" + target,
                    "CoreMechanismPullUp",
                ],
            }
        )
    return instances


def build_metric_bridge_receipt() -> dict[str, Any]:
    spec = importlib.util.spec_from_file_location(
        "pie_reality_metric_constants_bridge_v0_1",
        REALITY_METRIC_CONSTANTS_BRIDGE,
    )
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load reality-metric constants bridge from {REALITY_METRIC_CONSTANTS_BRIDGE}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module.build_receipt(write=True)


def run_follow_on(*, action_class: str, actuation_receipt: dict[str, Any], translation_receipt: dict[str, Any]) -> dict[str, Any]:
    local_receipt: dict[str, Any] | None = None
    metric_bridge_receipt: dict[str, Any] | None = None
    local_instances: list[dict[str, Any]] = []
    if action_class == "seat_recovery" and LANE_A_SEAT_INSTANTIATOR.exists():
        spec = importlib.util.spec_from_file_location(
            "epoch_13_lane_a_seat_instantiator",
            LANE_A_SEAT_INSTANTIATOR,
        )
        if spec is None or spec.loader is None:
            raise RuntimeError(f"Cannot load Lane A seat instantiator from {LANE_A_SEAT_INSTANTIATOR}")
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        local_receipt = module.build_receipt(translation_receipt, actuation_receipt)
        local_instances = list(local_receipt.get("local_seat_instances") or [])
        if REALITY_METRIC_CONSTANTS_BRIDGE.exists() and any(
            row.get("field_id") == "consequence_comparison_scale" for row in local_instances
        ):
            metric_bridge_receipt = build_metric_bridge_receipt()
            metric_instances = list(metric_bridge_receipt.get("local_seat_instances") or [])
            local_instances = [
                row for row in local_instances if row.get("field_id") != "consequence_comparison_scale"
            ] + metric_instances
    elif action_class == "metric_repair" and REALITY_METRIC_CONSTANTS_BRIDGE.exists():
        metric_bridge_receipt = build_metric_bridge_receipt()
        local_receipt = metric_bridge_receipt
        local_instances = list(metric_bridge_receipt.get("local_seat_instances") or [])

    scripts = derive_scripts(action_class, actuation_receipt)
    results = [run_script(path) for path in scripts]
    pull_up_receipt = bind_core_mechanism_to_child(
        action_class=action_class,
        actuation_receipt=actuation_receipt,
        translation_receipt=translation_receipt,
        script_results=results,
        local_instances=local_instances,
    )
    pulled_instances = refinement_local_instances(
        action_class=action_class,
        translation_receipt=translation_receipt,
        pull_up_receipt=pull_up_receipt,
    )
    if pulled_instances:
        by_field = {clean_text(row.get("field_id")): row for row in local_instances}
        by_field.update({clean_text(row.get("field_id")): row for row in pulled_instances})
        local_instances = list(by_field.values())
    pull_up_state = clean_text((pull_up_receipt.get("plan_instance_sort") or {}).get("state_after"))
    pull_up_success = (
        clean_text(pull_up_receipt.get("verdict")) == "CORE_MECHANISM_PULL_UP_ACCEPTED"
        and pull_up_state in {"LOCAL_INSTANCE_CALLABLE", "EXECUTED_RECEIPTED", "ALREADY_APPLIED"}
    )
    any_success = bool(local_instances) or any(row["return_code"] == 0 for row in results) or pull_up_success
    if pulled_instances:
        active_delta = (
            f"CoreMechanismPullUp realized {len(pulled_instances)} existing seat refinement(s) "
            "on the request-relative child floor."
        )
    elif local_instances:
        active_delta = f"Lane A instantiated {len(local_instances)} local seat(s) with receipts."
    elif results:
        active_delta = f"Active instantiation ran {len(results)} downstream tool(s). {summarize_runs(results)}"
    else:
        active_delta = "Active instantiation found no executable downstream tool for this action class."
    active_delta += (
        " Core pull-up: "
        f"{pull_up_receipt['plan_instance_sort']['state_before']}"
        f" -> {pull_up_receipt['plan_instance_sort']['state_after']}."
    )
    return {
        "schema": "pie_active_follow_on_receipt_v0_1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "action_class": action_class,
        "deepest_stage": clean_text(translation_receipt.get("deepest_stage")),
        "execution_digest": digest_payload(
            action_class,
            clean_text(actuation_receipt.get("verdict")),
            clean_text(actuation_receipt.get("demand_delta")),
            clean_text(translation_receipt.get("verdict")),
        ),
        "scripts_selected": [str(path) for path in scripts],
        "script_results": results,
        "local_instantiation_receipt": local_receipt,
        "comparison_scale_bridge_receipt": metric_bridge_receipt,
        "runtime_law_packet": (
            metric_bridge_receipt.get("runtime_law_packet") if metric_bridge_receipt else None
        ),
        "local_seat_instances": local_instances,
        "core_mechanism_pull_up_receipt": pull_up_receipt,
        "active_delta": active_delta,
        "verdict": "ACTIVE_FOLLOW_ON_EXECUTED" if any_success else "ACTIVE_FOLLOW_ON_OPEN",
    }
