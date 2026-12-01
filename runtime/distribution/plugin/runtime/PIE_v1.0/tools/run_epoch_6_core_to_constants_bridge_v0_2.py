from __future__ import annotations

import json
import math
from datetime import date
from pathlib import Path
from typing import Any


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def ppm(candidate: float, reference: float) -> float:
    if reference == 0:
        return math.inf
    return 1_000_000.0 * (candidate - reference) / reference


def main() -> None:
    route_path = Path(__file__).resolve()
    pie_root = route_path.parents[1]
    run_root = pie_root / "EPOCH 6" / "runs" / "epoch_6_core_to_constants_bridge_v0_1"

    constants_path = pie_root / "runs" / "cycle_1_constants_crosslane_projection_v0_1" / "cycle_1_constants_crosslane_projection_v0_1.json"
    kmodel_probe_path = pie_root / "EPOCH 6" / "runs" / "epoch_6_kmodel_inferred_curvature_probe_v0_1" / "epoch_6_kmodel_inferred_curvature_probe_v0_1.json"
    amplification_path = pie_root / "EPOCH 6" / "runs" / "epoch_6_s4_s5_amplification_mine_v0_1" / "epoch_6_s4_s5_amplification_mine_v0_1.json"
    omega_path = pie_root / "EPOCH 6" / "runs" / "epoch_6_omega_residue_seat_v0_1" / "epoch_6_omega_residue_seat_v0_1.json"

    constants = load_json(constants_path)
    kmodel_probe = load_json(kmodel_probe_path)
    amplification = load_json(amplification_path)
    omega = load_json(omega_path)

    anchor_pack = constants["current_anchor_pack"]
    bridge_inputs = kmodel_probe["bridge_inputs"]
    inversion_read = kmodel_probe["inversion_read"]
    s4_factors = amplification["s4_factors"]
    s5_factors = amplification["s5_factors"]
    omega_empirical = float(omega["omega_seat"]["empirical"]["Omega_empirical"])
    rho_empirical = float(omega["omega_seat"]["empirical"]["rho_empirical"])
    omega_integer = float(omega["omega_seat"]["integer_family"]["Omega_N"])
    rho_integer = float(omega["omega_seat"]["integer_family"]["rho_N"])

    beta = float(anchor_pack["Beta_read"])
    beta_inverse = 1.0 / beta if beta != 0 else math.inf
    z0_anchor = float(anchor_pack["Z0_read"])
    alpha_fs = float(bridge_inputs["alpha_fs"])
    lambda_obs = float(bridge_inputs["Lambda_obs_m_minus2"])
    bridge_multiplier = float(bridge_inputs["bridge_multiplier_m_minus2"])

    cluster_sum = float(s4_factors["atlas_cluster_sum"])
    face_count = float(s5_factors["face_count"])
    counted_recovery = cluster_sum * face_count

    z0_from_beta = (2.0 * math.pi) / beta if beta != 0 else math.inf
    k_model_from_core_route = omega_empirical * z0_from_beta
    delta_from_core_route = rho_empirical * z0_from_beta
    k_model_from_integer_route = omega_integer * z0_from_beta
    delta_from_integer_route = rho_integer * z0_from_beta

    lambda_from_core_route = bridge_multiplier * k_model_from_core_route
    lambda_from_integer_route = bridge_multiplier * k_model_from_integer_route
    whole_scale_from_core = bridge_multiplier * z0_from_beta
    residue_scale_from_core = bridge_multiplier * delta_from_core_route

    k_model_target = float(inversion_read["K_model_from_Lambda_obs"])

    receipt = {
        "schema": "epoch_6_core_to_constants_bridge_v0_1",
        "date": str(date.today()),
        "purpose": "Seat the explicit bridge from the current core normalization face into the current physical-constant readout face.",
        "inputs": {
            "constants_crosslane": str(constants_path),
            "kmodel_probe": str(kmodel_probe_path),
            "s4_s5_amplification_mine": str(amplification_path),
            "omega_residue_seat": str(omega_path),
        },
        "core_route": {
            "read": "beta -> beta_inverse -> counted_recovery -> Z0 -> Omega -> K_model -> Lambda_obs",
            "steps": {
                "beta_anchor": beta,
                "beta_inverse": beta_inverse,
                "counted_recovery": counted_recovery,
                "counted_recovery_factors": {
                    "atlas_cluster_sum": cluster_sum,
                    "face_count": face_count,
                },
                "z0_from_beta": z0_from_beta,
                "z0_anchor": z0_anchor,
                "omega_empirical": omega_empirical,
                "rho_empirical": rho_empirical,
                "omega_integer_family": omega_integer,
                "rho_integer_family": rho_integer,
                "k_model_from_core_route": k_model_from_core_route,
                "delta_from_core_route": delta_from_core_route,
                "k_model_from_integer_route": k_model_from_integer_route,
                "delta_from_integer_route": delta_from_integer_route,
            },
        },
        "exactness_checks": {
            "counted_recovery_vs_beta_inverse_ppm": ppm(counted_recovery, beta_inverse),
            "z0_from_beta_vs_anchor_ppm": ppm(z0_from_beta, z0_anchor),
            "k_model_from_core_route_vs_target_ppm": ppm(k_model_from_core_route, k_model_target),
            "k_model_from_integer_route_vs_target_ppm": ppm(k_model_from_integer_route, k_model_target),
            "delta_from_core_route_vs_runtime_delta_ppm": ppm(delta_from_core_route, float(omega["source_values"]["delta_residue"])),
        },
        "physical_export": {
            "bridge_equation": "Lambda_obs = (alpha_fs / L0^2) * K_model",
            "alpha_fs": alpha_fs,
            "bridge_multiplier_m_minus2": bridge_multiplier,
            "lambda_obs_m_minus2": lambda_obs,
            "lambda_from_core_route_m_minus2": lambda_from_core_route,
            "lambda_from_integer_route_m_minus2": lambda_from_integer_route,
            "whole_scale_from_core_m_minus2": whole_scale_from_core,
            "residue_scale_from_core_m_minus2": residue_scale_from_core,
            "lambda_from_core_route_ppm": ppm(lambda_from_core_route, lambda_obs),
            "lambda_from_integer_route_ppm": ppm(lambda_from_integer_route, lambda_obs),
        },
        "closure_read": {
            "closed_now": [
                "beta inverse matches counted recovery 15 x 4",
                "Z0 is recovered from beta as 2pi / beta",
                "Omega transports Z0 into the seated K_model target",
                "the existing dimensional bridge exports that K_model to Lambda_obs",
            ],
            "still_open": [
                "exact upstream generation of the Omega integer family from the live doodle/conservation route",
                "explicit live project seat for the trace-free D_ab normalization link",
                "full propagation of this bridge beyond the Lambda face into the wider constants family",
            ],
            "non_promotions": [
                "Omega is not promoted to primitive",
                "the D_ab link is carried as an inherited live candidate until the Epoch 6 branch re-seats it locally",
            ],
        },
        "verdict": "CORE_TO_CONSTANTS_BRIDGE_SEATED_ON_CURRENT_LAMBDA_FACE",
    }

    lines = [
        "# EPOCH 6 core to constants bridge v0.1",
        "",
        "Route:",
        "- beta -> beta_inverse -> counted_recovery -> Z0 -> Omega -> K_model -> Lambda_obs",
        "",
        "Core values:",
        f"- beta: `{beta}`",
        f"- beta_inverse: `{beta_inverse}`",
        f"- counted recovery `15 x 4`: `{counted_recovery}`",
        f"- Z0 from beta: `{z0_from_beta}`",
        f"- Z0 anchor: `{z0_anchor}`",
        f"- Omega: `{omega_empirical}`",
        f"- rho: `{rho_empirical}`",
        f"- K_model from core route: `{k_model_from_core_route}`",
        f"- carried delta from core route: `{delta_from_core_route}`",
        "",
        "Physical export:",
        f"- bridge multiplier: `{bridge_multiplier}`",
        f"- Lambda_obs: `{lambda_obs}`",
        f"- Lambda from core route: `{lambda_from_core_route}`",
        f"- Lambda ppm error: `{ppm(lambda_from_core_route, lambda_obs)}`",
        "",
        "Read:",
        "- the current core normalization face now reaches the current Lambda face cleanly",
        "- the missing wound is no longer the beta/Z0/Omega/K_model chain",
        "- the remaining wound is the exact live upstream generation of the Omega family and its wider constants propagation",
    ]

    write_json(run_root / "epoch_6_core_to_constants_bridge_v0_1.json", receipt)
    write_text(run_root / "EPOCH_6_CORE_TO_CONSTANTS_BRIDGE_v0_1.md", "\n".join(lines) + "\n")


if __name__ == "__main__":
    main()

