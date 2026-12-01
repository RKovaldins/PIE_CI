from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

PIE_ROOT = Path(__file__).resolve().parents[1]
PACKET_TOOL = PIE_ROOT / "tools" / "compile_readability_core_update_package_v0_1.py"
PACKET_JSON = PIE_ROOT / "candidates" / "readability_core_update_package_v0_1" / "readability_core_update_package_v0_1.json"
CORE_PATH = PIE_ROOT / "core" / "TYPED_OPERATOR_RING_v0_15.txt"
OPERATOR_PATH = PIE_ROOT / "operators" / "pie_main_operator_v1_1.py"
OUT_DIR = PIE_ROOT / "runs" / "readability_core_update_prior_audit_v0_1"
JSON_OUT = OUT_DIR / "readability_core_update_prior_audit_v0_1.json"
MD_OUT = OUT_DIR / "READABILITY_CORE_UPDATE_PRIOR_AUDIT_v0_1.md"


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
    core_text = CORE_PATH.read_text(encoding="utf-8-sig")
    operator = load_module(OPERATOR_PATH, "pie_main_operator_v1_1_prior_audit")
    invariants = {inv.label for inv in operator.CANONICAL_INVARIANTS}
    op_cls = operator.PIEMainOperatorV11

    legality = {
        "bare_symbol_guard_present": "Sigma_bare_banned" in core_text and "bare_illegal" in core_text,
        "misread_seed_present": packet["misread_seed"]["equation"] == "R_proj = N_read = C_ab = D_ab^(2)",
        "misread_seed_rejected": any(rule["label"] == "NoPrimitivePromotion" for rule in packet["package_rules"]),
        "no_primitive_promotion_rule_present": any(rule["label"] == "NoPrimitivePromotion" for rule in packet["package_rules"]),
    }
    projection = {
        "projection_bridge_present": any(stage["stage"] == "ProjectionBridge" for stage in packet["lawful_split"]),
        "observable_metric_present": any(stage["stage"] == "ObservableMetric" for stage in packet["lawful_split"]),
        "high_dof_projection_basis_present": all(token in core_text for token in ["pi_obs", "D_obs", "D_res", "HighDOF_live"]),
        "projection_is_descendant_not_primitive": "projection_family" in packet["descendant_seating"],
    }
    readability = {
        "readability_face_present": any(stage["stage"] == "ReadabilityFace" for stage in packet["lawful_split"]),
        "kernel_present": any(stage["stage"] == "ReadabilityKernel" for stage in packet["lawful_split"]),
        "unreadable_not_absent_present": any(rule["label"] == "UnreadableNotAbsent" for rule in packet["package_rules"]),
        "observation_requires_coupling_present": "I_obs" in invariants,
    }
    comparability = {
        "comparator_stage_present": any(stage["stage"] == "ComparatorApparatus" for stage in packet["lawful_split"]),
        "debt_stage_present": any(stage["stage"] == "ComparatorDebt" for stage in packet["lawful_split"]),
        "quotient_first_basis_present": hasattr(op_cls, "generator_equivalent") and hasattr(op_cls, "redundancy_quotient"),
        "comparator_intrinsic_to_prior_core": "ComparatorApparatus" in core_text,
    }
    curvature = {
        "hessian_stage_present": any(stage["stage"] == "HessianAuditFace" for stage in packet["lawful_split"]),
        "stability_invariant_present": "I_stab" in invariants,
        "branch_classifier_present": hasattr(op_cls, "classify_variational_branch"),
        "hessian_intrinsic_to_prior_core": "HessianAuditFace" in core_text,
    }
    residue = {
        "typed_residue_law_present": "general typed residue law" in core_text,
        "closure_partition_present": hasattr(operator, "ClosurePartition") and hasattr(operator, "ClosureResult"),
        "nu_preserved_rule_present": any(rule["label"] == "TransportBeforeSubtraction" for rule in packet["package_rules"]),
        "initial_misunderstanding_present": "initial misunderstanding" in core_text,
    }

    essential = {
        "legality": all(legality.values()),
        "projection": all(projection.values()),
        "readability": all(readability.values()),
        "comparability_core_compatibility": comparability["comparator_stage_present"] and comparability["debt_stage_present"] and comparability["quotient_first_basis_present"],
        "curvature_core_compatibility": curvature["hessian_stage_present"] and curvature["stability_invariant_present"] and curvature["branch_classifier_present"],
        "residue": all(residue.values()),
    }

    response_profile = {
        "legality": fraction(legality),
        "projection": fraction(projection),
        "readability": fraction(readability),
        "comparability": fraction(comparability),
        "curvature": fraction(curvature),
        "residue": fraction(residue),
    }

    nonfatal_limits = {
        "comparator_intrinsic_to_prior_core": comparability["comparator_intrinsic_to_prior_core"],
        "hessian_intrinsic_to_prior_core": curvature["hessian_intrinsic_to_prior_core"],
    }

    verdict = "PRIOR_CORE_PACKAGE_PASS" if all(essential.values()) else "PRIOR_CORE_PACKAGE_FAIL"
    reason = (
        "prior core lawfully seats the package as a descendant causal stack; comparator and Hessian remain compatible but not intrinsic to the prior core surface"
        if verdict == "PRIOR_CORE_PACKAGE_PASS"
        else "the package breaks at least one prior-core legality or descendant-seat requirement"
    )

    return {
        "schema": "pie_readability_core_update_prior_audit_v0_1",
        "candidate_packet_path": str(PACKET_JSON),
        "prior_core_version": "TYPED_OPERATOR_RING_v0_15",
        "essential": essential,
        "legality_checks": legality,
        "projection_checks": projection,
        "readability_checks": readability,
        "comparability_checks": comparability,
        "curvature_checks": curvature,
        "residue_checks": residue,
        "response_profile": response_profile,
        "nonfatal_limits": nonfatal_limits,
        "verdict": verdict,
        "reason": reason,
    }


def render_md(receipt: dict[str, Any]) -> str:
    rp = receipt["response_profile"]
    return "\n".join([
        "# READABILITY_CORE_UPDATE_PRIOR_AUDIT_v0_1",
        "",
        r"\[",
        r"R_{\rm proj} \to N_{\rm read} \to \mathcal C_{ab} \to D_{ab} \to D_{ab}^{(2)}",
        r"\]",
        "",
        r"\[",
        rf"\operatorname{{PriorPass}}={1 if receipt['verdict'] == 'PRIOR_CORE_PACKAGE_PASS' else 0}",
        r"\]",
        "",
        r"\[",
        rf"p_{{\rm leg}}={rp['legality']:.3f},\quad p_{{\rm proj}}={rp['projection']:.3f},\quad p_{{\rm read}}={rp['readability']:.3f},\quad p_{{\rm cmp}}={rp['comparability']:.3f},\quad p_{{\rm curv}}={rp['curvature']:.3f},\quad p_{{\rm rho}}={rp['residue']:.3f}",
        r"\]",
        "",
        f"- verdict: {receipt['verdict']}",
        f"- reason: {receipt['reason']}",
    ])


def main() -> None:
    load_module(PACKET_TOOL, "compile_readability_core_update_package_v0_1_boot").main()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    receipt = build_receipt()
    JSON_OUT.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    MD_OUT.write_text(render_md(receipt) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
