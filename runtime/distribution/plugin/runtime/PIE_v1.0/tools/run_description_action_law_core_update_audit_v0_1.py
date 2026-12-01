from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

PIE_ROOT = Path(__file__).resolve().parents[1]
PACKET_TOOL = PIE_ROOT / "tools" / "compile_description_action_law_core_update_package_v0_1.py"
PACKET_JSON = PIE_ROOT / "candidates" / "description_action_law_core_update_package_v0_1" / "description_action_law_core_update_package_v0_1.json"
RUN_DIR = PIE_ROOT / "runs" / "description_action_law_core_update_audit_v0_1"
JSON_OUT = RUN_DIR / "description_action_law_core_update_audit_v0_1.json"
MD_OUT = RUN_DIR / "DESCRIPTION_ACTION_LAW_CORE_UPDATE_AUDIT_v0_1.md"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def fraction(checks: dict[str, bool]) -> float:
    total = len(checks)
    count = sum(1 for value in checks.values() if value)
    return count / total if total else 0.0


def build_receipt() -> dict[str, Any]:
    packet = load_json(PACKET_JSON)
    stage_map = {stage["stage"]: stage for stage in packet["stages"]}
    rules = {rule["label"]: rule for rule in packet["package_rules"]}

    description_checks = {
        "description_seat_present": "DescriptionSeat" in stage_map,
        "route_body_present": "DescriptionRouteBody" in stage_map,
        "audit_body_present": "DescriptionAuditBody" in stage_map,
        "localization_composed_over_route": r"\mathfrak M_\star=\operatorname{LocalizeRecoverableDistinction}\circ T_\star" == stage_map["DescriptionSeat"]["equation"],
        "description_mentions_owner_shape": "owner" in stage_map["DescriptionSeat"]["meaning"],
    }
    action_checks = {
        "action_field_present": "ActionFieldSeat" in stage_map,
        "runtime_loop_present": "ActionFieldLoop" in stage_map,
        "primitive_outputs_present": "ActionFieldOutputs" in stage_map,
        "primitive_inside_loop": r"\mathbb P=R\big|_{\rm primitive}=\operatorname{Path}_{\mathcal O_{\rm ring}}\big|_{\text{primitive-family recovery}}" == stage_map["ActionFieldSeat"]["equation"],
        "action_mentions_recovery_fiber": "recovery" in stage_map["ActionFieldSeat"]["meaning"],
    }
    law_checks = {
        "generator_equivalence_present": "LawSeat" in stage_map,
        "recovery_necessity_present": "LawRecoveryNecessity" in stage_map,
        "trace_necessity_present": "LawTraceNecessity" in stage_map,
        "law_starts_from_equivalence": r"G\sim G'\iff \forall U_0,\quad \mathcal H(G,U_0)\equiv\mathcal H(G',U_0)" == stage_map["LawSeat"]["equation"],
        "law_mentions_traces": "trace" in stage_map["LawTraceNecessity"]["meaning"],
    }
    coupling_checks = {
        "no_seat_collapse_rule_present": "NoSeatCollapse" in rules,
        "description_to_action_rule_present": "DescriptionBeforeActionRead" in rules,
        "law_to_action_rule_present": "LawConstrainsActionField" in rules,
        "stack_read_present": packet["coupling"]["stack_read"] == r"\text{description}\to\text{action/field}\to\text{laws}",
        "labels_scrubbed_to_bodies": "ScrubLabelsToBodies" in rules and len(packet["label_scrub"]) == 3,
    }
    source_checks = {
        "description_sources_exist": all(Path(path).exists() for path in packet["source_cluster"]["description_sources"]),
        "action_sources_exist": all(Path(path).exists() for path in packet["source_cluster"]["action_sources"]),
        "law_sources_exist": all(Path(path).exists() for path in packet["source_cluster"]["law_sources"]),
        "candidate_status_submit": packet["status"] == "SUBMIT_TO_CORE_AUDIT",
    }

    response_profile = {
        "description": fraction(description_checks),
        "action": fraction(action_checks),
        "law": fraction(law_checks),
        "coupling": fraction(coupling_checks),
        "sources": fraction(source_checks),
    }

    all_checks = all(
        value
        for group in (description_checks, action_checks, law_checks, coupling_checks, source_checks)
        for value in group.values()
    )
    verdict = "CORE_UPDATE_STACK_PASS" if all_checks else "CORE_UPDATE_STACK_QUARANTINE"
    reason = (
        "after label scrubbing, the three seats close coherently as description, action/field, and law without role collapse"
        if verdict == "CORE_UPDATE_STACK_PASS"
        else "at least one seat, coupling rule, or source anchor is still missing or mis-typed"
    )

    return {
        "schema": "pie_description_action_law_core_update_audit_v0_1",
        "candidate_packet_path": str(PACKET_JSON),
        "description_checks": description_checks,
        "action_checks": action_checks,
        "law_checks": law_checks,
        "coupling_checks": coupling_checks,
        "source_checks": source_checks,
        "response_profile": response_profile,
        "verdict": verdict,
        "reason": reason,
        "direct_read": "1 = description, 2 = action and field, 3 = laws",
    }


def render_md(receipt: dict[str, Any]) -> str:
    rp = receipt["response_profile"]
    return "\n".join(
        [
            "# DESCRIPTION_ACTION_LAW_CORE_UPDATE_AUDIT_v0_1",
            "",
            r"\[",
            r"\text{description}\to\text{action/field}\to\text{laws}",
            r"\to",
            rf"\text{{{receipt['verdict']}}}",
            r"\]",
            "",
            r"\[",
            rf"s_{{\rm desc}}={rp['description']:.3f},\quad s_{{\rm act}}={rp['action']:.3f},\quad s_{{\rm law}}={rp['law']:.3f},\quad s_{{\rm coup}}={rp['coupling']:.3f},\quad s_{{\rm src}}={rp['sources']:.3f}",
            r"\]",
            "",
            f"- verdict: {receipt['verdict']}",
            f"- reason: {receipt['reason']}",
            f"- direct_read: {receipt['direct_read']}",
            f"- candidate_packet_path: `{receipt['candidate_packet_path']}`",
        ]
    )


def main() -> None:
    load_module(PACKET_TOOL, "compile_description_action_law_core_update_package_v0_1_boot").main()
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    receipt = build_receipt()
    JSON_OUT.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    MD_OUT.write_text(render_md(receipt) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
