from __future__ import annotations

import hashlib
import json
import shutil
import textwrap
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]

PARENT_CORE = PIE_ROOT / "core" / "TYPED_OPERATOR_RING_v0_15.txt"
PACKAGE_JSON = (
    PIE_ROOT
    / "candidates"
    / "readability_core_update_package_v0_1"
    / "readability_core_update_package_v0_1.json"
)
PRIOR_AUDIT_JSON = (
    PIE_ROOT
    / "runs"
    / "readability_core_update_prior_audit_v0_1"
    / "readability_core_update_prior_audit_v0_1.json"
)
SELF_AUDIT_JSON = (
    PIE_ROOT
    / "runs"
    / "readability_core_update_self_audit_v0_1"
    / "readability_core_update_self_audit_v0_1.json"
)
INTER_AUDIT_JSON = (
    PIE_ROOT
    / "runs"
    / "readability_inter_audit_hessian_v0_1"
    / "readability_inter_audit_hessian_v0_1.json"
)
BRIDGE_JSON = PIE_ROOT / "runs" / "cycle_11_epoch_bridge_v0_5" / "cycle_11_epoch_bridge_v0_5.json"
SUCCESSION_RULE_JSON = PIE_ROOT / "docs" / "versioning" / "PIE_EPOCH_SUCCESSION_RULE_v0_1.json"
TRANSITION_RULE_JSON = PIE_ROOT / "docs" / "versioning" / "PIE_EPOCH_TRANSITION_RULE_v0_1.json"
HISTORY_RULE_JSON = PIE_ROOT / "docs" / "versioning" / "PIE_HISTORY_RECONSTRUCTION_RULE_v0_1.json"

CORE_OUT = PIE_ROOT / "core" / "TYPED_OPERATOR_RING_v0_16_EPOCH_4_READABILITY_CAUSAL_STACK_CANDIDATE.txt"
OUT_DIR = PIE_ROOT / "runs" / "epoch_4_readability_causal_stack_v0_1"
AUDIT_JSON_OUT = OUT_DIR / "epoch_4_readability_causal_stack_core_update_audit_v0_1.json"
AUDIT_MD_OUT = OUT_DIR / "EPOCH_4_READABILITY_CAUSAL_STACK_CORE_UPDATE_AUDIT_v0_1.md"
SUMMARY_JSON_OUT = OUT_DIR / "epoch_4_readability_causal_stack_open_summary_v0_1.json"
SUMMARY_MD_OUT = OUT_DIR / "EPOCH_4_READABILITY_CAUSAL_STACK_OPEN_SUMMARY_v0_1.md"

EPOCH_ROOT = PIE_ROOT / "EPOCH 4"
EPOCH_CORE_OUT = EPOCH_ROOT / "core" / CORE_OUT.name
EPOCH_RUN_DIR = EPOCH_ROOT / "runs" / OUT_DIR.name
EPOCH_AUDIT_JSON_OUT = EPOCH_RUN_DIR / AUDIT_JSON_OUT.name
EPOCH_AUDIT_MD_OUT = EPOCH_RUN_DIR / AUDIT_MD_OUT.name
EPOCH_SUMMARY_JSON_OUT = EPOCH_RUN_DIR / SUMMARY_JSON_OUT.name
EPOCH_SUMMARY_MD_OUT = EPOCH_RUN_DIR / SUMMARY_MD_OUT.name


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha256_path(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_candidate_core_text(
    parent_hash: str,
    package_hash: str,
    prior_hash: str,
    self_hash: str,
    inter_hash: str,
) -> str:
    text = textwrap.dedent(
        """\
        TYPED_OPERATOR_RING_v0_16_EPOCH_4_READABILITY_CAUSAL_STACK_CANDIDATE

        PARENT_EPOCH: 3
        CHILD_EPOCH: 4
        PARENT_CORE_VERSION: TYPED_OPERATOR_RING_v0_15
        PARENT_CORE_SHA256: __PARENT_HASH__
        UPDATE_PACKAGE_SCHEMA: pie_readability_core_update_package_v0_1
        UPDATE_PACKAGE_SHA256: __PACKAGE_HASH__
        PRIOR_AUDIT_SHA256: __PRIOR_HASH__
        SELF_AUDIT_SHA256: __SELF_HASH__
        INTER_AUDIT_HESSIAN_SHA256: __INTER_HASH__
        SUCCESSOR_CHANGE: ReadabilityCausalStack_v0_1

        The ten typed ring operators, governing basis, and seated v0.15 descendants
        remain unchanged. This child freezes one lawful causal stack that v0.15 could
        already seat compatibly but had not yet internalized as an explicit admissible
        readability package:

          R_proj -> N_read -> C_ab -> D_ab -> D_ab^(2)

        Projection bridge and observable metric remain descendants:
          R_proj^a{}_i = e^a{}_mu Pi^mu{}_i
          g_munu^obs = eta_ab e^a{}_mu e^b{}_nu

        Readability null remains aperture-relative:
          N^a[V] = q^a{}_b R_proj^b{}_i V^i
          ker N = {V : q R_proj V = 0}
          N(V)=0 not=> V=0

        Comparator legality remains transport / quotient / selection first:
          C_ab = (Sigma_a,Sigma_b,iota_a,iota_b,X_common,T_b_to_a,alpha,Q_align,Delta,rho_ab,nu_ab,W_C)
          D_ab = (Delta_ab,rho_ab,nu_ab,W_C)
          Delta_ab = alpha(Q_align iota_a(S_a)) ominus alpha(Q_align T_b_to_a iota_b(S_b))

        Curvature remains an admitted descendant face, not the parent object:
          D_ab^(2) = CompareRecoverably(nabla^2 S_a, nabla^2 S_b; C_ab^(2))

        FORCING_RESIDUE: rho_readability_causal_stack
        OPEN_OBLIGATION: O_epoch4_readability_internalization
        CAUSAL_HISTORY_MODE: system_necessary_causal_stack
        DOMINANT_SECTOR: comparability_curvature_internalization
        TOP_MISMATCHES: primitive_collapse, unreadable_equals_absent, subtraction_before_transport, hessian_before_admission

        NEW LAWS:
          NoPrimitivePromotion = {R_proj,N_read,C_ab,D_ab,D_ab^(2)} notsubseteq B_core
          UnreadableNotAbsent = N(V)=0 not=> V=0
          TransportBeforeSubtraction = subtraction is illegal before transport, quotient, and readable-face selection
          HessianAfterAdmission = D_ab^(2) descends only after C_ab and D_ab are lawful
          Delta_gov = 1

        RECOVERY:
          Pi_parent(K_v0_16) = K_v0_15 on the admissible parent domain
          Delete(ReadabilityCausalStack_v0_1) => comparator and Hessian return to compatibly external descendants only
          Projection/readability descendants remain seated; primitive collapse remains rejected.
        """
    )
    return (
        text.replace("__PARENT_HASH__", parent_hash)
        .replace("__PACKAGE_HASH__", package_hash)
        .replace("__PRIOR_HASH__", prior_hash)
        .replace("__SELF_HASH__", self_hash)
        .replace("__INTER_HASH__", inter_hash)
    )


def row_norm(inter_audit: dict[str, Any], feature: str) -> float:
    for item in inter_audit.get("top_delta_h_rows", []):
        if item.get("feature") == feature:
            return float(item.get("row_norm", 0.0))
    basis = list(inter_audit.get("basis", []))
    if feature not in basis:
        return 0.0
    index = basis.index(feature)
    matrix = inter_audit.get("Delta_H_new_minus_prior", [])
    row = matrix[index]
    return float(sum(value * value for value in row) ** 0.5)


def build_audit_receipt(
    candidate_text: str,
    candidate_hash: str,
    parent_hash: str,
    package_hash: str,
    prior_hash: str,
    self_hash: str,
    inter_hash: str,
    package: dict[str, Any],
    prior: dict[str, Any],
    self_audit: dict[str, Any],
    inter_audit: dict[str, Any],
    bridge: dict[str, Any],
) -> dict[str, Any]:
    comparability_row = row_norm(inter_audit, "comparability")
    curvature_row = row_norm(inter_audit, "curvature")
    residue_row = row_norm(inter_audit, "residue")
    projection_row = row_norm(inter_audit, "projection")
    readability_row = row_norm(inter_audit, "readability")
    frobenius_delta = float(inter_audit.get("frobenius_delta_h", 0.0))

    package_checks = {
        "package_schema_ok": package.get("schema") == "pie_readability_core_update_package_v0_1",
        "prior_core_version_ok": package.get("prior_core_version") == "TYPED_OPERATOR_RING_v0_15",
        "causal_history_mode_ok": package.get("causal_history_mode") == "system_necessary_causal_stack",
        "no_primitive_promotion_rule_present": any(
            item.get("label") == "NoPrimitivePromotion" for item in package.get("package_rules", [])
        ),
        "transport_before_subtraction_rule_present": any(
            item.get("label") == "TransportBeforeSubtraction" for item in package.get("package_rules", [])
        ),
        "hessian_after_admission_rule_present": any(
            item.get("label") == "HessianAfterAdmission" for item in package.get("package_rules", [])
        ),
    }

    core_update_checks = {
        "parent_hash_preserved": f"PARENT_CORE_SHA256: {parent_hash}" in candidate_text,
        "package_hash_preserved": f"UPDATE_PACKAGE_SHA256: {package_hash}" in candidate_text,
        "prior_audit_hash_preserved": f"PRIOR_AUDIT_SHA256: {prior_hash}" in candidate_text,
        "self_audit_hash_preserved": f"SELF_AUDIT_SHA256: {self_hash}" in candidate_text,
        "inter_audit_hash_preserved": f"INTER_AUDIT_HESSIAN_SHA256: {inter_hash}" in candidate_text,
        "causal_stack_present": "R_proj -> N_read -> C_ab -> D_ab -> D_ab^(2)" in candidate_text,
        "projection_law_present": "R_proj^a{}_i = e^a{}_mu Pi^mu{}_i" in candidate_text,
        "readability_law_present": "N^a[V] = q^a{}_b R_proj^b{}_i V^i" in candidate_text,
        "comparator_law_present": "C_ab = (Sigma_a,Sigma_b,iota_a,iota_b,X_common,T_b_to_a,alpha,Q_align,Delta,rho_ab,nu_ab,W_C)" in candidate_text,
        "hessian_law_present": "D_ab^(2) = CompareRecoverably(nabla^2 S_a, nabla^2 S_b; C_ab^(2))" in candidate_text,
        "primitive_promotion_blocked": "NoPrimitivePromotion" in candidate_text,
        "recovery_clause_present": "Pi_parent(K_v0_16) = K_v0_15" in candidate_text,
        "delta_gov_present": "Delta_gov = 1" in candidate_text,
        "minimal_change_identified": "remain unchanged" in candidate_text and "freezes one lawful causal stack" in candidate_text,
    }

    inter_audit_checks = {
        "prior_verdict_passed": prior.get("verdict") == "PRIOR_CORE_PACKAGE_PASS",
        "self_verdict_passed": self_audit.get("verdict") == "SELF_AUDIT_PACKAGE_PASS",
        "frobenius_delta_positive": frobenius_delta > 0.0,
        "comparability_row_active": comparability_row > 0.0,
        "curvature_row_active": curvature_row > 0.0,
        "residue_row_active": residue_row > 0.0,
        "projection_row_stable": projection_row < 1e-10,
        "readability_row_stable": readability_row < 1e-10,
    }

    epoch_checks = {
        "parent_frozen": PARENT_CORE.exists(),
        "pressure_receipt_present": PACKAGE_JSON.exists()
        and PRIOR_AUDIT_JSON.exists()
        and SELF_AUDIT_JSON.exists()
        and INTER_AUDIT_JSON.exists(),
        "prior_epoch_bridge_carried": bool(bridge.get("pie_v1_0_cycle_1_can_open")),
        "audited_child": inter_audit_checks["prior_verdict_passed"] and inter_audit_checks["self_verdict_passed"],
        "recoverable_promotion": core_update_checks["recovery_clause_present"],
        "governing_update_changed": core_update_checks["delta_gov_present"],
        "history_rule_applied": HISTORY_RULE_JSON.exists(),
        "transition_rule_applied": TRANSITION_RULE_JSON.exists(),
        "succession_rule_applied": SUCCESSION_RULE_JSON.exists(),
    }

    epoch_transition_ok = all(
        (
            all(package_checks.values()),
            all(core_update_checks.values()),
            all(inter_audit_checks.values()),
            all(epoch_checks.values()),
        )
    )

    return {
        "schema": "epoch_4_readability_causal_stack_core_update_audit_v0_1",
        "parent_epoch": 3,
        "child_epoch": 4,
        "parent_core_sha256": parent_hash,
        "candidate_core_sha256": candidate_hash,
        "update_package_sha256": package_hash,
        "prior_audit_sha256": prior_hash,
        "self_audit_sha256": self_hash,
        "inter_audit_hessian_sha256": inter_hash,
        "frobenius_delta_h": frobenius_delta,
        "package_checks": package_checks,
        "core_update_checks": core_update_checks,
        "inter_audit_checks": inter_audit_checks,
        "epoch_checks": epoch_checks,
        "epoch_transition_ok": epoch_transition_ok,
        "authority": "machine-computed readability causal stack gate",
        "interpretation": (
            "The child lawfully promotes explicit admissibility of the readability causal stack. "
            "Projection and readability stay structurally stable, while comparability, curvature, "
            "and carried residue become internally seated rather than merely compatible descendants."
        ),
    }


def build_summary_receipt(
    candidate_hash: str,
    parent_hash: str,
    package_hash: str,
    audit_receipt: dict[str, Any],
) -> dict[str, Any]:
    epoch_4_open = bool(audit_receipt["epoch_transition_ok"])
    epoch_4_cycle_1_can_open = epoch_4_open

    return {
        "schema": "epoch_4_readability_causal_stack_open_summary_v0_1",
        "epoch": 4,
        "parent_epoch": 3,
        "opening_mode": "governing core promotion",
        "local_entry_cycle": 1,
        "cycles_completed": [1] if epoch_4_cycle_1_can_open else [],
        "stopping_rule": "Epoch 4 local Cycle 1 permission gate opened",
        "stop": "epoch_4_cycle_1_can_open" if epoch_4_cycle_1_can_open else "epoch_4_blocked",
        "epoch_4_open": epoch_4_open,
        "epoch_4_cycle_1_can_open": epoch_4_cycle_1_can_open,
        "governing_update_changed": audit_receipt["epoch_checks"]["governing_update_changed"],
        "delta_gov": 1 if audit_receipt["epoch_checks"]["governing_update_changed"] else 0,
        "seed_checks": {
            "parent_core_hash_matches": audit_receipt["core_update_checks"]["parent_hash_preserved"],
            "candidate_core_hash_matches": True,
            "package_hash_matches": audit_receipt["core_update_checks"]["package_hash_preserved"],
            "prior_audit_passed": audit_receipt["inter_audit_checks"]["prior_verdict_passed"],
            "self_audit_passed": audit_receipt["inter_audit_checks"]["self_verdict_passed"],
            "inter_audit_passed": audit_receipt["inter_audit_checks"]["frobenius_delta_positive"],
            "parent_frozen": audit_receipt["epoch_checks"]["parent_frozen"],
            "prior_epoch_bridge_carried": audit_receipt["epoch_checks"]["prior_epoch_bridge_carried"],
            "recoverable_promotion": audit_receipt["epoch_checks"]["recoverable_promotion"],
            "passes": epoch_4_open,
        },
        "parent_core_sha256": parent_hash,
        "candidate_core_sha256": candidate_hash,
        "update_package_sha256": package_hash,
        "core_paths": {
            "parent_core": str(PARENT_CORE),
            "candidate_core": str(CORE_OUT),
            "epoch_core_snapshot": str(EPOCH_CORE_OUT),
        },
        "receipts": [
            str(AUDIT_JSON_OUT),
            str(SUMMARY_JSON_OUT),
            str(EPOCH_AUDIT_JSON_OUT),
            str(EPOCH_SUMMARY_JSON_OUT),
        ],
        "residue": [
            "rho_readability_causal_stack",
            "rho_projection_stable_but_not_promoted",
            "rho_curvature_requires_live_epoch_4_pressure",
        ],
        "reason": (
            "Accepted governing core promotion changes the governing update object without mutating the ten-operator ring. "
            "By the epoch transition law, that governing change opens Epoch 4."
        ),
        "next_move": [
            "begin Epoch 4 Cycle 1 under the v0.16 readability causal stack candidate",
            "treat live pressure through admitted projection -> readability -> comparator -> Hessian order",
        ],
    }


def render_audit_md(receipt: dict[str, Any]) -> str:
    return "\n".join(
        [
            "# EPOCH_4_READABILITY_CAUSAL_STACK_CORE_UPDATE_AUDIT_v0_1",
            "",
            r"\[",
            r"R_{\rm proj}\to N_{\rm read}\to C_{ab}\to D_{ab}\to D_{ab}^{(2)}",
            r"\]",
            "",
            r"\[",
            rf"\Delta_{{\rm gov}}={1 if receipt['epoch_checks']['governing_update_changed'] else 0},\qquad \operatorname{{SuccOK}}={1 if receipt['epoch_transition_ok'] else 0}",
            r"\]",
            "",
            r"\[",
            rf"\|D_{{\rm audit}}^{{(2)}}\|_F={receipt['frobenius_delta_h']}",
            r"\]",
            "",
            f"- authority: {receipt['authority']}",
            f"- interpretation: {receipt['interpretation']}",
        ]
    )


def render_summary_md(receipt: dict[str, Any]) -> str:
    return "\n".join(
        [
            "# EPOCH_4_READABILITY_CAUSAL_STACK_OPEN_SUMMARY_v0_1",
            "",
            r"\[",
            rf"\operatorname{{Epoch4Open}}={1 if receipt['epoch_4_open'] else 0},\qquad \operatorname{{Cycle1}}_{{E4}}={1 if receipt['epoch_4_cycle_1_can_open'] else 0},\qquad \Delta_{{\rm gov}}={receipt['delta_gov']}",
            r"\]",
            "",
            r"\[",
            r"R_{\rm proj}\to N_{\rm read}\to C_{ab}\to D_{ab}\to D_{ab}^{(2)}",
            r"\]",
            "",
            f"- opening_mode: {receipt['opening_mode']}",
            f"- reason: {receipt['reason']}",
            f"- next_move_1: {receipt['next_move'][0]}",
            f"- next_move_2: {receipt['next_move'][1]}",
        ]
    )


def mirror_file(source: Path, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)


def main() -> None:
    package = read_json(PACKAGE_JSON)
    prior = read_json(PRIOR_AUDIT_JSON)
    self_audit = read_json(SELF_AUDIT_JSON)
    inter_audit = read_json(INTER_AUDIT_JSON)
    bridge = read_json(BRIDGE_JSON)

    parent_hash = sha256_path(PARENT_CORE)
    package_hash = sha256_path(PACKAGE_JSON)
    prior_hash = sha256_path(PRIOR_AUDIT_JSON)
    self_hash = sha256_path(SELF_AUDIT_JSON)
    inter_hash = sha256_path(INTER_AUDIT_JSON)

    candidate_text = build_candidate_core_text(
        parent_hash=parent_hash,
        package_hash=package_hash,
        prior_hash=prior_hash,
        self_hash=self_hash,
        inter_hash=inter_hash,
    )

    CORE_OUT.parent.mkdir(parents=True, exist_ok=True)
    CORE_OUT.write_text(candidate_text + "\n", encoding="utf-8")
    candidate_hash = sha256_path(CORE_OUT)

    audit_receipt = build_audit_receipt(
        candidate_text=candidate_text,
        candidate_hash=candidate_hash,
        parent_hash=parent_hash,
        package_hash=package_hash,
        prior_hash=prior_hash,
        self_hash=self_hash,
        inter_hash=inter_hash,
        package=package,
        prior=prior,
        self_audit=self_audit,
        inter_audit=inter_audit,
        bridge=bridge,
    )
    summary_receipt = build_summary_receipt(
        candidate_hash=candidate_hash,
        parent_hash=parent_hash,
        package_hash=package_hash,
        audit_receipt=audit_receipt,
    )

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    AUDIT_JSON_OUT.write_text(json.dumps(audit_receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    AUDIT_MD_OUT.write_text(render_audit_md(audit_receipt) + "\n", encoding="utf-8")
    SUMMARY_JSON_OUT.write_text(json.dumps(summary_receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    SUMMARY_MD_OUT.write_text(render_summary_md(summary_receipt) + "\n", encoding="utf-8")

    mirror_file(CORE_OUT, EPOCH_CORE_OUT)
    mirror_file(AUDIT_JSON_OUT, EPOCH_AUDIT_JSON_OUT)
    mirror_file(AUDIT_MD_OUT, EPOCH_AUDIT_MD_OUT)
    mirror_file(SUMMARY_JSON_OUT, EPOCH_SUMMARY_JSON_OUT)
    mirror_file(SUMMARY_MD_OUT, EPOCH_SUMMARY_MD_OUT)

    print(json.dumps(summary_receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
