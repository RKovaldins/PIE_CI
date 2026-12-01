from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
OPERATOR_PATH = PIE_ROOT / "operators" / "pie_main_operator_v1_13.py"
ACTUATION_BRIDGE_PATH = PIE_ROOT / "orchestrator" / "run_pie_actuation_bridge_v0_1.py"
RUN_DIR = PIE_ROOT / "runs" / "ratio_construendi_v0_1"
_ACTION_INVENTORY: dict[str, dict[str, Any]] | None = None


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def load_operator():
    spec = importlib.util.spec_from_file_location("pie_main_operator_v1_13_ratio_construendi", OPERATOR_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load operator from {OPERATOR_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module.PIEMainOperatorV23


def clean(value: Any) -> str:
    return " ".join(str(value or "").split())


def load_action_inventory() -> dict[str, dict[str, Any]]:
    global _ACTION_INVENTORY
    if _ACTION_INVENTORY is not None:
        return _ACTION_INVENTORY
    bridge = load_module(ACTUATION_BRIDGE_PATH, "pie_actuation_bridge_v0_1_ratio_construendi")
    surfaces = bridge.load_tool_surfaces()
    inventory: dict[str, dict[str, Any]] = {}
    for action_class, surface_name in sorted(bridge.ACTION_SURFACE.items()):
        surface = surfaces.get(surface_name, {})
        scripts = [str(item) for item in surface.get("authoritative_scripts") or []]
        inline = surface_name in bridge.INLINE_EXECUTORS
        inventory[action_class] = {
            "surface": surface_name,
            "surface_source": clean(surface.get("_source")),
            "authoritative_scripts": scripts,
            "registered": True,
            "callable": inline or bool(scripts),
            "inline": inline,
        }
    _ACTION_INVENTORY = inventory
    return inventory


def default_candidates(
    *,
    pressure_id: str,
    route_inventory: dict[str, dict[str, Any]],
    expected_action_class: str,
) -> list[dict[str, Any]]:
    common = {
        "preserves_invariants": True,
        "recoverable_after_transform": True,
        "preserves_parent": True,
        "trajectory": ["generate", "admit", "intersect", "compile", "bind", "perturb"],
        "shortcut_claim": False,
    }
    candidates: list[dict[str, Any]] = []
    for action_class, owner in sorted(route_inventory.items()):
        provenance = [
            str(ACTUATION_BRIDGE_PATH),
            clean(owner.get("surface_source")),
            *[str(item) for item in owner.get("authoritative_scripts") or []],
        ]
        provenance = [item for item in provenance if item]
        candidates.append(
            dict(
                common,
                route_id=f"Gamma::{action_class}",
                action_class=action_class,
                executable=bool(owner.get("callable")),
                binds_state=bool(owner.get("registered")),
                receipt_id=f"actuation::{owner.get('surface')}::{pressure_id}",
                provenance=provenance,
                owner=owner,
            )
        )
    correct = next(
        candidate for candidate in candidates if candidate["action_class"] == expected_action_class
    )
    candidates.extend(
        [
            dict(correct, route_id="Gamma::invariant_break", preserves_invariants=False),
            dict(correct, route_id="Gamma::shortcut", trajectory=[], shortcut_claim=True),
            dict(correct, route_id="Gamma::description_only", executable=False, binds_state=False),
            dict(correct, route_id="Gamma::unreceipted", receipt_id="", provenance=[]),
        ]
    )
    return candidates


def build_receipt(
    residue_packet: dict[str, Any],
    *,
    primary_obstruction: str,
    action_class: str,
    disabled_constraints: list[str] | None = None,
    residue_reentry: bool = True,
) -> dict[str, Any]:
    operator = load_operator()
    pressure_id = clean(residue_packet.get("residue_id")) or "rho_untyped"
    source_residue = [
        clean(residue_packet.get("residue_text")),
        *[clean(item) for item in residue_packet.get("carried_residue") or []],
    ]
    derived_action_class = operator.diagnostic_action_classes.get(primary_obstruction)
    if derived_action_class is None:
        raise ValueError(f"unknown construction diagnostic: {primary_obstruction}")
    if action_class != derived_action_class:
        raise ValueError(
            f"legacy failure route {action_class} conflicts with RatioConstruendi route {derived_action_class}"
        )
    route_inventory = load_action_inventory()
    receipt = operator.ratio_construendi(
        pressure_id=pressure_id,
        diagnostic=primary_obstruction,
        expected_action_class=action_class,
        candidates=default_candidates(
            pressure_id=pressure_id,
            route_inventory=route_inventory,
            expected_action_class=derived_action_class,
        ),
        active_invariants=("I_cov", "I_act", "I_cons", "I_erase", "I_obs"),
        admissible_transforms=("representation_change", "parent_projection", "deletion_replay"),
        source_residue=source_residue,
        disabled_constraints=disabled_constraints or [],
        residue_reentry=residue_reentry,
    )
    receipt["input_forced_roles"] = list(residue_packet.get("forced_roles") or [])
    receipt["input_indicators"] = dict(residue_packet.get("indicators") or {})
    receipt["action_owner_inventory"] = route_inventory
    return receipt


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Compile typed residue into a minimal bound construction witness")
    parser.add_argument("input", type=Path, help="Typed residue packet JSON")
    parser.add_argument("--primary", required=True, help="Selected obstruction class")
    parser.add_argument("--action-class", required=True, help="Expected lawful action class")
    parser.add_argument("--output", type=Path)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    residue_packet = json.loads(args.input.read_text(encoding="utf-8-sig"))
    receipt = build_receipt(
        residue_packet,
        primary_obstruction=args.primary,
        action_class=args.action_class,
    )
    output = args.output or RUN_DIR / "ratio_construendi_receipt_v0_1.json"
    write_json(output, receipt)
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
