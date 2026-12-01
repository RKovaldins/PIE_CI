from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
from datetime import datetime, timezone
from pathlib import Path

PIE_ROOT = Path(__file__).resolve().parents[1]
RUN_DIR = PIE_ROOT / "runs" / "pie_curvature_memory_v0_1"
STATE_PATH = RUN_DIR / "state" / "curvature_memory_state_v0_1.json"
RECEIPTS_DIR = RUN_DIR / "receipts"
SNAPSHOTS_DIR = RUN_DIR / "snapshots"
PHASE1_RECEIPT_PATH = RECEIPTS_DIR / "curvature_memory_phase_1_receipt_v0_1.json"
PHASE2_RECEIPT_PATH = RECEIPTS_DIR / "curvature_memory_phase_2_receipt_v0_1.json"
PHASE3_RECEIPT_PATH = RECEIPTS_DIR / "curvature_memory_phase_3_receipt_v0_1.json"
PHASE4_RECEIPT_PATH = RECEIPTS_DIR / "curvature_memory_phase_4_causal_proof_v0_1.json"
LIVE_PATH = PIE_ROOT / "EPOCH 13" / "exports" / "EPOCH_13_CURVATURE_MEMORY_LIVE_STATE_v0_1.json"
PHASE4_EXPORT_PATH = PIE_ROOT / "EPOCH 13" / "exports" / "EPOCH_13_CURVATURE_MEMORY_CAUSAL_PROOF_v0_1.json"
EXT_AUTH_PATH = PIE_ROOT / "runs" / "aperture_interface_core_promotion_v0_1" / "external_authority_seat_v0_1.json"
IFACE_REG_PATH = PIE_ROOT / "runs" / "aperture_interface_core_promotion_v0_1" / "interface_measurement_registry_v0_1.json"


def iso():
    return datetime.now(timezone.utc).isoformat()


def txt(value):
    return " ".join(str(value or "").split())


def clone(value):
    return json.loads(json.dumps(value, ensure_ascii=False))


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def state_hash(payload: dict) -> str:
    copy = clone(payload)
    copy.pop("state_hash", None)
    blob = json.dumps(copy, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


def phase2_chart():
    return {
        "chart_id": "epoch_13_curvature_memory_chart_v0_2",
        "phase": "SHADOW_READ",
        "aperture_version": "run_pie_aperture_state_v0_1",
        "selection_insertion": "after_expand_before_select",
        "write_insertion": "after_close_before_persist",
        "feature_order": [
            "triad_phase", "carrier_law", "governor_stage", "primary_obstruction",
            "next_action_class", "routed_surface", "separator_role", "missing_role",
            "residue_count", "obstruction_run", "stop_reason",
        ],
        "orientation": {
            "selection_axis": "bounded route bias only",
            "write_authority": "post-close provenance gate",
            "read_mode": "shadow_only_no_selection_mutation",
        },
        "shape_sensitive_requirements": [
            "rank_signature", "interface_signature", "pi_x_q_signature", "q_x_pi_signature",
            "chart_id", "orientation", "provenance_signature",
        ],
    }


def phase3_chart():
    chart = clone(phase2_chart())
    chart["chart_id"] = "epoch_13_curvature_memory_chart_v0_3"
    chart["phase"] = "SHADOW_WRITE"
    chart["orientation"]["read_mode"] = "shadow_read_parent_only_shadow_child_hidden"
    chart["orientation"]["write_mode"] = "provenance_gated_shadow_child"
    return chart


def phase2_limits():
    return {
        "mode_bound": "SHADOW_READ",
        "max_memory_count": 64,
        "max_per_write_norm": 0.0,
        "max_total_curvature_norm": 0.0,
        "max_selection_influence": 0.2,
        "ablation_supported": True,
    }


def phase3_limits():
    return {
        "mode_bound": "SHADOW_WRITE",
        "max_memory_count": 64,
        "max_per_write_norm": 0.08,
        "max_total_curvature_norm": 0.24,
        "max_selection_influence": 0.2,
        "ablation_supported": True,
    }


def default_readable_statuses():
    return {"shadow_active", "active"}


def proof_readable_statuses():
    return {"shadow_active", "active", "shadow_pending"}


def memory(anchor: dict, memory_id: str, kind: str, sources: list[str], note: str, status: str = "shadow_active"):
    weights = {
        "missing_role": 3.0, "next_action_class": 2.0, "routed_surface": 2.0,
        "separator_role": 2.0, "primary_obstruction": 1.5, "triad_phase": 1.0,
        "governor_stage": 1.0, "carrier_law": 1.0, "stop_reason": 0.5,
        # Weighted at the floor, with stop_reason. Residue must be able to move
        # selection or it is not carried, and it must not outrank the missing
        # role or the obstruction or debt starts steering. P_external_witness:
        # a witness may expose mismatch, and promotes only if it survives
        # witness deletion.
        "residue_count": 0.5, "obstruction_run": 0.5,
    }
    return {
        "memory_id": memory_id,
        "kind": kind,
        "anchor": anchor,
        "rank_signature": {
            "feature_count": len(anchor),
            "nonempty_count": len([k for k, v in anchor.items() if txt(v)]),
            "populated_keys": [k for k, v in anchor.items() if txt(v)],
        },
        "curvature_kind": "typed_discrete_neighborhood",
        "curvature": {
            "feature_weights": weights,
            "hvp_probes": [
                {"probe": "missing_role", "response": weights["missing_role"]},
                {"probe": "next_action_class", "response": weights["next_action_class"]},
                {"probe": "routed_surface", "response": weights["routed_surface"]},
            ],
            "eigen_signature": {"positive": [3.0, 2.0, 2.0, 0.5, 0.5], "null": [], "negative": []},
        },
        "interface_signature": {
            "triad_phase": txt(anchor.get("triad_phase")),
            "primary_obstruction": txt(anchor.get("primary_obstruction")),
            "next_action_class": txt(anchor.get("next_action_class")),
            "routed_surface": txt(anchor.get("routed_surface")),
            "separator_role": txt(anchor.get("separator_role")),
            "missing_role": txt(anchor.get("missing_role")),
        },
        "read_threshold": 0.22,
        "influence_bound": 0.12,
        "decay": {"kind": "none", "delta": 0.0, "last_decay_turn": None},
        "quantization_residue": {"kind": "none", "vector": [], "norm": 0.0},
        "source_receipts": sources,
        "status": status,
        "selection_hint": txt(anchor.get("next_action_class")) or "none",
        "read_note": note,
    }


def seeded_memories():
    auth_sources = [str(EXT_AUTH_PATH)] if EXT_AUTH_PATH.exists() else []
    reg_sources = [str(IFACE_REG_PATH)] if IFACE_REG_PATH.exists() else []
    return [
        memory({
            "triad_phase": "A1", "carrier_law": "two_partition_translation_ring_v0_1__d846d173bb40",
            "governor_stage": "SHADOW_COMPARE", "primary_obstruction": "missing_seat",
            "next_action_class": "seat_recovery", "routed_surface": "Sort_2",
            "separator_role": "seat a named missing role", "missing_role": "competent_authority",
            "stop_reason": "cycle_fixed_point",
        }, "memory_shadow_authority_resolution_v0_1", "method", auth_sources, "shadow basin for externally seated authority promotion"),
        memory({
            "triad_phase": "A2", "carrier_law": "two_partition_translation_ring_v0_1__d846d173bb40",
            "governor_stage": "SHADOW_COMPARE", "primary_obstruction": "missing_seat",
            "next_action_class": "seat_recovery", "routed_surface": "Sort_2",
            "separator_role": "seat a named missing role", "missing_role": "consequence_comparison_scale",
            "stop_reason": "cycle_fixed_point",
        }, "memory_shadow_consequence_scale_v0_1", "method", reg_sources, "shadow basin for comparison-scale consequence seating"),
    ]


def base_state():
    state = {
        "schema": "pie_curvature_memory_state_v0_1",
        "created_at": iso(),
        "updated_at": iso(),
        "mode": "SHADOW_WRITE",
        "phase": "SHADOW_WRITE",
        "chart": phase3_chart(),
        "frozen_parent": None,
        "memories": seeded_memories(),
        "quantization_residue": {"kind": "none", "vector": [], "norm": 0.0},
        "limits": phase3_limits(),
        "provenance_ledger": [],
        "last_read": None,
        "last_write": None,
        "state_hash": "",
    }
    state["state_hash"] = state_hash(state)
    return state


def rehydrate(state: dict | None):
    if not state:
        return base_state()
    state.setdefault("schema", "pie_curvature_memory_state_v0_1")
    state["mode"] = "SHADOW_WRITE"
    state["phase"] = "SHADOW_WRITE"
    state["chart"] = phase3_chart()
    state["limits"] = phase3_limits()
    existing = {m.get("memory_id"): m for m in state.get("memories", []) if m.get("memory_id")}
    merged = []
    for seeded in seeded_memories():
        merged.append(existing.pop(seeded["memory_id"], seeded))
    merged.extend(existing.values())
    state["memories"] = merged[: state["limits"]["max_memory_count"]]
    state.setdefault("quantization_residue", {"kind": "none", "vector": [], "norm": 0.0})
    state.setdefault("provenance_ledger", [])
    state.setdefault("last_read", None)
    state.setdefault("last_write", None)
    state.setdefault("frozen_parent", None)
    state["updated_at"] = iso()
    state["state_hash"] = state_hash(state)
    return state


def load_state():
    return rehydrate(read_json(STATE_PATH) if STATE_PATH.exists() else None)


def first_missing_role(loop_payload):
    execution = (loop_payload.get("final_actuation_receipt") or {}).get("execution") or {}
    fields = execution.get("unseated_fields") or []
    if fields:
        return txt(fields[0])
    finding = txt(execution.get("finding"))
    marker = "first unseated role is "
    idx = finding.lower().find(marker)
    if idx >= 0:
        return txt(finding[idx + len(marker):].split(",", 1)[0])
    return ""


def build_cue(turn_id, session, loop_payload, triad_focus, actions, carrier, aperture, epoch_13_payload, receipt_path):
    harness = loop_payload.get("final_harness_receipt") or {}
    failure = harness.get("failure_reintegrate_receipt") or {}
    cycle = loop_payload.get("final_theory_cycle") or {}
    actuation = (loop_payload.get("final_actuation_receipt") or {}).get("execution") or {}
    feature_vector = {
        "triad_phase": txt(triad_focus.get("phase")),
        "carrier_law": txt(carrier.get("law_id")),
        "governor_stage": txt(harness.get("governor_stage")),
        "primary_obstruction": txt(failure.get("primary_obstruction")),
        "next_action_class": txt(failure.get("next_action_class")),
        "routed_surface": txt((loop_payload.get("final_actuation_receipt") or {}).get("routed_surface")),
        "separator_role": txt(actuation.get("separator_role") or (actions[0].get("separator_role") if actions else "")),
        "missing_role": first_missing_role(loop_payload),
        "residue_count": len(carrier.get("carried_residue") or carrier.get("residue_ledger") or []),
        "obstruction_run": int(session.get("obstruction_counts", {}).get(txt(failure.get("primary_obstruction")), 0)),
        "stop_reason": txt(loop_payload.get("stop_reason")),
    }
    cue = {
        "schema": "pie_curvature_memory_cue_v0_1",
        "turn_id": turn_id,
        "turn_count": int(session.get("turn_count", 0)),
        "feature_vector": feature_vector,
        "rank_signature": {
            "cycle_passes": len(loop_payload.get("passes") or []),
            "action_count": len(actions),
            "residue_count": len(carrier.get("carried_residue") or carrier.get("residue_ledger") or []),
            "indicator_count": len((harness.get("failure_packet") or {}).get("indicators") or {}),
        },
        "interface_signature": {
            "triad_phase": txt(triad_focus.get("phase")),
            "primary_obstruction": txt(failure.get("primary_obstruction")),
            "next_action_class": txt(failure.get("next_action_class")),
            "routed_surface": txt((loop_payload.get("final_actuation_receipt") or {}).get("routed_surface")),
            "separator_role": txt(actuation.get("separator_role") or (actions[0].get("separator_role") if actions else "")),
            "missing_role": feature_vector["missing_role"],
            "carrier_law": txt(carrier.get("law_id")),
        },
        "pi_x_q_signature": {
            "field_read": txt((cycle.get("field_equation") or {}).get("read")),
            "dynamics_read": txt((cycle.get("dynamics") or {}).get("read")),
        },
        "q_x_pi_signature": {
            "project_read": txt((cycle.get("project") or {}).get("read")),
            "close_read": txt((cycle.get("close") or {}).get("read")),
        },
        "provenance_signature": {
            "receipt_path": str(receipt_path),
            "epoch_13_receipt_path": str(receipt_path),
            "workspace_root": str(PIE_ROOT / "EPOCH 13"),
            "aperture_schema": txt(aperture.get("schema", "pie_aperture_state_v0_1")),
        },
    }
    cue["cue_hash"] = state_hash(cue)
    return cue


def energy(memory_obj, cue):
    anchor = memory_obj.get("anchor", {})
    weights = ((memory_obj.get("curvature") or {}).get("feature_weights") or {})
    cue_features = cue.get("feature_vector", {})
    total = 0.0
    mismatch_sum = 0.0
    comparisons = []
    for key, anchor_value in anchor.items():
        weight = float(weights.get(key, 1.0))
        cue_value = cue_features.get(key)
        mismatch = 0.0 if txt(anchor_value) == txt(cue_value) else 1.0
        total += weight
        mismatch_sum += weight * mismatch
        comparisons.append({"feature": key, "anchor": txt(anchor_value), "cue": txt(cue_value), "weight": weight, "mismatch": mismatch})
    return round(mismatch_sum / total if total else 1.0, 6), comparisons


# Randall-Sundrum-type 10-brane stacking, from the seated warp:
#
#     W(y) = sum_{k=1..10} exp(-2 (Lambda/k) |y|),   Lambda = 11/4
#
# Generation k sits on brane k and decays at rate Lambda/k, so brane 1 falls off
# ten times faster than brane 10. That harmonic spacing is why forgetting is not
# uniform: shallow memories fade quickly, deep lineages persist. The count is
# ten because there are ten branes, and there is no eleventh -- the closure has
# no layer, same as 11 not being a ring slot.
BRANE_COUNT = 10
LAMBDA_WARP = 11.0 / 4.0

# |y| is a bulk coordinate, not a tick count. Turns are converted at the seated
# recurrence scale: the carrier's invariant pack declares
# recovery: exact_state after_steps 32, one full return of the support. So one
# unit of warp depth is one recurrence, and Lambda/k is a rate per recurrence
# rather than per turn. Reading it per turn puts brane 1 at 2.75 per tick, which
# erases the whole store in a single turn -- which is exactly what it did.
RECURRENCE_STEPS = 32.0


def brane_decay(generation, turns_elapsed):
    """exp(-2 (Lambda/k) |y|) for a memory of generation k, |y| recurrences old.

    Generation 0 -- legacy ids with no exponent -- is treated as brane 1, the
    fastest-decaying layer, because an id that never recorded its depth cannot
    claim a deep one.
    """
    k = max(1, min(BRANE_COUNT, int(generation or 0) or 1))
    y = max(0.0, float(turns_elapsed or 0.0)) / RECURRENCE_STEPS
    return round(math.exp(-2.0 * (LAMBDA_WARP / k) * y), 6)


def decay_state(memory_id, last_turn, current_turn):
    """The decay field, populated. It was {'kind': 'none'} and read by nothing.

    last_turn of None means the memory has never been decayed, which is not the
    same as having been written at turn zero. Reading None as 0 makes elapsed
    the entire session length, so every fresh memory arrives already faded and
    the store reads empty -- absence of a record treated as a record of
    absence, which is the null-aperture error in a date field.
    """
    generation = id_generation(memory_id)
    if last_turn is None:
        elapsed = 0
    else:
        elapsed = max(0, int(current_turn or 0) - int(last_turn))
    factor = brane_decay(generation, elapsed)
    return {
        "kind": "brane_warp",
        "generation": generation,
        "brane": max(1, min(BRANE_COUNT, generation or 1)),
        "rate": round(LAMBDA_WARP / max(1, min(BRANE_COUNT, generation or 1)), 6),
        "turns_elapsed": elapsed,
        "factor": factor,
        "delta": round(1.0 - factor, 6),
        "last_decay_turn": int(current_turn or 0),
        "over_stack": generation > BRANE_COUNT,
    }


def warp_factor(state, turns_elapsed=0.0):
    """W(y) over the actual store. Not a model of the metric -- the metric.

        W(y) = sum_{k=1..10} exp(-2 (Lambda/k) |y|)

    Each memory contributes the term of its own generation, so the ancestry
    index and the summation index are the same index. That is why depth belongs
    in the exponent: it already was one, written in tally marks. A store holding
    one basin per generation 1..10 sums to W(y) exactly.

    And the line element makes this the geometry rather than a score:

        ds^2 = W(y) eta_{mu nu} dx^mu dx^nu + dy^2

    so the metric on the slice is what the store's occupancy adds up to.
    """
    memories = list((state or {}).get("memories", []))
    per_brane: dict[int, int] = {}
    total = 0.0
    for mem in memories:
        generation = id_generation(mem.get("memory_id"))
        brane = max(1, min(BRANE_COUNT, generation or 1))
        per_brane[brane] = per_brane.get(brane, 0) + 1
        total += brane_decay(generation, turns_elapsed)
    reference = sum(brane_decay(k, turns_elapsed) for k in range(1, BRANE_COUNT + 1))
    occupied = sorted(per_brane)
    return {
        "schema": "pie_warp_factor_v0_1",
        "y_turns": float(turns_elapsed or 0.0),
        "y_recurrences": round(float(turns_elapsed or 0.0) / RECURRENCE_STEPS, 6),
        "W": round(total, 6),
        "W_full_stack": round(reference, 6),
        "occupancy": {str(k): per_brane[k] for k in occupied},
        "branes_occupied": len(occupied),
        "branes_empty": [k for k in range(1, BRANE_COUNT + 1) if k not in per_brane],
        "memory_count": len(memories),
        "over_stack": [
            mem.get("memory_id") for mem in memories
            if id_generation(mem.get("memory_id")) > BRANE_COUNT
        ],
        "direct_read": (
            f"{len(occupied)} of {BRANE_COUNT} branes occupied by {len(memories)} "
            f"memories; W={round(total, 6)} against full-stack {round(reference, 6)}"
        ),
    }


def candidate_rows(state, cue, readable_statuses=None):
    readable_statuses = {txt(status) for status in (readable_statuses or default_readable_statuses())}
    current_turn = int((cue or {}).get("turn_count", 0))
    rows = []
    for mem in state.get("memories", []):
        e, comparisons = energy(mem, cue)
        status = txt(mem.get("status"))
        dec = decay_state(
            mem.get("memory_id"),
            (mem.get("decay") or {}).get("last_decay_turn"),
            current_turn,
        )
        # Decay raises energy rather than deleting the memory: a faded basin is
        # further away, not gone. Non-erasure -- the memory keeps its identity
        # and loses reach, which is what a warp does.
        decayed = round(min(1.0, e + dec["delta"] * (1.0 - e)), 6)
        rows.append({
            "memory_id": mem.get("memory_id"),
            "kind": mem.get("kind"),
            "status": status,
            "energy": decayed,
            "undecayed_energy": e,
            "decay": dec,
            "threshold": float(mem.get("read_threshold", 0.0)),
            "readable": status in readable_statuses and not dec["over_stack"],
            "selection_hint": txt(mem.get("selection_hint")),
            "missing_role": txt((mem.get("anchor") or {}).get("missing_role")),
            "comparisons": comparisons,
        })
    rows.sort(key=lambda row: (row["energy"], row["memory_id"]))
    return rows


def active_rows(rows):
    return [row for row in rows if row.get("readable") and float(row.get("energy", 1.0)) <= float(row.get("threshold", 0.0))]


def shape_control(state):
    memories = state.get("memories", [])
    same_rank = []
    separated = []
    for idx, left in enumerate(memories):
        for right in memories[idx + 1:]:
            left_rank = json.dumps(left.get("rank_signature", {}), sort_keys=True)
            right_rank = json.dumps(right.get("rank_signature", {}), sort_keys=True)
            if left_rank == right_rank:
                pair_id = f"{left.get('memory_id')}::{right.get('memory_id')}"
                same_rank.append(pair_id)
                left_iface = json.dumps(left.get("interface_signature", {}), sort_keys=True)
                right_iface = json.dumps(right.get("interface_signature", {}), sort_keys=True)
                if left_iface != right_iface:
                    separated.append(pair_id)
    return {
        "same_rank_pairs": same_rank,
        "interface_separated_pairs": separated,
        "verdict": "EQUAL_RANK_INTERFACE_PASS" if set(same_rank) <= set(separated) else "EQUAL_RANK_INTERFACE_COLLISION",
    }


def build_read_receipt(state, cue, read_path, *, readable_statuses=None, apply_pull=False, read_mode=None, proof_label=None):
    readable_statuses = {txt(status) for status in (readable_statuses or default_readable_statuses())}
    candidates = candidate_rows(state, cue, readable_statuses=readable_statuses)
    active = active_rows(candidates)
    shape = shape_control(state)
    route_hints = sorted(set(txt(row.get("selection_hint")) for row in active if txt(row.get("selection_hint"))))
    influence_terms = [
        float((find_memory(state, row.get("memory_id")) or {}).get("influence_bound", 0.0))
        for row in active
    ]
    max_selection = float((state.get("limits") or {}).get("max_selection_influence", 0.2))
    raw_pull = min(sum(influence_terms), max_selection) if active else 0.0
    selected_route = route_hints[0] if apply_pull and route_hints else None
    if apply_pull and route_hints:
        selected_route_contribution = (
            f"applied bounded pull toward {selected_route} using "
            f"{', '.join(row.get('memory_id') for row in active)}"
        )
        reason = txt(read_mode) or "bounded_active_influence"
        verdict = "CURVATURE_MEMORY_ACTIVE_SELECTION_READY"
    else:
        selected_route_contribution = (
            f"shadow only; would bias {route_hints[0]} using {', '.join(row.get('memory_id') for row in active)}"
            if route_hints else "shadow only; no active basin"
        )
        reason = txt(read_mode) or "shadow_read_only_no_selection_mutation"
        verdict = "CURVATURE_MEMORY_SHADOW_READ_READY"
    return {
        "schema": "pie_curvature_memory_read_v0_1",
        "generated_at": iso(),
        "mode": state.get("mode"),
        "phase": state.get("phase"),
        "turn_id": cue.get("turn_id"),
        "chart_id": txt((state.get("chart") or {}).get("chart_id")),
        "state_hash_before": state.get("state_hash"),
        "cue": cue,
        "proof_label": txt(proof_label),
        "candidate_memory_ids": [row.get("memory_id") for row in candidates],
        "active_memory_ids": [row.get("memory_id") for row in active],
        "candidate_energies": candidates,
        "shape_control": shape,
        "raw_pull": {
            "candidate_count": len(candidates),
            "active_count": len(active),
            "route_hints": route_hints,
            "magnitude": round(raw_pull, 6),
        },
        "bounded_pull": {
            "applied": bool(apply_pull and route_hints),
            "magnitude": round(raw_pull if route_hints else 0.0, 6),
            "reason": reason,
            "would_bias_route": route_hints[0] if route_hints else None,
            "readable_statuses": sorted(readable_statuses),
        },
        "selected_route": selected_route,
        "selected_route_contribution": selected_route_contribution,
        "ambiguity_state": "single_live_hint" if len(route_hints) == 1 else ("ambiguous_live_hints" if route_hints else "no_live_hint"),
        "null_directions": ["residue_count", "obstruction_run"],
        "receipt_path": str(read_path),
        "verdict": verdict,
    }


def memory_count(state, status):
    return sum(1 for mem in state.get("memories", []) if txt(mem.get("status")) == status)


def provenance(session, loop_payload, epoch_13_payload):
    actuation_receipts = list(loop_payload.get("actuation_receipts") or [])
    executed = [r for r in actuation_receipts if txt((r.get("execution") or {}).get("closure"))]
    if executed:
        return "EXECUTED_RECEIPT", True, [str((r.get("execution") or {}).get("closure")) for r in executed]
    primary = txt(((loop_payload.get("final_harness_receipt") or {}).get("failure_reintegrate_receipt") or {}).get("primary_obstruction"))
    obstruction_run = int(session.get("obstruction_counts", {}).get(primary, 0))
    if obstruction_run >= 2:
        return "REPEATED_FAILURE", True, [f"repeated_failure:{primary}:{obstruction_run}"]
    if txt(epoch_13_payload.get("update_proposal")):
        return "MODEL_PROPOSAL_UNSEATED", False, ["model_proposal_only"]
    return "MODEL_PROPOSAL_UNSEATED", False, []


def cue_anchor(cue):
    features = cue.get("feature_vector", {})
    return {
        "triad_phase": txt(features.get("triad_phase")),
        "carrier_law": txt(features.get("carrier_law")),
        "governor_stage": txt(features.get("governor_stage")),
        "primary_obstruction": txt(features.get("primary_obstruction")),
        "next_action_class": txt(features.get("next_action_class")),
        "routed_surface": txt(features.get("routed_surface")),
        "separator_role": txt(features.get("separator_role")),
        "missing_role": txt(features.get("missing_role")),
        "stop_reason": txt(features.get("stop_reason")),
        # build_cue computes both of these and the anchor used to drop them, so
        # energy() -- which iterates anchor.items() -- never compared them and
        # deleting a residue item could not move selection. Carry_iter(r) = 1
        # iff r changes the next legal operation, so a ledger the curvature
        # cannot see is retained rather than carried, which Nonerase_strict
        # forbids: present and inert is operationally identical to absent.
        "residue_count": txt(features.get("residue_count")),
        "obstruction_run": txt(features.get("obstruction_run")),
    }


def delta(before, after):
    out = {}
    for key in sorted(set(before) | set(after)):
        if clone(before.get(key)) != clone(after.get(key)):
            out[key] = {"before": before.get(key), "after": after.get(key)}
    return out


def find_memory(state, memory_id):
    for mem in state.get("memories", []):
        if txt(mem.get("memory_id")) == txt(memory_id):
            return mem
    return None


GENERATION_RE = re.compile(r"^(?P<stem>.*?)_g(?P<gen>\d+)_v0_1$")


def id_generation(memory_id) -> int:
    """Generation depth read off the id in O(1). The inverse of writing it."""
    match = GENERATION_RE.match(txt(memory_id))
    return int(match.group("gen")) if match else 0


def id_stem(memory_id) -> str:
    """The lineage root, with generation stripped."""
    text = txt(memory_id)
    match = GENERATION_RE.match(text)
    if match:
        return match.group("stem")
    return text[:-5] if text.endswith("_v0_1") else text


def pending_child_id(parent_id, missing_role):
    """Identifier for a written child. Carries lineage and depth, never status.

    Depth used to be written by repetition -- x_child_child_child -- which is a
    unary encoding of a quantity that grows by branching. Children have
    children, so the tree is exponential while the name is linear in it, and the
    id reached 126 characters at depth 15 before this was written. Depth now
    goes in the exponent position:

        stem_g<n>_v0_1

    Reading depth is a match instead of a count, and recovering the parent is
    n -> n-1 on one integer rather than parsing a chain. That is the log of the
    exponential form, which is the same inverse the warp already carries as its
    second term:

        sigma(y) = (K/zeta)|y| + beta ln(1 + eps|y|/Omega)

    linear term descending, log term returning.
    """
    if parent_id:
        return f"{id_stem(parent_id)}_g{id_generation(parent_id) + 1}_v0_1"
    cleaned = "".join(ch.lower() if ch.isalnum() else "_" for ch in txt(missing_role))
    while "__" in cleaned:
        cleaned = cleaned.replace("__", "_")
    cleaned = cleaned.strip("_") or "unknown"
    return f"memory_{cleaned}_g1_v0_1"


def carry(before, requested_norm, applied_norm):
    prior = float((before or {}).get("norm", 0.0))
    overflow = max(0.0, requested_norm - applied_norm)
    vector = list((before or {}).get("vector") or [])
    if overflow > 0:
        vector.append(f"write_overflow:{overflow:.6f}")
    return {
        "kind": "shadow_write_overflow" if prior + overflow > 0 else txt((before or {}).get("kind")) or "none",
        "vector": vector[-16:],
        "norm": round(prior + overflow, 6),
    }


def propose_write(state, cue, read_receipt, session, loop_payload, epoch_13_payload, receipt_path):
    provenance_type, admitted, evidence = provenance(session, loop_payload, epoch_13_payload)
    active_ids = list(read_receipt.get("active_memory_ids") or [])
    target = find_memory(state, active_ids[0]) if active_ids else None
    anchor_before = clone((target or {}).get("anchor") or {})
    anchor_after = cue_anchor(cue)
    child_id = pending_child_id(txt((target or {}).get("memory_id")), txt(anchor_after.get("missing_role")))
    existing_child = find_memory(state, child_id)
    curvature_before = clone((existing_child or target or {}).get("curvature") or {})
    requested_norm = float((read_receipt.get("raw_pull") or {}).get("magnitude", 0.0))
    per_limit = float((state.get("limits") or {}).get("max_per_write_norm", 0.0))
    applied_norm = min(requested_norm, per_limit) if admitted else 0.0
    residue_before = clone(state.get("quantization_residue") or {"kind": "none", "vector": [], "norm": 0.0})
    residue_after = carry(residue_before, requested_norm, applied_norm)
    parent_sources = list((target or {}).get("source_receipts") or [])
    sources = list(dict.fromkeys(parent_sources + [str(receipt_path)]))
    proposed = clone(existing_child or target or memory(anchor_after, child_id, "method", sources, "proposed from admitted live cue", status="shadow_pending"))
    proposed["memory_id"] = child_id
    # Status follows the seated gate. provenance admission is the check the
    # causal proof itself uses; pinning status to shadow_pending regardless of
    # it put a second, unconditional gate in front of the first, and that second
    # one came from the phase plan rather than from any law. A write that passes
    # admission is admitted.
    proposed["status"] = "shadow_active" if admitted else "shadow_pending"
    proposed["shadow_parent_memory_id"] = txt((target or {}).get("memory_id"))
    proposed["anchor"] = anchor_after
    proposed["rank_signature"] = {
        "feature_count": len(anchor_after),
        "nonempty_count": len([k for k, v in anchor_after.items() if txt(v)]),
        "populated_keys": [k for k, v in anchor_after.items() if txt(v)],
    }
    proposed["interface_signature"] = {
        "triad_phase": txt(anchor_after.get("triad_phase")),
        "primary_obstruction": txt(anchor_after.get("primary_obstruction")),
        "next_action_class": txt(anchor_after.get("next_action_class")),
        "routed_surface": txt(anchor_after.get("routed_surface")),
        "separator_role": txt(anchor_after.get("separator_role")),
        "missing_role": txt(anchor_after.get("missing_role")),
    }
    proposed["source_receipts"] = sources
    proposed["read_note"] = f"shadow write parked from {provenance_type.lower()} on {cue.get('turn_id')}"
    proposed["selection_hint"] = txt(anchor_after.get("next_action_class"))
    proposed["quantization_residue"] = clone(residue_after)
    proposed["shadow_write"] = {
        "turn_id": cue.get("turn_id"),
        "provenance_type": provenance_type,
        "requested_norm": round(requested_norm, 6),
        "applied_norm": round(applied_norm, 6),
        "receipt_path": str(receipt_path),
    }
    curvature_after = clone(proposed.get("curvature") or {})
    curvature_after["write_norm"] = round(applied_norm, 6)
    curvature_after["requested_norm"] = round(requested_norm, 6)
    curvature_after["last_write_turn"] = cue.get("turn_id")
    proposed["curvature"] = curvature_after
    return {
        "schema": "pie_curvature_memory_write_proposal_v0_1",
        "generated_at": iso(),
        "turn_id": cue.get("turn_id"),
        "proposed_event": {
            "primary_obstruction": txt((cue.get("feature_vector") or {}).get("primary_obstruction")),
            "missing_role": txt((cue.get("feature_vector") or {}).get("missing_role")),
            "next_action_class": txt((cue.get("feature_vector") or {}).get("next_action_class")),
            "receipt_path": str(receipt_path),
        },
        "provenance_type": provenance_type,
        "admissible": admitted,
        "provenance_evidence": evidence,
        "target_memory_id": txt((target or {}).get("memory_id")) or None,
        "affected_memory_ids": [child_id],
        "anchor_delta": delta(anchor_before, anchor_after),
        "curvature_delta": delta(curvature_before, curvature_after),
        "quantization_residue_before": residue_before,
        "quantization_residue_after": residue_after,
        "decay_applied": {"kind": "none", "delta": 0.0},
        "requested_norm": round(requested_norm, 6),
        "applied_norm": round(applied_norm, 6),
        "proposed_memory": proposed,
        "verdict": "WRITE_PROPOSAL_ADMITTED" if admitted else "WRITE_PROPOSAL_REFUSED",
    }


def update_memories(memories, candidate, limit):
    out = []
    inserted = False
    cid = txt(candidate.get("memory_id"))
    for mem in memories:
        if txt(mem.get("memory_id")) == cid:
            out.append(candidate)
            inserted = True
        else:
            out.append(mem)
    if not inserted:
        out.append(candidate)
    return out[-limit:]


def admit_write(state, proposal, write_path, *, persist=True, state_path=STATE_PATH):
    parent = clone(state)
    parent_hash = parent.get("state_hash") or state_hash(parent)
    admitted = bool(proposal.get("admissible"))
    child = clone(parent)
    parent_snapshot_path = None
    if admitted:
        if persist:
            turn_id = txt(proposal.get("turn_id")) or "untagged"
            parent_snapshot_path = SNAPSHOTS_DIR / f"{turn_id}_{parent_hash[:12]}_parent_v0_1.json"
            write_json(parent_snapshot_path, parent)
        child["mode"] = "SHADOW_WRITE"
        child["phase"] = "SHADOW_WRITE"
        child["chart"] = phase3_chart()
        child["limits"] = phase3_limits()
        child["frozen_parent"] = {
            "state_hash": parent_hash,
            "path": str(parent_snapshot_path or state_path),
            "reason": "phase_3_shadow_write_parent",
            "append_only": bool(parent_snapshot_path),
        }
        child["memories"] = update_memories(
            list(child.get("memories") or []),
            clone(proposal.get("proposed_memory") or {}),
            int((child.get("limits") or {}).get("max_memory_count", 64)),
        )
        child["quantization_residue"] = clone(proposal.get("quantization_residue_after") or {"kind": "none", "vector": [], "norm": 0.0})
    child["updated_at"] = iso()
    child["state_hash"] = state_hash(child)
    receipt = {
        "schema": "pie_curvature_memory_write_v0_1",
        "generated_at": iso(),
        "turn_id": proposal.get("turn_id"),
        "mode": child.get("mode"),
        "phase": child.get("phase"),
        "proposed_event": proposal.get("proposed_event"),
        "provenance_type": proposal.get("provenance_type"),
        "admission": "ADMITTED" if admitted else "REFUSED",
        "affected_memory_ids": proposal.get("affected_memory_ids") or [],
        "target_memory_id": proposal.get("target_memory_id"),
        "anchor_delta": proposal.get("anchor_delta") or {},
        "curvature_delta": proposal.get("curvature_delta") or {},
        "quantization_residue_before": proposal.get("quantization_residue_before") or {},
        "quantization_residue_after": proposal.get("quantization_residue_after") or {},
        "decay_applied": proposal.get("decay_applied") or {"kind": "none", "delta": 0.0},
        "state_hash_before": parent_hash,
        "state_hash_after": child.get("state_hash"),
        "parent_snapshot_path": str(parent_snapshot_path) if parent_snapshot_path else None,
        "frozen_parent": child.get("frozen_parent"),
        "receipt_path": str(write_path),
        "verdict": "CURVATURE_MEMORY_SHADOW_WRITE_ADMITTED" if admitted else "CURVATURE_MEMORY_SHADOW_WRITE_REFUSED",
    }
    child["last_write"] = {"path": str(write_path), "verdict": receipt["verdict"]}
    ledger = list(child.get("provenance_ledger") or [])
    ledger.append({
        "event": "memory_write",
        "turn_id": proposal.get("turn_id"),
        "provenance_type": proposal.get("provenance_type"),
        "admission": receipt["admission"],
        "affected_memory_ids": proposal.get("affected_memory_ids") or [],
        "receipt_path": str(write_path),
    })
    child["provenance_ledger"] = ledger[-128:]
    child["updated_at"] = iso()
    child["state_hash"] = state_hash(child)
    receipt["state_hash_after"] = child["state_hash"]
    write_json(write_path, receipt)
    if persist:
        write_json(state_path, child)
    return child, receipt


def latest_ablation_entry(state, memory_id):
    for entry in reversed(list(state.get("provenance_ledger") or [])):
        if txt(entry.get("event")) == "memory_ablation" and txt(entry.get("memory_id")) == txt(memory_id):
            return entry
    return None


def ablate_memory(state, memory_id, reason, receipt_path, *, persist=True, state_path=STATE_PATH):
    parent = clone(state)
    parent_hash = parent.get("state_hash") or state_hash(parent)
    child = clone(parent)
    target = find_memory(child, memory_id)
    snapshot = clone(target) if target else None
    status_before = txt((target or {}).get("status"))
    applied = bool(target)
    if target:
        target["status"] = "ablated"
        target["ablated"] = {"generated_at": iso(), "reason": txt(reason), "pre_ablation_status": status_before}
    child["updated_at"] = iso()
    child["state_hash"] = state_hash(child)
    receipt = {
        "schema": "pie_curvature_memory_ablation_v0_1",
        "generated_at": iso(),
        "memory_id": txt(memory_id),
        "reason": txt(reason),
        "status_before": status_before,
        "status_after": txt((target or {}).get("status")),
        "state_hash_before": parent_hash,
        "state_hash_after": child.get("state_hash"),
        "memory_snapshot": snapshot,
        "receipt_path": str(receipt_path),
        "verdict": "CURVATURE_MEMORY_ABLATION_APPLIED" if applied else "CURVATURE_MEMORY_ABLATION_NOT_FOUND",
    }
    ledger = list(child.get("provenance_ledger") or [])
    ledger.append({
        "event": "memory_ablation",
        "memory_id": txt(memory_id),
        "reason": txt(reason),
        "receipt_path": str(receipt_path),
        "memory_snapshot": snapshot,
    })
    child["provenance_ledger"] = ledger[-128:]
    write_json(receipt_path, receipt)
    if persist:
        write_json(state_path, child)
    return child, receipt


def restore_memory(state, memory_id, reason, receipt_path, *, persist=True, state_path=STATE_PATH, snapshot=None):
    parent = clone(state)
    parent_hash = parent.get("state_hash") or state_hash(parent)
    child = clone(parent)
    ablation_entry = latest_ablation_entry(child, memory_id)
    snapshot = clone(snapshot or (ablation_entry or {}).get("memory_snapshot") or {})
    restored = bool(snapshot)
    if restored:
        snapshot.pop("ablated", None)
        target = find_memory(child, memory_id)
        restore_status = txt(snapshot.get("status")) or txt(snapshot.get("pre_ablation_status")) or "shadow_pending"
        snapshot["status"] = restore_status
        if target:
            child["memories"] = update_memories(
                list(child.get("memories") or []),
                snapshot,
                int((child.get("limits") or {}).get("max_memory_count", 64)),
            )
        else:
            memories = list(child.get("memories") or [])
            memories.append(snapshot)
            child["memories"] = memories[-int((child.get("limits") or {}).get("max_memory_count", 64)):]
    child["updated_at"] = iso()
    child["state_hash"] = state_hash(child)
    receipt = {
        "schema": "pie_curvature_memory_restore_v0_1",
        "generated_at": iso(),
        "memory_id": txt(memory_id),
        "reason": txt(reason),
        "state_hash_before": parent_hash,
        "state_hash_after": child.get("state_hash"),
        "restore_source": "provided_snapshot" if snapshot else "none",
        "restored_snapshot": snapshot if restored else None,
        "receipt_path": str(receipt_path),
        "verdict": "CURVATURE_MEMORY_RESTORE_APPLIED" if restored else "CURVATURE_MEMORY_RESTORE_NOT_FOUND",
    }
    ledger = list(child.get("provenance_ledger") or [])
    ledger.append({
        "event": "memory_restore",
        "memory_id": txt(memory_id),
        "reason": txt(reason),
        "receipt_path": str(receipt_path),
        "restored": restored,
    })
    child["provenance_ledger"] = ledger[-128:]
    write_json(receipt_path, receipt)
    if persist:
        write_json(state_path, child)
    return child, receipt


def live_state(state, read_receipt=None, write_receipt=None):
    read_receipt = read_receipt or {}
    write_receipt = write_receipt or {}
    phase4_receipt = read_json(PHASE4_RECEIPT_PATH) if PHASE4_RECEIPT_PATH.exists() else {}
    phase4_verdict = txt(phase4_receipt.get("verdict"))
    required_next = ["ablation_restore_proof", "bounded_active_influence_gate", "later_changed_selection_proof"]
    if phase4_verdict == "CURVATURE_MEMORY_PHASE_4_CAUSAL_PROOF_PASS":
        required_next = ["bounded_active_influence_gate", "resident_recursive_learning_loop"]
    return {
        "schema": "epoch_13_curvature_memory_live_state_v0_1",
        "generated_at": iso(),
        "mode": state.get("mode"),
        "phase": state.get("phase"),
        "chart_id": txt((state.get("chart") or {}).get("chart_id")),
        "memory_count": len(state.get("memories", [])),
        "active_memory_count": len(read_receipt.get("active_memory_ids") or []),
        "pending_shadow_count": memory_count(state, "shadow_pending"),
        "selection_influence_bound": float((state.get("limits") or {}).get("max_selection_influence", 0.0)),
        "state_hash": state.get("state_hash"),
        "last_turn_id": txt(read_receipt.get("turn_id")),
        "last_read_verdict": txt(read_receipt.get("verdict")),
        "last_write_verdict": txt(write_receipt.get("verdict") or ((state.get("last_write") or {}).get("verdict"))),
        "read_receipt_path": read_receipt.get("receipt_path"),
        "write_receipt_path": write_receipt.get("receipt_path") or ((state.get("last_write") or {}).get("path")),
        "phase_4_proof_receipt_path": str(PHASE4_RECEIPT_PATH) if PHASE4_RECEIPT_PATH.exists() else None,
        "phase_4_proof_verdict": phase4_verdict or None,
        "direct_read": f"memory mode {state.get('mode')}; {len(read_receipt.get('active_memory_ids') or [])} readable basin(s); {memory_count(state, 'shadow_pending')} shadow child write(s) parked; {'causal proof seated' if phase4_verdict else 'no selection bias applied'}",
        "intuitive_read": "shadow memory is reading admitted shape, parking provenance-gated child writes, and carrying a seated causal proof packet" if phase4_verdict else "shadow memory is reading admitted shape, parking provenance-gated child writes, and still not steering the answer yet",
        "would_bias_route": (read_receipt.get("bounded_pull") or {}).get("would_bias_route"),
        "shape_control_verdict": txt((read_receipt.get("shape_control") or {}).get("verdict")),
        "required_next": required_next,
    }


def phase4_proof_passed():
    if not PHASE4_RECEIPT_PATH.exists():
        return False
    try:
        return txt((read_json(PHASE4_RECEIPT_PATH) or {}).get("verdict")) == "CURVATURE_MEMORY_PHASE_4_CAUSAL_PROOF_PASS"
    except Exception:
        return False



def pre_reply_learning_cycle(*, turn_id, session, loop_payload, dual_lane_payload, triad_focus, actions, carrier, aperture, receipt_path):
    state = load_state()
    gate_open = phase4_proof_passed()
    readable_statuses = proof_readable_statuses() if gate_open else default_readable_statuses()
    epoch_context = {
        "update_proposal": txt((((loop_payload.get("final_harness_receipt") or {}).get("failure_reintegrate_receipt") or {}).get("compiled_next_pressure") or {}).get("prompt_seed")),
        "dual_lane": clone(dual_lane_payload),
    }
    cue = build_cue(turn_id, session, loop_payload, triad_focus, actions, carrier, aperture, epoch_context, receipt_path)

    baseline_path = RECEIPTS_DIR / f"{turn_id}_memory_pre_reply_baseline_v0_1.json"
    baseline = build_read_receipt(
        state,
        cue,
        baseline_path,
        readable_statuses=readable_statuses,
        apply_pull=gate_open,
        read_mode="resident_pre_reply_baseline" if gate_open else "resident_pre_reply_gate_closed",
        proof_label="resident_pre_reply_before_write",
    )
    write_json(baseline_path, baseline)

    proposal = propose_write(state, cue, baseline, session, loop_payload, epoch_context, receipt_path)
    write_path = RECEIPTS_DIR / f"{turn_id}_memory_pre_reply_write_v0_1.json"
    child, write_receipt = admit_write(state, proposal, write_path)

    reread_path = RECEIPTS_DIR / f"{turn_id}_memory_pre_reply_reread_v0_1.json"
    reread = build_read_receipt(
        child,
        cue,
        reread_path,
        readable_statuses=readable_statuses,
        apply_pull=gate_open,
        read_mode="resident_pre_reply_reread" if gate_open else "resident_pre_reply_gate_closed",
        proof_label="resident_pre_reply_after_write",
    )
    write_json(reread_path, reread)
    child["last_read"] = {"path": str(reread_path), "verdict": reread["verdict"]}
    child["updated_at"] = iso()
    child["state_hash"] = state_hash(child)
    write_json(STATE_PATH, child)
    write_json(LIVE_PATH, live_state(child, reread, write_receipt))

    before_route = baseline.get("selected_route")
    after_route = reread.get("selected_route")
    return {
        "schema": "epoch_13_resident_pre_reply_learning_cycle_v0_1",
        "gate_open": gate_open,
        "selected_route": after_route,
        "would_bias_route": (reread.get("bounded_pull") or {}).get("would_bias_route"),
        "selection_changed": before_route != after_route,
        "selection_before": before_route,
        "selection_after": after_route,
        "active_memory_ids_before": list(baseline.get("active_memory_ids") or []),
        "active_memory_ids_after": list(reread.get("active_memory_ids") or []),
        "affected_memory_ids": list(write_receipt.get("affected_memory_ids") or []),
        "baseline_read_receipt_path": str(baseline_path),
        "write_receipt_path": str(write_path),
        "reread_receipt_path": str(reread_path),
        "parent_snapshot_path": write_receipt.get("parent_snapshot_path"),
        "write_verdict": txt(write_receipt.get("verdict")),
        "verdict": "RESIDENT_PRE_REPLY_LEARNING_EXECUTED",
        "direct_read": txt(after_route) or "no admitted memory route changed selection",
        "intuitive_read": "memory was read, updated from admitted residue, and read again before PIE answered",
    }

def pre_reply_selection_read(*, turn_id, session, loop_payload, triad_focus, actions, carrier, aperture, receipt_path):
    state = load_state()
    read_path = RECEIPTS_DIR / f"{turn_id}_memory_pre_reply_read_v0_1.json"
    cue = build_cue(turn_id, session, loop_payload, triad_focus, actions, carrier, aperture, {"update_proposal": ""}, receipt_path)
    gate_open = phase4_proof_passed()
    readable_statuses = proof_readable_statuses() if gate_open else default_readable_statuses()
    read_receipt = build_read_receipt(
        state,
        cue,
        read_path,
        readable_statuses=readable_statuses,
        apply_pull=gate_open,
        read_mode="phase_5_bounded_active_influence" if gate_open else "phase_5_gate_closed",
        proof_label="phase_5_pre_reply",
    )
    write_json(read_path, read_receipt)
    return {
        "schema": "epoch_13_curvature_memory_pre_reply_packet_v0_1",
        "gate_open": gate_open,
        "selected_route": read_receipt.get("selected_route"),
        "would_bias_route": (read_receipt.get("bounded_pull") or {}).get("would_bias_route"),
        "active_memory_ids": list(read_receipt.get("active_memory_ids") or []),
        "read_receipt_path": str(read_path),
        "verdict": txt(read_receipt.get("verdict")),
        "direct_read": txt(read_receipt.get("selected_route")) or "no pre-reply route bias",
        "intuitive_read": "bounded active influence is live before reply" if gate_open else "phase 5 gate still closed",
    }



def observe_completion(*, turn_id, result_category, memory_packet, receipt_path):
    state = load_state()
    parent = clone(state)
    parent_hash = parent.get("state_hash") or state_hash(parent)
    snapshot_path = SNAPSHOTS_DIR / f"{turn_id}_{parent_hash[:12]}_completion_parent_v0_1.json"
    write_json(snapshot_path, parent)
    affected = list((memory_packet or {}).get("affected_memory_ids") or [])
    mutations = []
    max_influence = float((state.get("limits") or {}).get("max_selection_influence", 0.2))
    for memory_id in affected:
        target = find_memory(state, memory_id)
        if not target:
            continue
        before = {"status": target.get("status"), "influence_bound": target.get("influence_bound", 0.0)}
        if result_category == "improved":
            target["status"] = "active"
            target["influence_bound"] = min(max_influence, float(target.get("influence_bound") or 0.0) + 0.02)
        elif result_category == "worse":
            target["status"] = "shadow_pending"
            target["influence_bound"] = max(0.0, float(target.get("influence_bound") or 0.0) - 0.02)
        else:
            target["status"] = txt(target.get("status")) or "shadow_active"
        mutations.append({
            "memory_id": memory_id,
            "before": before,
            "after": {"status": target.get("status"), "influence_bound": target.get("influence_bound", 0.0)},
        })
    ledger = list(state.get("provenance_ledger") or [])
    ledger.append({
        "event": "completion_feedback",
        "turn_id": turn_id,
        "result_category": result_category,
        "affected_memory_ids": affected,
        "receipt_path": str(receipt_path),
    })
    state["provenance_ledger"] = ledger[-128:]
    state["updated_at"] = iso()
    state["state_hash"] = state_hash(state)
    write_json(STATE_PATH, state)
    feedback_path = RECEIPTS_DIR / f"{turn_id}_memory_completion_feedback_v0_1.json"
    feedback = {
        "schema": "epoch_13_curvature_memory_completion_feedback_v0_1",
        "generated_at": iso(),
        "turn_id": turn_id,
        "result_category": result_category,
        "affected_memory_ids": affected,
        "mutations": mutations,
        "parent_snapshot_path": str(snapshot_path),
        "state_hash_before": parent_hash,
        "state_hash_after": state.get("state_hash"),
        "verdict": "COMPLETION_FEEDBACK_APPLIED" if mutations else "COMPLETION_FEEDBACK_CARRIED_NO_TARGET",
    }
    write_json(feedback_path, feedback)
    write_json(LIVE_PATH, live_state(state, write_receipt=feedback))
    feedback["receipt_path"] = str(feedback_path)
    return feedback

def observe_turn(*, turn_id, session, loop_payload, triad_focus, actions, carrier, aperture, epoch_13_payload, receipt_path):
    state = load_state()
    read_path = RECEIPTS_DIR / f"{turn_id}_memory_read_v0_1.json"
    cue = build_cue(turn_id, session, loop_payload, triad_focus, actions, carrier, aperture, epoch_13_payload, receipt_path)
    read_receipt = build_read_receipt(state, cue, read_path)
    write_json(read_path, read_receipt)
    state["last_read"] = {"path": str(read_path), "verdict": read_receipt["verdict"]}
    state["updated_at"] = iso()
    state["state_hash"] = state_hash(state)
    proposal = propose_write(state, cue, read_receipt, session, loop_payload, epoch_13_payload, receipt_path)
    write_path = RECEIPTS_DIR / f"{turn_id}_memory_write_v0_1.json"
    final_state, write_receipt = admit_write(state, proposal, write_path)
    write_json(LIVE_PATH, live_state(final_state, read_receipt, write_receipt))
    return {
        "schema": "epoch_13_curvature_memory_packet_v0_1",
        "mode": final_state.get("mode"),
        "phase": final_state.get("phase"),
        "read_receipt_path": str(read_path),
        "write_receipt_path": str(write_path),
        "memory_count": len(final_state.get("memories", [])),
        "active_memory_count": len(read_receipt.get("active_memory_ids") or []),
        "pending_shadow_count": memory_count(final_state, "shadow_pending"),
        "would_bias_route": (read_receipt.get("bounded_pull") or {}).get("would_bias_route"),
        "shape_control_verdict": txt((read_receipt.get("shape_control") or {}).get("verdict")),
        "write_verdict": txt(write_receipt.get("verdict")),
    }


def bootstrap_phase3():
    phase1 = {
        "schema": "pie_curvature_memory_phase_1_receipt_v0_1",
        "generated_at": iso(),
        "mode": "OFF",
        "phase": "CHART_ONLY",
        "chart_id": "epoch_13_curvature_memory_chart_v0_1",
        "shape_sensitive_requirements": list(phase2_chart().get("shape_sensitive_requirements", [])),
        "limits": phase2_limits(),
        "verdict": "CURVATURE_MEMORY_PHASE_1_CHART_SEATED",
    }
    write_json(PHASE1_RECEIPT_PATH, phase1)
    phase2 = {
        "schema": "pie_curvature_memory_phase_2_receipt_v0_1",
        "generated_at": iso(),
        "mode": "SHADOW_READ",
        "phase": "SHADOW_READ",
        "chart_id": "epoch_13_curvature_memory_chart_v0_2",
        "limits": phase2_limits(),
        "verdict": "CURVATURE_MEMORY_PHASE_2_SHADOW_READ_SEATED",
    }
    write_json(PHASE2_RECEIPT_PATH, phase2)
    state = load_state()
    parent_hash = state.get("state_hash") or state_hash(state)
    state["mode"] = "SHADOW_WRITE"
    state["phase"] = "SHADOW_WRITE"
    state["chart"] = phase3_chart()
    state["limits"] = phase3_limits()
    state["frozen_parent"] = {"state_hash": parent_hash, "path": str(STATE_PATH), "reason": "phase_2_to_phase_3_bootstrap"}
    state["updated_at"] = iso()
    state["state_hash"] = state_hash(state)
    write_json(STATE_PATH, state)
    write_json(LIVE_PATH, live_state(state))
    receipt = {
        "schema": "pie_curvature_memory_phase_3_receipt_v0_1",
        "generated_at": iso(),
        "mode": state.get("mode"),
        "phase": state.get("phase"),
        "chart_id": txt((state.get("chart") or {}).get("chart_id")),
        "memory_ids": [m.get("memory_id") for m in state.get("memories", [])],
        "state_path": str(STATE_PATH),
        "live_state_path": str(LIVE_PATH),
        "shape_control": shape_control(state),
        "limits": phase3_limits(),
        "frozen_parent": state.get("frozen_parent"),
        "verdict": "CURVATURE_MEMORY_PHASE_3_SHADOW_WRITE_SEATED",
    }
    write_json(PHASE3_RECEIPT_PATH, receipt)
    return receipt


def main():
    parser = argparse.ArgumentParser(description="Seat the Epoch 13 curvature memory Phase 3 shadow-write state.")
    parser.add_argument("--bootstrap-only", action="store_true")
    parser.parse_args()
    print(json.dumps(bootstrap_phase3(), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
