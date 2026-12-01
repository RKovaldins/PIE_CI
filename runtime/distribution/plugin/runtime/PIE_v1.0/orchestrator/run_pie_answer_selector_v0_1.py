"""PIE answer selector v0.1.

The reply as the minimal separator between the demand and the state.

    A(u, S) = argmin { |K| : rho(K) = 0, Sep_alpha(u, S; K) = 1 }

Nothing here is new. Sigma_star is seated as the target-indexed separator face
of the primitive generator, prose -> invariants now routes, and the objective
form is the one already carried:

    a* = argmax || [Pi,[Pi,X]] ||^2 - beta |K|

which is the same statement as the argmin above once the interface term is held
at "separates or does not". A separator that separates nothing scores zero
regardless of size, so among those that do separate, the smallest wins.

Why this shape and not a report:

    the current surface answers from S alone, so it returns S for every u
    a separator is a relation on (u, S), so it cannot be constant in u
    argmin over |K| bounds the answer, so it stops instead of dumping the ledger
    and if u is already in S there is no separator owed, which is the honest
    reply to an empty demand rather than a risk case missing five fields

Carried, and it blocks the loop from closing rather than the selector from
running: residue sits in the curvature's declared null space
(eigen_signature.null = residue_count, obstruction_run) and carries no feature
weight, so a separator written to memory cannot yet make residue answer-
changing. By the ring's own audit grammar, Carry_iter(r) = 1 iff r changes the
next legal operation -- so the present ledger is retained, not carried.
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
TRANSLATOR_PATH = PIE_ROOT / "orchestrator" / "run_operational_demand_translation_v0_1.py"
MEMORY_PATH = PIE_ROOT / "orchestrator" / "run_pie_curvature_memory_v0_1.py"
SESSION_PATH = PIE_ROOT / "runs" / "tamagotchi_chat_loop_v0_1" / "session_state_v0_1.json"
RUN_DIR = PIE_ROOT / "runs" / "pie_answer_selector_v0_1"

BETA = 1.0 / 60.0  # seated: 1/|I_X| at the rank-5 split of the 11 carrier


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


TRANSLATOR = load_module(TRANSLATOR_PATH, "pie_answer_selector_translator_v0_1")
MEMORY = load_module(MEMORY_PATH, "pie_answer_selector_memory_v0_1")


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def iso() -> str:
    return datetime.now(timezone.utc).isoformat()


# --------------------------------------------------------------------------
# u : what the demand names
# --------------------------------------------------------------------------


def demand_face(prompt: str) -> dict[str, Any]:
    receipt = TRANSLATOR.build_receipt(prompt)
    form = receipt.get("translation_form", {})
    fields = form.get("domain_fields", [])
    return {
        "prompt": prompt,
        "reached": [
            row["field_id"] for row in fields
            if row.get("state") == "PARTIAL_REQUIRES_CONFIRMATION"
        ],
        "owed": [row["field_id"] for row in fields if row.get("state") == "REQUIRED_UNSEATED"],
        "seated": [
            row["field_id"] for row in fields
            if row.get("state") in {"SEATED", "EXTERNALLY_SEATED"}
        ],
        "deepest_stage": receipt.get("deepest_stage"),
        "verdict": receipt.get("verdict"),
    }


# --------------------------------------------------------------------------
# S : what the state holds
# --------------------------------------------------------------------------


def state_face() -> dict[str, Any]:
    session = read_json(SESSION_PATH) if SESSION_PATH.exists() else {}
    carrier = session.get("carrier") or {}
    aperture = session.get("aperture") or {}
    mem = MEMORY.load_state()
    residue = list(carrier.get("carried_residue") or [])
    residue += [r for r in (aperture.get("carried_residue") or []) if r not in residue]
    return {
        "obstruction_counts": session.get("obstruction_counts") or {},
        "last_obstruction": aperture.get("last_obstruction"),
        "obstruction_run": aperture.get("obstruction_run", 0),
        "residue": residue,
        "carrier_seated": bool(carrier.get("seated")),
        "carrier_law": carrier.get("law_id"),
        "memory_count": len(mem.get("memories", []) if isinstance(mem, dict) else []),
        "aperture_tick": aperture.get("tick", 0),
    }


# --------------------------------------------------------------------------
# Sep_alpha(u, S; K) : what distinguishes the demand from the state
# --------------------------------------------------------------------------


def candidate_separators(u: dict[str, Any], s: dict[str, Any]) -> list[dict[str, Any]]:
    """Every distinction the pair admits, each with its key.

    A candidate is only admissible if it actually separates: it must name
    something true of one side and not the other. Candidates that hold on both
    sides separate nothing and are dropped rather than scored, because a
    non-separating key is not a small separator, it is not one at all.
    """
    out: list[dict[str, Any]] = []

    # the demand named an owed seat: it points at a real gap in S
    for field in u["reached"]:
        out.append({
            "kind": "demand_names_owed_seat",
            "key": [field],
            "read": f"you named {field}; it is owed and unseated",
        })

    # the demand went somewhere the state has no stage for
    if u["deepest_stage"] and not u["reached"]:
        out.append({
            "kind": "demand_reaches_no_owed_seat",
            "key": [u["deepest_stage"]],
            "read": f"nothing in that reaches an owed seat; deepest stage is {u['deepest_stage']}",
        })

    # the state is stuck and the demand did not touch what it is stuck on
    if s["obstruction_run"] and s["last_obstruction"] and not u["reached"]:
        out.append({
            "kind": "state_stuck_demand_elsewhere",
            "key": [s["last_obstruction"], "obstruction_run"],
            "read": (
                f"state has held {s['last_obstruction']} for {s['obstruction_run']} tick(s) "
                "and nothing in that demand touches it"
            ),
        })

    # the carrier is not seated and the demand assumes a world
    if not s["carrier_seated"]:
        out.append({
            "kind": "carrier_unseated",
            "key": ["carrier"],
            "read": "no carrier is seated, so support, contact and crossing are undefined",
        })

    return out


def score(candidate: dict[str, Any]) -> float:
    """argmin |K| expressed as the seated objective.

    The interface term is held at 1 for any candidate that separates, since all
    survivors of candidate_separators do. What is left is the parsimony term, so
    maximising the objective is minimising |K|.
    """
    return 1.0 - BETA * len(candidate["key"])


def select(prompt: str) -> dict[str, Any]:
    u = demand_face(prompt)
    s = state_face()
    candidates = candidate_separators(u, s)
    for candidate in candidates:
        candidate["key_size"] = len(candidate["key"])
        candidate["score"] = score(candidate)
    ranked = sorted(candidates, key=lambda c: (c["key_size"], c["kind"]))
    chosen = ranked[0] if ranked else None

    # residue cannot yet be a separator: it is null in the curvature and carries
    # no feature weight, so writing one would not change the next legal
    # operation. Reported rather than silently omitted.
    residue_blocked = bool(s["residue"])

    return {
        "schema": "pie_answer_selector_receipt_v0_1",
        "generated_at": iso(),
        "law": "A(u,S) = argmin { |K| : rho(K)=0, Sep_alpha(u,S;K)=1 }",
        "beta": BETA,
        "demand_face": u,
        "state_face": s,
        "candidates": ranked,
        "candidate_count": len(ranked),
        "selected": chosen,
        "answer": chosen["read"] if chosen else "nothing you said separates from what is held",
        "answer_key_size": chosen["key_size"] if chosen else 0,
        "residue_admissible_as_separator": not residue_blocked,
        "carried_residue": (
            ["residue_in_curvature_null_space_cannot_separate"] if residue_blocked else []
        ),
        "verdict": "SEPARATOR_SELECTED" if chosen else "NO_SEPARATION_OWED",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Select the minimal separator between a demand and the state.")
    parser.add_argument("prompt", nargs="?", default="yp")
    parser.add_argument("--output")
    args = parser.parse_args()
    receipt = select(args.prompt)
    out = Path(args.output) if args.output else RUN_DIR / "pie_answer_selector_receipt_v0_1.json"
    write_json(out, receipt)
    print(json.dumps({
        "prompt": args.prompt,
        "verdict": receipt["verdict"],
        "answer": receipt["answer"],
        "key_size": receipt["answer_key_size"],
        "candidates": receipt["candidate_count"],
        "residue_admissible": receipt["residue_admissible_as_separator"],
        "output": str(out),
    }, indent=2))


if __name__ == "__main__":
    main()
