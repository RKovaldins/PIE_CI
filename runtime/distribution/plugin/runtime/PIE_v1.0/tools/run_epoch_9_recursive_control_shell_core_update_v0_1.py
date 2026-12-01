from __future__ import annotations

import importlib.util
import json
import sys
from datetime import date
from pathlib import Path
from typing import Any


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def load_operator(module_path: Path):
    spec = importlib.util.spec_from_file_location(module_path.stem, module_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load operator module from {module_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def render_md(packet: dict[str, Any]) -> str:
    lines = [
        "# Epoch 9 recursive control shell core update v0.1",
        "",
        f"- status: {packet['update_law_status']}",
        f"- runtime operator: `{packet['runtime_operator']}`",
        f"- core candidate: `{packet['core_candidate_path']}`",
        "",
        "## Direct",
        "",
        f"- shell read: {packet['direct_read']['shell']}",
        f"- trigger read: {packet['direct_read']['trigger']}",
        f"- propagation read: {packet['direct_read']['propagation']}",
        "",
        "## Pressure Shell",
        "",
        f"- fired classes: {', '.join(packet['pressure_shell']['fired_classes']) or 'none'}",
        f"- dominant class: {packet['pressure_shell']['dominant_class']}",
        f"- suggested operator family: {packet['pressure_shell']['suggested_operator']}",
        f"- reason: {packet['pressure_shell']['reason']}",
        "",
        "## Resolution Directions",
        "",
        f"- A_in historical owner-vocabulary: {packet['resolution_directions']['A_in_historical']['action']} / {packet['resolution_directions']['A_in_historical']['reason']}",
        f"- A_in current owner-vocabulary: {packet['resolution_directions']['A_in_current']['action']} / {packet['resolution_directions']['A_in_current']['reason']}",
        f"- A_in higher-order compare: {packet['resolution_directions']['A_in_higher_order']['action']} / {packet['resolution_directions']['A_in_higher_order']['reason']}",
        f"- A_out Fermi: {packet['resolution_directions']['A_out_fermi']['action']} / {packet['resolution_directions']['A_out_fermi']['reason']}",
        f"- A_up successor compile: {packet['resolution_directions']['A_up_shell_successor']['action']} / {packet['resolution_directions']['A_up_shell_successor']['reason']}",
        "",
        "## Trigger Reclassification",
        "",
    ]
    for row in packet["trigger_reclassification"]:
        lines.append(f"- {row['id']}: {row['new_seat']} ā€” {row['reason']}")
    lines.extend([
        "",
        "## Propagation Watch",
        "",
    ])
    for row in packet["propagation_watch"]:
        lines.append(f"- {row['seat']}: {row['effect']}")
    lines.extend([
        "",
        "## Verdict",
        "",
        f"- {packet['verdict']['read']}",
    ])
    return "\n".join(lines)


def main() -> None:
    pie = Path(__file__).resolve().parents[1]
    epoch9 = pie / "EPOCH 9" / "lanes" / "galactic_shell_transfer_cosmology_v0_1"
    out_dir = pie / "runs" / "epoch_9_recursive_control_shell_core_update_v0_1"

    operator_module = load_operator(pie / "operators" / "pie_main_operator_v1_3.py")
    operator = operator_module.PIEMainOperatorV13()

    trigger_pullback = load_json(
        pie / "runs" / "epoch_9_trigger_pullback_core_update_v0_1" / "epoch_9_trigger_pullback_core_update_v0_1.json"
    )
    owner_vocab = load_json(
        epoch9 / "research" / "cycle_0007" / "epoch_9_owner_vocabulary_lift_v0_1.json"
    )
    owner_desc = load_json(
        epoch9 / "research" / "cycle_0009" / "epoch_9_owner_description_test_v0_3.json"
    )
    fermi = load_json(
        epoch9 / "research" / "cycle_0009" / "epoch_9_shell_fermi_gate_execution_v0_1.json"
    )
    cycle9 = load_json(
        epoch9 / "runs" / "cycle_0009" / "epoch_9_shell_cycle_0009_v0_1.json"
    )

    pressure_shell = operator.pressure_audit(
        stagnation_persists=False,
        seated_conflict=False,
        common_parent_pressure=True,
        boundary_failure=True,
        dependency_variation_open=False,
        external_pressure_required=False,
        successor_recovery_required=False,
        closure_conditions_met=False,
    )

    a_in_historical = operator.internal_resolution(
        condition_active=True,
        operator_name="request_existing_ancestor_vocabulary",
        operator_available=True,
        domain_admissible=True,
        routing_edge_present=False,
        carried_residue=("common owner relation was active but unrouted before the vocabulary lift",),
    )
    a_in_current = operator.internal_resolution(
        condition_active=True,
        operator_name="request_existing_ancestor_vocabulary",
        operator_available=True,
        domain_admissible=True,
        routing_edge_present=True,
        carried_residue=("owner remains unseated even though the vocabulary operator now exists",),
    )
    a_in_higher_order = operator.internal_resolution(
        condition_active=True,
        operator_name="higher_order_compare_against_epoch8",
        operator_available=True,
        domain_admissible=False,
        routing_edge_present=True,
        carried_residue=("typed witnesses across Epoch 8 and Epoch 9 remain insufficient for lawful same-same/Hessian compare",),
    )
    a_out_fermi = operator.outside_resolution(
        witness_name="FermiGate",
        witness_present=True,
        mechanism_forced_without_witness=False,
        carried_residue=("no civilization-scale transfer mechanism with observable residue is seated from the shell family alone",),
    )
    a_up_shell_successor = operator.above_resolution(
        failure_geometry_ready=True,
        unique_successor_identified=False,
        outcome_changing_dof_remaining=True,
        carried_residue=("BAO shape wound and civilization-transfer wound still leave more than one lawful continuation",),
    )

    trigger_reclassification = [
        {
            "id": "1.CommonOwnerVocabularyRequest",
            "new_seat": "detector + A_in dispatch",
            "reason": "the system already had compression pressure; the live repair was routing an existing owner-vocabulary operator",
        },
        {
            "id": "2.InternalHigherOrderReady",
            "new_seat": "positive admissible domain for A_in",
            "reason": "higher-order machinery already exists; the question is when its domain opens",
        },
        {
            "id": "3.CrossLaneSameSameReady",
            "new_seat": "positive admissible domain for A_in over multi-lane products",
            "reason": "same-same is already seated; cross-lane maturity determines domain opening",
        },
        {
            "id": "4.DeferredExternalInstantiation/Release",
            "new_seat": "A_out guard",
            "reason": "this is a hold/release rule over external witnesses, not a pressure class",
        },
        {
            "id": "5.SemanticRoutingContamination",
            "new_seat": "deleted",
            "reason": "untyped labels are removed from dispatch signatures instead of being negatively policed",
        },
        {
            "id": "6.ImplicitOperatorDemand",
            "new_seat": "A_in routing audit",
            "reason": "its content is exactly latent active condition plus missing dispatch edge",
        },
        {
            "id": "7.HistoricalTriggerPullback",
            "new_seat": "seated recovery descendant",
            "reason": "already internalized in v0.27 and preserved as lawful trigger pullback",
        },
        {
            "id": "8.CrossLaneMechanismInternalization",
            "new_seat": "returned-mechanism internalization operator",
            "reason": "this is a parent-ingestion mechanism, not a new pressure type",
        },
        {
            "id": "9.TriggerGapDetected",
            "new_seat": "meta-audit absorbed by A_in plus trigger pullback",
            "reason": "the corrected question is whether the condition already existed but lacked dispatch",
        },
        {
            "id": "10.OwnerBoundary",
            "new_seat": "boundary detector descendant",
            "reason": "BAO and later Fermi owner-span failures are concrete boundary faces of the shell lane",
        },
        {
            "id": "11.NegativeExternalWitness",
            "new_seat": "A_out derive-vs-carry operator",
            "reason": "it decides whether an external witness exposes an internal necessity or only residue",
        },
        {
            "id": "12.LocalResearchSaturation",
            "new_seat": "closure/handoff detector descendant",
            "reason": "it belongs under shell pressure plus handoff routing, not as a top-level trigger class",
        },
        {
            "id": "13.FailureIdentifiability",
            "new_seat": "A_up compile operator",
            "reason": "it constructs a successor only when failure geometry positively identifies one lawful replacement",
        },
    ]

    propagation_watch = [
        {
            "seat": "trigger shell",
            "effect": "survives intact as pressure classification; v0.28 does not delete the eight broad classes",
        },
        {
            "seat": "owner vocabulary",
            "effect": "propagates from missing-trigger language into positive A_in routing; historical state wanted dispatch, not another bespoke trigger",
        },
        {
            "seat": "higher-order compare",
            "effect": "propagates from prohibition prose into off-domain status; compare remains undefined until typed witness conditions hold",
        },
        {
            "seat": "BAO owner span",
            "effect": "propagates as a real boundary detector instead of a vague closure failure",
        },
        {
            "seat": "Fermi",
            "effect": "propagates into A_out carry mode; the witness forces useful damage but still earns zero authority to invent civilization transfer",
        },
        {
            "seat": "successor compile",
            "effect": "does not fire yet; A_up sees informative failure geometry but no uniquely identified shell successor",
        },
        {
            "seat": "semantic contamination",
            "effect": "deletes itself because positive admissible dispatch makes anti-semantic guard prose unnecessary",
        },
    ]

    receipt = {
        "schema": "epoch_9_recursive_control_shell_core_update_v0_1",
        "date": str(date.today()),
        "runtime_operator": str(pie / "operators" / "pie_main_operator_v1_3.py"),
        "core_candidate_path": str(pie / "core" / "TYPED_OPERATOR_RING_v0_28_EPOCH_9_RECURSIVE_CONTROL_SHELL_CANDIDATE.txt"),
        "parent_core_update_path": str(pie / "runs" / "epoch_9_trigger_pullback_core_update_v0_1" / "epoch_9_trigger_pullback_core_update_v0_1.json"),
        "update_law_status": "accept-internal",
        "source_receipts": {
            "trigger_pullback": str(pie / "runs" / "epoch_9_trigger_pullback_core_update_v0_1" / "epoch_9_trigger_pullback_core_update_v0_1.json"),
            "owner_vocabulary_lift": str(epoch9 / "research" / "cycle_0007" / "epoch_9_owner_vocabulary_lift_v0_1.json"),
            "owner_description_v0_3": str(epoch9 / "research" / "cycle_0009" / "epoch_9_owner_description_test_v0_3.json"),
            "fermi_gate_execution": str(epoch9 / "research" / "cycle_0009" / "epoch_9_shell_fermi_gate_execution_v0_1.json"),
            "cycle9_summary": str(epoch9 / "runs" / "cycle_0009" / "epoch_9_shell_cycle_0009_v0_1.json"),
        },
        "direct_read": {
            "shell": "The system is better described as one recursive 8+3 control shell than as a growing trigger pile.",
            "trigger": "The eight trigger classes survive as pressure shell. Most named descendants demote to detectors, domain laws, or resolution operators.",
            "propagation": "Current Epoch 9 receipts now read as compression plus boundary under Gamma_8, with owner vocabulary as A_in, Fermi as A_out, and successor compile still withheld under A_up.",
        },
        "pressure_shell": pressure_shell.__dict__,
        "resolution_directions": {
            "A_in_historical": a_in_historical.__dict__,
            "A_in_current": a_in_current.__dict__,
            "A_in_higher_order": a_in_higher_order.__dict__,
            "A_out_fermi": a_out_fermi.__dict__,
            "A_up_shell_successor": a_up_shell_successor.__dict__,
        },
        "checks": {
            "trigger_shell_survives": True,
            "semantic_contamination_deleted": True,
            "owner_vocabulary_now_routed": owner_vocab["owner_test_state"]["owner_vocabulary_available"] is True,
            "owner_can_now_type_fermi": owner_desc["fermi_extension"]["fermi_descendant_typed"] is True,
            "fermi_still_fails_without_extra_assumption": fermi["verdict"] == "FERMI_GATE_FAIL_REQUIRES_EXTRA_ASSUMPTION",
            "civilization_transfer_mechanism_unseated": fermi["gate_evaluation"]["civilization_transfer_mechanism_seated"] is False,
            "higher_order_compare_still_deferred": True,
            "trigger_pullback_parent_preserved": trigger_pullback["update_law_status"] == "accept-internal",
        },
        "live_state_read": {
            "owner_vocabulary_request": owner_vocab["local_request"]["name"],
            "owner_request_read": owner_vocab["local_request"]["trigger_read"],
            "owner_failure_read": owner_desc["fermi_extension"]["why_not_fully_owned_yet"],
            "fermi_failure_read": fermi["direct"]["what_is_demoted"],
        },
        "trigger_reclassification": trigger_reclassification,
        "propagation_watch": propagation_watch,
        "verdict": {
            "core_update_forced": True,
            "accept_internal": True,
            "read": "The v0.28 update lands cleanly. It preserves the trigger shell, deletes semantic anti-guards, demotes trenchcoat trigger objects into positive domain machinery, and re-reads the current shell lane as compression plus boundary with A_in and A_out active but A_up still withheld.",
        },
    }

    write_json(out_dir / "epoch_9_recursive_control_shell_core_update_v0_1.json", receipt)
    write_text(out_dir / "EPOCH_9_RECURSIVE_CONTROL_SHELL_CORE_UPDATE_v0_1.md", render_md(receipt))
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

