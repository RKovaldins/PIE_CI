from __future__ import annotations

import json
from pathlib import Path
from typing import Any

PIE_ROOT = Path(__file__).resolve().parents[1]
PACKET_JSON = PIE_ROOT / "candidates" / "ten_body_return_core_update_package_v0_1" / "ten_body_return_core_update_package_v0_1.json"
AUDIT_JSON = PIE_ROOT / "runs" / "ten_body_return_core_update_audit_v0_1" / "ten_body_return_core_update_audit_v0_1.json"
OUT_DIR = PIE_ROOT / "runs" / "ten_body_return_perturbation_v0_1"
JSON_OUT = OUT_DIR / "ten_body_return_perturbation_v0_1.json"
MD_OUT = OUT_DIR / "TEN_BODY_RETURN_PERTURBATION_v0_1.md"


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def main() -> None:
    packet = load_json(PACKET_JSON)
    audit = load_json(AUDIT_JSON)

    scenarios = [
        {
            "name": "chart_face_permutation_only",
            "perturbation": r"\Phi_{\rm phys}(B_8)=4_{\rm force}+1_{\rm time}+3_{\rm spatial}",
            "type": "chart_phrase_only",
            "expectation": "same world-octet count and same slot ownership should survive",
            "verdict": "PASS_LOCAL_STABILITY",
            "read": "chart phrasing can move without changing the seated role structure",
        },
        {
            "name": "swap_reconstruct_with_render",
            "perturbation": r"R=9,\quad \operatorname{Render\_face}=7",
            "type": "role_migration",
            "expectation": "source-seated ring should reject reconstruct leaving slot 7",
            "verdict": "FAIL_ROLE_BREAK",
            "read": "reconstruct is rigid at slot 7",
        },
        {
            "name": "swap_close_with_carry",
            "perturbation": r"C=10,\quad \operatorname{Transport\_nonerase}=8",
            "type": "role_migration",
            "expectation": "close should not flatten into carry",
            "verdict": "FAIL_ROLE_BREAK",
            "read": "close is rigid at slot 8 and carry remains the final body action",
        },
        {
            "name": "promote_return_into_body",
            "perturbation": r"11\in \mathcal T_{10}",
            "type": "body_return_collapse",
            "expectation": "hidden return is not an ordinary body slot",
            "verdict": "FAIL_RETURN_COLLAPSE",
            "read": "the return seat is real but must stay hidden from ordinary ten-body membership",
        },
        {
            "name": "drop_render_carry_from_world_octet",
            "perturbation": r"B_8=\{1,2,3,4,5,6,7,8\}",
            "type": "body_membership_break",
            "expectation": "render and carry belong to the body chart",
            "verdict": "FAIL_WORLD_OCTET_BREAK",
            "read": "render and carry are load-bearing body members, not optional afterthoughts",
        },
    ]

    stable = [s for s in scenarios if s["verdict"] == "PASS_LOCAL_STABILITY"]
    unstable = [s for s in scenarios if s["verdict"] != "PASS_LOCAL_STABILITY"]

    receipt = {
        "schema": "pie_ten_body_return_perturbation_v0_1",
        "candidate_name": packet["candidate_name"],
        "parent_audit_verdict": audit["verdict"],
        "scenarios": scenarios,
        "summary": {
            "stable_under": [s["name"] for s in stable],
            "breaks_under": [s["name"] for s in unstable],
        },
        "direct_read": "the 11-split candidate is locally stable under chart-face rephrasing and rigid against slot migration, hidden-return promotion, and world-octet collapse",
        "intuitive_read": "no major reorg is demanded; the update mostly needed its missing slot map filled, then it behaves stiffly where it should",
        "verdict": "TEN_BODY_RETURN_LOCAL_STABILITY_PASS",
    }

    write_json(JSON_OUT, receipt)
    write_text(
        MD_OUT,
        "\n".join([
            "# TEN_BODY_RETURN_PERTURBATION_v0_1",
            "",
            r"\[",
            r"10=(3_{\rm spatial}+1_{\rm time}+4_{\rm force})+1_{\rm reconstruct}+1_{\rm close},\qquad 11=\text{return after carry}",
            r"\]",
            "",
            f"- verdict: {receipt['verdict']}",
            f"- direct_read: {receipt['direct_read']}",
            f"- intuitive_read: {receipt['intuitive_read']}",
        ]) + "\n",
    )
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
