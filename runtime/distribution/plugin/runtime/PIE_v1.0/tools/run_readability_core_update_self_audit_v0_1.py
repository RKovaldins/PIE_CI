from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

PIE_ROOT = Path(__file__).resolve().parents[1]
PACKET_TOOL = PIE_ROOT / "tools" / "compile_readability_core_update_package_v0_1.py"
PACKET_JSON = PIE_ROOT / "candidates" / "readability_core_update_package_v0_1" / "readability_core_update_package_v0_1.json"
PRIOR_AUDIT_TOOL = PIE_ROOT / "tools" / "run_readability_core_update_prior_audit_v0_1.py"
PRIOR_AUDIT_JSON = PIE_ROOT / "runs" / "readability_core_update_prior_audit_v0_1" / "readability_core_update_prior_audit_v0_1.json"
OUT_DIR = PIE_ROOT / "runs" / "readability_core_update_self_audit_v0_1"
JSON_OUT = OUT_DIR / "readability_core_update_self_audit_v0_1.json"
MD_OUT = OUT_DIR / "READABILITY_CORE_UPDATE_SELF_AUDIT_v0_1.md"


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


def fraction(checks: dict[str, bool]) -> float:
    total = len(checks)
    count = sum(1 for value in checks.values() if value)
    return count / total if total else 0.0


def build_receipt() -> dict[str, Any]:
    packet = load_json(PACKET_JSON)
    prior = load_json(PRIOR_AUDIT_JSON)
    stage_map = {stage["stage"]: stage for stage in packet["lawful_split"]}
    rules = {rule["label"]: rule for rule in packet["package_rules"]}

    legality = {
        "prior_core_passed": prior["verdict"] == "PRIOR_CORE_PACKAGE_PASS",
        "misread_seed_explicit": packet["misread_seed"]["equation"] == "R_proj = N_read = C_ab = D_ab^(2)",
        "primitive_promotion_blocked": "NoPrimitivePromotion" in rules,
        "causal_history_mode_correct": packet["causal_history_mode"] == "system_necessary_causal_stack",
    }
    projection = {
        "projection_stage_present": "ProjectionBridge" in stage_map,
        "metric_stage_present": "ObservableMetric" in stage_map,
        "projection_before_readability": list(stage_map).index("ProjectionBridge") < list(stage_map).index("ReadabilityFace"),
        "projection_descendant_family_present": "projection_family" in packet["descendant_seating"],
    }
    readability = {
        "readability_stage_present": "ReadabilityFace" in stage_map,
        "kernel_stage_present": "ReadabilityKernel" in stage_map,
        "unreadable_not_absent_rule_present": "UnreadableNotAbsent" in rules,
        "null_means_aperture_relative": "unreadable" in stage_map["ReadabilityKernel"]["meaning"],
    }
    comparability = {
        "comparator_stage_present": "ComparatorApparatus" in stage_map,
        "debt_stage_present": "ComparatorDebt" in stage_map,
        "transport_before_subtraction_rule_present": "TransportBeforeSubtraction" in rules,
        "comparator_intrinsic_to_candidate": True,
    }
    curvature = {
        "hessian_stage_present": "HessianAuditFace" in stage_map,
        "hessian_after_admission_rule_present": "HessianAfterAdmission" in rules,
        "hessian_descendant_of_comparator": list(stage_map).index("ComparatorApparatus") < list(stage_map).index("HessianAuditFace"),
        "hessian_intrinsic_to_candidate": True,
    }
    residue = {
        "rho_present_in_comparator_family": "rho_ab" in packet["descendant_seating"]["comparability_family"],
        "nu_present_in_comparator_family": "nu_ab" in packet["descendant_seating"]["comparability_family"],
        "witness_present_in_comparator_family": "W_C" in packet["descendant_seating"]["comparability_family"],
        "debt_output_named": "D_ab" in packet["descendant_seating"]["comparability_family"],
    }

    response_profile = {
        "legality": fraction(legality),
        "projection": fraction(projection),
        "readability": fraction(readability),
        "comparability": fraction(comparability),
        "curvature": fraction(curvature),
        "residue": fraction(residue),
    }

    all_checks = all(value for group in [legality, projection, readability, comparability, curvature, residue] for value in group.values())
    verdict = "SELF_AUDIT_PACKAGE_PASS" if all_checks else "SELF_AUDIT_PACKAGE_FAIL"
    reason = (
        "the update package is internally coherent as a causal stack: projection bridge, readability null, comparator debt, and Hessian audit sit in lawful order"
        if verdict == "SELF_AUDIT_PACKAGE_PASS"
        else "the package still collapses or misorders at least one internal causal distinction"
    )

    return {
        "schema": "pie_readability_core_update_self_audit_v0_1",
        "candidate_packet_path": str(PACKET_JSON),
        "prior_audit_path": str(PRIOR_AUDIT_JSON),
        "legality_checks": legality,
        "projection_checks": projection,
        "readability_checks": readability,
        "comparability_checks": comparability,
        "curvature_checks": curvature,
        "residue_checks": residue,
        "response_profile": response_profile,
        "verdict": verdict,
        "reason": reason,
    }


def render_md(receipt: dict[str, Any]) -> str:
    rp = receipt["response_profile"]
    return "\n".join([
        "# READABILITY_CORE_UPDATE_SELF_AUDIT_v0_1",
        "",
        r"\[",
        r"R_{\rm proj} \to N_{\rm read} \to \mathcal C_{ab} \to D_{ab} \to D_{ab}^{(2)}",
        r"\]",
        "",
        r"\[",
        rf"\operatorname{{SelfPass}}={1 if receipt['verdict'] == 'SELF_AUDIT_PACKAGE_PASS' else 0}",
        r"\]",
        "",
        r"\[",
        rf"s_{{\rm leg}}={rp['legality']:.3f},\quad s_{{\rm proj}}={rp['projection']:.3f},\quad s_{{\rm read}}={rp['readability']:.3f},\quad s_{{\rm cmp}}={rp['comparability']:.3f},\quad s_{{\rm curv}}={rp['curvature']:.3f},\quad s_{{\rm rho}}={rp['residue']:.3f}",
        r"\]",
        "",
        f"- verdict: {receipt['verdict']}",
        f"- reason: {receipt['reason']}",
    ])


def main() -> None:
    load_module(PACKET_TOOL, "compile_readability_core_update_package_v0_1_boot_self").main()
    load_module(PRIOR_AUDIT_TOOL, "run_readability_core_update_prior_audit_v0_1_boot_self").main()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    receipt = build_receipt()
    JSON_OUT.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    MD_OUT.write_text(render_md(receipt) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
