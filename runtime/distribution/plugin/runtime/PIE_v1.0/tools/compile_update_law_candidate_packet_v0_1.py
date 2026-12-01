from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = PIE_ROOT / "candidates" / "update_law_candidate_v0_1"
JSON_OUT = OUT_DIR / "update_law_candidate_v0_1.json"
MD_OUT = OUT_DIR / "UPDATE_LAW_CANDIDATE_v0_1.md"
OPERATOR_PATH = PIE_ROOT / "operators" / "pie_main_operator_v1_0.py"


def load_operator_module(path: Path):
    spec = importlib.util.spec_from_file_location("pie_main_operator_v1_0", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load operator module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def build_candidate_packet() -> dict[str, Any]:
    module = load_operator_module(OPERATOR_PATH)
    operator = module.PIEMainOperatorV10()
    return {
        "schema": "pie_v1_0_update_law_candidate_v0_1",
        "core_version": operator.core_version,
        "candidate_name": "causal_residue_update_action_candidate",
        "status": "SUBMIT_TO_PIE_SELF_AUDIT",
        "laws": [
            {
                "label": "ConstitutiveBookkeeping",
                "equation": "X_{k+1}=F(X_k,\\Pi_k,\\rho_k,A_k,W_k)",
                "meaning": "ancestry, witness, projection, and residue are state variables iff changing them changes the lawful successor",
            },
            {
                "label": "CausalFaceRecovery",
                "equation": "R_{\\rm hist}(\\Pi_C E_{n+1},\\rho_n)=[E_n]_{\\sim_C}",
                "meaning": "recovery preserves causal necessity rather than literal full-history replay",
            },
            {
                "label": "CausalOrder",
                "equation": "A\\prec_C B\\iff B\\text{ cannot be lawfully reconstructed without }A\\text{ or residue descended from }A",
                "meaning": "causality is the readable ordering of lawful dependencies",
            },
            {
                "label": "MethodEpochCorrespondenceDefect",
                "equation": "\\Delta_\\Phi(P)=d(\\Pi_E\\Phi(T_M(P)),\\Pi_E T_U(\\Phi(P)))",
                "meaning": "cross-domain promotion requires low defect under lawful projection, not narrative similarity",
            },
        ],
        "submission_contract": {
            "reject": "candidate breaks invariants or destroys lawful recoverability",
            "quarantine": "candidate language is attractive but missing executable support",
            "accept_internal": "candidate reduces internal residue and matches project-side update behavior",
            "promote_cross_domain": "candidate also survives independent physical-lane support under lawful projection",
        },
        "next_pressure_if_internal": [
            "test S8 / baryon / constants-crosslane under the same candidate law",
            "compare method-side and epoch-side transitions under causal-face projection",
        ],
    }


def render_md(packet: dict[str, Any]) -> str:
    laws = packet["laws"]
    lines = [
        "# UPDATE_LAW_CANDIDATE_v0_1",
        "",
        r"\[",
        r"\text{UpdateLawCandidate}",
        r"\to",
        r"\text{PIE self-audit}",
        r"\to",
        r"\{\text{reject},\text{quarantine},\text{accept-internal},\text{promote-cross-domain}\}",
        r"\to",
        r"\text{continue simulation}",
        r"\]",
        "",
    ]
    for law in laws:
        lines.extend(
            [
                f"## {law['label']}",
                "",
                r"\[",
                law["equation"],
                r"\]",
                "",
                law["meaning"],
                "",
            ]
        )
    return "\n".join(lines)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    packet = build_candidate_packet()
    JSON_OUT.write_text(json.dumps(packet, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    MD_OUT.write_text(render_md(packet) + "\n", encoding="utf-8")
    print(json.dumps(packet, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
