from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
RUN_DIR = ROOT / "runs" / "failure_reintegrate_v0_1"
DEMO_INPUT = RUN_DIR / "demo_language_residue_packet_v0_1.json"
DEMO_OUTPUT = RUN_DIR / "demo_failure_reintegrate_receipt_v0_1.json"
RATIO_CONSTRUENDI_PATH = ROOT / "tools" / "run_ratio_construendi_v0_1.py"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


RATIO_CONSTRUENDI = load_module(RATIO_CONSTRUENDI_PATH, "pie_ratio_construendi_v0_1_failure")


LEGACY_RESIDUE_MAP = {
    "rho_unwitnessed": "missing_witness",
    "rho_no_legal_response": "missing_operator",
    "rho_choice": "missing_separator",
    "rho_external_action": "open_external_pressure_carry",
    "rho_operator_gain": "new_operator_required",
    "rho_posthoc_event_split": "missing_ledger",
    "rho_face_conflict": "missing_interpretation_bridge",
    "rho_null_inline": "inline_fix_available",
    "rho_obligation_open": "missing_seat",
}

PRIORITY = [
    "missing_operator",
    "new_operator_required",
    "misbound",
    "under_specified",
    "missing_separator",
    "missing_seat",
    "missing_witness",
    "missing_ledger",
    "missing_interpretation_bridge",
    "label_bias",
    "zero_ledger_bias",
    "new_invariant_family_candidate",
    "measurement_residue",
    "metric_residue",
    "open_external_pressure_carry",
    "inline_fix_available",
]

ACTION_CLASS = {
    "missing_operator": "operator_derivation",
    "new_operator_required": "operator_compile_audit",
    "misbound": "operator_rebinding",
    "under_specified": "operator_refinement",
    "missing_separator": "separator_generation",
    "missing_seat": "seat_recovery",
    "missing_witness": "witness_search",
    "missing_ledger": "ledger_recovery",
    "missing_interpretation_bridge": "bridge_recovery",
    "label_bias": "symbol_scrub_rerun",
    "zero_ledger_bias": "zero_event_residue_test",
    "new_invariant_family_candidate": "invariant_family_audit",
    "measurement_residue": "observation_contract_repair",
    "metric_residue": "metric_repair",
    "open_external_pressure_carry": "carry_external_pressure",
    "inline_fix_available": "inline_fix",
}

PRESSURE_TEMPLATE = {
    "missing_operator": "Derive the least operator that makes the current route executable without inventing extra ontology.",
    "new_operator_required": "Compile the newly forced operator candidate and require witness plus deletion tests before seating.",
    "misbound": "Bind the already-existing capability to the active local operator realization before deriving another mechanism.",
    "under_specified": "Refine the existing operator on the same seat by the least domain-forced extension that preserves its old domain.",
    "missing_separator": "Derive the target-indexed primitive recovery path whose Y=separator face yields the least admitted operator that partitions the surviving candidate classes without guessing the target ontology.",
    "missing_seat": "Seat the exact missing role before continuing the route.",
    "missing_witness": "Obtain or emit the witness that makes the current distinction auditable.",
    "missing_ledger": "Recover the ledger that preserves the event/update distinction instead of collapsing it.",
    "missing_interpretation_bridge": "Recover the bridge from current readout face back to the operative body.",
    "label_bias": "Scrub labels and rerun from forced roles only.",
    "zero_ledger_bias": "Test whether an apparent zero still leaves nonzero event residue.",
    "new_invariant_family_candidate": "Promote the repeated residue class into a candidate invariant-family audit.",
    "measurement_residue": "Tighten the observation contract and measurement semantics before concluding.",
    "metric_residue": "Tighten the metric or readable chart before subtraction or ranking.",
    "open_external_pressure_carry": "Carry the witness as external pressure; do not compile it as internal mechanism.",
    "inline_fix_available": "Apply the inline repair only if it preserves next operation and residue type.",
}


@dataclass
class ResidueRead:
    classes: list[str]
    primary: str
    next_action_class: str
    prompt_seed: str


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def boolish(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value != 0
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "y", "pass", "active"}
    return False


def collect_classes(packet: dict[str, Any]) -> list[str]:
    classes: set[str] = set()

    indicators = packet.get("indicators", {})
    for key, value in indicators.items():
        if boolish(value):
            classes.add(str(key))

    legacy = packet.get("legacy_residue")
    if isinstance(legacy, str) and legacy in LEGACY_RESIDUE_MAP:
        classes.add(LEGACY_RESIDUE_MAP[legacy])

    failure_kind = packet.get("failure_kind")
    if failure_kind == "wrong_face":
        classes.add("missing_interpretation_bridge")
    elif failure_kind == "zero_illusion":
        classes.add("zero_ledger_bias")
    elif failure_kind == "label_collapse":
        classes.add("label_bias")

    source_domain = packet.get("source_domain")
    if source_domain == "language":
        if boolish(packet.get("unmapped_claim")):
            classes.add("missing_seat")
        if boolish(packet.get("surviving_classes_gt_one")):
            classes.add("missing_separator")
        if boolish(packet.get("operator_not_found")):
            classes.add("missing_operator")
        if boolish(packet.get("repeated_residue_pattern")):
            classes.add("new_invariant_family_candidate")

    if boolish(packet.get("external_pressure_only")):
        classes.add("open_external_pressure_carry")

    if boolish(packet.get("inline_fix_available")):
        classes.add("inline_fix_available")

    return sorted(classes)


def choose_primary(classes: list[str]) -> str:
    for key in PRIORITY:
        if key in classes:
            return key
    return classes[0]


def compile_prompt(packet: dict[str, Any], primary: str) -> str:
    residue_text = packet.get("residue_text") or packet.get("direct_read") or packet.get("residue_id") or "unclosed residue"
    forced_roles = packet.get("forced_roles", [])
    forced_roles_text = ", ".join(str(x) for x in forced_roles) if forced_roles else "forced roles not yet exported"
    legality_pressure = packet.get("next_legality_pressure") or PRESSURE_TEMPLATE[primary]
    return (
        f"Start from forced roles: {forced_roles_text}. "
        f"Current residue: {residue_text}. "
        f"Pressure: {legality_pressure}. "
        "Do not name the expected target object."
    )


def classify(packet: dict[str, Any]) -> ResidueRead:
    classes = collect_classes(packet)
    if not classes:
        return ResidueRead(
            classes=[],
            primary="none",
            next_action_class="close",
            prompt_seed="",
        )
    primary = choose_primary(classes)
    return ResidueRead(
        classes=classes,
        primary=primary,
        next_action_class=ACTION_CLASS[primary],
        prompt_seed=compile_prompt(packet, primary),
    )


def build_receipt(packet: dict[str, Any], input_path: str) -> dict[str, Any]:
    read = classify(packet)
    no_obstruction = not read.classes
    construction = None
    next_action_class = read.next_action_class
    if not no_obstruction:
        construction = RATIO_CONSTRUENDI.build_receipt(
            packet,
            primary_obstruction=read.primary,
            action_class=read.next_action_class,
        )
        witness = construction.get("witness") or {}
        if construction.get("closure") == "CONSTRUCTION_WITNESS_BOUND":
            next_action_class = str(witness.get("action_class") or read.next_action_class)
    return {
        "schema": "pie_failure_reintegrate_receipt_v0_1",
        "date": str(date.today()),
        "input_path": input_path,
        "residue_id": packet.get("residue_id", "rho_untyped"),
        "source_domain": packet.get("source_domain", "unknown"),
        "legacy_residue": packet.get("legacy_residue"),
        "obstruction_classes": read.classes,
        "primary_obstruction": read.primary,
        "next_action_class": next_action_class,
        "compiled_next_pressure": {
            "forced_roles": packet.get("forced_roles", []),
            "unclosed_residue": None if no_obstruction else packet.get("residue_text") or packet.get("residue_id", "rho_untyped"),
            "next_legality_pressure": None if no_obstruction else packet.get("next_legality_pressure") or PRESSURE_TEMPLATE[read.primary],
            "no_target_label": True,
            "prompt_seed": read.prompt_seed,
            "construction_witness": (construction or {}).get("witness"),
            "minimal_sufficient_pile": (construction or {}).get("minimal_sufficient_pile", []),
            "valentia": ((construction or {}).get("valentia") or {}).get("outward_ports", []),
        },
        "ratio_construendi_receipt": construction,
        "direct_read": (
            "typed failure / residue -> minimal construction pile -> bound operational witness "
            "-> next pressure, carry, or successor obligation"
        ),
        "verdict": "NO_REINTEGRATION_REQUIRED" if no_obstruction else "REINTEGRATED_PRESSURE_EMITTED",
    }

def demo_packet() -> dict[str, Any]:
    return {
        "schema": "pie_residue_packet_v0_1",
        "residue_id": "rho_lang_operator_gap",
        "source_domain": "language",
        "residue_text": "generic request maps to several surviving classes and no seated operator closes them",
        "legacy_residue": "rho_choice",
        "failure_kind": "label_collapse",
        "forced_roles": ["carrier", "distinction", "witness", "comparison"],
        "next_legality_pressure": "recover the lawful separator or operator without naming the expected ontology",
        "surviving_classes_gt_one": True,
        "operator_not_found": True,
        "repeated_residue_pattern": True,
        "indicators": {
            "missing_separator": True,
            "missing_operator": True,
            "label_bias": True,
        },
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="PIE FailureReintegrate executable body")
    parser.add_argument("input", nargs="?", help="Path to residue packet JSON")
    parser.add_argument("--output", help="Path to write receipt JSON")
    parser.add_argument("--demo", action="store_true", help="Run built-in demo packet")
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    if args.demo or not args.input:
        packet = demo_packet()
        input_path = str(DEMO_INPUT)
        write_json(DEMO_INPUT, packet)
        output_path = Path(args.output) if args.output else DEMO_OUTPUT
    else:
        input_path = str(Path(args.input).resolve())
        packet = load_json(Path(args.input))
        output_path = Path(args.output) if args.output else (RUN_DIR / "failure_reintegrate_receipt_v0_1.json")

    receipt = build_receipt(packet, input_path=input_path)
    write_json(output_path, receipt)
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
