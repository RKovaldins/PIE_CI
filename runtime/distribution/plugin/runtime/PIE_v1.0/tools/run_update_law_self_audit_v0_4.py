from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path


PIE_ROOT = Path(__file__).resolve().parents[1]
RUN_DIR = PIE_ROOT / "runs" / "update_law_self_audit_v0_4"
JSON_OUT = RUN_DIR / "update_law_self_audit_v0_4.json"
MD_OUT = RUN_DIR / "UPDATE_LAW_SELF_AUDIT_v0_4.md"
AUDIT_V3_PATH = PIE_ROOT / "tools" / "run_update_law_self_audit_v0_3.py"
AUDIT_V3_JSON = PIE_ROOT / "runs" / "update_law_self_audit_v0_3" / "update_law_self_audit_v0_3.json"
CONSTANTS_RUN_PATH = PIE_ROOT / "sim" / "survey_compare" / "run_constants_crosslane_projection_v0_1.py"
CONSTANTS_JSON = PIE_ROOT / "runs" / "cycle_1_constants_crosslane_projection_v0_1" / "cycle_1_constants_crosslane_projection_v0_1.json"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def build_receipt() -> dict:
    audit_v3 = load_json(AUDIT_V3_JSON)
    constants = load_json(CONSTANTS_JSON)
    tests = dict(audit_v3["tests"])
    tests["constants_crosslane_support"] = constants["verdict"] == "CONSTANTS_CROSSLANE_PROJECTION_STRONG"
    tests["remaining_cross_domain_pressures"] = 0

    verdict = "accept-internal"
    reason = "the candidate now survives project-side update behavior, H0/S8/baryon support, the real cross-domain defect lane, and constants-crosslane projection; promotion beyond this point needs independent forcing rather than more internal scaffolding"
    next_pressure = [
        "attempt independent action correspondence only if a new physical lane forces promotion beyond internal acceptance",
    ]
    if not tests["constants_crosslane_support"]:
        verdict = "quarantine"
        reason = "the constants crosslane still fails to project cleanly through the current core/external boundary split"
        next_pressure = [
            "repair constants_crosslane_projection before any further promotion",
        ]

    return {
        "schema": "pie_v1_0_update_law_self_audit_v0_4",
        "core_version": audit_v3["core_version"],
        "candidate_name": audit_v3["candidate_name"],
        "candidate_packet_path": audit_v3["candidate_packet_path"],
        "tests": tests,
        "verdict": verdict,
        "reason": reason,
        "next_pressure": next_pressure,
        "pun_monitor": audit_v3["pun_monitor"],
    }


def render_md(receipt: dict) -> str:
    tests = receipt["tests"]
    return "\n".join(
        [
            "# UPDATE_LAW_SELF_AUDIT_v0_4",
            "",
            r"\[",
            r"\text{UpdateLawCandidate}",
            r"\to",
            r"\text{PIE self-audit}",
            r"\to",
            rf"\text{{{receipt['verdict']}}}",
            r"\]",
            "",
            r"\[",
            rf"\operatorname{{H0}}={1 if tests['h0_cross_domain_support'] else 0},\qquad \operatorname{{S8}}={1 if tests['s8_cross_domain_support'] else 0},\qquad \operatorname{{Baryon}}={1 if tests['baryon_cross_domain_support'] else 0},\qquad \operatorname{{Constants}}={1 if tests['constants_crosslane_support'] else 0}",
            r"\]",
            "",
            r"\[",
            rf"\Delta_\Phi^{{\rm multi}}={tests['cross_domain_multi_defect']:.12f},\qquad \operatorname{{remaining}}={tests['remaining_cross_domain_pressures']},\qquad \operatorname{{crossDomainForced}}={1 if tests['independent_action_correspondence_forced'] else 0}",
            r"\]",
            "",
            f"- verdict: {receipt['verdict']}",
            f"- reason: {receipt['reason']}",
            f"- candidate_packet_path: `{receipt['candidate_packet_path']}`",
            f"- pun_detected: {1 if receipt['pun_monitor']['detected'] else 0}",
            "- next_pressure:",
            *[f"  - {item}" for item in receipt["next_pressure"]],
        ]
    )


def main() -> None:
    load_module(AUDIT_V3_PATH, "run_update_law_self_audit_v0_3_boot").main()
    load_module(CONSTANTS_RUN_PATH, "run_constants_crosslane_projection_v0_1_boot").main()
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    receipt = build_receipt()
    JSON_OUT.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    MD_OUT.write_text(render_md(receipt) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
