from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
RUN_DIR = PIE_ROOT / "runs" / "update_law_self_audit_v0_5"
JSON_OUT = RUN_DIR / "update_law_self_audit_v0_5.json"
MD_OUT = RUN_DIR / "UPDATE_LAW_SELF_AUDIT_v0_5.md"
AUDIT_V4_PATH = PIE_ROOT / "tools" / "run_update_law_self_audit_v0_4.py"
AUDIT_V4_JSON = PIE_ROOT / "runs" / "update_law_self_audit_v0_4" / "update_law_self_audit_v0_4.json"
IDENTITY_V2_PATH = PIE_ROOT / "tools" / "run_identity_boundary_check_v0_2.py"
IDENTITY_V2_JSON = PIE_ROOT / "runs" / "cycle_1_identity_boundary_check_v0_2" / "cycle_1_identity_boundary_check_v0_2.json"
BRIDGE_JSON = PIE_ROOT / "runs" / "cycle_11_epoch_bridge_v0_5" / "cycle_11_epoch_bridge_v0_5.json"
CORE_PATH = PIE_ROOT / "core" / "TYPED_OPERATOR_RING_v0_15.txt"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def build_receipt() -> dict[str, Any]:
    audit_v4 = load_json(AUDIT_V4_JSON)
    identity = load_json(IDENTITY_V2_JSON)
    bridge = load_json(BRIDGE_JSON)
    core_text = CORE_PATH.read_text(encoding="utf-8-sig")
    tests = dict(audit_v4["tests"])
    tests.update(
        {
            "analytic_completion_present": "THE_lawful" in core_text,
            "typed_incident_intake_present": "Xi_incident" in core_text,
            "no_teleology_boundary_present": "NoTele_u" in core_text,
            "branch_classifier_present": "Branch_sig_self" in core_text,
            "quotient_before_generator_present": "GenEq_var" in core_text and "RedundancyQuotient_U" in core_text,
            "metric_guard_present": "NeedG_var" in core_text and "g_var_candidate" in core_text,
            "law_failure_typed_residue_present": "rho_tau(A; K)" in core_text,
            "prior_epoch_bridge_carried": bool(bridge.get("cycle_12_can_open")) and bool(bridge.get("pie_v1_0_cycle_1_can_open")),
            "version_boundary_promoted": identity["verdict"] == "PROMOTE_TO_PIE_V1_1",
        }
    )

    promoted_checks = all(
        (
            tests["analytic_completion_present"],
            tests["typed_incident_intake_present"],
            tests["no_teleology_boundary_present"],
            tests["branch_classifier_present"],
            tests["quotient_before_generator_present"],
            tests["metric_guard_present"],
            tests["law_failure_typed_residue_present"],
            tests["prior_epoch_bridge_carried"],
            tests["version_boundary_promoted"],
            tests["h0_cross_domain_support"],
            tests["s8_cross_domain_support"],
            tests["baryon_cross_domain_support"],
            tests["constants_crosslane_support"],
        )
    )

    if promoted_checks:
        verdict = "PROMOTE_VERSION_INTERNAL"
        reason = "the prior internal candidate survives intact, the carried epoch bridge is preserved, and the self-interaction/update sector is now explicitly seated as a lawful analytic completion rather than implicit scaffolding"
        next_pressure = [
            "run the PIE_v1.1 cycle gate on the carried epoch bridge",
            "run the PIE_v1.1 domain probe under the promoted operator",
            "keep the domain crown external unless a new physical lane forces promotion beyond operational acceptance",
        ]
    else:
        verdict = "QUARANTINE_PROMOTION"
        reason = "the promotion candidate is missing either carried bridge continuity or one of the lawful analytic-completion guards"
        next_pressure = [
            "repair missing analytic-completion guards or bridge carry",
            "rerun the identity boundary and update-law self audit",
        ]

    return {
        "schema": "pie_v1_1_update_law_self_audit_v0_5",
        "core_version": "TYPED_OPERATOR_RING_v0_15",
        "candidate_name": audit_v4["candidate_name"],
        "candidate_packet_path": audit_v4["candidate_packet_path"],
        "tests": tests,
        "verdict": verdict,
        "reason": reason,
        "next_pressure": next_pressure,
        "version_name": identity["version_name"],
        "pun_monitor": audit_v4["pun_monitor"],
    }


def render_md(receipt: dict[str, Any]) -> str:
    tests = receipt["tests"]
    return "\n".join(
        [
            "# UPDATE_LAW_SELF_AUDIT_v0_5",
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
            rf"\operatorname{{AnalyticCompletion}}={1 if tests['analytic_completion_present'] else 0},\qquad \operatorname{{TypedIncident}}={1 if tests['typed_incident_intake_present'] else 0},\qquad \operatorname{{NoTele}}={1 if tests['no_teleology_boundary_present'] else 0},\qquad \operatorname{{QuotientFirst}}={1 if tests['quotient_before_generator_present'] else 0}",
            r"\]",
            "",
            r"\[",
            rf"\operatorname{{BridgeCarry}}={1 if tests['prior_epoch_bridge_carried'] else 0},\qquad \operatorname{{PromoteV11}}={1 if tests['version_boundary_promoted'] else 0},\qquad \operatorname{{crossDomainForced}}={1 if tests['independent_action_correspondence_forced'] else 0}",
            r"\]",
            "",
            f"- verdict: {receipt['verdict']}",
            f"- reason: {receipt['reason']}",
            f"- version_name: `{receipt['version_name']}`",
            f"- pun_detected: {1 if receipt['pun_monitor']['detected'] else 0}",
        ]
    )


def main() -> None:
    load_module(AUDIT_V4_PATH, "run_update_law_self_audit_v0_4_boot").main()
    load_module(IDENTITY_V2_PATH, "run_identity_boundary_check_v0_2_boot").main()
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    receipt = build_receipt()
    JSON_OUT.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    MD_OUT.write_text(render_md(receipt) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
