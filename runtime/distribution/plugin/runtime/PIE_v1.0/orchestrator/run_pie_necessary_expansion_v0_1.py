"""PIE necessary expansion v0.1.

Seats the closure -> reopen transition against the live residue ledger.

The grammar is imported, not invented. From the Harvey necessary-expansion
formal run (2026-06-17) and PLAN_50_ITERATION_CYCLE_EQUATIONS_v0_3:

    NecessaryExpand = HoldTrace -> Rel_G -> Q_G -> Expand_Q -> Elim_G
                      -> rho_star -> wedge_event -> L_learn -> PressureType

    Retain_t(x)     =/=>  Necessary_t(x)
    Retain_t(x)     = 1  iff x may be carried as trace, residue, or open material
    Necessary_t(x)  = 1  iff G_t > 0
                          and AnswerChanging_t(x) = 1
                          and Delete(x) => rho_x
                          and rho_x changes lawful continuation

    AnswerChanging_t(x) = 1 iff Delete(x) changes legal continuation, recovery,
                               or round-trip receipt

    G_t = 0  =>  NecessaryExpand_t = 0     except HoldTrace_t or rho_open,t

The chat surface satisfies the exception permanently: it carries open residue on
every turn. So the no-pressure gate is bypassed and expansion is licensed. What
was never computed is Necessary itself, because nothing evaluated
AnswerChanging. A ledger that is entirely Retained and nowhere Necessary cannot
drive an expansion no matter how long it grows.

This surface computes AnswerChanging by the only honest method available: delete
one residue item, run a real turn, and compare the decision-bearing fields
against the unablated baseline. That is the same lesion test the phase 4 causal
proof already runs on curvature memory, pointed at the residue ledger instead.

The session file is snapshotted before any ablation and restored after every
one, so no ablation is observed by the next and the live session survives the
run unchanged.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
CHAT_LOOP_PATH = PIE_ROOT / "orchestrator" / "run_tamagotchi_chat_loop_v0_1.py"
RUN_DIR = PIE_ROOT / "runs" / "pie_necessary_expansion_v0_1"

# PressureType(G) -> one of these six. From the seated taxonomy; none is lawful.
PRESSURE_FAMILIES = ("transport", "readout", "comparison", "balance", "invariance", "none")


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


LOOP = load_module(CHAT_LOOP_PATH, "pie_necessary_expansion_chat_loop_v0_1")


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def iso() -> str:
    return datetime.now(timezone.utc).isoformat()


# --------------------------------------------------------------------------
# the decision-bearing face: what "legal continuation" means operationally
# --------------------------------------------------------------------------


def continuation_face(turn: dict[str, Any]) -> dict[str, Any]:
    """The fields a deletion has to move to count as answer-changing.

    Not the whole receipt: a receipt differs on timestamps and turn ids every
    run, and treating that as a change would make every item necessary and the
    test worthless. These are the fields that decide what happens next.
    """
    summary = turn.get("loop_summary", {})
    return {
        "primary_obstruction": summary.get("primary_obstruction"),
        "next_action_class": summary.get("next_action_class"),
        "governor_stage": summary.get("governor_stage"),
        "stop_reason": summary.get("stop_reason"),
        "final_harness_verdict": summary.get("final_harness_verdict"),
        "final_translation_verdict": summary.get("final_translation_verdict"),
        "actions": [a.get("type") for a in turn.get("actions", [])],
    }


def residue_ledger(session: dict[str, Any]) -> list[str]:
    carrier = session.get("carrier") or {}
    aperture = session.get("aperture") or {}
    items = list(carrier.get("carried_residue") or [])
    items += [r for r in (aperture.get("carried_residue") or []) if r not in items]
    return items


def ablate(session: dict[str, Any], item: str) -> dict[str, Any]:
    """Return a copy of the session with one residue item deleted."""
    copy = json.loads(json.dumps(session))
    for holder in ("carrier", "aperture"):
        block = copy.get(holder) or {}
        if isinstance(block.get("carried_residue"), list):
            block["carried_residue"] = [r for r in block["carried_residue"] if r != item]
    return copy


# --------------------------------------------------------------------------
# Necessary_t(x) by lesion, not by assertion
# --------------------------------------------------------------------------


def run_probe(prompt: str) -> dict[str, Any]:
    return continuation_face(LOOP.process_chat_turn(prompt, {"mode": "world"}))


def necessary_expansion(prompt: str = "carry what is open and expand from it") -> dict[str, Any]:
    session_path = LOOP.SESSION_PATH
    backup = session_path.with_suffix(".necessary_expansion_backup.json")
    shutil.copyfile(session_path, backup)
    try:
        session = read_json(session_path)
        items = residue_ledger(session)
        baseline = run_probe(prompt)
        # the probe itself advances the session; restore so every ablation is
        # measured against the same parent
        shutil.copyfile(backup, session_path)

        rows: list[dict[str, Any]] = []
        for item in items:
            write_json(session_path, ablate(read_json(backup), item))
            face = run_probe(prompt)
            changed = {k: (baseline.get(k), face.get(k)) for k in baseline if baseline.get(k) != face.get(k)}
            rows.append({
                "residue_item": item,
                "retained": True,
                "answer_changing": bool(changed),
                "necessary": bool(changed),
                "changed_fields": sorted(changed),
                "delta": changed,
            })
            shutil.copyfile(backup, session_path)
    finally:
        shutil.copyfile(backup, session_path)
        backup.unlink(missing_ok=True)

    necessary = [row for row in rows if row["necessary"]]
    # FamilySelect_del(G) -> first_family_or_none, chosen by deletion priority.
    # With nothing necessary there is no G to select on, and the lawful answer
    # is none rather than a guess.
    selected = necessary[0]["residue_item"] if necessary else None
    pressure_type = "none" if not necessary else "unresolved_requires_typing"

    return {
        "schema": "pie_necessary_expansion_receipt_v0_1",
        "generated_at": iso(),
        "grammar_source": "Harvey necessary-expansion formal run 2026-06-17; PLAN_50_ITERATION_CYCLE_EQUATIONS_v0_3",
        "probe_prompt": prompt,
        "baseline_continuation_face": baseline,
        "ledger_size": len(items),
        "retained_count": len(rows),
        "necessary_count": len(necessary),
        "rows": rows,
        "rho_open": bool(items),
        "gate_exception_met": bool(items),
        "G_t": len(necessary),
        "necessary_expand_fires": bool(necessary),
        "family_select_del": selected,
        "pressure_type": pressure_type,
        "direct_read": (
            f"ledger carries {len(items)} item(s); {len(necessary)} are answer-changing"
        ),
        "verdict": (
            "NECESSARY_EXPANSION_FIRES" if necessary else "RETAINED_BUT_NOWHERE_NECESSARY"
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Compute Necessary_t over the live residue ledger by lesion.")
    parser.add_argument("--prompt", default="carry what is open and expand from it")
    parser.add_argument("--output")
    args = parser.parse_args()
    receipt = necessary_expansion(args.prompt)
    out = Path(args.output) if args.output else RUN_DIR / "pie_necessary_expansion_receipt_v0_1.json"
    write_json(out, receipt)
    print(json.dumps({
        "verdict": receipt["verdict"],
        "ledger_size": receipt["ledger_size"],
        "retained": receipt["retained_count"],
        "necessary": receipt["necessary_count"],
        "G_t": receipt["G_t"],
        "rho_open": receipt["rho_open"],
        "gate_exception_met": receipt["gate_exception_met"],
        "necessary_expand_fires": receipt["necessary_expand_fires"],
        "family_select_del": receipt["family_select_del"],
        "pressure_type": receipt["pressure_type"],
        "output": str(out),
    }, indent=2))


if __name__ == "__main__":
    main()
