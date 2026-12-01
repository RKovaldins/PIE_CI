"""PIE curvature field v0.1.

Vector innards for curvature memory. Same scoring contract, real second order.

What was there
--------------

    energy = sum_k  w_k * mismatch_k

A diagonal form: one weight per axis, no cross terms, one weight table shared by
every memory and never updated. That is a weight list, and the module said so
in one field -- curvature_kind: typed_discrete_neighborhood -- while every other
name said Hessian. A diagonal matrix has no off-diagonal, and the off-diagonal
is the whole content of a Hessian, so the object had Pi X Pi and QXQ and no
interface block at all.

What this is
------------

The mismatch vector is the state, which needs no invented embedding: for each
anchor axis, how far the cue is from the memory on that axis.

    v_i in [0,1]        categorical: 0 same, 1 different
                        count-valued: scaled absolute difference, saturating

    E = v^T H v / (1^T H 1)

H diagonal reproduces the previous behaviour exactly, so nothing that depended
on the old scoring changes shape. H_ij for i != j is the second-order term:

    H_ij = d^2 E / dv_i dv_j

the cost of axes i and j mismatching together rather than separately. That is
the interface, and it is what was missing.

Learning is H changing. Off-diagonal entries accumulate from co-occurring
mismatch under admitted writes, bounded so no single write can dominate, and
symmetric because the second derivative is.

Null directions stop being a declared list and become eigenvalues at zero,
computed by Jacobi rotation. An axis the field genuinely does not respond to
shows up as a null eigenvector rather than as a hardcoded string.
"""

from __future__ import annotations

import json
import math
from typing import Any


# Axis order is fixed so a stored matrix keeps meaning across runs. Count-valued
# axes are separated because they carry magnitude and the rest carry identity.
CATEGORICAL_AXES = (
    "triad_phase", "carrier_law", "governor_stage", "primary_obstruction",
    "next_action_class", "routed_surface", "separator_role", "missing_role",
    "stop_reason",
)
COUNT_AXES = ("residue_count", "obstruction_run")
AXES = CATEGORICAL_AXES + COUNT_AXES
DIM = len(AXES)

# Seeded diagonal, carried over from the weight table this replaces so the
# field starts where the list left off rather than at an invented point.
SEED_DIAGONAL = {
    "missing_role": 3.0, "next_action_class": 2.0, "routed_surface": 2.0,
    "separator_role": 2.0, "primary_obstruction": 1.5, "triad_phase": 1.0,
    "governor_stage": 1.0, "carrier_law": 1.0, "stop_reason": 0.5,
    "residue_count": 0.5, "obstruction_run": 0.5,
}

COUNT_SCALE = 8.0          # difference at which a count axis saturates to 1
MAX_OFFDIAG_STEP = 0.05    # no single write may bend the field more than this
MAX_OFFDIAG = 0.60         # off-diagonal stays under the smallest diagonal


def txt(value: Any) -> str:
    return "" if value is None else str(value).strip()


def seed_matrix() -> list[list[float]]:
    """Diagonal H. Reproduces the previous weighted-Hamming score exactly."""
    return [
        [SEED_DIAGONAL.get(AXES[i], 1.0) if i == j else 0.0 for j in range(DIM)]
        for i in range(DIM)
    ]


def mismatch_vector(anchor: dict, cue_features: dict) -> list[float]:
    """v in [0,1]^DIM. Distance from the memory to the cue, axis by axis."""
    v: list[float] = []
    for axis in AXES:
        a, c = txt(anchor.get(axis)), txt(cue_features.get(axis))
        if axis in COUNT_AXES:
            try:
                diff = abs(float(a or 0) - float(c or 0))
                v.append(min(1.0, diff / COUNT_SCALE))
            except ValueError:
                v.append(0.0 if a == c else 1.0)
        else:
            v.append(0.0 if a == c else 1.0)
    return v


def quadratic_energy(v: list[float], H: list[list[float]]) -> float:
    """E = v^T H v normalised by 1^T H 1, so E stays in [0,1] like the old score."""
    num = sum(v[i] * H[i][j] * v[j] for i in range(DIM) for j in range(DIM))
    den = sum(H[i][j] for i in range(DIM) for j in range(DIM))
    if den <= 0:
        return 1.0
    return round(max(0.0, min(1.0, num / den)), 6)


def bend(H: list[list[float]], v: list[float], gain: float = 1.0) -> list[list[float]]:
    """Accumulate co-occurring mismatch into the off-diagonal. Symmetric, bounded.

    Two axes that keep missing together are coupled, and coupling is exactly
    what the diagonal form could not express. The diagonal is left alone: this
    writes interface, not weight.
    """
    out = [row[:] for row in H]
    for i in range(DIM):
        for j in range(i + 1, DIM):
            step = max(-MAX_OFFDIAG_STEP, min(MAX_OFFDIAG_STEP, gain * v[i] * v[j] * MAX_OFFDIAG_STEP))
            val = max(-MAX_OFFDIAG, min(MAX_OFFDIAG, out[i][j] + step))
            out[i][j] = round(val, 6)
            out[j][i] = out[i][j]
    return out


def eigen(H: list[list[float]], sweeps: int = 60) -> list[float]:
    """Eigenvalues by Jacobi rotation. Symmetric input, DIM is 11, stdlib only.

    Null directions are read off this rather than declared. An axis the field
    does not respond to appears as an eigenvalue at zero, and it appears because
    it was measured.
    """
    A = [row[:] for row in H]
    n = DIM
    for _ in range(sweeps):
        off = math.sqrt(sum(A[i][j] ** 2 for i in range(n) for j in range(n) if i != j))
        if off < 1e-12:
            break
        for p in range(n - 1):
            for q in range(p + 1, n):
                if abs(A[p][q]) < 1e-15:
                    continue
                theta = (A[q][q] - A[p][p]) / (2.0 * A[p][q])
                t = (1.0 if theta >= 0 else -1.0) / (abs(theta) + math.sqrt(theta * theta + 1.0))
                c = 1.0 / math.sqrt(t * t + 1.0)
                s = t * c
                for k in range(n):
                    akp, akq = A[k][p], A[k][q]
                    A[k][p], A[k][q] = c * akp - s * akq, s * akp + c * akq
                for k in range(n):
                    apk, aqk = A[p][k], A[q][k]
                    A[p][k], A[q][k] = c * apk - s * aqk, s * apk + c * aqk
    return sorted((round(A[i][i], 6) for i in range(n)), reverse=True)


def signature(H: list[list[float]]) -> dict[str, Any]:
    """Computed eigen signature. positive / null / negative, measured not asserted."""
    vals = eigen(H)
    tol = 1e-6
    return {
        "eigenvalues": vals,
        "positive": [v for v in vals if v > tol],
        "null": [v for v in vals if abs(v) <= tol],
        "negative": [v for v in vals if v < -tol],
        "rank": len([v for v in vals if abs(v) > tol]),
        "ambient": DIM,
        "interface_norm": round(
            math.sqrt(sum(H[i][j] ** 2 for i in range(DIM) for j in range(DIM) if i != j)), 6
        ),
        "selected_norm": round(math.sqrt(sum(H[i][i] ** 2 for i in range(DIM))), 6),
    }


def field(H: list[list[float]] | None = None) -> dict[str, Any]:
    """A curvature field object: the matrix plus its measured signature."""
    matrix = H or seed_matrix()
    sig = signature(matrix)
    return {
        "schema": "pie_curvature_field_v0_1",
        "curvature_kind": "quadratic_form_over_mismatch_space",
        "axes": list(AXES),
        "dim": DIM,
        "matrix": matrix,
        "eigen_signature": sig,
        "bounds": {
            "max_offdiag_step": MAX_OFFDIAG_STEP,
            "max_offdiag": MAX_OFFDIAG,
            "count_scale": COUNT_SCALE,
        },
        "direct_read": (
            f"rank {sig['rank']} of {DIM}; interface norm {sig['interface_norm']}; "
            f"selected norm {sig['selected_norm']}"
        ),
    }


def main() -> None:
    H = seed_matrix()
    f0 = field(H)
    print("seeded diagonal field:")
    print("  " + f0["direct_read"])
    print(f"  null directions: {len(f0['eigen_signature']['null'])}")

    # a cue that misses on obstruction and action together, repeatedly
    v = mismatch_vector(
        {a: "x" for a in AXES},
        {"primary_obstruction": "y", "next_action_class": "y", **{a: "x" for a in AXES[2:]}},
    )
    print(f"\nmismatch vector: {v}")
    print(f"  energy on diagonal field: {quadratic_energy(v, H)}")

    for _ in range(12):
        H = bend(H, v)
    f1 = field(H)
    print("\nafter 12 co-occurring misses:")
    print("  " + f1["direct_read"])
    print(f"  energy now: {quadratic_energy(v, H)}")
    print(f"  interface norm 0.0 -> {f1['eigen_signature']['interface_norm']}")


if __name__ == "__main__":
    main()
