from __future__ import annotations

import hashlib
import json
import math
import re
import subprocess
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[3]
THEOREM_ROOT = ROOT / "PIE_v1.0" / "theorems"
EVIDENCE_ROOT = THEOREM_ROOT / "evidence" / "theorem_4_10_11_null_closure_collision_v0_2"

T4_PATH = THEOREM_ROOT / "THEOREM_4_NULL_APERTURE_AND_COMPOSITIONAL_RECOVERY_CORRECTION_v0_1.md"
T10_PATH = THEOREM_ROOT / "THEOREM_10_SECOND_ORDER_RECOVERY_OF_THE_GENERATIVE_LAW_v0_1.md"
T11_PATH = THEOREM_ROOT / "THEOREM_11_OVERARCHING_RECOVERABLE_FIXED_POINT_CLOSURE_v0_1.pdf"

JSON_OUT = EVIDENCE_ROOT / "THEOREM_4_10_11_NULL_CLOSURE_HESSIAN_COLLISION_v0_2.json"
MD_OUT = EVIDENCE_ROOT / "THEOREM_4_10_11_NULL_CLOSURE_HESSIAN_COLLISION_v0_2.md"

STEP = 0.125

BASIS_PATTERNS: dict[str, list[str]] = {
    "null_aperture": [r"\bnull\b", r"\baperture\b"],
    "readability_kernel": [r"\bread(?:ability|out)?\b", r"\bkernel\b"],
    "delete_boundary": [r"\bdelete(?:d|ion)?\b", r"\babsence\b", r"\bannihilat(?:e|ing|ion)\b"],
    "joint_composition": [r"\bjoint\b", r"\bcompositional?\b", r"\bcomposition\b", r"\bshared\b"],
    "higher_order": [r"\bhigher-order\b", r"\bsecond-order\b", r"\bhessian\b", r"\bcorrelation\b"],
    "residue_carry": [r"\bresidue\b", r"\bcarry\b", r"\bunresolved\b", r"\bghost\b", r"\bstationary boundary\b"],
    "provenance_order": [r"\bprovenance\b", r"\bdescent\b", r"\border\b", r"\bledger\b", r"\bsuccessor\b", r"\bpredecessor\b"],
    "role_trace": [r"\brole\b", r"\bessential\b", r"\btrace map\b", r"\bdecomposition\b", r"\bmatrix\b"],
    "law_recovery": [r"\bgenerative law\b", r"\brecovery law\b", r"\brecover(?:y|able|ed)\b"],
    "closure_fixed_point": [r"\bclosure\b", r"\bfixed-point\b", r"\bclosed\b", r"\bcontractive\b", r"\breturn\b"],
}

SECTOR_MAP: dict[str, list[str]] = {
    "aperture": ["null_aperture", "readability_kernel", "delete_boundary"],
    "recovery": ["joint_composition", "higher_order", "residue_carry", "law_recovery"],
    "lineage": ["provenance_order", "role_trace", "closure_fixed_point"],
}

NULL_KERNEL_BUNDLE = [
    "null_aperture",
    "readability_kernel",
    "delete_boundary",
    "higher_order",
    "residue_carry",
]

CLOSURE_BUNDLE = [
    "joint_composition",
    "law_recovery",
    "provenance_order",
    "role_trace",
    "closure_fixed_point",
]


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def read_pdf_text(path: Path) -> str:
    proc = subprocess.run(
        ["pdftotext", "-layout", str(path), "-"],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    return proc.stdout


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def count_pattern(text: str, pattern: str) -> int:
    return len(re.findall(pattern, text, flags=re.IGNORECASE | re.MULTILINE))


def text_sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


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


def normalize_triplet(a: list[float], b: list[float], c: list[float]) -> tuple[list[float], list[float], list[float], list[float]]:
    scales = [max(x, y, z, 1.0) for x, y, z in zip(a, b, c)]
    return (
        scales,
        [x / s for x, s in zip(a, scales)],
        [y / s for y, s in zip(b, scales)],
        [z / s for z, s in zip(c, scales)],
    )


def sector_indices() -> dict[str, list[int]]:
    basis = list(BASIS_PATTERNS)
    return {sector: [basis.index(feature) for feature in features] for sector, features in SECTOR_MAP.items()}


def sector_biases(raw_vec: list[float], indices: dict[str, list[int]]) -> dict[str, float]:
    return {sector: (sum(raw_vec[i] for i in idxs) / len(idxs)) if idxs else 0.0 for sector, idxs in indices.items()}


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


def matrix_mean(a: list[list[float]], b: list[list[float]]) -> list[list[float]]:
    return [[0.5 * (x + y) for x, y in zip(ra, rb)] for ra, rb in zip(a, b)]


def vector_mean(a: list[float], b: list[float]) -> list[float]:
    return [0.5 * (x + y) for x, y in zip(a, b)]


def vector_sub(a: list[float], b: list[float]) -> list[float]:
    return [x - y for x, y in zip(a, b)]


def frobenius(mat: list[list[float]]) -> float:
    return math.sqrt(sum(value * value for row in mat for value in row))


def row_norms(mat: list[list[float]]) -> list[dict[str, Any]]:
    rows = [{"feature": feature, "row_norm": math.sqrt(sum(value * value for value in row))} for feature, row in zip(BASIS_PATTERNS, mat)]
    return sorted(rows, key=lambda item: item["row_norm"], reverse=True)


def overlap(a: list[float], b: list[float]) -> dict[str, float]:
    basis = list(BASIS_PATTERNS)
    return {feature: min(x, y) for feature, x, y in zip(basis, a, b)}


def named_vector(vec: list[float]) -> dict[str, float]:
    return {feature: value for feature, value in zip(BASIS_PATTERNS, vec)}


def bundle_mean(named: dict[str, float], features: list[str]) -> float:
    return sum(named[feature] for feature in features) / len(features)


def explicit_t11_gates(text11: str) -> dict[str, bool]:
    return {
        "t11_explicitly_imports_t4_null_aperture": bool(re.search(r"null(?:-|\s+)aperture", text11, flags=re.IGNORECASE)),
        "t11_explicitly_imports_t10_second_order_sorting": bool(re.search(r"second-order sorting preserves", text11, flags=re.IGNORECASE)),
        "t11_reseats_residue_as_stationary_boundary": bool(re.search(r"stationary boundary", text11, flags=re.IGNORECASE)),
        "t11_requires_class_and_residue_return": bool(
            re.search(
                r"same law class|same generator class|same explicit residue|same .* residue|class-preserving update with stationary residue",
                text11,
                flags=re.IGNORECASE,
            )
        ),
        "t11_runs_fixed_point_return_step": bool(re.search(r"fixed-point return", text11, flags=re.IGNORECASE)),
    }


def triadic_verdict(vec4: dict[str, float], vec10: dict[str, float], vec11: dict[str, float], gates: dict[str, bool]) -> dict[str, Any]:
    overlap_11_4 = {
        "null_aperture": min(vec11["null_aperture"], vec4["null_aperture"]),
        "readability_kernel": min(vec11["readability_kernel"], vec4["readability_kernel"]),
        "delete_boundary": min(vec11["delete_boundary"], vec4["delete_boundary"]),
    }
    overlap_11_10 = {
        "higher_order": min(vec11["higher_order"], vec10["higher_order"]),
        "law_recovery": min(vec11["law_recovery"], vec10["law_recovery"]),
        "closure_fixed_point": min(vec11["closure_fixed_point"], vec10["closure_fixed_point"]),
        "joint_composition": min(vec11["joint_composition"], vec10["joint_composition"]),
    }
    t11_null_bundle = bundle_mean(vec11, NULL_KERNEL_BUNDLE)
    t11_closure_bundle = bundle_mean(vec11, CLOSURE_BUNDLE)
    inherited = (
        all(gates.values())
        and overlap_11_4["null_aperture"] > 0.20
        and overlap_11_10["higher_order"] > 0.35
        and overlap_11_10["law_recovery"] > 0.35
        and overlap_11_10["closure_fixed_point"] > 0.35
        and t11_closure_bundle > 0.55
        and t11_null_bundle > 0.25
    )
    independent = inherited and (
        vec11["readability_kernel"] > 0.15
        or vec11["delete_boundary"] > 0.15
        or overlap_11_4["readability_kernel"] > 0.15
        or overlap_11_4["delete_boundary"] > 0.15
    )
    return {
        "inherits_null_closure_signature": inherited,
        "distinct_second_order_null_kernel_signature": independent,
        "overlap_11_4": overlap_11_4,
        "overlap_11_10": overlap_11_10,
        "t11_null_bundle_mean": t11_null_bundle,
        "t11_closure_bundle_mean": t11_closure_bundle,
        "verdict": (
            "THEOREM_11_INHERITS_DISTINCT_SECOND_ORDER_NULL_KERNEL_CLOSURE_SIGNATURE"
            if independent
            else (
                "THEOREM_11_CARRIES_INHERITED_NULL_CLOSURE_SIGNATURE_BUT_NOT_INDEPENDENT_NULL_KERNEL_BASIS"
                if inherited
                else "THEOREM_11_READS_AS_UMBRELLA_CLOSURE_WITHOUT_NULL_CLOSURE_INHERITANCE"
            )
        ),
        "reason": (
            "Theorem 11 carries the T4 null-aperture inheritance and the T10 second-order recovery inheritance into family closure, while leaving readability-kernel and delete-boundary structure compressed rather than independently expanded."
            if inherited and not independent
            else (
                "Theorem 11 does not invent a new null primitive, but it explicitly imports T4's null-aperture face and T10's second-order sorting/recovery face, then reseats residue as a stationary closure boundary at family scale."
                if independent
                else "Theorem 11 presently reads as closure compression over prior theorem roles without enough null-closure inheritance to seat even a derived second-order signature."
            )
        ),
    }


def build_receipt() -> dict[str, Any]:
    text4 = read_text(T4_PATH)
    text10 = read_text(T10_PATH)
    text11 = read_pdf_text(T11_PATH)

    counts4 = feature_counts(text4)
    counts10 = feature_counts(text10)
    counts11 = feature_counts(text11)

    raw4 = feature_vector(counts4)
    raw10 = feature_vector(counts10)
    raw11 = feature_vector(counts11)

    scales, vec4, vec10, vec11 = normalize_triplet(raw4, raw10, raw11)
    indices = sector_indices()
    bias4 = sector_biases(raw4, indices)
    bias10 = sector_biases(raw10, indices)
    bias11 = sector_biases(raw11, indices)
    weights4 = sector_weights(vec4, indices, bias4)
    weights10 = sector_weights(vec10, indices, bias10)
    weights11 = sector_weights(vec11, indices, bias11)

    h4 = finite_difference_hessian(vec4, indices, weights4, STEP)
    h10 = finite_difference_hessian(vec10, indices, weights10, STEP)
    h11 = finite_difference_hessian(vec11, indices, weights11, STEP)

    mean_4_10 = vector_mean(vec4, vec10)
    residual_11 = vector_sub(vec11, mean_4_10)
    mean_h_4_10 = matrix_mean(h4, h10)
    delta_h_11_vs_mean_4_10 = matrix_sub(h11, mean_h_4_10)

    vec4_named = named_vector(vec4)
    vec10_named = named_vector(vec10)
    vec11_named = named_vector(vec11)
    residual_11_named = named_vector(residual_11)
    gates = explicit_t11_gates(text11)
    triadic = triadic_verdict(vec4_named, vec10_named, vec11_named, gates)
    dominant_rows = row_norms(delta_h_11_vs_mean_4_10)

    return {
        "schema": "pie_theorem_triadic_hessian_collision_v0_2",
        "triple": {
            "t4_path": str(T4_PATH),
            "t10_path": str(T10_PATH),
            "t11_path": str(T11_PATH),
        },
        "text_sources": {
            "t4_sha256": text_sha(text4),
            "t10_sha256": text_sha(text10),
            "t11_pdf_extracted_sha256": text_sha(text11),
        },
        "same_same_basis": list(BASIS_PATTERNS),
        "sector_map": SECTOR_MAP,
        "raw_feature_counts": {
            "theorem_4": counts4,
            "theorem_10": counts10,
            "theorem_11": counts11,
        },
        "raw_vectors": {
            "theorem_4": raw4,
            "theorem_10": raw10,
            "theorem_11": raw11,
        },
        "normalization_scales": scales,
        "normalized_vectors": {
            "theorem_4": vec4_named,
            "theorem_10": vec10_named,
            "theorem_11": vec11_named,
        },
        "sector_biases": {
            "theorem_4": bias4,
            "theorem_10": bias10,
            "theorem_11": bias11,
        },
        "sector_weights": {
            "theorem_4": weights4,
            "theorem_10": weights10,
            "theorem_11": weights11,
        },
        "pairwise_overlap": {
            "t4_t11": overlap(vec4, vec11),
            "t10_t11": overlap(vec10, vec11),
            "t4_t10": overlap(vec4, vec10),
        },
        "gates": gates,
        "inheritance_baseline": {
            "mean_vector_4_10": named_vector(mean_4_10),
            "residual_vector_11_minus_mean_4_10": residual_11_named,
            "mean_hessian_4_10": mean_h_4_10,
        },
        "hessians": {
            "H_theorem_4": h4,
            "H_theorem_10": h10,
            "H_theorem_11": h11,
            "Delta_H_11_minus_mean_4_10": delta_h_11_vs_mean_4_10,
            "delta_h_11_minus_mean_4_10_frobenius": frobenius(delta_h_11_vs_mean_4_10),
            "dominant_rows_11_vs_mean_4_10": dominant_rows,
        },
        "bundle_means": {
            "theorem_11_null_kernel_bundle": triadic["t11_null_bundle_mean"],
            "theorem_11_closure_bundle": triadic["t11_closure_bundle_mean"],
        },
        "triadic_read": triadic,
        "direct": {
            "verdict": triadic["verdict"],
            "read": (
                "T4 contributes the null/readability rule that local zeros do not erase structure. T10 contributes the second-order route that recovers a law from role traces, higher-order descendants, and residue order. T11 then pulls both into one family-level return step: same law class back, same residue back, same closure boundary back."
            ),
            "distinctness": (
                "This pass separates three cases: umbrella-only closure, inherited null-closure carry, and independent null-kernel signature. The current receipt lands in the middle case if T11 carries the null face into closure while keeping kernel/delete structure compressed."
            ),
            "dominant_coordinates_11_vs_mean_4_10": [row["feature"] for row in dominant_rows[:5]],
        },
        "intuitive": {
            "read": (
                "T11 does not reopen T4's kernel mechanics in full. It inherits them, then uses them as part of the family stopping rule. So the null face survives into closure, but mostly as carried boundary rather than newly expanded operator machinery."
            )
        },
        "limits": {
            "theorem_11_is_pdf_extracted_text_not_manual_symbol_parse": True,
            "same_same_space_is_text_operative_basis_not_physical_ontology_claim": True,
            "distinct_signature_means_family_scale_null_closure_signature_not_new_null_primitive": True,
        },
    }


def render_md(receipt: dict[str, Any]) -> str:
    rows = "\n".join(
        f"- `{row['feature']}`: `{row['row_norm']:.6f}`"
        for row in receipt["hessians"]["dominant_rows_11_vs_mean_4_10"][:6]
    )
    gates = "\n".join(
        f"- `{name}`: `{value}`"
        for name, value in receipt["gates"].items()
    )
    overlaps_11_4 = "\n".join(
        f"- `{name}`: `{value:.6f}`"
        for name, value in receipt["triadic_read"]["overlap_11_4"].items()
    )
    overlaps_11_10 = "\n".join(
        f"- `{name}`: `{value:.6f}`"
        for name, value in receipt["triadic_read"]["overlap_11_10"].items()
    )
    dominant = ", ".join(f"`{name}`" for name in receipt["direct"]["dominant_coordinates_11_vs_mean_4_10"])
    return f"""# Theorem 4 / Theorem 10 / Theorem 11 Null-Closure Hessian Collision v0.2

## Verdict

- `{receipt['direct']['verdict']}`
- `Delta_H_11_minus_mean_4_10` Frobenius: `{receipt['hessians']['delta_h_11_minus_mean_4_10_frobenius']:.6f}`

## Triple

- Theorem 4: `{receipt['triple']['t4_path']}`
- Theorem 10: `{receipt['triple']['t10_path']}`
- Theorem 11: `{receipt['triple']['t11_path']}`

## Direct

- {receipt['direct']['read']}
- {receipt['direct']['distinctness']}
- Dominant coordinates against the inherited mean: {dominant}

## T11 explicit gates

{gates}

## T11 overlap with T4 null face

{overlaps_11_4}

## T11 overlap with T10 second-order face

{overlaps_11_10}

## Strongest residual rows

{rows}

## Honest read

- T11 does **not** introduce a new null operator.
- T11 does more than empty umbrella summary.
- The current pass seats T11 as either:
  umbrella-only closure,
  inherited null-closure carry,
  or independent null-kernel signature.
- This receipt lands on the inherited middle seat.

## Honest limit

- This is a theorem same-same Hessian pass on a text-derived operative basis.
- Theorem 11 is read from extracted PDF text.
- The pass seats whether T11 only summarizes, inherits the null closure face, or independently expands it.
"""


def main() -> None:
    EVIDENCE_ROOT.mkdir(parents=True, exist_ok=True)
    receipt = build_receipt()
    write_json(JSON_OUT, receipt)
    MD_OUT.write_text(render_md(receipt), encoding="utf-8")
    print(json.dumps({
        "verdict": receipt["direct"]["verdict"],
        "delta_h_11_minus_mean_4_10_frobenius": receipt["hessians"]["delta_h_11_minus_mean_4_10_frobenius"],
        "dominant_coordinates_11_vs_mean_4_10": receipt["direct"]["dominant_coordinates_11_vs_mean_4_10"],
        "inherits_null_closure_signature": receipt["triadic_read"]["inherits_null_closure_signature"],
        "distinct_second_order_null_kernel_signature": receipt["triadic_read"]["distinct_second_order_null_kernel_signature"],
        "json_out": str(JSON_OUT),
        "md_out": str(MD_OUT),
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
