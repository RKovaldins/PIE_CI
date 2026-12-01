"""PIE world carrier v0.1.

Seats the tamagotchi as the shared world carrier F.

The floor law from `EPOCH 6/runs/epoch_6_doodle_world_floor_v0_1`:

    no_floor -> pictures_only
    floor -> glyphs_become_operators_on_shared_support
    lawful_chain_requires_successive_deformation_of_the_same_support
    support/contact/crossing/inside_outside inherit meaning from the common carrier

The chat loop previously rendered its world snapshot into the demand as text,
which is stage 01: nearby drawings with no shared support. This module holds
the carrier as a typed object instead, seated from an admitted invariant pack
so that the floor is inherited rather than declared.

Roles:

    carrier   the tamagotchi world state, deformed successively on one support
    observer  the user, reading the carrier through a partition frame
    PIE       operates between them, never merging the two faces

The observer face and the carrier state are kept separate, per the Lane B
cycle 12 rule: E_obs and E_U are never merged in storage or UI.
"""

from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = (
    PIE_ROOT
    / "CABBAGE UNIVERSE"
    / "tamagotchi"
    / "exports"
    / "playable_world_catalog_v0_1"
    / "playable_world_catalog_v0_1.json"
)
RUN_DIR = PIE_ROOT / "runs" / "pie_world_carrier_v0_1"


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def clean(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


# --------------------------------------------------------------------------
# seating: the floor is inherited from an admitted pack, never declared here
# --------------------------------------------------------------------------


def catalog_entries() -> list[dict[str, Any]]:
    if not CATALOG_PATH.exists():
        return []
    return list(read_json(CATALOG_PATH).get("entries", []))


def choose_entry(pack_id: str | None = None) -> dict[str, Any] | None:
    entries = catalog_entries()
    if not entries:
        return None
    if pack_id:
        for entry in entries:
            if entry.get("pack_id") == pack_id:
                return entry
        return None
    for entry in entries:
        if entry.get("lane_a_playable"):
            return entry
    return entries[0]


def seat_carrier(pack_id: str | None = None) -> dict[str, Any]:
    """Seat F from an admitted pack. Returns an unseated carrier if none exists."""
    entry = choose_entry(pack_id)
    if entry is None:
        return {
            "schema": "pie_world_carrier_v0_1",
            "seated": False,
            "reason": "no admitted pack in the playable world catalog",
            "carried_residue": ["carrier_unseated_no_admitted_pack"],
        }

    descriptor = entry.get("world_descriptor") or {}
    support = descriptor.get("shared_support") or {}
    pack_path = Path(entry["invariant_pack_path"])
    pack = read_json(pack_path) if pack_path.exists() else {}
    initial = pack.get("initial_conditions", {})
    invariants = pack.get("invariants", {})

    size = int(support.get("size") or initial.get("cell_count") or 0)
    occupancy = sorted(int(c) % size for c in initial.get("occupied_cells", [])) if size else []

    return {
        "schema": "pie_world_carrier_v0_1",
        "seated": True,
        "pack_id": entry.get("pack_id"),
        "law_id": descriptor.get("law_id"),
        "shared_support": {
            "kind": support.get("kind"),
            "size": size,
            "topology": support.get("topology"),
        },
        "generated_class": descriptor.get("generated_class"),
        "recovered_class": descriptor.get("recovered_class"),
        "occupancy": occupancy,
        "orientation": int(initial.get("orientation", 1)),
        "partitions": initial.get("partitions", []),
        "conserved_quantities": invariants.get("conserved_quantities", []),
        "conserved": {"occupied_cell_count": len(occupancy)},
        "conserved_seed": {"occupied_cell_count": len(occupancy)},
        "recovery_horizon": int((invariants.get("recovery") or {}).get("after_steps") or size or 1),
        "age_ticks": 0,
        "carried_residue": [],
        "provenance": {
            "invariant_pack_path": str(pack_path),
            "world_descriptor_path": entry.get("world_descriptor_path"),
            "closure_receipt_path": entry.get("closure_receipt_path"),
            "seated_closure": entry.get("clean_closure"),
        },
    }


# --------------------------------------------------------------------------
# deformation: the same support, successively, never a fresh one
# --------------------------------------------------------------------------


ADMITTED_OPS = ("shift_forward", "shift_back", "wound", "heal", "hold")


def deform(carrier: dict[str, Any], op: str, *, reason: str = "") -> dict[str, Any]:
    """Deform F by one admitted operation and return (carrier, receipt)."""
    op = clean(op)
    size = int(carrier.get("shared_support", {}).get("size") or 0)
    if not carrier.get("seated") or size <= 0:
        return {
            "schema": "pie_carrier_deformation_receipt_v0_1",
            "op": op,
            "applied": False,
            "reason": "carrier is not seated on a support",
            "closure": "OPEN_CARRIED",
            "carried_residue": ["carrier_unseated_no_admitted_pack"],
        }
    if op not in ADMITTED_OPS:
        return {
            "schema": "pie_carrier_deformation_receipt_v0_1",
            "op": op,
            "applied": False,
            "reason": f"{op} is not an admitted deformation of this support",
            "closure": "REJECTED",
            "carried_residue": [f"{op}_not_admitted_on_support"],
        }

    before = list(carrier["occupancy"])
    conserved_before = len(before)
    residue: list[str] = []

    if op == "shift_forward":
        after = sorted((c + 1) % size for c in before)
    elif op == "shift_back":
        after = sorted((c - 1) % size for c in before)
    elif op == "wound":
        after = before[1:] if before else []
        if before:
            residue.append(f"occupancy_lost_at_cell_{before[0]}")
    elif op == "heal":
        free = [c for c in range(size) if c not in before]
        after = sorted(before + free[:1]) if free else list(before)
        # healing restores a cell but does not restore which cell was lost
        if carrier.get("carried_residue"):
            residue.append("healed_cell_identity_not_recovered")
    else:  # hold
        after = list(before)

    carrier["occupancy"] = after
    carrier["age_ticks"] = int(carrier.get("age_ticks", 0)) + 1

    conserved_after = len(after)
    conserved_ok = conserved_after == conserved_before
    if not conserved_ok:
        residue.append(
            f"occupied_cell_count_changed_{conserved_before}_to_{conserved_after}"
        )

    carrier["conserved"] = {"occupied_cell_count": conserved_after}
    for item in residue:
        if item not in carrier["carried_residue"]:
            carrier["carried_residue"].append(item)

    return {
        "schema": "pie_carrier_deformation_receipt_v0_1",
        "op": op,
        "applied": True,
        "reason": clean(reason),
        "support_size": size,
        "occupancy_before": before,
        "occupancy_after": after,
        "conservation_held": conserved_ok,
        "age_ticks": carrier["age_ticks"],
        "closure": "ACCEPTED" if conserved_ok and not residue else "ACCEPTED_WITH_RESIDUE",
        "carried_residue": residue,
    }


# --------------------------------------------------------------------------
# carrier face: what support/contact/crossing/inside_outside mean on F
# --------------------------------------------------------------------------


def carrier_face(carrier: dict[str, Any]) -> dict[str, Any]:
    """The typed relations that only exist relative to the carrier."""
    if not carrier.get("seated"):
        return {"seated": False, "support": [], "contact": [], "crossing": [], "inside_outside": {}}

    size = int(carrier["shared_support"]["size"])
    occupancy = list(carrier["occupancy"])
    occupied = set(occupancy)

    contact = [
        [a, b]
        for a in occupancy
        for b in [(a + 1) % size]
        if b in occupied
    ]

    anchors = {p.get("id"): int(p.get("anchor", 0)) % size for p in carrier.get("partitions", [])}
    crossing = [
        {"partition": pid, "anchor": anchor}
        for pid, anchor in anchors.items()
        if anchor in occupied
    ]

    inside_outside = {}
    partition_ids = sorted(anchors)
    for index, pid in enumerate(partition_ids):
        start = anchors[pid]
        end = anchors[partition_ids[(index + 1) % len(partition_ids)]] if len(partition_ids) > 1 else start
        span = [(start + k) % size for k in range((end - start) % size or size)]
        inside_outside[pid] = {
            "inside": [c for c in occupancy if c in span],
            "outside": [c for c in occupancy if c not in span],
        }

    return {
        "seated": True,
        "support": occupancy,
        "support_size": size,
        "contact": contact,
        "crossing": crossing,
        "inside_outside": inside_outside,
    }


# --------------------------------------------------------------------------
# observer face: the user's read. never merged into carrier state.
# --------------------------------------------------------------------------


def observer_read(carrier: dict[str, Any], partition_id: str | None = None) -> dict[str, Any]:
    """E_obs. What the observer sees through one partition frame.

    This is a projection of F, not a component of it. It is returned as its
    own object and is never written back into the carrier.
    """
    if not carrier.get("seated"):
        return {
            "schema": "pie_observer_read_v0_1",
            "readable": False,
            "reason": "no carrier is seated, so there is nothing to observe",
        }

    partitions = carrier.get("partitions", [])
    frame = None
    for candidate in partitions:
        if partition_id is None or candidate.get("id") == partition_id:
            frame = candidate
            break
    if frame is None:
        return {
            "schema": "pie_observer_read_v0_1",
            "readable": False,
            "reason": f"no partition frame {partition_id} on this carrier",
        }

    size = int(carrier["shared_support"]["size"])
    anchor = int(frame.get("anchor", 0))
    orientation = int(frame.get("orientation", 1))
    local = sorted(((c - anchor) * orientation) % size for c in carrier["occupancy"])

    return {
        "schema": "pie_observer_read_v0_1",
        "readable": True,
        "partition_id": frame.get("id"),
        "anchor": anchor,
        "orientation": orientation,
        "readout_kind": frame.get("readout_kind"),
        "local_occupancy": local,
        "age_ticks": carrier.get("age_ticks", 0),
        "separation_rule": "E_obs is an observer projection; it is never merged into carrier state",
    }


def rehydrate(carrier: dict[str, Any]) -> dict[str, Any]:
    """Backfill fields a carrier persisted under an earlier schema is missing.

    The seed count and recovery horizon are properties of the admitted pack,
    not of the current occupancy, so they are re-read from the pack rather than
    inferred from a carrier that has already been deformed.
    """
    if not carrier.get("seated"):
        return carrier
    if carrier.get("conserved_seed") and carrier.get("recovery_horizon"):
        return carrier

    entry = choose_entry(carrier.get("pack_id"))
    if entry is None:
        return carrier
    pack_path = Path(entry["invariant_pack_path"])
    if not pack_path.exists():
        return carrier
    pack = read_json(pack_path)
    initial = pack.get("initial_conditions", {})
    invariants = pack.get("invariants", {})
    size = int(carrier.get("shared_support", {}).get("size") or 0) or 1

    carrier.setdefault(
        "conserved_seed",
        {"occupied_cell_count": len(initial.get("occupied_cells", []))},
    )
    carrier.setdefault(
        "recovery_horizon",
        int((invariants.get("recovery") or {}).get("after_steps") or size),
    )
    return carrier


def world_projection(carrier: dict[str, Any]) -> dict[str, Any]:
    """The dashboard's world face, projected from F.

    These numbers are a readout of the carrier, not state of their own. The
    dashboard previously owned them, which put a second support under the same
    chain. Every field here is derived from the ring; nothing is stored back.
    """
    if not carrier.get("seated"):
        return {
            "schema": "pie_world_projection_v0_1",
            "authoritative": False,
            "seated": False,
            "phase": "unseated",
            "metrics": {"closure": 0.0, "carriedResidue": 0.0, "wound": 0.0, "memory": 0.0},
        }

    seed = int(carrier.get("conserved_seed", {}).get("occupied_cell_count") or 0) or 1
    current = int(carrier.get("conserved", {}).get("occupied_cell_count") or 0)
    horizon = int(carrier.get("recovery_horizon") or 1) or 1
    residue = list(carrier.get("carried_residue", []))

    wound = max(0.0, (seed - current) / seed)
    closure = max(0.0, 1.0 - wound)
    carried = min(1.0, len(residue) / float(seed + len(residue) or 1))
    memory = min(1.0, int(carrier.get("age_ticks", 0)) / float(horizon))

    if wound > 0:
        phase = "wounded"
    elif residue:
        phase = "carrying"
    elif memory > 0:
        phase = "stable"
    else:
        phase = "forming"

    return {
        "schema": "pie_world_projection_v0_1",
        "authoritative": False,
        "projection_of": carrier.get("law_id"),
        "seated": True,
        "phase": phase,
        "metrics": {
            "closure": round(closure, 3),
            "carriedResidue": round(carried, 3),
            "wound": round(wound, 3),
            "memory": round(memory, 3),
        },
        "occupancy": list(carrier.get("occupancy", [])),
        "support_size": carrier.get("shared_support", {}).get("size"),
        "age_ticks": carrier.get("age_ticks", 0),
        "carried_residue": residue,
    }


def carrier_demand_binding(carrier: dict[str, Any]) -> dict[str, Any]:
    """What PIE binds clauses to. A typed object, not a rendered sentence."""
    face = carrier_face(carrier)
    return {
        "schema": "pie_carrier_binding_v0_1",
        "seated": bool(carrier.get("seated")),
        "law_id": carrier.get("law_id"),
        "shared_support": carrier.get("shared_support"),
        "face": face,
        "conserved": carrier.get("conserved"),
        "carried_residue": list(carrier.get("carried_residue", [])),
        "age_ticks": carrier.get("age_ticks", 0),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Seat and deform the PIE world carrier F.")
    parser.add_argument("--pack-id", help="admitted pack id; defaults to the lane_a_playable entry")
    parser.add_argument("--ops", nargs="*", default=[], help=f"deformations to apply, from {ADMITTED_OPS}")
    parser.add_argument("--observer", help="partition id to read through")
    parser.add_argument("--output", help="receipt json path")
    args = parser.parse_args()

    carrier = seat_carrier(args.pack_id)
    receipts = [deform(carrier, op, reason="cli") for op in args.ops]

    receipt = {
        "schema": "pie_world_carrier_receipt_v0_1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "seated_carrier": carrier,
        "deformations": receipts,
        "carrier_face": carrier_face(carrier),
        "observer_read": observer_read(carrier, args.observer),
        "binding": carrier_demand_binding(carrier),
    }
    out = Path(args.output) if args.output else RUN_DIR / "pie_world_carrier_receipt_v0_1.json"
    write_json(out, receipt)
    print(json.dumps({
        "seated": carrier.get("seated"),
        "pack_id": carrier.get("pack_id"),
        "shared_support": carrier.get("shared_support"),
        "occupancy": carrier.get("occupancy"),
        "age_ticks": carrier.get("age_ticks"),
        "carried_residue": carrier.get("carried_residue"),
        "output": str(out),
    }, indent=2))


if __name__ == "__main__":
    main()
