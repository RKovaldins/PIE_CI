from __future__ import annotations

import json
from pathlib import Path


PIE_ROOT = Path(__file__).resolve().parents[2]
ROOT = PIE_ROOT.parent
SOURCE_PATH = ROOT / "forward_sky_survey_test" / "freos_forward_sky_survey_audit.json"
OUT_JSON = PIE_ROOT / "sim" / "survey_compare" / "S8_SURVEY_TARGET_PACKET_v0_1.json"
OUT_MD = PIE_ROOT / "sim" / "survey_compare" / "S8_SURVEY_TARGET_PACKET_v0_1.md"


def build_packet() -> dict:
    source = json.loads(SOURCE_PATH.read_text(encoding="utf-8"))
    result = source["results"]["KiDS_lensing"]
    signature = source["forward_signature"]["KiDS_lensing_S8"]
    return {
        "schema": "pie_v1_0_s8_survey_target_packet_v0_1",
        "source_path": str(SOURCE_PATH),
        "observed_target": {
            "weighted_mean_S8": float(result["weighted_mean"]["S8"]),
            "planck_reference_S8": float(result["planck_reference"]["S8"]),
            "delta_S8_vs_Planck": float(result["delta_S8_vs_Planck"]),
            "family_axis": str(signature["axis"]),
        },
        "screen_projector_heritage": {
            "screen_load": r"I_{AB}=s_A^a s_B^b D_{ab}",
            "measurement_object": r"M_{\rm screen}=\sqrt{\det(h_0+I)}",
            "projector_kappa": r"P_\kappa^{ab}=\frac12 T^{ab}",
            "projector_gamma_plus": r"P_{\gamma+}^{ab}=\frac12 \Pi_+^{ab}",
            "projector_gamma_cross": r"P_{\gamma\times}^{ab}=\frac12 \Pi_\times^{ab}",
            "family_axis": r"A_{S_8}: C_0 + C_+ + C_\times",
        },
        "typed_statement": "S8 is admitted as a typed transverse-screen pressure; the live principal-screen witness is negative kappa with dormant plus/cross split.",
    }


def render_md(packet: dict) -> str:
    obs = packet["observed_target"]
    heritage = packet["screen_projector_heritage"]
    return "\n".join(
        [
            "# S8_SURVEY_TARGET_PACKET_v0_1",
            "",
            r"\[",
            heritage["screen_load"],
            r"\]",
            "",
            r"\[",
            heritage["projector_kappa"],
            r"\]",
            "",
            r"\[",
            rf"\Delta S_8^{{\rm obs}}={obs['delta_S8_vs_Planck']:.12f}",
            r"\]",
            "",
            f"- typed_statement: {packet['typed_statement']}",
        ]
    )


def main() -> None:
    packet = build_packet()
    OUT_JSON.write_text(json.dumps(packet, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    OUT_MD.write_text(render_md(packet) + "\n", encoding="utf-8")
    print(json.dumps(packet, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
