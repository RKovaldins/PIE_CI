from __future__ import annotations

import importlib.util
import json
import math
import sys
from pathlib import Path
from typing import Any

PIE_ROOT = Path(__file__).resolve().parents[1]
PRIOR_TOOL = PIE_ROOT / "tools" / "run_readability_core_update_prior_audit_v0_1.py"
SELF_TOOL = PIE_ROOT / "tools" / "run_readability_core_update_self_audit_v0_1.py"
PRIOR_JSON = PIE_ROOT / "runs" / "readability_core_update_prior_audit_v0_1" / "readability_core_update_prior_audit_v0_1.json"
SELF_JSON = PIE_ROOT / "runs" / "readability_core_update_self_audit_v0_1" / "readability_core_update_self_audit_v0_1.json"
OUT_DIR = PIE_ROOT / "runs" / "readability_inter_audit_hessian_v0_1"
JSON_OUT = OUT_DIR / "readability_inter_audit_hessian_v0_1.json"
MD_OUT = OUT_DIR / "READABILITY_INTER_AUDIT_HESSIAN_v0_1.md"
STEP = 0.05
BASIS = ["legality", "projection", "readability", "comparability", "curvature", "residue"]
GROUPS = {
    "projection_bundle": [0, 1, 2],
    "comparison_bundle": [3, 5],
    "curvature_bundle": [4, 0],
}


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def normalize_vectors(a: list[float], b: list[float]) -> tuple[list[float], list[float], list[float]]:
    scales, na, nb = [], [], []
    for x, y in zip(a, b):
        s = max(1.0, abs(x), abs(y))
        scales.append(s)
        na.append(x / s)
        nb.append(y / s)
    return scales, na, nb


def local_action(eps: list[float], base_vec: list[float], weights: dict[str, float]) -> float:
    diag = sum(0.5 * (1.0 + abs(base_vec[i])) * e * e for i, e in enumerate(eps))
    coupled = 0.0
    for name, idxs in GROUPS.items():
        s = sum(eps[i] for i in idxs)
        coupled += 0.5 * weights[name] * s * s
    return diag + coupled


def finite_difference_hessian(base_vec: list[float], weights: dict[str, float], step: float) -> list[list[float]]:
    dim = len(base_vec)
    h = [[0.0 for _ in range(dim)] for _ in range(dim)]
    zero = [0.0] * dim
    f0 = local_action(zero, base_vec, weights)
    for i in range(dim):
        ei = [0.0] * dim
        ei[i] = step
        f_plus = local_action(ei, base_vec, weights)
        ei[i] = -step
        f_minus = local_action(ei, base_vec, weights)
        h[i][i] = (f_plus - 2.0 * f0 + f_minus) / (step * step)
    for i in range(dim):
        for j in range(i + 1, dim):
            epp = [0.0] * dim; epm = [0.0] * dim; emp = [0.0] * dim; emm = [0.0] * dim
            epp[i] = step; epp[j] = step
            epm[i] = step; epm[j] = -step
            emp[i] = -step; emp[j] = step
            emm[i] = -step; emm[j] = -step
            value = (local_action(epp, base_vec, weights) - local_action(epm, base_vec, weights) - local_action(emp, base_vec, weights) + local_action(emm, base_vec, weights)) / (4.0 * step * step)
            h[i][j] = value
            h[j][i] = value
    return h


def matrix_sub(a: list[list[float]], b: list[list[float]]) -> list[list[float]]:
    return [[x - y for x, y in zip(ra, rb)] for ra, rb in zip(a, b)]


def frobenius(mat: list[list[float]]) -> float:
    return math.sqrt(sum(v * v for row in mat for v in row))


def row_norms(mat: list[list[float]]) -> list[dict[str, Any]]:
    rows = []
    for feature, row in zip(BASIS, mat):
        rows.append({"feature": feature, "row_norm": math.sqrt(sum(v * v for v in row))})
    return sorted(rows, key=lambda item: item["row_norm"], reverse=True)


def sector_weights(vec: list[float], bias: dict[str, float]) -> dict[str, float]:
    out = {}
    for name, idxs in GROUPS.items():
        mean_abs = sum(abs(vec[i]) for i in idxs) / len(idxs)
        out[name] = 1.0 + mean_abs + bias.get(name, 0.0)
    return out


def build_receipt() -> dict[str, Any]:
    prior = load_json(PRIOR_JSON)
    new = load_json(SELF_JSON)
    vec_prior = [float(prior["response_profile"][key]) for key in BASIS]
    vec_new = [float(new["response_profile"][key]) for key in BASIS]
    scales, norm_prior, norm_new = normalize_vectors(vec_prior, vec_new)

    bias_prior = {
        "projection_bundle": 0.0,
        "comparison_bundle": 1.0 - prior["response_profile"]["comparability"],
        "curvature_bundle": 1.0 - prior["response_profile"]["curvature"],
    }
    bias_new = {
        "projection_bundle": 0.0,
        "comparison_bundle": 1.0 - new["response_profile"]["comparability"],
        "curvature_bundle": 1.0 - new["response_profile"]["curvature"],
    }

    w_prior = sector_weights(norm_prior, bias_prior)
    w_new = sector_weights(norm_new, bias_new)
    h_prior = finite_difference_hessian(norm_prior, w_prior, STEP)
    h_new = finite_difference_hessian(norm_new, w_new, STEP)
    delta_h = matrix_sub(h_new, h_prior)

    return {
        "schema": "pie_readability_inter_audit_hessian_v0_1",
        "basis": BASIS,
        "step": STEP,
        "prior_vector": vec_prior,
        "new_vector": vec_new,
        "normalization_scales": scales,
        "prior_vector_normalized": norm_prior,
        "new_vector_normalized": norm_new,
        "weights_prior": w_prior,
        "weights_new": w_new,
        "H_prior": h_prior,
        "H_new": h_new,
        "Delta_H_new_minus_prior": delta_h,
        "frobenius_delta_h": frobenius(delta_h),
        "top_delta_h_rows": row_norms(delta_h)[:6],
        "interpretation": "positive curvature drift marks the sectors that become internally seated in the new package but remain only compatibly external in the prior-core audit",
    }


def render_md(receipt: dict[str, Any]) -> str:
    top = ",\\qquad ".join(f"{row['feature']}={row['row_norm']:.6f}" for row in receipt["top_delta_h_rows"])
    return "\n".join([
        "# READABILITY_INTER_AUDIT_HESSIAN_v0_1",
        "",
        r"\[",
        r"D_{\rm audit}^{(2)} = H_{\rm new} - H_{\rm prior}",
        r"\]",
        "",
        r"\[",
        rf"\|D_{{\rm audit}}^{{(2)}}\|_F = {receipt['frobenius_delta_h']:.6f}",
        r"\]",
        "",
        r"\[",
        rf"\mathcal F_{{\rm top}}^{{D_{{\rm audit}}^{{(2)}}}} = \{{{top}\}}",
        r"\]",
    ])


def main() -> None:
    load_module(PRIOR_TOOL, "run_readability_core_update_prior_audit_v0_1_boot_h").main()
    load_module(SELF_TOOL, "run_readability_core_update_self_audit_v0_1_boot_h").main()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    receipt = build_receipt()
    JSON_OUT.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    MD_OUT.write_text(render_md(receipt) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
