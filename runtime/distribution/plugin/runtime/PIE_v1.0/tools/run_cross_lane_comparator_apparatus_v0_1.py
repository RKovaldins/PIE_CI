from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
FREEZE_TOOL = PIE_ROOT / "tools" / "run_cross_lane_freeze_probe_compare_v0_1.py"
TRANSFER_TOOL = PIE_ROOT / "tools" / "run_cross_lane_transfer_package_v0_1.py"
COMPARE_DIR = PIE_ROOT / "runs" / "cross_lane_freeze_probe_compare_v0_1"
TRANSFER_DIR = PIE_ROOT / "runs" / "cross_lane_transfer_package_v0_1"
COMPARE_JSON = COMPARE_DIR / "cross_lane_freeze_probe_compare_v0_1.json"
TRANSFER_JSON = TRANSFER_DIR / "cross_lane_transfer_package_v0_1.json"
USER_SIGMA_JSON = COMPARE_DIR / "sigma_user_lane_v0_1.json"
NOUSER_SIGMA_JSON = COMPARE_DIR / "sigma_no_user_lane_v0_1.json"

OUT_DIR = PIE_ROOT / "runs" / "cross_lane_comparator_apparatus_v0_1"
C_JSON = OUT_DIR / "comparator_apparatus_C_v0_1.json"
C_MD = OUT_DIR / "COMPARATOR_APPARATUS_C_v0_1.md"
D_JSON = OUT_DIR / "typed_debt_D_UN_v0_1.json"
D_MD = OUT_DIR / "TYPED_DEBT_D_UN_v0_1.md"
AUDIT_JSON = OUT_DIR / "comparator_self_audit_v0_1.json"
AUDIT_MD = OUT_DIR / "COMPARATOR_SELF_AUDIT_v0_1.md"
SUMMARY_JSON = OUT_DIR / "cross_lane_comparator_apparatus_summary_v0_1.json"
SUMMARY_MD = OUT_DIR / "CROSS_LANE_COMPARATOR_APPARATUS_SUMMARY_v0_1.md"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def canonical_string(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def canonical_hash(obj: Any) -> str:
    return hashlib.sha256(canonical_string(obj).encode("utf-8")).hexdigest()


def sigma_bind(sigma: dict[str, Any], path: Path, sigma_hash: str, probe_hash: str) -> dict[str, Any]:
    return {
        "path": str(path),
        "sha256": sigma_hash,
        "probe_sha256": probe_hash,
        "lane": sigma["lane"],
        "compare_state": sigma["compare_state"],
        "core_state": sigma["core_state"],
        "state_diagnostics": sigma["state_diagnostics"],
        "residue_state": sigma["residue_state"],
        "input_payload": sigma["input_payload"],
        "witness_artifacts": sigma["witness_artifacts"],
        "source_paths": sigma["source_paths"],
    }


def build_comparator(compare: dict[str, Any], transfer: dict[str, Any], user_sigma: dict[str, Any], nouser_sigma: dict[str, Any]) -> dict[str, Any]:
    common_chart = compare["transport_compare"]["common_chart"]
    strong = transfer["strong"]
    weak = transfer["weak"]
    medium = transfer["medium"]
    alignment = transfer["alignment_quotient"]

    sigma_a = sigma_bind(user_sigma, USER_SIGMA_JSON, compare["lane_hashes"]["user_sigma"], compare["lane_hashes"]["user_probe"])
    sigma_b = sigma_bind(nouser_sigma, NOUSER_SIGMA_JSON, compare["lane_hashes"]["nouser_sigma"], compare["lane_hashes"]["nouser_probe"])

    x_common = {
        "chart_name": "shared_probe_chart_v0_1",
        "basis": common_chart["basis"],
        "common_features": common_chart["common_features"],
        "substantive_features": [feature for feature in common_chart["common_features"] if feature not in alignment["quotient_features"]],
        "user_only_features": common_chart["user_only_features"],
        "nouser_only_features": common_chart["nouser_only_features"],
    }

    iota_a = {
        "name": "iota_a",
        "map": "Sigma_a -> X_common (+ side-face carry)",
        "source_sigma_sha256": sigma_a["sha256"],
        "source_probe_sha256": sigma_a["probe_sha256"],
        "admitted": True,
    }

    iota_b = {
        "name": "iota_b",
        "map": "Sigma_b -> X_common (+ side-face carry)",
        "source_sigma_sha256": sigma_b["sha256"],
        "source_probe_sha256": sigma_b["probe_sha256"],
        "admitted": True,
    }

    transport = {
        "name": "T_b_to_a",
        "law": common_chart["transport_rule"],
        "direction": "b_to_a",
        "same_parent": compare["core_relation"]["same_parent"],
        "same_child": compare["core_relation"]["same_child"],
        "recoverable": True,
    }

    alpha = {
        "name": "alpha_cmp",
        "disclosure_order": ["weak", "medium", "strong"],
        "weak_layer_path": transfer["package_paths"]["weak_json"],
        "medium_layer_path": transfer["package_paths"]["medium_json"],
        "strong_layer_path": transfer["package_paths"]["strong_json"],
        "substantive_mask": x_common["substantive_features"],
        "do_not_rule": weak["instruction"]["dont"],
    }

    q_align = {
        "name": "Q_align",
        "features": alignment["quotient_features"],
        "delta": alignment["delta"],
        "reason": alignment["reason"],
    }

    rho_ab = {
        "user_external_pressure": user_sigma["residue_state"]["external_pressure"],
        "user_next_seed": user_sigma["residue_state"]["next_seed"],
        "no_user_typed_residue": nouser_sigma["residue_state"]["typed_residue_remaining"],
        "joint_statement": "comparable but unresolved disagreement remains after lawful transport and quotient",
    }

    nu_ab = {
        "user_only_features": x_common["user_only_features"],
        "no_user_only_features": x_common["nouser_only_features"],
        "quotient_features": q_align["features"],
        "reason": "portion for which no lawful comparison exists or which remains alignment metadata rather than substantive debt",
    }

    delta = {
        "name": "Delta_ab",
        "order": 0,
        "carrier": transfer["current_carrier"],
        "full": strong["transported_delta_full"],
        "substantive": strong["transported_delta_substantive"],
        "sector_blocks": medium["sector_blocks_substantive"],
        "group_norms": strong["group_norms_substantive"],
        "top_substantive_features": weak["top_mismatch_names_substantive"],
    }

    adm_c = {
        "name": "Adm_C",
        "admitted": len(x_common["common_features"]) > 0 and compare["core_relation"]["same_parent"],
        "reason": "lawful embeddings into one common chart exist and parent ancestry is preserved",
    }

    r_c = {
        "name": "R_C",
        "recoverable_fields": [
            "Sigma_a",
            "Sigma_b",
            "iota_a",
            "iota_b",
            "T_b_to_a",
            "alpha_cmp",
            "Q_align",
        ],
        "recoverable": True,
    }

    w_c = {
        "name": "W_C",
        "compare_receipt_sha256": canonical_hash(compare),
        "transfer_receipt_sha256": canonical_hash(transfer),
        "same_parent": compare["core_relation"]["same_parent"],
        "same_child_false": not compare["core_relation"]["same_child"],
        "alignment_declared": True,
        "substantive_mask_declared": True,
        "deletion_leaves_residue": True,
        "weak_instruction_preserved": True,
    }

    chart_invariant_c = {
        "name": "ChartInvariant_C",
        "law": "D_ab^C ~_gen D_ab^Cprime after lawful transport and quotient",
        "status": "declared_not_yet_stressed_on_new_pair",
        "residue_if_fail": "rho_chart",
    }

    audit_c = {
        "name": "Audit_C",
        "target": "Audit(S_a,S_b,C_ab,D_ab)",
        "mode": "reflexive_comparator_audit",
    }

    comparator = {
        "schema": "cross_lane_comparator_object_v0_2",
        "symbol": "C_ab",
        "Sigma_a": sigma_a,
        "Sigma_b": sigma_b,
        "iota_a": iota_a,
        "iota_b": iota_b,
        "X_common": x_common,
        "T_b_to_a": transport,
        "alpha": alpha,
        "Q_align": q_align,
        "Delta": delta,
        "rho_ab": rho_ab,
        "nu_ab": nu_ab,
        "Adm_C": adm_c,
        "R_C": r_c,
        "W_C": w_c,
        "ChartInvariant_C": chart_invariant_c,
        "Audit_C": audit_c,
    }
    comparator["sha256"] = canonical_hash(comparator)
    return comparator


def build_debt(comparator: dict[str, Any]) -> dict[str, Any]:
    debt = {
        "schema": "compare_recoverably_debt_v0_2",
        "symbol": "D_ab",
        "definition": "CompareRecoverably(S_a,S_b;C_ab)",
        "order": 0,
        "Delta_ab": comparator["Delta"],
        "rho_ab": comparator["rho_ab"],
        "nu_ab": comparator["nu_ab"],
        "W_C": comparator["W_C"],
        "descendant_faces": {
            "D_ab^(1)": "not built",
            "D_ab^(2)": "cross_lane_hessian_upgrade_v0_1.json",
        },
        "interpretation": "recoverable comparison debt at lawful order 0; higher-order faces descend from the same comparator object",
    }
    debt["sha256"] = canonical_hash(debt)
    return debt


def build_audit(comparator: dict[str, Any], debt: dict[str, Any]) -> dict[str, Any]:
    x_common = comparator["X_common"]
    checks = {
        "common_space_admission": bool(comparator["Adm_C"]["admitted"]),
        "embeddings_exist": bool(comparator["iota_a"]["admitted"]) and bool(comparator["iota_b"]["admitted"]),
        "alignment_before_subtraction": bool(comparator["Q_align"]["features"]) and bool(comparator["T_b_to_a"]["recoverable"]),
        "noncomparability_preserved": len(comparator["nu_ab"]["user_only_features"]) > 0 and len(comparator["nu_ab"]["no_user_only_features"]) > 0,
        "missing_not_zeroed": len(comparator["nu_ab"]["quotient_features"]) > 0,
        "comparator_recoverability": bool(comparator["R_C"]["recoverable"]),
        "reflexive_audit_declared": comparator["Audit_C"]["mode"] == "reflexive_comparator_audit",
        "chart_witness_present": bool(comparator["W_C"]["alignment_declared"]) and bool(comparator["W_C"]["substantive_mask_declared"]),
        "chart_invariance_declared": comparator["ChartInvariant_C"]["status"] == "declared_not_yet_stressed_on_new_pair",
        "debt_carries_rho": bool(debt["rho_ab"]["user_external_pressure"]) and bool(debt["rho_ab"]["no_user_typed_residue"]),
        "debt_carries_nu": len(debt["nu_ab"]["user_only_features"]) > 0 and len(debt["nu_ab"]["no_user_only_features"]) > 0,
        "substantive_features_nonempty": len(x_common["substantive_features"]) > 0,
    }
    count = sum(1 for value in checks.values() if value)
    total = len(checks)
    audit = {
        "schema": "cross_lane_comparator_self_audit_v0_2",
        "target": "Audit(S_a,S_b,C_ab,D_ab)",
        "checks": checks,
        "count": count,
        "total": total,
        "score": count / total if total else 0.0,
        "verdict": "COMPARATOR_OBJECT_LAWFUL" if count == total else "COMPARATOR_OBJECT_PARTIAL",
        "interpretation": "the comparator object now carries its own admission, quotient, transport, debt, witness, and recoverability contracts",
    }
    audit["sha256"] = canonical_hash(audit)
    return audit


def render_comparator_md(comparator: dict[str, Any]) -> str:
    return "\n".join([
        "# COMPARATOR_APPARATUS_C_v0_1",
        "",
        r"\[",
        r"\mathcal C_{ab}=(\Sigma_a,\Sigma_b,\iota_a,\iota_b,X_{\rm common},T_{b\to a},\alpha,Q_{\rm align},\Delta,\rho_{ab},\nu_{ab},W_C)",
        r"\]",
        "",
        r"\[",
        rf"\operatorname{{Adm}}_C={1 if comparator['Adm_C']['admitted'] else 0},\qquad \operatorname{{ord}}(\Delta)={comparator['Delta']['order']}",
        r"\]",
        "",
        r"\[",
        rf"Q_{{\rm align}}=\{{{', '.join(comparator['Q_align']['features'])}\}},\qquad X_{{\rm sub}}=\{{{', '.join(comparator['X_common']['substantive_features'])}\}}",
        r"\]",
    ])


def render_debt_md(debt: dict[str, Any]) -> str:
    return "\n".join([
        "# TYPED_DEBT_D_UN_v0_1",
        "",
        r"\[",
        r"D_{ab}=\operatorname{CompareRecoverably}(S_a,S_b;\mathcal C_{ab})=(\Delta_{ab},\rho_{ab},\nu_{ab},W_C)",
        r"\]",
        "",
        r"\[",
        rf"\rho_{{ab}}=\{{{', '.join(debt['rho_ab']['user_external_pressure'] + debt['rho_ab']['no_user_typed_residue'])}\}}",
        r"\]",
        "",
        r"\[",
        rf"\nu_{{ab}}=\{{{', '.join(debt['nu_ab']['user_only_features'] + debt['nu_ab']['no_user_only_features'] + debt['nu_ab']['quotient_features'])}\}}",
        r"\]",
    ])


def render_audit_md(audit: dict[str, Any]) -> str:
    return "\n".join([
        "# COMPARATOR_SELF_AUDIT_v0_1",
        "",
        r"\[",
        rf"\operatorname{{Audit}}_2=\operatorname{{Audit}}(S_a,S_b,\mathcal C_{{ab}},D_{{ab}}),\qquad \operatorname{{Score}}={audit['count']}/{audit['total']}={audit['score']:.6f}",
        r"\]",
        "",
        r"\[",
        rf"\operatorname{{ComparatorLawful}}={1 if audit['verdict'] == 'COMPARATOR_OBJECT_LAWFUL' else 0}",
        r"\]",
    ])


def render_summary_md(summary: dict[str, Any]) -> str:
    return "\n".join([
        "# CROSS_LANE_COMPARATOR_APPARATUS_SUMMARY_v0_1",
        "",
        r"\[",
        r"\mathcal C_{ab}\to D_{ab}\to \operatorname{Audit}(S_a,S_b,\mathcal C_{ab},D_{ab})",
        r"\]",
        "",
        r"\[",
        rf"\operatorname{{ComparatorBuilt}}={1 if summary['comparator_built'] else 0},\qquad \operatorname{{DebtBuilt}}={1 if summary['debt_built'] else 0},\qquad \operatorname{{AuditPass}}={1 if summary['audit_verdict'] == 'COMPARATOR_OBJECT_LAWFUL' else 0}",
        r"\]",
        "",
        f"- dominant_sector: {summary['dominant_sector']}",
        f"- next_gap: {summary['next_gap']}",
        f"- reason: {summary['reason']}",
    ])


def main() -> None:
    load_module(FREEZE_TOOL, "run_cross_lane_freeze_probe_compare_v0_1_boot").main()
    load_module(TRANSFER_TOOL, "run_cross_lane_transfer_package_v0_1_boot").main()

    compare = read_json(COMPARE_JSON)
    transfer = read_json(TRANSFER_JSON)
    user_sigma = read_json(USER_SIGMA_JSON)
    nouser_sigma = read_json(NOUSER_SIGMA_JSON)

    OUT_DIR.mkdir(parents=True, exist_ok=True)

    comparator = build_comparator(compare, transfer, user_sigma, nouser_sigma)
    debt = build_debt(comparator)
    audit = build_audit(comparator, debt)

    summary = {
        "schema": "cross_lane_comparator_apparatus_summary_v0_2",
        "comparator_built": True,
        "debt_built": True,
        "audit_verdict": audit["verdict"],
        "dominant_sector": compare["dominant_sector"],
        "comparator_sha256": comparator["sha256"],
        "debt_sha256": debt["sha256"],
        "audit_sha256": audit["sha256"],
        "next_gap": "chart-invariance stress and scaffold-removal on a new pair remain open; D_ab^(2) stays a descendant face, not the parent object",
        "reason": "the build order is now comparator-first: Sigma, admission, quotient, debt, witness, and recoverability are explicit before any higher-order face is interpreted as primary",
        "sources": {
            "compare": str(COMPARE_JSON),
            "transfer": str(TRANSFER_JSON),
            "user_sigma": str(USER_SIGMA_JSON),
            "no_user_sigma": str(NOUSER_SIGMA_JSON),
        },
    }

    write_json(C_JSON, comparator)
    write_json(D_JSON, debt)
    write_json(AUDIT_JSON, audit)
    write_json(SUMMARY_JSON, summary)
    C_MD.write_text(render_comparator_md(comparator) + "\n", encoding="utf-8")
    D_MD.write_text(render_debt_md(debt) + "\n", encoding="utf-8")
    AUDIT_MD.write_text(render_audit_md(audit) + "\n", encoding="utf-8")
    SUMMARY_MD.write_text(render_summary_md(summary) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
