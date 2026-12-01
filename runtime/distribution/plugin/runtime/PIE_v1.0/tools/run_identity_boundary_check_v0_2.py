from __future__ import annotations

import json
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
CORE_PATH = PIE_ROOT / "core" / "TYPED_OPERATOR_RING_v0_15.txt"
OPERATOR_PATH = PIE_ROOT / "operators" / "pie_main_operator_v1_1.py"
POLICY_PATH = PIE_ROOT / "docs" / "versioning" / "PIE_VERSION_BOUNDARY_POLICY_v0_2.json"
OUT_DIR = PIE_ROOT / "runs" / "cycle_1_identity_boundary_check_v0_2"
JSON_OUT = OUT_DIR / "cycle_1_identity_boundary_check_v0_2.json"
MD_OUT = OUT_DIR / "PIE_V1_IDENTITY_BOUNDARY_CHECK_v0_2.md"


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def build_receipt() -> dict[str, Any]:
    core_text = CORE_PATH.read_text(encoding="utf-8-sig")
    operator_text = OPERATOR_PATH.read_text(encoding="utf-8-sig")
    policy = read_json(POLICY_PATH)

    predicates = {
        "split_core_preserved": "X = Pi X Pi + I_X + QXQ" in core_text,
        "ring_unchanged": "RING (10 OPERATORS)" in core_text,
        "anchor_pack_preserved": "Anchor_pack(X; Pi)" in core_text,
        "residue_update_route_preserved": "ContinuationRepairCycle" in core_text,
        "typed_incident_intake_present": "Xi_incident" in core_text,
        "host_selection_present": "K_sel_u" in core_text,
        "no_teleology_present": "NoTele_u" in core_text,
        "stationary_branch_present": "Stat_self" in core_text and "H_var_self" in core_text,
        "quotient_before_generator_present": "GenEq_var" in core_text and "RedundancyQuotient_U" in core_text,
        "metric_guard_present": "NeedG_var" in core_text and "g_var_candidate" in core_text,
        "governing_update_promoted": "PIEMainOperatorV11" in operator_text and "classify_variational_branch" in operator_text and "generator_equivalent" in operator_text,
        "explicit_lawful_completion_present": "THE_lawful" in core_text,
    }

    symbolic_continuity = all(
        (
            predicates["split_core_preserved"],
            predicates["ring_unchanged"],
            predicates["anchor_pack_preserved"],
            predicates["residue_update_route_preserved"],
        )
    )
    operational_promotion = all(
        (
            predicates["typed_incident_intake_present"],
            predicates["host_selection_present"],
            predicates["no_teleology_present"],
            predicates["stationary_branch_present"],
            predicates["quotient_before_generator_present"],
            predicates["metric_guard_present"],
            predicates["governing_update_promoted"],
        )
    )
    ontological_promotion = predicates["explicit_lawful_completion_present"] and operational_promotion

    if symbolic_continuity and operational_promotion and ontological_promotion:
        verdict = "PROMOTE_TO_PIE_V1_1"
        version_name = "PIE_v1.1"
        same_lineage = True
        same_version_identity = False
        answer = "Yes. The framework remains genealogically continuous, but its governing update object has been promoted and the active version must be denoted PIE_v1.1."
        reason = "The split grammar and ten-operator ring are preserved, but governing update authority is now seated in an explicit lawful analytic-completion sector over the v0.14 self-interaction descendants."
    else:
        verdict = "STILL_PIE_V1_0"
        version_name = "PIE_v1.0"
        same_lineage = symbolic_continuity
        same_version_identity = True
        answer = "No. The framework has not yet crossed the version boundary into PIE_v1.1."
        reason = "The promoted analytic-completion sector is not yet seated strongly enough to change version identity."

    return {
        "schema": "pie_identity_boundary_check_v0_2",
        "version_question": policy["version_question"],
        "predicates": predicates,
        "symbolic_continuity": symbolic_continuity,
        "operational_promotion": operational_promotion,
        "ontological_promotion": ontological_promotion,
        "same_lineage": same_lineage,
        "same_version_identity": same_version_identity,
        "verdict": verdict,
        "version_name": version_name,
        "answer": answer,
        "reason": reason,
        "sources": {
            "core": str(CORE_PATH),
            "operator": str(OPERATOR_PATH),
            "policy": str(POLICY_PATH),
        },
    }


def render_md(receipt: dict[str, Any]) -> str:
    return "\n".join(
        [
            "# PIE_V1_IDENTITY_BOUNDARY_CHECK_v0_2",
            "",
            r"\[",
            receipt["version_question"],
            r"\]",
            "",
            r"\[",
            rf"\Delta_{{\rm symbolic}}={0 if receipt['symbolic_continuity'] else 1},\qquad \Delta_{{\rm operational}}={1 if receipt['operational_promotion'] else 0},\qquad \Delta_{{\rm ontological}}={1 if receipt['ontological_promotion'] else 0}",
            r"\]",
            "",
            r"\[",
            rf"\operatorname{{sameLineage}}={1 if receipt['same_lineage'] else 0},\qquad \operatorname{{sameVersionIdentity}}={1 if receipt['same_version_identity'] else 0},\qquad \operatorname{{verdict}}=\text{{{receipt['verdict']}}}",
            r"\]",
            "",
            f"- answer: {receipt['answer']}",
            f"- reason: {receipt['reason']}",
            f"- version_name: `{receipt['version_name']}`",
        ]
    )


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    receipt = build_receipt()
    JSON_OUT.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    MD_OUT.write_text(render_md(receipt) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
