from __future__ import annotations

import json
from pathlib import Path
from typing import Any

PIE_ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = PIE_ROOT / "candidates" / "readability_core_update_package_v0_1"
JSON_OUT = OUT_DIR / "readability_core_update_package_v0_1.json"
MD_OUT = OUT_DIR / "READABILITY_CORE_UPDATE_PACKAGE_v0_1.md"


def build_packet() -> dict[str, Any]:
    stages = [
        {
            "stage": "MisreadSeed",
            "equation": "R_proj = N_read = C_ab = D_ab^(2)",
            "meaning": "illegal collapse of projection bridge, readability face, comparator apparatus, and curvature face into one object",
        },
        {
            "stage": "ProjectionBridge",
            "equation": "R_proj^a{}_i = e^a{}_mu Pi^mu{}_i",
            "meaning": "tetrad-framed projection bridge from higher object into observer-eligible structure",
            "prior_core_seat": ["pi_obs", "D_obs", "D_res", "HighDOF_live"],
        },
        {
            "stage": "ObservableMetric",
            "equation": "g_munu^obs = eta_ab e^a{}_mu e^b{}_nu",
            "meaning": "observable metric is a readout descendant of the frame bridge rather than a primitive object",
            "prior_core_seat": ["pi_obs"],
        },
        {
            "stage": "ReadabilityFace",
            "equation": "N^a[V] = q^a{}_b R_proj^b{}_i V^i",
            "meaning": "readability operator tests what the projection bridge can actually render on the observer face",
            "prior_core_seat": ["I_obs", "render_diagnostic_boundary"],
        },
        {
            "stage": "ReadabilityKernel",
            "equation": "ker N = {V : q R_proj V = 0}",
            "meaning": "null means unreadable relative to aperture, not absent",
            "prior_core_seat": ["initial_misunderstanding", "typed_residue"],
        },
        {
            "stage": "ComparatorApparatus",
            "equation": "C_ab = (Sigma_a,Sigma_b,iota_a,iota_b,X_common,T_b_to_a,alpha,Q_align,Delta,rho_ab,nu_ab,W_C)",
            "meaning": "explicit lawful readability machinery for getting two structures into one admitted readable chart",
            "prior_core_seat": ["mu", "kappa", "generator_equivalence", "closure_partition"],
        },
        {
            "stage": "ComparatorDebt",
            "equation": "D_ab = (Delta_ab,rho_ab,nu_ab,W_C)",
            "meaning": "typed output of lawful comparison after admission, transport, quotient, and readable-face selection",
            "prior_core_seat": ["typed_residue", "closure_partition"],
        },
        {
            "stage": "HessianAuditFace",
            "equation": "D_ab^(2) = CompareRecoverably(nabla^2 S_a, nabla^2 S_b; C_ab^(2))",
            "meaning": "curvature face of readable differences under lawful perturbation after comparator admission",
            "prior_core_seat": ["I_stab", "Branch_sig_self", "NeedG_var"],
        },
    ]

    return {
        "schema": "pie_readability_core_update_package_v0_1",
        "candidate_name": "projection_readability_comparator_hessian_split",
        "status": "SUBMIT_TO_PRIOR_CORE_AUDIT",
        "prior_core_version": "TYPED_OPERATOR_RING_v0_15",
        "operator_surface": "PIEMainOperatorV11",
        "causal_history_mode": "system_necessary_causal_stack",
        "misread_seed": stages[0],
        "lawful_split": stages[1:],
        "package_rules": [
            {
                "label": "NoPrimitivePromotion",
                "equation": "{R_proj,N_read,C_ab,D_ab,D_ab^(2)} notsubseteq B_core",
                "meaning": "the update package may seat these objects as typed descendants without promoting them into the ten-operator ring",
            },
            {
                "label": "UnreadableNotAbsent",
                "equation": "N(V)=0 not=> V=0",
                "meaning": "null is aperture-relative unreadability, not ontic erasure",
            },
            {
                "label": "TransportBeforeSubtraction",
                "equation": "Delta_ab = alpha(Q_align iota_a(S_a)) ominus alpha(Q_align T_b_to_a iota_b(S_b))",
                "meaning": "subtraction is illegal before transport, quotient, and readable-face selection",
            },
            {
                "label": "HessianAfterAdmission",
                "equation": "D_ab^(2) descends only after C_ab and D_ab are lawful",
                "meaning": "curvature is a descendant audit face rather than the parent comparison object",
            },
        ],
        "descendant_seating": {
            "projection_family": ["R_proj", "e", "g_obs"],
            "readability_family": ["N_read", "ker_N"],
            "comparability_family": ["C_ab", "D_ab", "rho_ab", "nu_ab", "W_C"],
            "curvature_family": ["D_ab^(2)", "Delta_H_ab"],
        },
        "audit_question": "Can the prior core lawfully seat projection bridge, readability null, comparator apparatus, and Hessian audit as one causal stack without primitive collapse?",
    }


def render_md(packet: dict[str, Any]) -> str:
    lines = [
        "# READABILITY_CORE_UPDATE_PACKAGE_v0_1",
        "",
        r"\[",
        r"R_{\rm proj} \to N_{\rm read} \to \mathcal C_{ab} \to D_{ab} \to D_{ab}^{(2)}",
        r"\]",
        "",
        r"\[",
        r"N(V)=0 \not\Rightarrow V=0",
        r"\]",
        "",
        r"\[",
        r"\Delta_{ab}=\alpha(Q_{\rm align}\iota_a(S_a))\ominus\alpha(Q_{\rm align}T_{b\to a}\iota_b(S_b))",
        r"\]",
        "",
    ]
    lines.append("## Misread Seed")
    lines.append("")
    lines.extend([r"\[", packet["misread_seed"]["equation"], r"\]", "", packet["misread_seed"]["meaning"], ""])
    for stage in packet["lawful_split"]:
        lines.append(f"## {stage['stage']}")
        lines.append("")
        lines.extend([r"\[", stage["equation"], r"\]", "", stage["meaning"], ""])
    return "\n".join(lines)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    packet = build_packet()
    JSON_OUT.write_text(json.dumps(packet, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    MD_OUT.write_text(render_md(packet) + "\n", encoding="utf-8")
    print(json.dumps(packet, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
