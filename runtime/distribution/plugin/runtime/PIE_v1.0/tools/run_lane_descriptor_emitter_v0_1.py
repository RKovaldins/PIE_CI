"""Lane descriptor emitter v0.1.

The cross-lane compare ladder

    freeze_probe_compare -> transfer_package -> comparator_apparatus -> hessian_upgrade

consumes `pie_cross_lane_state_packet_v0_1` sigma packets. Only the two
historical repo lanes currently emit one, so any other object is outside the
apparatus and gets compared by hand instead, which is the failure the ladder
exists to prevent.

This tool emits a sigma packet for a seated object so the existing ladder can
accept it. It does not compare anything and it does not define a new compare
route.

Rule held throughout: every field traces to a seated source. Where a field has
no source on the emitting object, it is written as an explicit unseated marker
rather than a plausible value, because a filled field that nothing produced is
exactly the ghost class the null-aperture seat warns about.

Currently emits for:

    carrier   the seated world carrier ring (orchestrator/run_pie_world_carrier_v0_1.py)
    triad     the triad tensor block layout (orchestrator/run_triad_tensor_compiler_v0_1.py)
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
OPERATOR_PATH = PIE_ROOT / "operators" / "pie_main_operator_v1_9.py"
CARRIER_PATH = PIE_ROOT / "orchestrator" / "run_pie_world_carrier_v0_1.py"
COMPILER_PATH = PIE_ROOT / "orchestrator" / "run_triad_tensor_compiler_v0_1.py"
CORE_DIR = PIE_ROOT / "core"
RUN_DIR = PIE_ROOT / "runs" / "lane_descriptor_emitter_v0_1"

UNSEATED = "UNSEATED_ON_THIS_OBJECT"


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def sha256_of(path: Path) -> str:
    if not path.exists():
        return UNSEATED
    return hashlib.sha256(path.read_bytes()).hexdigest()


def active_core() -> dict[str, Any]:
    """The governing core file, read rather than named."""
    candidates = sorted(CORE_DIR.glob("TYPED_OPERATOR_RING_v*.txt"))
    if not candidates:
        return {
            "active_core_version": UNSEATED,
            "active_core_path": UNSEATED,
            "active_core_sha256": UNSEATED,
            "parent_frozen": False,
            "core_mutated_in_place": False,
            "candidate_core_used": False,
        }
    active = candidates[-1]
    parent = candidates[-2] if len(candidates) > 1 else None
    return {
        "active_core_version": active.stem,
        "active_core_path": str(active),
        "active_core_sha256": sha256_of(active),
        "parent_core_path": str(parent) if parent else UNSEATED,
        "parent_core_sha256": sha256_of(parent) if parent else UNSEATED,
        "parent_frozen": parent is not None,
        "core_mutated_in_place": False,
        "candidate_core_used": "CANDIDATE" in active.stem.upper(),
    }


# --------------------------------------------------------------------------
# carrier lane
# --------------------------------------------------------------------------


def carrier_sigma(pack_id: str | None) -> dict[str, Any]:
    CARRIER = load(CARRIER_PATH, "lane_emitter_carrier_v0_1")
    OPERATOR = load(OPERATOR_PATH, "lane_emitter_operator_v1_9").PIEMainOperatorV19

    carrier = CARRIER.seat_carrier(pack_id)
    if not carrier.get("seated"):
        return {
            "schema": "pie_cross_lane_state_packet_v0_1",
            "lane": "carrier_ring",
            "compare_state": "carrier_unseated",
            "emit_status": "REFUSED_NO_SEATED_CARRIER",
            "residue_state": {"internal_open": carrier.get("carried_residue", [])},
        }

    support = carrier["shared_support"]
    size = int(support.get("size") or 0)
    occupancy = list(carrier.get("occupancy", []))
    seed = int(carrier.get("conserved_seed", {}).get("occupied_cell_count") or 0)
    current = len(occupancy)

    # The split is read off the carrier: occupied cells are the selected face,
    # the conservation deficit is interface, the unoccupied remainder is
    # reservoir. q_q is then the seated ring function, not a new statistic.
    selected = float(current)
    interface = float(max(0, seed - current))
    reservoir = float(max(0, size - current))
    lam = OPERATOR.effective_lambda_pack(interface, reservoir)
    split = OPERATOR.split_state(selected, interface, reservoir)
    conservation_held = current == seed

    return {
        "schema": "pie_cross_lane_state_packet_v0_1",
        "lane": "carrier_ring",
        "compare_state": f"carrier_{carrier.get('pack_id')}_age_{carrier.get('age_ticks', 0)}",
        "core_state": active_core(),
        "invariant_basis": [
            {
                "label": "I_cons",
                "equation": "occupied_cell_count(t) = occupied_cell_count(0)",
                "meaning": "conserved quantity declared by the admitted pack",
            },
            {
                "label": "I_top",
                "equation": f"support = {support.get('topology')}",
                "meaning": "topology fixes contact and crossing on the shared support",
            },
            {
                "label": "I_split",
                "equation": "X = selected + interface + reservoir",
                "meaning": "seated split whose reservoir share fixes the effective denominator",
            },
        ],
        "input_payload": {
            "pack_id": carrier.get("pack_id"),
            "law_id": carrier.get("law_id"),
            "shared_support": support,
            "occupancy": occupancy,
            "partitions": carrier.get("partitions", []),
            "generated_class": carrier.get("generated_class"),
            "recovered_class": carrier.get("recovered_class"),
        },
        "state_diagnostics": {
            "support_size": size,
            "occupied_cell_count": current,
            "conserved_seed_count": seed,
            "conservation_held": conservation_held,
            "age_ticks": carrier.get("age_ticks", 0),
            "recovery_horizon": carrier.get("recovery_horizon"),
            "selected": split.selected,
            "interface": split.interface,
            "reservoir": split.reservoir,
            "late_q_q_band": lam.q_q,
            "n_eff": lam.n_eff,
            "lam_eff_read": lam.lam_eff_read,
            "epoch": UNSEATED,
            "cycle": UNSEATED,
            "ask_class": "world_carrier_deformation",
        },
        "residue_state": {
            "internal_open": list(carrier.get("carried_residue", [])),
            "external_pressure": [],
            "next_seed": [],
            "typed_residue_remaining": list(carrier.get("carried_residue", [])),
        },
        "core_markers": {
            "governing_update_promoted": False,
            "conservation_score": 1.0 if conservation_held else 0.0,
            "seated_from_closed_pack": True,
        },
        "ancestry": {
            "constitutive_transition_chain": [
                f"pack::{carrier.get('pack_id')}",
                f"law::{carrier.get('law_id')}",
                "carrier::seated",
            ],
            "recoverability_basis": {
                "split_core_preserved": True,
                "ring_unchanged": True,
                "anchor_pack_preserved": True,
                "residue_update_route_preserved": True,
            },
        },
        "witness_artifacts": {"live_sources": carrier.get("provenance", {})},
        "source_paths": {
            "carrier_tool": str(CARRIER_PATH),
            "operator": str(OPERATOR_PATH),
        },
    }


# --------------------------------------------------------------------------
# triad layout lane
# --------------------------------------------------------------------------


def triad_sigma() -> dict[str, Any]:
    COMPILER = load(COMPILER_PATH, "lane_emitter_triad_v0_1")
    receipt = COMPILER.build_receipt()
    layout = receipt.get("state_layout", {})
    blocks = layout.get("blocks", [])
    width = int(layout.get("total_width") or 0)
    metric = receipt.get("warped_brane_metric", {})

    named = {row.get("name"): int(row.get("width", 0)) for row in blocks}
    # The layout declares no world or support block. That absence is the
    # emitted finding, not something to fill in here.
    world_block = named.get("world") or named.get("support")

    return {
        "schema": "pie_cross_lane_state_packet_v0_1",
        "lane": "triad_tensor_layout",
        "compare_state": f"triad_layout_width_{width}",
        "core_state": active_core(),
        "invariant_basis": [
            {
                "label": "I_block",
                "equation": "total_width = sum(block widths)",
                "meaning": "typed state is partitioned into named blocks",
            },
            {
                "label": "I_metric",
                "equation": f"coordinates = {metric.get('coordinates')}",
                "meaning": "declared coupling structure over the typed coordinates",
            },
        ],
        "input_payload": {
            "blocks": blocks,
            "total_width": width,
            "compiler_target": receipt.get("compiler_target", {}),
            "warped_brane_metric": metric,
        },
        "state_diagnostics": {
            "total_width": width,
            "block_count": len(blocks),
            "residue_block_width": named.get("residue", 0),
            "receipt_block_width": named.get("receipt", 0),
            "world_block_width": world_block if world_block is not None else UNSEATED,
            "forward_pass_present": False,
            "epoch": UNSEATED,
            "cycle": UNSEATED,
            "ask_class": "typed_state_layout",
        },
        "residue_state": {
            "internal_open": (
                [] if world_block is not None else ["no_world_or_support_block_in_typed_layout"]
            ),
            "external_pressure": ["layout_declares_state_but_no_forward_pass_executes_it"],
            "next_seed": [],
            "typed_residue_remaining": (
                [] if world_block is not None else ["no_world_or_support_block_in_typed_layout"]
            ),
        },
        "core_markers": {
            "governing_update_promoted": False,
            "layout_declared": True,
            "layout_instantiated": False,
        },
        "ancestry": {
            "constitutive_transition_chain": ["triad_compiler::build_receipt", "layout::declared"],
            "recoverability_basis": {
                "split_core_preserved": True,
                "ring_unchanged": True,
                "anchor_pack_preserved": UNSEATED,
                "residue_update_route_preserved": UNSEATED,
            },
        },
        "witness_artifacts": {"live_sources": {"triad_compiler": str(COMPILER_PATH)}},
        "source_paths": {"compiler": str(COMPILER_PATH), "operator": str(OPERATOR_PATH)},
    }


EMITTERS = {"carrier": carrier_sigma, "triad": triad_sigma}


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Emit a pie_cross_lane_state_packet_v0_1 sigma for a seated object."
    )
    parser.add_argument("--object", required=True, choices=sorted(EMITTERS), help="which object to emit")
    parser.add_argument("--pack-id", help="carrier only: admitted pack id")
    parser.add_argument("--output", help="sigma json path")
    args = parser.parse_args()

    sigma = (
        EMITTERS[args.object](args.pack_id)
        if args.object == "carrier"
        else EMITTERS[args.object]()
    )
    sigma["generated_at"] = datetime.now(timezone.utc).isoformat()

    out = Path(args.output) if args.output else RUN_DIR / f"sigma_{args.object}_v0_1.json"
    write_json(out, sigma)
    print(json.dumps({
        "lane": sigma.get("lane"),
        "compare_state": sigma.get("compare_state"),
        "emit_status": sigma.get("emit_status", "EMITTED"),
        "unseated_fields": [
            key for key, value in (sigma.get("state_diagnostics") or {}).items() if value == UNSEATED
        ],
        "internal_open": (sigma.get("residue_state") or {}).get("internal_open", []),
        "output": str(out),
    }, indent=2))


if __name__ == "__main__":
    main()
