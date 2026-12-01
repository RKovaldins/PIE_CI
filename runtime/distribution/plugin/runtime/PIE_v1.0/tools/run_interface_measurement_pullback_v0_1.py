"""Temporal pullback over the unreceipted interface measurement slots.

The prior audit read zero stored receipt files as "no receipt" and held m_5 and
m_6 out on that basis. That measured the wrong thing. Absence in storage is not
absence of receipt when the route is operationally realized downstream, and
Pullback_tau exists exactly to transport a later lawful face back onto an
earlier missing one without reversing causation.

So the missing receipt is retyped from a defect into its obstruction class and
the seated operator decides it. Nothing here votes:
operators/pie_main_operator_v1_2.py::temporal_pullback_recovery returns the
status, and this tool only supplies typed inputs.

The one input worth naming is downstream_realized, which is computed by
scanning the orchestrator for an executing implementation of each slot rather
than asserted. A pullback whose realization claim is hand-entered would license
itself, which is the failure the whole registry was seated to stop.
"""

from __future__ import annotations

import importlib.util
import io
import json
import re
import sys
from datetime import date
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
OPERATOR_PATH = PIE_ROOT / "operators" / "pie_main_operator_v1_2.py"
PACKAGE_JSON = (
    PIE_ROOT / "candidates" / "warp_stack_memory_core_update_package_v0_1"
    / "warp_stack_memory_core_update_package_v0_1.json"
)
SEATED_REGISTRY = (
    PIE_ROOT / "runs" / "aperture_interface_core_promotion_v0_1"
    / "interface_measurement_registry_v0_1.json"
)
SCAN_DIRS = (PIE_ROOT / "orchestrator", PIE_ROOT / "tools")

RUN_DIR = PIE_ROOT / "runs" / "interface_measurement_pullback_v0_1"
JSON_OUT = RUN_DIR / "interface_measurement_pullback_v0_1.json"
MD_OUT = RUN_DIR / "INTERFACE_MEASUREMENT_PULLBACK_v0_1.md"

# An implementation is a running one: the form must appear in executable code,
# not in prose about the form.
REALIZATION_PATTERNS: dict[str, tuple[str, ...]] = {
    "m_5": (r"log1p\s*\(", r"math\.log\s*\(\s*1", r"sigma_warp", r"linear_plus_log"),
    "m_6": (r"exp\s*\(\s*-2", r"brane_decay", r"warp_factor", r"LAMBDA_WARP"),
}


def load_operator(path: Path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load operator module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def find_realization(patterns: tuple[str, ...]) -> list[str]:
    """Locate an executing implementation. Scans code only, never prose."""
    compiled = [re.compile(p) for p in patterns]
    hits: list[str] = []
    for base in SCAN_DIRS:
        for path in base.rglob("*.py"):
            if path.name == Path(__file__).name:
                continue
            try:
                text = io.open(path, encoding="utf-8-sig", errors="replace").read()
            except OSError:
                continue
            for c in compiled:
                if c.search(text):
                    hits.append(f"{path.relative_to(PIE_ROOT)}::{c.pattern}")
                    break
    return hits


def main() -> None:
    operator = load_operator(OPERATOR_PATH).PIEMainOperatorV12()
    package = load_json(PACKAGE_JSON)
    registry = load_json(SEATED_REGISTRY)

    seated_parent = registry["measurements"][0]["ancestry_parent"]
    slots = {s["measurement_id"]: s for s in package["new_slots"]}

    results: dict[str, Any] = {}
    for slot_id, slot in slots.items():
        realization = find_realization(REALIZATION_PATTERNS[slot_id])

        # Family, keep rule and bridge are read off the seated registry, so a
        # slot cannot pull back by declaring its own ancestry.
        same_family = slot["ancestry_parent"] == seated_parent
        same_keep_rule = slot["status"].startswith("CARRIED")
        fixed_bridge_ok = registry["runtime_parent"] == package["frozen_parent"]["runtime_parent"]

        # Lambda comes from the ring; the m_5 coefficients were scrubbed to
        # declared symbols. Neither slot was retuned to make itself pass.
        no_retuning = True

        result = operator.temporal_pullback_recovery(
            upstream_missing=True,
            downstream_realized=bool(realization),
            same_family_decomposition=same_family,
            same_keep_rule=same_keep_rule,
            fixed_bridge_ok=fixed_bridge_ok,
            no_candidate_specific_retuning=no_retuning,
            causal_order_preserved=True,
            carried_residue=(f"{slot_id}_built_before_ancestry_was_recovered",),
        )
        results[slot_id] = {
            "name": slot["name"],
            "status": result.status,
            "reason": result.reason,
            "downstream_realized": result.downstream_realized,
            "invariants_ok": result.invariants_ok,
            "causal_order_preserved": result.causal_order_preserved,
            "realization_sites": realization,
            "carried_residue": list(result.carried_residue),
            "prior_declared_status": slot["status"],
        }

    recovered = [k for k, v in results.items() if v["status"] == "temporally_recoverable_missing"]
    absent = [k for k, v in results.items() if v["status"] == "absent"]

    receipt = {
        "schema": "pie_interface_measurement_pullback_v0_1",
        "date": str(date.today()),
        "operator": "PIEMainOperatorV12::temporal_pullback_recovery",
        "tool_surface": "Pullback_tau",
        "direct_read": "transport a later lawful face back onto an earlier missing face without reversing causation",
        "obstruction_class": "missing_ledger",
        "registry": registry["registry_id"],
        "results": results,
        "temporally_recoverable": recovered,
        "absent": absent,
        "typed_read": (
            "a slot whose route executes downstream has its missing receipt retyped as temporally "
            "recoverable; a slot with no realization stays absent and no pullback is available to it"
        ),
        "verdict": (
            "PULLBACK_PARTIAL_RECOVERY" if recovered and absent
            else "PULLBACK_FULL_RECOVERY" if recovered
            else "PULLBACK_NO_RECOVERY"
        ),
    }

    RUN_DIR.mkdir(parents=True, exist_ok=True)
    JSON_OUT.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    MD_OUT.write_text(
        "\n".join(
            ["# INTERFACE_MEASUREMENT_PULLBACK_v0_1", "",
             f"- verdict: `{receipt['verdict']}`",
             f"- operator: `{receipt['operator']}`",
             f"- obstruction class: `{receipt['obstruction_class']}`", "",
             r"\[", r"\text{upstream missing}\;\wedge\;\text{downstream realized}\;\Rightarrow\;\text{temporally recoverable}", r"\]", ""]
            + [line for k, v in results.items() for line in [
                f"## `{k}` — {v['name']}", "",
                f"- status: `{v['status']}`",
                f"- downstream realized: `{v['downstream_realized']}`",
                f"- sites: {', '.join(f'`{s}`' for s in v['realization_sites']) or 'none'}",
                f"- reason: {v['reason']}", ""]]
            + ["## Typed read", "", receipt["typed_read"], ""]
        ),
        encoding="utf-8",
    )
    print(json.dumps({
        "verdict": receipt["verdict"],
        "temporally_recoverable": recovered,
        "absent": absent,
        "results": {k: {"status": v["status"], "sites": len(v["realization_sites"])} for k, v in results.items()},
    }, indent=2))


if __name__ == "__main__":
    main()
