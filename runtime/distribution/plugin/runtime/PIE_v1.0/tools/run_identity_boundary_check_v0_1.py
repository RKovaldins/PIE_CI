from __future__ import annotations

import json
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
CORE_PATH = PIE_ROOT / "core" / "TYPED_OPERATOR_RING_v0_14.txt"
OPERATOR_PATH = PIE_ROOT / "operators" / "pie_main_operator_v1_0.py"
UPDATE_AUDIT_PATH = PIE_ROOT / "runs" / "update_law_self_audit_v0_4" / "update_law_self_audit_v0_4.json"
POLICY_PATH = PIE_ROOT / "docs" / "versioning" / "PIE_VERSION_BOUNDARY_POLICY_v0_1.json"
GEOMETRY_PATH = PIE_ROOT / "docs" / "geometry" / "typed_event_reorganization_geometry_v0_1.json"
OUT_DIR = PIE_ROOT / "runs" / "cycle_1_identity_boundary_check_v0_1"
JSON_OUT = OUT_DIR / "cycle_1_identity_boundary_check_v0_1.json"
MD_OUT = OUT_DIR / "PIE_V1_IDENTITY_BOUNDARY_CHECK_v0_1.md"


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def build_receipt() -> dict[str, Any]:
    core_text = CORE_PATH.read_text(encoding="utf-8-sig")
    operator_text = OPERATOR_PATH.read_text(encoding="utf-8-sig")
    audit = read_json(UPDATE_AUDIT_PATH)
    policy = read_json(POLICY_PATH)
    geometry = read_json(GEOMETRY_PATH)

    predicates = {
        "split_core_preserved": "X = Pi X Pi + I_X + QXQ" in core_text,
        "interface_preserved": "I_X = Pi X Q + Q X Pi" in core_text,
        "anchor_pack_preserved": "Anchor_pack(X; Pi)" in core_text,
        "lam_eff_pack_preserved": "Lam_eff_pack(X; Pi)" in core_text,
        "residue_update_route_preserved": "faithful_transport" in operator_text and "epoch_close" in operator_text,
        "typed_event_geometry_present": geometry.get("schema") == "typed_event_reorganization_geometry_v0_1",
        "typed_event_geometry_first_class_in_core": "typed_event" in core_text or "K(E | H" in core_text,
        "update_law_internal_support_closed": bool(audit["tests"]["h0_cross_domain_support"]) and bool(audit["tests"]["s8_cross_domain_support"]) and bool(audit["tests"]["baryon_cross_domain_support"]) and bool(audit["tests"]["constants_crosslane_support"]),
        "independent_forcing_still_open": not bool(audit["tests"]["independent_action_correspondence_forced"])
    }

    same_thing = all(
        (
            predicates["split_core_preserved"],
            predicates["interface_preserved"],
            predicates["anchor_pack_preserved"],
            predicates["lam_eff_pack_preserved"],
            predicates["residue_update_route_preserved"],
        )
    ) and not predicates["typed_event_geometry_first_class_in_core"]

    if same_thing:
        verdict = "STILL_PIE_V1_0"
        version_name = "PIE_v1.0"
        answer = "No. The system has changed in articulation and outer-shell organization, but it has not changed so much that it is no longer the same thing."
        rename_required = False
    else:
        verdict = "PROMOTE_TO_PIE_V1_1"
        version_name = "PIE_v1.1"
        answer = "Yes. The system has crossed its identity boundary and must be denoted as PIE_v1.1."
        rename_required = True

    return {
        "schema": "pie_identity_boundary_check_v0_1",
        "version_question": policy["version_question"],
        "predicates": predicates,
        "same_thing": same_thing,
        "verdict": verdict,
        "version_name": version_name,
        "rename_required": rename_required,
        "answer": answer,
        "reason": "The split-core object, anchor descent, and residue-carry route remain primary. Typed-event reorganization geometry is now present as a cleaner outer-shell formalization, but it is not yet first-class inside the canonical core/operator identity.",
        "next_pressure": audit["next_pressure"],
        "sources": {
            "core": str(CORE_PATH),
            "operator": str(OPERATOR_PATH),
            "update_audit": str(UPDATE_AUDIT_PATH),
            "policy": str(POLICY_PATH),
            "geometry": str(GEOMETRY_PATH)
        }
    }


def render_md(receipt: dict[str, Any]) -> str:
    p = receipt["predicates"]
    return "\n".join(
        [
            "# PIE_V1_IDENTITY_BOUNDARY_CHECK_v0_1",
            "",
            r"\[",
            receipt["version_question"],
            r"\]",
            "",
            r"\[",
            rf"\operatorname{{split}}={1 if p['split_core_preserved'] else 0},\qquad \operatorname{{anchor}}={1 if p['anchor_pack_preserved'] else 0},\qquad \operatorname{{typedEventCore}}={1 if p['typed_event_geometry_first_class_in_core'] else 0}",
            r"\]",
            "",
            r"\[",
            rf"\operatorname{{sameThing}}={1 if receipt['same_thing'] else 0},\qquad \operatorname{{renameRequired}}={1 if receipt['rename_required'] else 0},\qquad \operatorname{{verdict}}=\text{{{receipt['verdict']}}}",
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
    JSON_OUT.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8-sig")
    MD_OUT.write_text(render_md(receipt) + "\n", encoding="utf-8-sig")
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

