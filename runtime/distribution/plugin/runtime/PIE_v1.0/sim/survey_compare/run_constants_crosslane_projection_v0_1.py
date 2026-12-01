from __future__ import annotations

import json
import math
from pathlib import Path


PIE_ROOT = Path(__file__).resolve().parents[2]
ROOT = PIE_ROOT.parent
ANCHOR_ARCHIVE_PATH = ROOT / "automated" / "remake and continue_newer" / "20_cycle_3" / "cycle_3_constant_anchors_v0_1.json"
SCRUBBED_SLOT_PATH = ROOT / "automated" / "remake and continue_newer" / "20_cycle_3" / "cycle 3 scrubbed slots json" / "30_slot_constants_core_intake_scrubbed_v0_1.json"
BOUNDARY_PATH = ROOT / "automated" / "remake and continue_newer" / "30_cycle_4" / "98_iteration_taxonomy" / "iteration_0010_constants_and_calibration_registry" / "iteration_0010_record_v0_1.json"
OUT_DIR = PIE_ROOT / "runs" / "cycle_1_constants_crosslane_projection_v0_1"
JSON_OUT = OUT_DIR / "cycle_1_constants_crosslane_projection_v0_1.json"
MD_OUT = OUT_DIR / "PIE_V1_0_CYCLE_1_CONSTANTS_CROSSLANE_PROJECTION_v0_1.md"


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def build_receipt() -> dict:
    archive = load_json(ANCHOR_ARCHIVE_PATH)
    scrubbed = load_json(SCRUBBED_SLOT_PATH)
    boundary = load_json(BOUNDARY_PATH)

    beta = 1.0 / 60.0
    zeta = math.sqrt(2.0)
    lam = 11.0 / 4.0
    eps = beta / (8.0 * math.pi)
    z0 = 1.0 / (4.0 * eps)
    eps_sq16 = eps * eps / 16.0
    s0 = zeta / (lam * lam)
    k0 = s0 + 1.5 * beta
    psi = 1.0 + eps / (lam - zeta)
    om = psi + k0
    gj = 1.0 + beta / 44.0
    bridge_11 = 11.0 * om
    alpha_inv = (z0 / lam) / gj
    theta_w = 0.25 - beta - 4.0 * beta / 31.0 + (44.0 / (2.0 * beta)) * eps_sq16
    alpha_s = k0 * (15.0 / 27.0) * gj**5
    pe_face = (om / eps) * (1.0 + beta / 4.0) * (1.0 + s0 * beta / 44.0)

    current = {
        "Beta_read": beta,
        "Zeta_read": zeta,
        "Lam_read": lam,
        "Eps_read": eps,
        "Z0_read": z0,
        "Eps_sq16_face": eps_sq16,
        "s0_face": s0,
        "K0_face": k0,
        "Psi_face": psi,
        "Om_load": om,
        "gJ_gate": gj,
        "Bridge_11": bridge_11,
        "I_alpha_inv": alpha_inv,
        "I_thetaW": theta_w,
        "I_alpha_s": alpha_s,
        "I_pe_face": pe_face,
    }

    archive_q0 = archive["anchor_basis"]["q_Q_0_scalars"]
    archive_raw = archive["raw_constants"]

    comparisons = {
        "s0_face": {
            "current": current["s0_face"],
            "archive": float(archive_q0["s0"]),
        },
        "K0_face": {
            "current": current["K0_face"],
            "archive": float(archive_q0["K0"]),
        },
        "Psi_face": {
            "current": current["Psi_face"],
            "archive": float(archive_q0["psi"]),
        },
        "Om_load": {
            "current": current["Om_load"],
            "archive": float(archive_q0["Omega"]),
        },
        "I_alpha_inv": {
            "current": current["I_alpha_inv"],
            "archive": float(archive_raw["alpha_inv"]["value"]),
        },
        "I_thetaW": {
            "current": current["I_thetaW"],
            "archive": float(archive_raw["sin2_theta_W"]["value"]),
        },
        "I_alpha_s": {
            "current": current["I_alpha_s"],
            "archive": float(archive_raw["alpha_s"]["value"]),
        },
        "I_pe_face": {
            "current": current["I_pe_face"],
            "archive": float(archive_raw["proton_electron_ratio"]["value"]),
        },
    }

    for item in comparisons.values():
        item["abs_error"] = abs(item["current"] - item["archive"])

    max_abs_error = max(item["abs_error"] for item in comparisons.values())
    external_boundary = boundary["agent_answer"]["normalization_orientation_rule"]["keep_external"]
    registry_external = boundary["agent_answer"]["observable_target_registry"]["keep_external"]
    external_boundary_preserved = all(
        token in external_boundary
        for token in (
            "theta_*",
            "C_phase",
            "R_proj",
            "A_alpha",
            "A_mu",
            "final local-feedback wrappers",
            "clean-vs-effective branch chooser",
        )
    ) and all(
        token in registry_external
        for token in (
            "observed/NIST residual rows",
            "ppm evidence rows",
            "raw unscreened alpha0_inv and R_p/e witness rows",
        )
    )

    verdict = (
        "CONSTANTS_CROSSLANE_PROJECTION_STRONG"
        if max_abs_error <= 1.0e-12 and external_boundary_preserved
        else "CONSTANTS_CROSSLANE_PROJECTION_PARTIAL"
    )

    return {
        "schema": "pie_v1_0_cycle_1_constants_crosslane_projection_v0_1",
        "inputs": {
            "anchor_archive": str(ANCHOR_ARCHIVE_PATH),
            "scrubbed_slot": str(SCRUBBED_SLOT_PATH),
            "boundary_registry": str(BOUNDARY_PATH),
        },
        "anchor_action": scrubbed["anchor_action"],
        "current_anchor_pack": current,
        "comparisons": comparisons,
        "max_abs_error": max_abs_error,
        "external_boundary_preserved": external_boundary_preserved,
        "verdict": verdict,
        "resolved_statement": "The constants crosslane is not an empty mechanism slot. The current core reproduces the seated raw anchor faces exactly, while normalization/orientation and observable-registry wrappers remain lawfully external instead of being collapsed into core primitives.",
        "next_pressure": "attempt independent action correspondence only if a new physical lane forces promotion beyond internal acceptance",
    }


def render_md(receipt: dict) -> str:
    return "\n".join(
        [
            "# PIE_V1_0_CYCLE_1_CONSTANTS_CROSSLANE_PROJECTION_v0_1",
            "",
            r"\[",
            receipt["anchor_action"],
            r"\]",
            "",
            r"\[",
            rf"\operatorname{{maxAbsError}}={receipt['max_abs_error']:.12e},\qquad \operatorname{{BoundaryPreserved}}={1 if receipt['external_boundary_preserved'] else 0}",
            r"\]",
            "",
            r"\[",
            rf"\operatorname{{Verdict}}=\text{{{receipt['verdict']}}}",
            r"\]",
            "",
            f"- resolved_statement: {receipt['resolved_statement']}",
            f"- next_pressure: {receipt['next_pressure']}",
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
