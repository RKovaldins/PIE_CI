from __future__ import annotations

import json
from pathlib import Path


PIE_ROOT = Path(__file__).resolve().parents[2]
ROOT = PIE_ROOT.parent
ATLAS_CONTRACT_PATH = ROOT / "automated" / "remake and continue_newer" / "80_cycle_9" / "10_generated_dab_atlas" / "generated_dab_atlas_contract_packet_v0_1.json"
ARCHIVE_BARYON_PATH = ROOT / "automated" / "remake and continue_newer" / "80_cycle_9" / "10_generated_dab_atlas" / "generated_dab_baryon_native_column_replay_packet_v0_1.json"
OUT_JSON = PIE_ROOT / "sim" / "survey_compare" / "BARYON_SURVEY_TARGET_PACKET_v0_1.json"
OUT_MD = PIE_ROOT / "sim" / "survey_compare" / "BARYON_SURVEY_TARGET_PACKET_v0_1.md"


def build_packet() -> dict:
    atlas = json.loads(ATLAS_CONTRACT_PATH.read_text(encoding="utf-8"))
    baryon = json.loads(ARCHIVE_BARYON_PATH.read_text(encoding="utf-8"))
    active = {row["contestant_id"]: row for row in atlas["already_seated_descendants"]["active_tournament_families"]}
    return {
        "schema": "pie_v1_0_baryon_survey_target_packet_v0_1",
        "source_paths": {
            "atlas_contract": str(ATLAS_CONTRACT_PATH),
            "archive_baryon": str(ARCHIVE_BARYON_PATH),
        },
        "column_basis_heritage": baryon["column_basis_heritage"],
        "frb_column_rule": baryon["frb_column_rule"],
        "observed_target": {
            "delta_Omega_b_target": float(active["A_baryon_FRB_total"]["observed_or_proxy"]["delta_value"]),
            "delta_halo_target": float(active["A_baryon_halo_retention"]["observed_or_proxy"]["delta_value"]),
            "expected_total_sign": str(active["A_baryon_FRB_total"]["expected_sign"]),
            "expected_halo_sign": str(active["A_baryon_halo_retention"]["expected_sign"]),
        },
        "typed_statement": "Baryon pressure is admitted as a split object: near-zero FRB total consistency, nonzero line-of-sight scatter, and separate negative halo-retention residue.",
    }


def render_md(packet: dict) -> str:
    obs = packet["observed_target"]
    rules = packet["frb_column_rule"]
    return "\n".join(
        [
            "# BARYON_SURVEY_TARGET_PACKET_v0_1",
            "",
            r"\[",
            rules["total_consistency"],
            r"\]",
            "",
            r"\[",
            rules["los_scatter"],
            r"\]",
            "",
            r"\[",
            rf"\Delta\Omega_b^{{\rm target}}={obs['delta_Omega_b_target']:.6f},\qquad \Delta_{{\rm halo}}^{{\rm target}}={obs['delta_halo_target']:.4f}",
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
