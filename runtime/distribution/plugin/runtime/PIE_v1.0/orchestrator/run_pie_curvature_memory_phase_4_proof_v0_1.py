from __future__ import annotations
import json
import run_pie_curvature_memory_v0_1 as MEMORY
PROOF_STATE_PATH = MEMORY.RUN_DIR / "state" / "curvature_memory_phase_4_proof_state_v0_1.json"
SOURCE_TURN_PATH = MEMORY.RECEIPTS_DIR / "phase_4_source_turn_v0_1.json"
BASELINE_READ_PATH = MEMORY.RECEIPTS_DIR / "phase_4_baseline_read_v0_1.json"
WRITE_PATH = MEMORY.RECEIPTS_DIR / "phase_4_write_v0_1.json"
LATER_READ_PATH = MEMORY.RECEIPTS_DIR / "phase_4_later_read_v0_1.json"
ABLATION_PATH = MEMORY.RECEIPTS_DIR / "phase_4_ablation_v0_1.json"
ABLATION_READ_PATH = MEMORY.RECEIPTS_DIR / "phase_4_ablation_read_v0_1.json"
RESTORE_PATH = MEMORY.RECEIPTS_DIR / "phase_4_restore_v0_1.json"
RESTORE_READ_PATH = MEMORY.RECEIPTS_DIR / "phase_4_restore_read_v0_1.json"
def proof_inputs():
    session = {
        "turn_count": 4,
        "obstruction_counts": {"missing_separator": 2},
    }
    loop_payload = {
        "passes": ["expand", "select", "project", "close"],
        "final_theory_cycle": {
            "field_equation": {"read": "proof field seated"},
            "dynamics": {"read": "proof dynamics seated"},
            "project": {"read": "proof project seated"},
            "close": {"read": "proof close seated"},
        },
        "final_harness_receipt": {
            "governor_stage": "ACTIVE_FOLLOW_ON_OPEN",
            "failure_reintegrate_receipt": {
                "primary_obstruction": "missing_separator",
                "next_action_class": "operator_derivation",
            },
        },
        "final_actuation_receipt": {
            "routed_surface": "Compare",
            "execution": {
                "separator_role": "partition surviving classes",
                "closure": "proof_admitted_route_v0_1",
                # separator_generation_kernel is seated as P|_{Y=separator}; the fixture no
                # longer claims otherwise. The key is kept so the payload keeps a real
                # receipt's shape, and it does not enter the verdict, which gates only on
                # changed_selection, ablation_removed, restore_recovered, provenance_admitted.
                "unseated_fields": [],
            },
        },
        "actuation_receipts": [
            {"execution": {"closure": "proof_admitted_route_v0_1"}},
        ],
        "stop_reason": "pressure_open",
    }
    triad_focus = {"phase": "A3"}
    actions = [{"separator_role": "partition surviving classes"}]
    carrier = {
        "law_id": "proof_rank_interface_ring_v0_1",
        "residue_ledger": ["rho_proof_carried"],
    }
    aperture = {"schema": "pie_aperture_state_v0_1"}
    epoch_13_payload = {"update_proposal": ""}
    return session, loop_payload, triad_focus, actions, carrier, aperture, epoch_13_payload
def route_of(read_receipt):
    return (read_receipt.get("bounded_pull") or {}).get("would_bias_route")
def active_ids(read_receipt):
    return list(read_receipt.get("active_memory_ids") or [])
def main():
    state = MEMORY.load_state()
    session, loop_payload, triad_focus, actions, carrier, aperture, epoch_13_payload = proof_inputs()
    source_turn = {
        "schema": "pie_curvature_memory_phase_4_source_turn_v0_1",
        "generated_at": MEMORY.iso(),
        "kind": "executed_receipt_proof_source",
        "session": session,
        "loop_payload": loop_payload,
        "triad_focus": triad_focus,
        "actions": actions,
        "carrier": carrier,
        "aperture": aperture,
        "epoch_13": epoch_13_payload,
    }
    MEMORY.write_json(SOURCE_TURN_PATH, source_turn)
    cue = MEMORY.build_cue(
        "phase4_causal_turn",
        session,
        loop_payload,
        triad_focus,
        actions,
        carrier,
        aperture,
        epoch_13_payload,
        SOURCE_TURN_PATH,
    )
    baseline_read = MEMORY.build_read_receipt(
        state,
        cue,
        BASELINE_READ_PATH,
        readable_statuses=MEMORY.default_readable_statuses(),
        apply_pull=False,
        read_mode="phase_4_baseline",
        proof_label="phase_4_baseline",
    )
    MEMORY.write_json(BASELINE_READ_PATH, baseline_read)
    proposal = MEMORY.propose_write(state, cue, baseline_read, session, loop_payload, epoch_13_payload, SOURCE_TURN_PATH)
    post_write_state, write_receipt = MEMORY.admit_write(state, proposal, WRITE_PATH, persist=False)
    later_read = MEMORY.build_read_receipt(
        post_write_state,
        cue,
        LATER_READ_PATH,
        readable_statuses=MEMORY.proof_readable_statuses(),
        apply_pull=True,
        read_mode="phase_4_active_pull",
        proof_label="phase_4_after_write",
    )
    MEMORY.write_json(LATER_READ_PATH, later_read)
    child_id = (proposal.get("affected_memory_ids") or [None])[0]
    ablated_state, _ablation_receipt = MEMORY.ablate_memory(
        post_write_state,
        child_id,
        "phase_4_causal_memory_proof",
        ABLATION_PATH,
        persist=False,
    )
    ablated_read = MEMORY.build_read_receipt(
        ablated_state,
        cue,
        ABLATION_READ_PATH,
        readable_statuses=MEMORY.proof_readable_statuses(),
        apply_pull=True,
        read_mode="phase_4_after_ablation",
        proof_label="phase_4_after_ablation",
    )
    MEMORY.write_json(ABLATION_READ_PATH, ablated_read)
    restored_state, _restore_receipt = MEMORY.restore_memory(
        ablated_state,
        child_id,
        "phase_4_causal_memory_proof",
        RESTORE_PATH,
        persist=False,
    )
    restored_read = MEMORY.build_read_receipt(
        restored_state,
        cue,
        RESTORE_READ_PATH,
        readable_statuses=MEMORY.proof_readable_statuses(),
        apply_pull=True,
        read_mode="phase_4_after_restore",
        proof_label="phase_4_after_restore",
    )
    MEMORY.write_json(RESTORE_READ_PATH, restored_read)
    MEMORY.write_json(PROOF_STATE_PATH, restored_state)
    baseline_route = route_of(baseline_read)
    later_route = route_of(later_read)
    ablated_route = route_of(ablated_read)
    restored_route = route_of(restored_read)
    changed_selection = baseline_route != later_route and later_route == "operator_derivation"
    ablation_removed = ablated_route != later_route and child_id not in active_ids(ablated_read)
    restore_recovered = restored_route == later_route and active_ids(restored_read) == active_ids(later_read)
    provenance_admitted = write_receipt.get("admission") == "ADMITTED"
    verdict = "CURVATURE_MEMORY_PHASE_4_CAUSAL_PROOF_PASS" if all([
        changed_selection,
        ablation_removed,
        restore_recovered,
        provenance_admitted,
    ]) else "CURVATURE_MEMORY_PHASE_4_CAUSAL_PROOF_FAIL"
    receipt = {
        "schema": "pie_curvature_memory_phase_4_causal_proof_v0_1",
        "generated_at": MEMORY.iso(),
        "turn_id": cue.get("turn_id"),
        "baseline_route": baseline_route,
        "later_route": later_route,
        "ablated_route": ablated_route,
        "restored_route": restored_route,
        "implicated_memory_id": child_id,
        "causal_chain": {
            "write": str(WRITE_PATH),
            "later_changed_selection": str(LATER_READ_PATH),
            "ablation": str(ABLATION_PATH),
            "restore": str(RESTORE_PATH),
        },
        "checks": {
            "provenance_admitted": provenance_admitted,
            "changed_selection": changed_selection,
            "ablation_removed": ablation_removed,
            "restore_recovered": restore_recovered,
        },
        "baseline_read_path": str(BASELINE_READ_PATH),
        "later_read_path": str(LATER_READ_PATH),
        "ablation_read_path": str(ABLATION_READ_PATH),
        "restore_read_path": str(RESTORE_READ_PATH),
        "source_turn_path": str(SOURCE_TURN_PATH),
        "proof_state_path": str(PROOF_STATE_PATH),
        "direct_read": (
            f"baseline route {baseline_route or 'none'} -> later route {later_route or 'none'}; "
            f"ablation drops to {ablated_route or 'none'}; restore returns {restored_route or 'none'}"
        ),
        "intuitive_read": "a provenance-admitted write bends the same cue, ablation removes the bend, and restore brings it back",
        "verdict": verdict,
    }
    MEMORY.write_json(MEMORY.PHASE4_RECEIPT_PATH, receipt)
    MEMORY.write_json(MEMORY.PHASE4_EXPORT_PATH, {
        "schema": "epoch_13_curvature_memory_causal_proof_export_v0_1",
        "generated_at": MEMORY.iso(),
        "proof_receipt_path": str(MEMORY.PHASE4_RECEIPT_PATH),
        "verdict": verdict,
        "direct_read": receipt["direct_read"],
        "intuitive_read": receipt["intuitive_read"],
    })
    print(json.dumps(receipt, indent=2, ensure_ascii=False))
if __name__ == "__main__":
    main()
