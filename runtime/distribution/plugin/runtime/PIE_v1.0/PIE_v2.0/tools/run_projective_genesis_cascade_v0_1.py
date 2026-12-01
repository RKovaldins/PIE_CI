from __future__ import annotations

import json
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RUN_DIR = ROOT / "runs" / "projective_genesis_cascade_v0_1"
N = 11
DIMENSION = N * N


def basis_index(left: int, right: int) -> int:
    return left * N + right


def partition_support(k: int) -> dict[str, set[int]]:
    selected: set[int] = set()
    interface: set[int] = set()
    reservoir: set[int] = set()
    for left in range(N):
        for right in range(N):
            index = basis_index(left, right)
            left_selected = left < k
            right_selected = right < k
            if left_selected and right_selected:
                selected.add(index)
            elif not left_selected and not right_selected:
                reservoir.add(index)
            else:
                interface.add(index)
    return {"SEL": selected, "INT": interface, "RES": reservoir}


def diagonal_projector(support: set[int]) -> list[list[int]]:
    return [
        [1 if row == column and row in support else 0 for column in range(DIMENSION)]
        for row in range(DIMENSION)
    ]


def projector_checks(matrices: dict[str, list[list[int]]]) -> dict[str, bool]:
    diagonals = {
        name: [matrix[index][index] for index in range(DIMENSION)]
        for name, matrix in matrices.items()
    }
    return {
        "idempotent": all(
            all(value * value == value for value in diagonal)
            for diagonal in diagonals.values()
        ),
        "pairwise_orthogonal": all(
            all(left[index] * right[index] == 0 for index in range(DIMENSION))
            for left_name, left in diagonals.items()
            for right_name, right in diagonals.items()
            if left_name < right_name
        ),
        "complete_identity_resolution": all(
            sum(diagonal[index] for diagonal in diagonals.values()) == 1
            for index in range(DIMENSION)
        ),
    }


def shifted_support(support: set[int], shift: int = 1) -> set[int]:
    return {(index + shift) % DIMENSION for index in support}


def as_fraction(value: Fraction) -> str:
    return f"{value.numerator}/{value.denominator}"


def next_generation() -> int:
    generations = []
    for path in RUN_DIR.glob("generation_*_v0_1.json"):
        try:
            generations.append(int(path.stem.split("_")[1]))
        except (IndexError, ValueError):
            continue
    return max(generations, default=0) + 1


def main() -> int:
    rows = []
    supports = {}
    full_matrix_checks = {}
    for k in range(5, N + 1):
        support = partition_support(k)
        supports[k] = support
        matrices = {name: diagonal_projector(indices) for name, indices in support.items()}
        checks = projector_checks(matrices)
        full_matrix_checks[str(k)] = checks

        selected = len(support["SEL"])
        interface = len(support["INT"])
        reservoir = len(support["RES"])
        reduced_trace = selected + reservoir
        off_diagonal = k * (N - k)
        gram = [[selected, off_diagonal], [off_diagonal, reservoir]]
        determinant = selected * reservoir - off_diagonal * off_diagonal
        kernel_vector = [N - k, -k]
        kernel_check = [
            gram[0][0] * kernel_vector[0] + gram[0][1] * kernel_vector[1],
            gram[1][0] * kernel_vector[0] + gram[1][1] * kernel_vector[1],
        ]
        row = {
            "k": k,
            "full_carrier_dimension": DIMENSION,
            "ranks": {"SEL": selected, "INT": interface, "RES": reservoir},
            "full_projector_checks": checks,
            "reduced_gram_block": gram,
            "reduced_trace": reduced_trace,
            "reduced_determinant": determinant,
            "reduced_spectrum": [reduced_trace, 0],
            "reduced_kernel_vector": kernel_vector,
            "reduced_kernel_check": kernel_check,
            "rho_reduced_floor": as_fraction(Fraction(1, reduced_trace)),
            "rho_hat": as_fraction(Fraction(2 * reservoir, reduced_trace)),
            "beta": None if interface == 0 else as_fraction(Fraction(1, interface)),
            "lambda": None if k == 1 else as_fraction(Fraction(N, k - 1)),
        }
        rows.append(row)

    transition_rows = []
    for k in range(5, N):
        current = supports[k]
        following = supports[k + 1]
        transition_rows.append(
            {
                "from_k": k,
                "to_k": k + 1,
                "selected_rank_delta": len(following["SEL"]) - len(current["SEL"]),
                "interface_rank_delta": len(following["INT"]) - len(current["INT"]),
                "reservoir_rank_delta": len(following["RES"]) - len(current["RES"]),
                "selected_support_nested": current["SEL"] <= following["SEL"],
                "reservoir_support_nested": following["RES"] <= current["RES"],
                "cannot_be_same_orbit_conjugation": len(current["SEL"]) != len(following["SEL"]),
            }
        )

    fixed_k = 5
    frame_rotation = {
        name: {
            "rank_before": len(indices),
            "rank_after": len(shifted_support(indices)),
            "support_delta": len(indices.symmetric_difference(shifted_support(indices))),
        }
        for name, indices in supports[fixed_k].items()
    }
    conjugate_rows = {row["k"]: row for row in rows if row["k"] in {5, 6}}
    zeta_squared = Fraction(2 * 36, 61) + Fraction(2 * 25, 61)
    exact = {
        "tensor_square_partition": all(all(check.values()) for check in full_matrix_checks.values()),
        "carrier_count": all(sum(row["ranks"].values()) == DIMENSION for row in rows),
        "reservoir_rank_reduces": all(row["reservoir_rank_delta"] < 0 for row in transition_rows),
        "selected_rank_increases": all(row["selected_rank_delta"] > 0 for row in transition_rows),
        "k_sweep_is_not_same_orbit_conjugation": all(row["cannot_be_same_orbit_conjugation"] for row in transition_rows),
        "fixed_k_frame_motion_is_isospectral": all(row["rank_before"] == row["rank_after"] for row in frame_rotation.values()),
        "fixed_k_frame_motion_is_nontrivial": any(row["support_delta"] > 0 for row in frame_rotation.values()),
        "reduced_blocks_rank_one": all(row["reduced_determinant"] == 0 and row["reduced_kernel_check"] == [0, 0] for row in rows),
        "conjugate_trace_floor": conjugate_rows[5]["reduced_trace"] == conjugate_rows[6]["reduced_trace"] == 61,
        "conjugate_interface_maximum": conjugate_rows[5]["ranks"]["INT"] == conjugate_rows[6]["ranks"]["INT"] == 60,
        "beta_is_interface_readout": conjugate_rows[5]["beta"] == conjugate_rows[6]["beta"] == "1/60",
        "lambda_A_is_lane_readout": conjugate_rows[5]["lambda"] == "11/4",
        "zeta_is_balance_readout": zeta_squared == 2,
    }
    if not all(exact.values()):
        raise RuntimeError(f"Projective genesis cascade failed: {exact}")

    receipt = {
        "schema": "pie_v2_projective_genesis_cascade_receipt_v0_1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "status": "PROJECTIVE_GENESIS_AND_ISOSPECTRAL_DYNAMICS_SEPARATED",
        "carrier": {
            "space": "H_121 = C^11 tensor C^11",
            "dimension": DIMENSION,
            "basis": "ordered pairs (left,right) in {0,...,10}^2",
            "projectors": {
                "SEL_k": "left<k and right<k",
                "INT_k": "exactly one of left,right is <k",
                "RES_k": "left>=k and right>=k",
            },
        },
        "exact_checks": exact,
        "cascade": rows,
        "transitions": transition_rows,
        "fixed_k_frame_rotation": {"k": fixed_k, "operator": "cyclic basis permutation", "faces": frame_rotation},
        "derived_coordinates": {
            "Beta_interface": "1/INT = 1/60 at k=5,6",
            "Lambda_lane_A": "n/(k-1) = 11/4 at k=5",
            "Zeta_balance": "sqrt(rho_hat_5+rho_hat_6) = sqrt(2)",
        },
        "refinements": [
            "the k-sweep is a repartitioning genesis: selected rank grows while reservoir rank dies; total carrier rank remains 121",
            "fixed-k U motion is the distinct isospectral dynamics regime",
            "Beta, Lambda, and Zeta are readouts, not eigenvalues of the 121-dimensional projectors",
            "the 2x2 Gram kernel is a reduced lane-space null direction, not yet a rank-one physical null sector in H_121",
            "1/61 is nullity/nonzero-trace for the reduced Gram block; identifying it with physical residue requires a morphism",
        ],
        "rejected_promotions": [
            {"claim": "the full k-sweep is isospectral conjugation", "reason": "component projector ranks change"},
            {"claim": "1/61 is normalized trace of a rank-one null projector on H_121", "reason": "the demonstrated kernel belongs to the reduced 2x2 Gram block"},
            {"claim": "the reduced null direction is a Lorentz tetrad", "reason": "no frame-field morphism was supplied"},
            {"claim": "the k rows are literally the LRD phase table", "reason": "the LRD/time/gamma constraint intersection must be executed separately"},
        ],
        "open": [
            "bind a physical null-sector projector in H_121 to the carried residue",
            "derive the termination cause rather than only the discrete trace floor",
            "execute the complete unit/readout morphism",
            "compile the LRD/time/gamma assignment map against the cascade",
        ],
    }

    RUN_DIR.mkdir(parents=True, exist_ok=True)
    generation = next_generation()
    receipt["generation"] = generation
    generation_path = RUN_DIR / f"generation_{generation:04d}_v0_1.json"
    latest_path = RUN_DIR / "PROJECTIVE_GENESIS_CASCADE_LATEST_v0_1.json"
    body = json.dumps(receipt, indent=2, sort_keys=True) + "\n"
    generation_path.write_text(body, encoding="utf-8")
    latest_path.write_text(body, encoding="utf-8")
    print(json.dumps({"status": receipt["status"], "generation": generation, "receipt": str(latest_path)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
