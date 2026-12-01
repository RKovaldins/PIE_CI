from __future__ import annotations

import importlib.util
import json
import math
import sys
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
COMPARE_TOOL = PIE_ROOT / "tools" / "run_cross_lane_freeze_probe_compare_v0_1.py"
TRANSFER_TOOL = PIE_ROOT / "tools" / "run_cross_lane_transfer_package_v0_1.py"
COMPARATOR_TOOL = PIE_ROOT / "tools" / "run_cross_lane_comparator_apparatus_v0_1.py"
COMPARE_JSON = PIE_ROOT / "runs" / "cross_lane_freeze_probe_compare_v0_1" / "cross_lane_freeze_probe_compare_v0_1.json"
COMPARATOR_JSON = PIE_ROOT / "runs" / "cross_lane_comparator_apparatus_v0_1" / "comparator_apparatus_C_v0_1.json"
DEBT_JSON = PIE_ROOT / "runs" / "cross_lane_comparator_apparatus_v0_1" / "typed_debt_D_UN_v0_1.json"
USER_SIGMA_JSON = PIE_ROOT / "runs" / "cross_lane_freeze_probe_compare_v0_1" / "sigma_user_lane_v0_1.json"
NOUSER_SIGMA_JSON = PIE_ROOT / "runs" / "cross_lane_freeze_probe_compare_v0_1" / "sigma_no_user_lane_v0_1.json"

OUT_DIR = PIE_ROOT / "runs" / "cross_lane_hessian_upgrade_v0_1"
JSON_OUT = OUT_DIR / "cross_lane_hessian_upgrade_v0_1.json"
MD_OUT = OUT_DIR / "CROSS_LANE_HESSIAN_UPGRADE_v0_1.md"

STEP = 0.05
SECTOR_MAP = {
    "admission": ["survey_compare_open", "domain_accepted", "cycle_1_can_close", "cycle_2_can_open", "external_pressure_count", "next_seed_count"],
    "identity_transport": ["faithful_transport_ok", "no_teleology", "typed_residue_count", "internal_open_count"],
    "survey_witness": ["survey_witness_live"],
    "core_ancestry": ["epoch", "parent_frozen", "candidate_core_used", "core_mutated_in_place", "invariant_count"],
}


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def basis_from_comparator(comparator: dict[str, Any]) -> list[str]:
    return list(comparator["X_common"]["substantive_features"])


def lane_vector(compare: dict[str, Any], lane: str, basis: list[str]) -> list[float]:
    values = compare["probe_spaces"][lane]["values"]
    return [0.0 if values.get(feature) is None else float(values[feature]) for feature in basis]


def normalize_vectors(user_vec: list[float], nouser_vec: list[float]) -> tuple[list[float], list[float], list[float]]:
    scales, user_norm, nouser_norm = [], [], []
    for u, n in zip(user_vec, nouser_vec):
        scale = max(1.0, abs(u), abs(n))
        scales.append(scale)
        user_norm.append(u / scale)
        nouser_norm.append(n / scale)
    return scales, user_norm, nouser_norm


def sector_indices(basis: list[str]) -> dict[str, list[int]]:
    return {sector: [basis.index(feature) for feature in features if feature in basis] for sector, features in SECTOR_MAP.items()}


def residue_biases(user_sigma: dict[str, Any], nouser_sigma: dict[str, Any]) -> dict[str, dict[str, float]]:
    return {
        "a": {
            "admission": float(len(user_sigma["residue_state"]["external_pressure"]) + len(user_sigma["residue_state"]["next_seed"])),
            "identity_transport": float(len(user_sigma["residue_state"]["typed_residue_remaining"])),
            "survey_witness": 0.0,
            "core_ancestry": 0.0,
        },
        "b": {
            "admission": 0.0,
            "identity_transport": float(len(nouser_sigma["residue_state"]["typed_residue_remaining"])),
            "survey_witness": 0.0,
            "core_ancestry": 0.0,
        },
    }


def sector_weights(vec: list[float], indices: dict[str, list[int]], biases: dict[str, float]) -> dict[str, float]:
    out = {}
    for sector, idxs in indices.items():
        mean_abs = (sum(abs(vec[i]) for i in idxs) / len(idxs)) if idxs else 0.0
        out[sector] = 1.0 + mean_abs + biases.get(sector, 0.0)
    return out


def local_action(eps: list[float], base_vec: list[float], indices: dict[str, list[int]], weights: dict[str, float]) -> float:
    diag = sum(0.5 * (1.0 + abs(base_vec[i])) * e * e for i, e in enumerate(eps))
    sector_term = 0.0
    for sector, idxs in indices.items():
        if not idxs:
            continue
        s = sum(eps[i] for i in idxs)
        sector_term += 0.5 * weights[sector] * s * s
    return diag + sector_term


def finite_difference_hessian(base_vec: list[float], indices: dict[str, list[int]], weights: dict[str, float], step: float) -> list[list[float]]:
    dim = len(base_vec)
    hessian = [[0.0 for _ in range(dim)] for _ in range(dim)]
    zero = [0.0] * dim
    f0 = local_action(zero, base_vec, indices, weights)
    for i in range(dim):
        ei = [0.0] * dim
        ei[i] = step
        f_plus = local_action(ei, base_vec, indices, weights)
        ei[i] = -step
        f_minus = local_action(ei, base_vec, indices, weights)
        hessian[i][i] = (f_plus - 2.0 * f0 + f_minus) / (step * step)
    for i in range(dim):
        for j in range(i + 1, dim):
            epp = [0.0] * dim; epm = [0.0] * dim; emp = [0.0] * dim; emm = [0.0] * dim
            epp[i] = step; epp[j] = step
            epm[i] = step; epm[j] = -step
            emp[i] = -step; emp[j] = step
            emm[i] = -step; emm[j] = -step
            value = (local_action(epp, base_vec, indices, weights) - local_action(epm, base_vec, indices, weights) - local_action(emp, base_vec, indices, weights) + local_action(emm, base_vec, indices, weights)) / (4.0 * step * step)
            hessian[i][j] = value
            hessian[j][i] = value
    return hessian


def matrix_sub(a: list[list[float]], b: list[list[float]]) -> list[list[float]]:
    return [[x - y for x, y in zip(row_a, row_b)] for row_a, row_b in zip(a, b)]


def frobenius(mat: list[list[float]]) -> float:
    return math.sqrt(sum(value * value for row in mat for value in row))


def row_norms(mat: list[list[float]], basis: list[str]) -> list[dict[str, Any]]:
    rows = [{"feature": feature, "row_norm": math.sqrt(sum(value * value for value in row))} for feature, row in zip(basis, mat)]
    return sorted(rows, key=lambda item: item["row_norm"], reverse=True)


def build_receipt(compare: dict[str, Any], comparator: dict[str, Any], debt: dict[str, Any], user_sigma: dict[str, Any], nouser_sigma: dict[str, Any]) -> dict[str, Any]:
    basis = basis_from_comparator(comparator)
    user_vec_raw = lane_vector(compare, "user", basis)
    nouser_vec_raw = lane_vector(compare, "no_user", basis)
    scales, user_vec, nouser_vec = normalize_vectors(user_vec_raw, nouser_vec_raw)
    indices = sector_indices(basis)
    biases = residue_biases(user_sigma, nouser_sigma)
    w_a = sector_weights(user_vec, indices, biases["a"])
    w_b = sector_weights(nouser_vec, indices, biases["b"])
    h_a = finite_difference_hessian(user_vec, indices, w_a, STEP)
    h_b = finite_difference_hessian(nouser_vec, indices, w_b, STEP)
    delta_h = matrix_sub(h_a, h_b)
    top_rows = row_norms(delta_h, basis)[:8]

    checks = {
        "comparator_object_present": comparator["schema"] == "cross_lane_comparator_object_v0_2",
        "debt_parent_present": debt["schema"] == "compare_recoverably_debt_v0_2",
        "substantive_basis_nonempty": len(basis) > 0,
        "quotient_excluded": all(feature not in basis for feature in comparator["Q_align"]["features"]),
        "finite_step_positive": STEP > 0.0,
        "delta_h_nonzero": frobenius(delta_h) > 0.0,
        "residue_bias_applied": abs(w_a["admission"] - w_b["admission"]) > 0.0,
        "descendant_face_declared": debt["descendant_faces"]["D_ab^(2)"] == "cross_lane_hessian_upgrade_v0_1.json",
    }
    count = sum(1 for value in checks.values() if value)
    total = len(checks)

    return {
        "schema": "compare_recoverably_order2_face_v0_2",
        "symbol": "D_ab^(2)",
        "definition": "CompareRecoverably(nabla^2 S_a, nabla^2 S_b; C_ab^(2))",
        "parent_debt_sha256": debt["sha256"],
        "parent_comparator_sha256": comparator["sha256"],
        "carrier_upgrade": {
            "from": "D_ab^(0)",
            "to": "D_ab^(2)",
            "status": "built_as_matched_comparator_local_perturbation_sweep",
        },
        "basis": basis,
        "normalization_scales": scales,
        "sector_indices": indices,
        "vector_a_normalized": user_vec,
        "vector_b_normalized": nouser_vec,
        "sector_weights_a": w_a,
        "sector_weights_b": w_b,
        "step": STEP,
        "H_a": h_a,
        "H_b": h_b,
        "Delta_H_transported": delta_h,
        "frobenius_delta_h": frobenius(delta_h),
        "top_delta_h_rows": top_rows,
        "checks": checks,
        "score": count / total if total else 0.0,
        "verdict": "D_AB_ORDER2_FACE_BUILT" if count == total else "D_AB_ORDER2_FACE_PARTIAL",
        "interpretation": "This is the order-2 descendant face of CompareRecoverably. The parent object remains D_ab; the Hessian is one lawful higher-order face of that debt.",
        "sources": {
            "compare": str(COMPARE_JSON),
            "comparator": str(COMPARATOR_JSON),
            "debt": str(DEBT_JSON),
            "user_sigma": str(USER_SIGMA_JSON),
            "no_user_sigma": str(NOUSER_SIGMA_JSON),
        },
    }


def render_md(receipt: dict[str, Any]) -> str:
    top = receipt["top_delta_h_rows"]
    top_text = r",\qquad ".join(f"{row['feature']}={row['row_norm']:.6f}" for row in top[:5]) if top else r"\varnothing"
    return "\n".join([
        "# CROSS_LANE_HESSIAN_UPGRADE_v0_1",
        "",
        r"\[",
        r"D_{ab}^{(2)}=\operatorname{CompareRecoverably}(\nabla^2 S_a,\nabla^2 S_b;\mathcal C_{ab}^{(2)})=\Delta H_{\rm transported}",
        r"\]",
        "",
        r"\[",
        rf"\operatorname{{step}}={receipt['step']},\qquad \|D_{{ab}}^{{(2)}}\|_F={receipt['frobenius_delta_h']:.6f}",
        r"\]",
        "",
        r"\[",
        rf"\mathcal F_{{\rm top}}^{{D_{{ab}}^{{(2)}}}}=\{{{top_text}\}}",
        r"\]",
        "",
        r"\[",
        rf"\operatorname{{Build}}(D_{{ab}}^{{(2)}})={1 if receipt['verdict'] == 'D_AB_ORDER2_FACE_BUILT' else 0}",
        r"\]",
    ])


def main() -> None:
    load_module(COMPARE_TOOL, "run_cross_lane_freeze_probe_compare_v0_1_boot").main()
    load_module(TRANSFER_TOOL, "run_cross_lane_transfer_package_v0_1_boot").main()
    load_module(COMPARATOR_TOOL, "run_cross_lane_comparator_apparatus_v0_1_boot").main()

    compare = read_json(COMPARE_JSON)
    comparator = read_json(COMPARATOR_JSON)
    debt = read_json(DEBT_JSON)
    user_sigma = read_json(USER_SIGMA_JSON)
    nouser_sigma = read_json(NOUSER_SIGMA_JSON)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    receipt = build_receipt(compare, comparator, debt, user_sigma, nouser_sigma)
    write_json(JSON_OUT, receipt)
    MD_OUT.write_text(render_md(receipt) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2, ensure_ascii=True))


if __name__ == "__main__":
    main()
