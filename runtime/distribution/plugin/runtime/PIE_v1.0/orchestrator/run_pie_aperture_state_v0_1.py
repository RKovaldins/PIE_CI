"""PIE aperture state v0.1.

Seats the pressure object R_n as owned, persistent state.

The epoch succession rule in `docs/versioning/PIE_EPOCH_SUCCESSION_RULE_v0_1.md`
already types the transition:

    K_n^frozen -> R_n -> K_{n+1}^cand -> SuccOK(K_n, K_{n+1}, R_n) = 1

    R_n = (K_n, rho_n, W_n, O_n, Delta K_n)

with recoverability:

    Pi_n K_{n+1} = K_n

on the prior admissible domain. The law was written; nothing held R_n as an
object. A turn computed the pressure, wrote a record *that pressure happened*
into a receipt, and exited. So R_n had no duration, no coordinates, and no
residency: a state-to-state map with a zero-width middle.

That is why higher-order interrogation charted degenerate. K_n and K_{n+1} are
both states, both readable, both faces. R_n is not a state; it is what stands
between two of them. Charted in state coordinates it reads null, because in
that chart it is null.

Roles, per `run_pie_world_carrier_v0_1.py`:

    carrier   the tamagotchi world, deformed successively on one support
    observer  the user, reading the carrier through a partition frame
    PIE       operates between them

This module is that between. It holds no carrier state and no observer state.
Every coordinate it emits is a property of the transition, never of either face.

The owned cut
-------------

The surface could not previously place the partition separating its own
self-interaction from the question asked, so the cut was implicit in whatever
the loop happened to do. Here it is declared, and declared *here* rather than
on either face:

    RECOVERED  must project back to the parent exactly     (Pi_n's image)
    MONOTONE   may only grow                               (residue, ticks)
    FREE       may move                                    (occupancy)

That partition is Pi. Owning it is what makes this an aperture rather than a
log line.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
RUN_DIR = PIE_ROOT / "runs" / "pie_aperture_state_v0_1"
RECORDS_DIR = RUN_DIR / "records"

SCHEMA = "pie_aperture_state_v0_1"
RECORD_SCHEMA = "pie_pressure_record_v0_1"
OPERATOR_PATH = PIE_ROOT / "operators" / "pie_main_operator_v1_12.py"


def load_projection_owner():
    spec = importlib.util.spec_from_file_location("pie_main_operator_v1_12_aperture", OPERATOR_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load projection owner from {OPERATOR_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module.PIEMainOperatorV22


PROJECTION_OWNER = load_projection_owner()


# --------------------------------------------------------------------------
# the cut. owned here, by neither face.
# --------------------------------------------------------------------------

RECOVERED_DOMAIN = ("law_id", "pack_id", "shared_support", "conserved_names")
MONOTONE_DOMAIN = ("age_ticks", "carried_residue")
FREE_DOMAIN = ("occupancy", "conserved_values")


def declared_cut() -> dict[str, Any]:
    return {
        "schema": "pie_aperture_cut_v0_1",
        "owner": "tick_zero_seed",
        "primitive_parent": "P_local_cut",
        "source": "tick_zero_seed",
        "recovered": list(RECOVERED_DOMAIN),
        "monotone": list(MONOTONE_DOMAIN),
        "free": list(FREE_DOMAIN),
        "sort_residue": [],
        "rule": "Pi_n K_{n+1} = K_n on the recovered domain; monotone may only grow",
    }


def pressure_records(current: dict[str, Any] | None = None, limit: int = 256) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if RECORDS_DIR.exists():
        for path in sorted(RECORDS_DIR.glob("tick_*.json"))[-limit:]:
            try:
                rows.append(read_json(path))
            except (OSError, json.JSONDecodeError):
                continue
    if current:
        current_key = (current.get("tick"), current.get("turn_id"))
        rows = [
            row for row in rows
            if (row.get("tick"), row.get("turn_id")) != current_key
        ]
        rows.append(current)
    return rows[-limit:]


def generated_cut(current: dict[str, Any] | None = None) -> dict[str, Any]:
    return PROJECTION_OWNER.generate_aperture_cut(
        pressure_records(current),
        seed_cut=declared_cut(),
    )


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def now() -> datetime:
    return datetime.now(timezone.utc)


# --------------------------------------------------------------------------
# K: the governing state, read off the carrier through the owned cut
# --------------------------------------------------------------------------


def governing_state(carrier: dict[str, Any]) -> dict[str, Any]:
    """K. Only the fields the cut names, so K is defined by Pi and not by the carrier."""
    carrier = carrier or {}
    support = carrier.get("shared_support") or {}
    return {
        "seated": bool(carrier.get("seated")),
        "law_id": carrier.get("law_id"),
        "pack_id": carrier.get("pack_id"),
        "shared_support": {
            "kind": support.get("kind"),
            "size": support.get("size"),
            "topology": support.get("topology"),
        },
        "conserved_names": sorted((carrier.get("conserved") or {}).keys()),
        "conserved_values": dict(carrier.get("conserved") or {}),
        "occupancy": list(carrier.get("occupancy") or []),
        "age_ticks": int(carrier.get("age_ticks", 0) or 0),
        "carried_residue": list(carrier.get("carried_residue") or []),
    }


def project(child: dict[str, Any], cut: dict[str, Any] | None = None) -> dict[str, Any]:
    """Pi_n. Restrict a candidate through the currently generated cut."""
    active_cut = cut or declared_cut()
    return {field: child.get(field) for field in active_cut.get("recovered", [])}


def monotone_holds(parent: Any, child: Any) -> bool:
    if parent == child:
        return True
    if isinstance(parent, bool) or isinstance(child, bool):
        return False
    if isinstance(parent, (int, float)) and isinstance(child, (int, float)):
        return child >= parent
    if isinstance(parent, list) and isinstance(child, list):
        return {repr(item) for item in parent}.issubset({repr(item) for item in child})
    return False


def recoverability(
    parent: dict[str, Any],
    child: dict[str, Any],
    cut: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """SuccOK's recoverability clause: Pi_n K_{n+1} = K_n.

    A break is reported as typed residue rather than refused, per the carrier's
    own conservation rule. The aperture names the violation; it does not veto.
    """
    active_cut = cut or declared_cut()
    violations: list[str] = []

    projected_child = project(child, active_cut)
    projected_parent = project(parent, active_cut)
    for field in active_cut.get("recovered", []):
        if projected_child.get(field) != projected_parent.get(field):
            violations.append(f"recovered_domain_broken_{field}")

    for field in active_cut.get("monotone", []):
        if not monotone_holds(parent.get(field), child.get(field)):
            violations.append(f"monotone_domain_broken_{field}")

    return {
        "schema": "pie_recoverability_check_v0_1",
        "holds": not violations,
        "projection": projected_child,
        "expected": projected_parent,
        "violations": violations,
        "cut_owner": active_cut.get("owner"),
        "cut_source": active_cut.get("source"),
    }


# --------------------------------------------------------------------------
# R_n: opened before the transition, closed after it
# --------------------------------------------------------------------------


def seat_aperture() -> dict[str, Any]:
    """A fresh aperture. Owns the cut, owns its own clock, holds no face state."""
    return {
        "schema": SCHEMA,
        "seated": True,
        "seated_at": now().isoformat(),
        "cut": declared_cut(),
        "cut_history": [],
        "tick": 0,
        "open_record": None,
        "last_obstruction": None,
        "obstruction_run": 0,
        "coordinate_series": [],
        "carried_residue": [],
    }


def rehydrate(aperture: dict[str, Any] | None) -> dict[str, Any]:
    """Backfill an aperture persisted under an earlier shape."""
    if not aperture or not aperture.get("seated"):
        return seat_aperture()
    base = seat_aperture()
    for key, value in base.items():
        aperture.setdefault(key, value)
    active_cut = aperture.get("cut") or declared_cut()
    if active_cut.get("source") in (None, "tick_zero_seed") and pressure_records():
        active_cut = generated_cut()
    aperture["cut"] = active_cut
    aperture.setdefault("cut_history", [])
    return aperture


def open_pressure(aperture: dict[str, Any], carrier: dict[str, Any], *, turn_id: str,
                  demand: str = "") -> dict[str, Any]:
    """Freeze K_n and open R_n. The parent is frozen before anything acts on it."""
    aperture["open_record"] = {
        "schema": RECORD_SCHEMA,
        "turn_id": turn_id,
        "tick": int(aperture.get("tick", 0)) + 1,
        "opened_at": now().isoformat(),
        "demand": demand,
        "frozen_parent": governing_state(carrier),
    }
    return aperture["open_record"]


def close_pressure(
    aperture: dict[str, Any],
    carrier: dict[str, Any],
    *,
    obstruction: str = "",
    action_class: str = "",
    obligations: list[str] | None = None,
    witnesses: list[dict[str, Any]] | None = None,
    deformations: list[dict[str, Any]] | None = None,
    loop_passes: int = 0,
) -> dict[str, Any]:
    """Complete R_n against the frozen parent and run the recoverability check."""
    record = aperture.get("open_record")
    if not record:
        record = open_pressure(aperture, carrier, turn_id="unopened", demand="")

    parent = record["frozen_parent"]
    child = governing_state(carrier)
    deformations = list(deformations or [])
    obligations = [o for o in (obligations or []) if o]
    witnesses = list(witnesses or [])

    opened_at = datetime.fromisoformat(record["opened_at"])
    dwell = max(0.0, (now() - opened_at).total_seconds())

    parent_residue = set(parent.get("carried_residue") or [])
    child_residue = set(child.get("carried_residue") or [])
    new_residue = sorted(child_residue - parent_residue)

    applied = [d for d in deformations if d.get("applied")]
    refused = [d for d in deformations if not d.get("applied")]
    breaks = [d for d in applied if d.get("conservation_held") is False]

    obstruction = (obstruction or "").strip()
    if obstruction and obstruction == aperture.get("last_obstruction"):
        aperture["obstruction_run"] = int(aperture.get("obstruction_run", 0)) + 1
    else:
        aperture["obstruction_run"] = 1 if obstruction else 0
    aperture["last_obstruction"] = obstruction or aperture.get("last_obstruction")

    cut_before = dict(aperture.get("cut") or declared_cut())
    check = recoverability(parent, child, cut_before)

    record.update({
        "closed_at": now().isoformat(),
        "dwell_seconds": round(dwell, 6),
        "rho": {
            "primary_obstruction": obstruction,
            "carried": sorted(child_residue),
            "new_this_step": new_residue,
            "run_length": int(aperture.get("obstruction_run", 0)),
        },
        "witness": witnesses,
        "obligation": obligations,
        "delta_k": {
            "action_class": (action_class or "").strip(),
            "applied": [d.get("op") for d in applied],
            "refused": [d.get("op") for d in refused],
            "conservation_breaks": len(breaks),
        },
        "candidate_child": child,
        "recoverability": check,
        "succ_ok": bool(check["holds"]),
        "loop_passes": int(loop_passes or 0),
        "cut_before": cut_before,
    })
    record["coordinates"] = coordinates(record)
    cut_after = generated_cut(record)
    record["cut_after"] = cut_after
    record["cut_transition"] = {
        "from_source": cut_before.get("source"),
        "to_source": cut_after.get("source"),
        "from_record_count": int(cut_before.get("record_count", 0) or 0),
        "to_record_count": int(cut_after.get("record_count", 0) or 0),
        "changed": {
            role: cut_before.get(role, []) != cut_after.get(role, [])
            for role in ("recovered", "monotone", "free", "sort_residue")
        },
    }

    for item in check["violations"]:
        if item not in aperture["carried_residue"]:
            aperture["carried_residue"].append(item)

    aperture["tick"] = int(record["tick"])
    aperture["coordinate_series"] = [
        *aperture.get("coordinate_series", []),
        {"tick": record["tick"], "turn_id": record["turn_id"], **record["coordinates"]},
    ][-512:]
    aperture["open_record"] = None
    aperture["cut"] = cut_after
    aperture["cut_history"] = [
        *aperture.get("cut_history", []),
        {
            "tick": record["tick"],
            "turn_id": record["turn_id"],
            "source": cut_after.get("source"),
            "record_count": cut_after.get("record_count"),
            "changed": record["cut_transition"]["changed"],
        },
    ][-512:]

    write_json(RECORDS_DIR / f"tick_{record['tick']:04d}.json", record)
    return record


# --------------------------------------------------------------------------
# coordinates. every one is a property of the transition, never of a face.
# --------------------------------------------------------------------------


def coordinates(record: dict[str, Any]) -> dict[str, float]:
    """The chartable vector for R_n.

    No entry here reads carrier occupancy or observer readout. If a coordinate
    could be computed from K_n alone, or from K_{n+1} alone, it belongs to a
    face and does not appear.
    """
    rho = record.get("rho", {})
    delta = record.get("delta_k", {})
    check = record.get("recoverability", {})
    parent = record.get("frozen_parent", {})
    child = record.get("candidate_child", {})

    parent_occ = set(parent.get("occupancy") or [])
    child_occ = set(child.get("occupancy") or [])
    support = int((parent.get("shared_support") or {}).get("size") or 0) or 1

    return {
        # pressure
        "rho_new": float(len(rho.get("new_this_step") or [])),
        "rho_carried": float(len(rho.get("carried") or [])),
        "rho_run_length": float(rho.get("run_length") or 0),
        # obligation and witness. a refusal is still a witness that the
        # pressure was not dischargeable, so both counts are kept: they are
        # different quantities and only their gap says whether anything ran.
        "obligation_count": float(len(record.get("obligation") or [])),
        "witness_count": float(len(record.get("witness") or [])),
        "witness_executed": float(
            sum(1 for w in (record.get("witness") or []) if w.get("executed"))
        ),
        # minimal lawful change
        "delta_applied": float(len(delta.get("applied") or [])),
        "delta_refused": float(len(delta.get("refused") or [])),
        "conservation_breaks": float(delta.get("conservation_breaks") or 0),
        # transition geometry: symmetric difference over the shared support
        "support_displacement": round(len(parent_occ ^ child_occ) / float(support), 6),
        # succession
        "recoverable": 1.0 if check.get("holds") else 0.0,
        "violation_count": float(len(check.get("violations") or [])),
        "loop_passes": float(record.get("loop_passes") or 0),
        # t. currently the turn's own compute time, because nothing runs
        # between turns. under a resident process this becomes real duration.
        "dwell_seconds": float(record.get("dwell_seconds") or 0.0),
    }


COORDINATE_NAMES = tuple(coordinates({}).keys())


def aperture_projection(aperture: dict[str, Any]) -> dict[str, Any]:
    """The aperture's own readout. Not a face; the between, reported."""
    series = list(aperture.get("coordinate_series", []))
    latest = series[-1] if series else None
    dwell = [float(row.get("dwell_seconds") or 0.0) for row in series]
    return {
        "schema": "pie_aperture_projection_v0_1",
        "seated": bool(aperture.get("seated")),
        "tick": int(aperture.get("tick", 0)),
        "cut": aperture.get("cut"),
        "coordinate_names": list(COORDINATE_NAMES),
        "latest": latest,
        "series_length": len(series),
        "total_dwell_seconds": round(sum(dwell), 6),
        "obstruction_run": int(aperture.get("obstruction_run", 0)),
        "last_obstruction": aperture.get("last_obstruction"),
        "carried_residue": list(aperture.get("carried_residue", [])),
        "chartable": len(series) >= 3,
        "chart_note": (
            "support has rank only if these coordinates vary; they are transition"
            " properties, so a flat series means no pressure ran, not a flat face"
        ),
    }


def support_rank(aperture: dict[str, Any]) -> dict[str, Any]:
    """How many coordinates actually move. This is what was degenerate before.

    Reported without a verdict: a rank of zero on a two-tick series is a short
    series, not a degenerate manifold, and the two are only distinguishable by
    letting the clock run.
    """
    series = list(aperture.get("coordinate_series", []))
    varying: list[str] = []
    constant: list[str] = []
    for name in COORDINATE_NAMES:
        values = {round(float(row.get(name) or 0.0), 9) for row in series}
        (varying if len(values) > 1 else constant).append(name)
    return {
        "schema": "pie_aperture_support_rank_v0_1",
        "ticks": len(series),
        "varying": varying,
        "constant": constant,
        "rank": len(varying),
        "ambient": len(COORDINATE_NAMES),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Inspect the seated PIE aperture state R_n.")
    parser.add_argument("--session", help="chat session json holding the aperture")
    parser.add_argument("--output", help="receipt json path")
    args = parser.parse_args()

    session_path = Path(args.session) if args.session else (
        PIE_ROOT / "runs" / "tamagotchi_chat_loop_v0_1" / "session_state_v0_1.json"
    )
    aperture = seat_aperture()
    if session_path.exists():
        aperture = rehydrate(read_json(session_path).get("aperture"))

    receipt = {
        "schema": "pie_aperture_state_receipt_v0_1",
        "generated_at": now().isoformat(),
        "session_path": str(session_path),
        "projection": aperture_projection(aperture),
        "support_rank": support_rank(aperture),
    }
    out = Path(args.output) if args.output else RUN_DIR / "pie_aperture_state_receipt_v0_1.json"
    write_json(out, receipt)
    print(json.dumps({
        "tick": receipt["projection"]["tick"],
        "series_length": receipt["projection"]["series_length"],
        "rank": receipt["support_rank"]["rank"],
        "ambient": receipt["support_rank"]["ambient"],
        "varying": receipt["support_rank"]["varying"],
        "total_dwell_seconds": receipt["projection"]["total_dwell_seconds"],
        "output": str(out),
    }, indent=2))


if __name__ == "__main__":
    main()
