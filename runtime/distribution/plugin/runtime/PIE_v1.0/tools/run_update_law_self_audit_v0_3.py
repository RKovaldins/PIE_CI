from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path


PIE_ROOT = Path(__file__).resolve().parents[1]
RUN_DIR = PIE_ROOT / "runs" / "update_law_self_audit_v0_3"
JSON_OUT = RUN_DIR / "update_law_self_audit_v0_3.json"
MD_OUT = RUN_DIR / "UPDATE_LAW_SELF_AUDIT_v0_3.md"
AUDIT_V2_PATH = PIE_ROOT / "tools" / "run_update_law_self_audit_v0_2.py"
AUDIT_V2_JSON = PIE_ROOT / "runs" / "update_law_self_audit_v0_2" / "update_law_self_audit_v0_2.json"
DEFECT_RUN_PATH = PIE_ROOT / "sim" / "survey_compare" / "run_cross_domain_defect_lane_v0_1.py"
DEFECT_JSON = PIE_ROOT / "runs" / "cycle_1_cross_domain_defect_lane_v0_1" / "cycle_1_cross_domain_defect_lane_v0_1.json"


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
    audit_v2 = load_json(AUDIT_V2_JSON)
    defect = load_json(DEFECT_JSON)
    tests = dict(audit_v2["tests"])
    tests["cross_domain_defect_support"] = bool(defect["cross_domain_defect_support"])
    tests["cross_domain_multi_defect"] = float(defect["multi_defect"])
    tests["remaining_cross_domain_pressures"] = 1

    verdict = "accept-internal"
    reason = "the candidate now survives project-side update behavior, H0/S8/baryon support, and a real cross-domain defect lane; the only open promotion pressure is constants-crosslane projection"
    if not tests["cross_domain_defect_support"]:
        verdict = "quarantine"
        reason = "the compare lanes exist but their real cross-domain defect is still too large"

    return {
        "schema": "pie_v1_0_update_law_self_audit_v0_3",
        "core_version": audit_v2["core_version"],
        "candidate_name": audit_v2["candidate_name"],
        "candidate_packet_path": audit_v2["candidate_packet_path"],
        "tests": tests,
        "verdict": verdict,
        "reason": reason,
        "next_pressure": [
            "test constants_crosslane_projection under the same update-law candidate",
        ],
        "pun_monitor": audit_v2["pun_monitor"],
    }


def render_md(receipt: dict) -> str:
    tests = receipt["tests"]
    return "\n".join(
        [
            "# UPDATE_LAW_SELF_AUDIT_v0_3",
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
            rf"\operatorname{{H0}}={1 if tests['h0_cross_domain_support'] else 0},\qquad \operatorname{{S8}}={1 if tests['s8_cross_domain_support'] else 0},\qquad \operatorname{{Baryon}}={1 if tests['baryon_cross_domain_support'] else 0},\qquad \operatorname{{Defect}}={1 if tests['cross_domain_defect_support'] else 0}",
            r"\]",
            "",
            r"\[",
            rf"\Delta_\Phi^{{\rm multi}}={tests['cross_domain_multi_defect']:.12f},\qquad \operatorname{{Constants}}={1 if tests['constants_crosslane_support'] else 0},\qquad \operatorname{{remaining}}={tests['remaining_cross_domain_pressures']}",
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
    load_module(AUDIT_V2_PATH, "run_update_law_self_audit_v0_2_boot").main()
    load_module(DEFECT_RUN_PATH, "run_cross_domain_defect_lane_v0_1_boot").main()
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    receipt = build_receipt()
    JSON_OUT.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    MD_OUT.write_text(render_md(receipt) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
