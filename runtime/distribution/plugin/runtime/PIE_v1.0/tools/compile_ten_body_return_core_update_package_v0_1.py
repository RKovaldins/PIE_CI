from __future__ import annotations

import json
from pathlib import Path


PIE_ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = PIE_ROOT / "candidates" / "ten_body_return_core_update_package_v0_1"
JSON_OUT = OUT_DIR / "ten_body_return_core_update_package_v0_1.json"
MD_OUT = OUT_DIR / "TEN_BODY_RETURN_CORE_UPDATE_PACKAGE_v0_1.md"


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def build_package() -> dict:
    ring_source = PIE_ROOT / "core" / "TYPED_OPERATOR_RING_v0_15.txt"
    current_core = PIE_ROOT / "core" / "TYPED_OPERATOR_RING_v0_29_EPOCH_9_LOCAL_CUT_PRIMITIVE_FAMILIES_CANDIDATE.txt"
    epochclose_source = ring_source
    return {
        "schema": "pie_ten_body_return_core_update_package_v0_1",
        "candidate_name": "ten_body_dual_chart_with_hidden_return",
        "status": "SUBMIT_TO_CORE_AUDIT",
        "prior_core_version": "TYPED_OPERATOR_RING_v0_29_EPOCH_9_LOCAL_CUT_PRIMITIVE_FAMILIES_CANDIDATE",
        "operator_surface": "PIEMainOperatorV20",
        "causal_history_mode": "extrapolate_11_split_pattern_from_seated_ring_and_forces_mapping",
        "source_cluster": {
            "ring_sources": [str(ring_source), str(current_core)],
            "closure_sources": [str(epochclose_source)],
        },
        "stages": [
            {
                "stage": "RingChart",
                "equation": r"\Phi_{\rm ring}(\mathcal T_{10})=(1,2,3,4,5,6,7,8,9,10)",
                "meaning": "the seated source chart is the ten-operator ring order itself",
            },
            {
                "stage": "RingAssignments",
                "equation": r"(1,2,3,4,5,6,7,8,9,10)=(\operatorname{Triad\_sort},\operatorname{All\_split},\operatorname{Face\_cat},\operatorname{Canon\_select},\operatorname{Pack\_face},\operatorname{Two\_split},\operatorname{Fer},\operatorname{Close\_one},\operatorname{Render\_face},\operatorname{Transport\_nonerase})",
                "meaning": "the numbered operator assignments are source-seated and remain unchanged in the current core",
            },
            {
                "stage": "WorldOctetBody",
                "equation": r"B_8=\{1,2,3,4,5,6,9,10\}",
                "meaning": "the world-body octet is the pre-reconstruct structural sextet plus render and carry",
            },
            {
                "stage": "ReconstructSeat",
                "equation": r"R=7=\operatorname{Fer}",
                "meaning": "reconstruction is the recomposition seat",
            },
            {
                "stage": "CloseSeat",
                "equation": r"C=8=\operatorname{Close\_one}",
                "meaning": "closure is the selected-route close seat",
            },
            {
                "stage": "PhysicsChart",
                "equation": r"\Phi_{\rm phys}(B_8)=3_{\rm spatial}+1_{\rm time}+4_{\rm force}",
                "meaning": "space, time, and the four forces are proposed as one chart over the world-body octet rather than as the seated ring order itself",
            },
            {
                "stage": "TenBodyCompression",
                "equation": r"\mathcal T_{10}=B_8\oplus R\oplus C=(3_{\rm spatial}+1_{\rm time}+4_{\rm force})+1_{\rm reconstruct}+1_{\rm close}",
                "meaning": "the ten-body candidate compresses to world-octet plus reconstruct plus close",
            },
            {
                "stage": "ReturnSeat",
                "equation": r"10\xrightarrow{\operatorname{Transport\_nonerase}}11\xrightarrow{\operatorname{EpochClose}_{11}\,/\,\operatorname{Instantiate}_1}1",
                "meaning": "the hidden 11 is the return seat entered after carry and exited by reseed",
            },
        ],
        "package_rules": [
            {
                "label": "NoSourceOrderOverwrite",
                "equation": r"\Phi_{\rm phys}\neq \Phi_{\rm ring}",
                "meaning": "the physics chart may not overwrite the source-seated operator order",
            },
            {
                "label": "EightPlusOnePlusOne",
                "equation": r"10=8_{\rm world}+1_{\rm reconstruct}+1_{\rm close}",
                "meaning": "the extrapolated ten-body candidate is an octet plus reconstruct and close",
            },
            {
                "label": "HiddenReturnNotBodySlot",
                "equation": r"11\notin\mathcal T_{10}",
                "meaning": "the return seat is not an eleventh ordinary body operator",
            },
            {
                "label": "CarryIsFinalBodyAction",
                "equation": r"10=\operatorname{Transport\_nonerase}",
                "meaning": "the last ring action before return is the carry",
            },
            {
                "label": "RenderCarryBelongToBodyOctet",
                "equation": r"\{9,10\}\subset B_8",
                "meaning": "render and carry are part of the operational world-body chart, not postscript noise after closure",
            },
        ],
        "audit_question": "Can the seated ten-operator ring and the proposed space-time-force compression be read as two lawful charts on one ten-body with hidden return seat 11, where reconstruct=7, close=8, and carry=10 remains the last body action before reseed?",
    }


def build_markdown(package: dict) -> str:
    lines = [
        "# TEN_BODY_RETURN_CORE_UPDATE_PACKAGE_v0_1",
        "",
        r"\[",
        r"\mathcal T_{10}=B_8\oplus R\oplus C",
        r"\]",
        "",
        r"\[",
        r"B_8=\{1,2,3,4,5,6,9,10\},\qquad R=7,\qquad C=8",
        r"\]",
        "",
        r"\[",
        r"\Phi_{\rm phys}(B_8)=3_{\rm spatial}+1_{\rm time}+4_{\rm force}",
        r"\]",
        "",
        r"\[",
        r"10\xrightarrow{\operatorname{Transport\_nonerase}}11\xrightarrow{\operatorname{EpochClose}_{11}\,/\,\operatorname{Instantiate}_1}1",
        r"\]",
        "",
        f"- candidate_name: `{package['candidate_name']}`",
        f"- prior_core_version: `{package['prior_core_version']}`",
        f"- operator_surface: `{package['operator_surface']}`",
        "",
    ]
    for stage in package["stages"]:
        lines.extend(
            [
                f"## {stage['stage']}",
                "",
                r"\[",
                stage["equation"],
                r"\]",
                "",
                f"- meaning: {stage['meaning']}",
                "",
            ]
        )
    return "\n".join(lines).rstrip() + "\n"


def main() -> None:
    package = build_package()
    write_json(JSON_OUT, package)
    write_text(MD_OUT, build_markdown(package))
    print(str(JSON_OUT))


if __name__ == "__main__":
    main()
