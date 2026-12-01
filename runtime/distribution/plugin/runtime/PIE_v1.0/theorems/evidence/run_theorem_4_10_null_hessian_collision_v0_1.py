from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[3]
THEOREM_ROOT = ROOT / "PIE_v1.0" / "theorems"
EVIDENCE_ROOT = THEOREM_ROOT / "evidence" / "theorem_4_10_null_hessian_collision_v0_1"

T4_PATH = THEOREM_ROOT / "THEOREM_4_NULL_APERTURE_AND_COMPOSITIONAL_RECOVERY_CORRECTION_v0_1.md"
T10_PATH = THEOREM_ROOT / "THEOREM_10_SECOND_ORDER_RECOVERY_OF_THE_GENERATIVE_LAW_v0_1.md"
T11_PATH = THEOREM_ROOT / "THEOREM_11_OVERARCHING_RECOVERABLE_FIXED_POINT_CLOSURE_v0_1.pdf"

JSON_OUT = EVIDENCE_ROOT / "THEOREM_4_10_NULL_OPERATOR_HESSIAN_COLLISION_v0_1.json"
MD_OUT = EVIDENCE_ROOT / "THEOREM_4_10_NULL_OPERATOR_HESSIAN_COLLISION_v0_1.md"

STEP = 0.125

BASIS_PATTERNS: dict[str, list[str]] = {
    "null_aperture": [r"\bnull\b", r"\baperture\b"],
    "readability_kernel": [r"\bread(?:ability|out)?\b", r"\bkernel\b"],
    "delete_boundary": [r"\bdelete(?:d|ion)?\b", r"\babsence\b", r"\bannihilat(?:e|ing|ion)\b"],
    "joint_composition": [r"\bjoint\b", r"\bcompositional?\b", r"\bcomposition\b", r"\bshared\b"],
    "higher_order": [r"\bhigher-order\b", r"\bsecond-order\b", r"\bhessian\b", r"\bcorrelation\b"],
    "residue_carry": [r"\bresidue\b", r"\bcarry\b", r"\bunresolved\b", r"\bghost\b"],
    "provenance_order": [r"\bprovenance\b", r"\bdescent\b", r"\border\b", r"\bledger\b", r"\bsuccessor\b", r"\bpredecessor\b"],
    "role_trace": [r"\brole\b", r"\bessential\b", r"\btrace map\b", r"\bdecomposition\b"],
    "law_recovery": [r"\bgenerative law\b", r"\brecovery law\b", r"\brecover(?:y|able|ed)\b"],
    "closure_fixed_point": [r"\bclosure\b", r"\bfixed-point\b", r"\bclosed\b", r"\bcontractive\b"],
}

SECTOR_MAP: dict[str, list[str]] = {
    "aperture": ["null_aperture", "readability_kernel", "delete_boundary"],
    "recovery": ["joint_composition", "higher_order", "residue_carry", "law_recovery"],
    "lineage": ["provenance_order", "role_trace", "closure_fixed_point"],
}


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def count_pattern(text: str, pattern: str) -> int:
    return len(re.findall(pattern, text, flags=re.IGNORECASE | re.MULTILINE))


def feature_counts(text: str) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for feature, patterns in BASIS_PATTERNS.items():
        counts = {pattern: count_pattern(text, pattern) for pattern in patterns}
        out[feature] = {
            "patterns": patterns,
            "pattern_counts": counts,
            "count": sum(counts.values()),
        }
    return out


def feature_vector(counts: dict[str, dict[str, Any]]) -> list[float]:
    return [math.log1p(float(counts[feature]["count"])) for feature in BASIS_PATTERNS]


def normalize_pair(a: list[float], b: list[float]) -> tuple[list[float], list[float], list[float]]:
    scales = [max(x, y, 1.0) for x, y in zip(a, b)]
    return scales, [x / s for x, s in zip(a, scales)], [y / s for y, s in zip(b, scales)]


def sector_indices() -> dict[str, list[int]]:
    basis = list(BASIS_PATTERNS)
    return {sector: [basis.index(feature) for feature in features] for sector, features in SECTOR_MAP.items()}


def sector_biases(raw_vec: list[float], indices: dict[str, list[int]]) -> dict[str, float]:
    out: dict[str, float] = {}
    for sector, idxs in indices.items():
        if not idxs:
            out[sector] = 0.0
            continue
        out[sector] = sum(raw_vec[i] for i in idxs) / len(idxs)
    return out


def sector_weights(vec: list[float], indices: dict[str, list[int]], biases: dict[str, float]) -> dict[str, float]:
    out: dict[str, float] = {}
    for sector, idxs in indices.items():
        mean_abs = (sum(abs(vec[i]) for i in idxs) / len(idxs)) if idxs else 0.0
        out[sector] = 1.0 + mean_abs + biases[sector]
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
            e = [0.0] * dim
            e[i] = step
            e[j] = step
            f_pp = local_action(e, base_vec, indices, weights)
            e[j] = -step
            f_pm = local_action(e, base_vec, indices, weights)
            e[i] = -step
            e[j] = step
            f_mp = local_action(e, base_vec, indices, weights)
            e[j] = -step
            f_mm = local_action(e, base_vec, indices, weights)
            value = (f_pp - f_pm - f_mp + f_mm) / (4.0 * step * step)
            hessian[i][j] = value
            hessian[j][i] = value
    return hessian


def matrix_sub(a: list[list[float]], b: list[list[float]]) -> list[list[float]]:
    return [[x - y for x, y in zip(ra, rb)] for ra, rb in zip(a, b)]


def frobenius(mat: list[list[float]]) -> float:
    return math.sqrt(sum(value * value for row in mat for value in row))


def row_norms(mat: list[list[float]]) -> list[dict[str, Any]]:
    rows = [{"feature": feature, "row_norm": math.sqrt(sum(value * value for value in row))} for feature, row in zip(BASIS_PATTERNS, mat)]
    return sorted(rows, key=lambda item: item["row_norm"], reverse=True)


def overlap(a: list[float], b: list[float]) -> dict[str, float]:
    basis = list(BASIS_PATTERNS)
    return {feature: min(x, y) for feature, x, y in zip(basis, a, b)}


def admission_read(vec4: list[float], vec10: list[float], overlaps: dict[str, float], text10: str) -> dict[str, Any]:
    basis = list(BASIS_PATTERNS)
    i = {name: basis.index(name) for name in basis}
    gates = {
        "theorem_4_has_null_kernel": vec4[i["null_aperture"]] > 0.35 and vec4[i["readability_kernel"]] > 0.35,
        "theorem_10_imports_higher_order_roles": vec10[i["higher_order"]] > 0.45 and vec10[i["role_trace"]] > 0.45,
        "shared_residue_face": overlaps["residue_carry"] > 0.40,
        "shared_joint_recovery_face": overlaps["joint_composition"] > 0.40,
        "shared_higher_order_face": overlaps["higher_order"] > 0.40,
        "theorem_10_explicitly_names_t4_role": bool(re.search(r"T_4\s*&\s*\\text\{description-blind ancestral recovery and null aperture\}", text10)),
    }
    admitted = all(gates.values())
    return {
        "admitted": admitted,
        "gates": gates,
        "reason": (
            "Theorem 4 blocks Hessian before shared readability, but Theorem 10 explicitly imports T4's null-aperture role and demands higher-order, residue-bearing, joint recovery traces; therefore nullity becomes the admission boundary, not the collision stopper."
            if admitted
            else "The null/readability boundary is not yet crossed strongly enough for an honest theorem-level Hessian admission."
        ),
    }


def direct_read(delta_rows: list[dict[str, Any]]) -> list[str]:
    return [row["feature"] for row in delta_rows[:4]]


def build_receipt() -> dict[str, Any]:
    text4 = read_text(T4_PATH)
    text10 = read_text(T10_PATH)
    counts4 = feature_counts(text4)
    counts10 = feature_counts(text10)
    raw4 = feature_vector(counts4)
    raw10 = feature_vector(counts10)
    scales, vec4, vec10 = normalize_pair(raw4, raw10)
    indices = sector_indices()
    bias4 = sector_biases(raw4, indices)
    bias10 = sector_biases(raw10, indices)
    weights4 = sector_weights(vec4, indices, bias4)
    weights10 = sector_weights(vec10, indices, bias10)
    h4 = finite_difference_hessian(vec4, indices, weights4, STEP)
    h10 = finite_difference_hessian(vec10, indices, weights10, STEP)
    delta = matrix_sub(h10, h4)
    overlaps = overlap(vec4, vec10)
    admission = admission_read(vec4, vec10, overlaps, text10)
    dominant = direct_read(row_norms(delta))
    verdict = (
        "ADMITTED_NULL_OPERATOR_TO_GENERATIVE_LAW_HESSIAN_COLLISION"
        if admission["admitted"]
        else "NULL_OPERATOR_BOUNDARY_STILL_BLOCKS_HESSIAN_ADMISSION"
    )
    return {
        "schema": "pie_theorem_hessian_collision_v0_1",
        "pair": {
            "a_id": "T4_null_aperture_and_compositional_recovery_correction",
            "a_path": str(T4_PATH),
            "b_id": "T10_second_order_recovery_of_the_generative_law",
            "b_path": str(T10_PATH),
            "closure_parent_reference": str(T11_PATH),
        },
        "same_same_basis": list(BASIS_PATTERNS),
        "sector_map": SECTOR_MAP,
        "raw_feature_counts": {
            "theorem_4": counts4,
            "theorem_10": counts10,
        },
        "raw_vectors": {
            "theorem_4": raw4,
            "theorem_10": raw10,
        },
        "normalization_scales": scales,
        "normalized_vectors": {
            "theorem_4": vec4,
            "theorem_10": vec10,
        },
        "sector_biases": {
            "theorem_4": bias4,
            "theorem_10": bias10,
        },
        "sector_weights": {
            "theorem_4": weights4,
            "theorem_10": weights10,
        },
        "shared_overlap": overlaps,
        "admission": admission,
        "step": STEP,
        "H_theorem_4": h4,
        "H_theorem_10": h10,
        "Delta_H_10_minus_4": delta,
        "delta_h_frobenius": frobenius(delta),
        "delta_row_norms": row_norms(delta),
        "dominant_collision_coordinates": dominant,
        "direct": {
            "verdict": verdict,
            "read": (
                "Theorem 4 contributes the null/readability boundary and the rule that locally null structure may survive into higher-order recovery; Theorem 10 contributes the second-order law-recovery frame that explicitly demands higher-order, residue-bearing, role-separating theorem traces."
            ),
            "collision_face": (
                "Nullity does not oppose second-order recovery; it shapes the admissible aperture through which second-order recovery must pass."
            ),
            "dominant_coordinates": dominant,
        },
        "intuitive": {
            "read": (
                "T4 says some structure can disappear from a local read without being gone. T10 says the big law is only recoverable from descendants if higher-order traces, residue, and role-composition survive. In Hessian language, T4 supplies the hidden-curvature permission slip and T10 supplies the recovery machine that uses it."
            )
        },
        "limits": {
            "not_a_pdf_parse_of_t11": True,
            "theorem_11_used_only_as_closure_parent_reference": True,
            "feature_space_is_text-derived_same_same_space_not_claimed_physical_ontology": True,
        },
    }


def render_md(receipt: dict[str, Any]) -> str:
    rows = "\n".join(
        f"- `{row['feature']}`: `{row['row_norm']:.6f}`"
        for row in receipt["delta_row_norms"][:6]
    )
    gates = "\n".join(
        f"- `{name}`: `{value}`"
        for name, value in receipt["admission"]["gates"].items()
    )
    dominant = ", ".join(f"`{name}`" for name in receipt["dominant_collision_coordinates"])
    return f"""# Theorem 4 / Theorem 10 Null-Operator Hessian Collision v0.1

## Verdict

- `{receipt['direct']['verdict']}`
- `Delta_H` Frobenius: `{receipt['delta_h_frobenius']:.6f}`

## Pair

- Theorem 4: `{receipt['pair']['a_path']}`
- Theorem 10: `{receipt['pair']['b_path']}`
- Theorem 11 parent reference: `{receipt['pair']['closure_parent_reference']}`

## Direct

- {receipt['direct']['read']}
- {receipt['direct']['collision_face']}
- Dominant collision coordinates: {dominant}

## Admission gates

{gates}

## Strongest delta rows

{rows}

## Honest limit

- This is a theorem same-same Hessian pass on a text-derived operative basis.
- It seats whether T4 and T10 collide lawfully in second order.
- It does **not** claim physical ontology from text counts alone.
"""


def main() -> None:
    EVIDENCE_ROOT.mkdir(parents=True, exist_ok=True)
    receipt = build_receipt()
    write_json(JSON_OUT, receipt)
    MD_OUT.write_text(render_md(receipt), encoding="utf-8")
    print(json.dumps({
        "verdict": receipt["direct"]["verdict"],
        "delta_h_frobenius": receipt["delta_h_frobenius"],
        "dominant_collision_coordinates": receipt["dominant_collision_coordinates"],
        "admitted": receipt["admission"]["admitted"],
        "json_out": str(JSON_OUT),
        "md_out": str(MD_OUT),
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
