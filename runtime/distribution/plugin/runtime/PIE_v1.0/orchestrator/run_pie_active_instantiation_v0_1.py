from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
RUN_DIR = PIE_ROOT / "runs" / "pie_active_instantiation_v0_1"
TRANSLATOR_PATH = PIE_ROOT / "orchestrator" / "run_operational_demand_translation_v0_1.py"
HARNESS_PATH = PIE_ROOT / "orchestrator" / "run_honest_self_improvement_harness_v0_1.py"
BRIDGE_PATH = PIE_ROOT / "orchestrator" / "run_pie_actuation_bridge_v0_1.py"
ACTIVE_PATH = PIE_ROOT / "orchestrator" / "pie_active_instantiation_common_v0_1.py"
MAX_PASSES = 4

DEMO_TEXT = (
    "Run intake before guesswork. Sort before compare. Preserve trace, residue, and replay. "
    "If separator pressure survives the local pass, execute the random intake branch and seat "
    "the next lawful distinction instead of re-reading the same seed."
)


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


TRANSLATOR = load_module(TRANSLATOR_PATH, "pie_active_instantiation_translator_v0_1")
HARNESS = load_module(HARNESS_PATH, "pie_active_instantiation_harness_v0_1")
BRIDGE = load_module(BRIDGE_PATH, "pie_active_instantiation_bridge_v0_1")
ACTIVE = load_module(ACTIVE_PATH, "pie_active_instantiation_common_v0_1")


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def clean_text(value: Any) -> str:
    return " ".join(str(value or "").split())


def run_active_loop(source_text: str) -> dict[str, Any]:
    demand = clean_text(source_text)
    passes: list[dict[str, Any]] = []
    seen_obstructions: list[str] = []
    stop_reason = "loop_cap"

    for index in range(1, MAX_PASSES + 1):
        translation = TRANSLATOR.build_receipt(demand)
        harness = HARNESS.build_receipt(demand)
        failure = harness["failure_reintegrate_receipt"]
        action_class = clean_text(failure["next_action_class"])
        primary = clean_text(failure["primary_obstruction"])
        prompt_seed = clean_text(failure["compiled_next_pressure"]["prompt_seed"])
        actuation = BRIDGE.build_receipt(action_class, translation)
        active_follow_on = ACTIVE.run_follow_on(
            action_class=action_class,
            actuation_receipt=actuation,
            translation_receipt=translation,
        )

        passes.append(
            {
                "index": index,
                "demand": demand,
                "deepest_stage": clean_text(translation.get("deepest_stage")),
                "governor_stage": clean_text(harness.get("governor_stage")),
                "primary_obstruction": primary,
                "next_action_class": action_class,
                "translation_verdict": clean_text(translation.get("verdict")),
                "harness_verdict": clean_text(harness.get("verdict")),
                "actuation_verdict": clean_text(actuation.get("verdict")),
                "actuation_finding": clean_text(actuation.get("execution", {}).get("finding")),
                "active_follow_on_verdict": clean_text(active_follow_on.get("verdict")),
                "active_follow_on_delta": clean_text(active_follow_on.get("active_delta")),
                "active_scripts": active_follow_on.get("scripts_selected", []),
            }
        )

        if harness["governor_stage"] == "BLOCKED":
            stop_reason = "blocked_scope"
            break
        if primary in seen_obstructions:
            stop_reason = "repeated_residue"
            break

        next_demand = clean_text(
            f"{prompt_seed} {actuation['demand_delta']} {active_follow_on['active_delta']}"
        )
        if not next_demand or next_demand == demand:
            stop_reason = "fixed_point"
            break

        seen_obstructions.append(primary)
        demand = next_demand

    final_pass = passes[-1]
    return {
        "schema": "pie_active_instantiation_receipt_v0_1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source_text": source_text,
        "stop_reason": stop_reason,
        "pass_count": len(passes),
        "passes": passes,
        "final_obstruction": final_pass["primary_obstruction"],
        "final_action_class": final_pass["next_action_class"],
        "final_follow_on_status": final_pass["active_follow_on_verdict"],
        "direct_read": (
            "TranslateDemand -> FailureReintegrate -> ActuationBridge -> real downstream tool execution "
            "-> returned receipt pressure -> next pass"
        ),
    }


def render_markdown(receipt: dict[str, Any]) -> str:
    lines = [
        "# PIE active instantiation v0.1",
        "",
        "- This pass executes the downstream tool stage instead of stopping at the action-class label.",
        f"- stop_reason: `{receipt['stop_reason']}`",
        f"- pass_count: `{receipt['pass_count']}`",
        f"- final_obstruction: `{receipt['final_obstruction']}`",
        f"- final_action_class: `{receipt['final_action_class']}`",
        f"- final_follow_on_status: `{receipt['final_follow_on_status']}`",
        "",
        "## Passes",
        "",
    ]
    for row in receipt["passes"]:
        lines.extend(
            [
                f"### Pass {row['index']}",
                f"- obstruction: `{row['primary_obstruction']}`",
                f"- action: `{row['next_action_class']}`",
                f"- actuation: `{row['actuation_verdict']}` :: {row['actuation_finding']}",
                f"- active_follow_on: `{row['active_follow_on_verdict']}`",
                f"- scripts: {', '.join(row['active_scripts']) or 'none'}",
                f"- delta: {row['active_follow_on_delta']}",
                "",
            ]
        )
    return "\n".join(lines).rstrip() + "\n"

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run a real PIE active-instantiation loop with downstream tool execution.")
    parser.add_argument("input", nargs="?", help="Plain-text source prompt")
    parser.add_argument("--demo", action="store_true", help="Run the built-in demo demand")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.demo or not args.input:
        source_text = DEMO_TEXT
    else:
        source_text = args.input

    receipt = run_active_loop(source_text)
    json_path = RUN_DIR / "pie_active_instantiation_receipt_v0_1.json"
    md_path = RUN_DIR / "PIE_ACTIVE_INSTANTIATION_RECEIPT_v0_1.md"
    write_json(json_path, receipt)
    write_text(md_path, render_markdown(receipt))
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
