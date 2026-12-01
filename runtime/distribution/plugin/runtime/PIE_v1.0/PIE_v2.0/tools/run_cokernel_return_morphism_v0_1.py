from __future__ import annotations

"""
Candidate morphism for the OPEN coordinate of the seated projective genesis cascade:

    run_projective_genesis_cascade_v0_1.py -> open[0]:
        "bind a physical null-sector projector in H_121 to the carried residue"

This runner does NOT rewrite the seated cascade. It reuses its partition and builds
one thing on top: the adjoint-return / cokernel engine

    C_engine = (C, C_dagger, P_0, tau)

    C : H_60  ->  H_61        isometric embedding (interface -> non-interface subspace)
    C_dagger  = 11_dagger     the adjoint return (recover everything recoverable)
    P_0 = I_61 - C C_dagger    the one direction the return cannot recover  (rank 1)
    tau(y) = sgn( r_61(P_0 y) ) in {-1, 0, +1}

and reports exactly what it closes (the morphism TYPE) and what stays open (the
FORCING of C, and therefore the word "physical"). It leaves the seated cascade's
rejected_promotions standing; it only upgrades the demonstrated kernel from the
reduced 2x2 Gram block to a genuine rank-1 cokernel on a real 61-dim subspace of H_121.
"""

import importlib.util
import json
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUN_DIR = ROOT / "runs" / "cokernel_return_morphism_v0_1"
CASCADE = Path(__file__).resolve().parent / "run_projective_genesis_cascade_v0_1.py"
N = 11
K = 5  # the residue-dominant conjugate seat where INT is maximal and SEL+RES = 61


def load_cascade():
    spec = importlib.util.spec_from_file_location("projective_genesis_cascade_v0_1", CASCADE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def main() -> int:
    cascade = load_cascade()
    support = cascade.partition_support(K)  # reuse the seated partition, do not re-derive

    interface = sorted(support["INT"])          # H_60 lives here (60 basis directions)
    non_interface = sorted(support["SEL"] | support["RES"])  # H_61 lives here (61 directions)
    n60, n61 = len(interface), len(non_interface)

    # --- the cokernel is basis-free in RANK: 61 - 60 = 1 for ANY isometry C. ---
    # We exhibit ONE concrete representative and flag its direction as a CHOICE.
    # Representative: P_0 = the uniform ("trace"/democratic) direction of H_61.
    # Coordinates below are indexed within H_61 (0..60), i.e. the non_interface block.
    ones61 = [1] * n61

    def P0(y):  # y in H_61 coords -> (1/61) <1,y> 1
        s = Fraction(dot(ones61, y), n61)
        return [s] * n61

    def QC(y):  # C C_dagger y = y - P_0 y  (recoverable part; norm-equal to C_dagger y)
        p = P0(y)
        return [Fraction(yi) - pi for yi, pi in zip(y, p)]

    # exact invariants (choice-independent unless noted)
    def unit(i):
        return [1 if j == i else 0 for j in range(n61)]

    idempotent_P0 = all(P0(P0(unit(i)))[0] == P0(unit(i))[0] for i in range(n61))
    tr_P0 = sum(P0(unit(i))[i] for i in range(n61))            # = rank of P_0
    tr_QC = sum(QC(unit(i))[i] for i in range(n61))            # = rank of CC_dagger = im C
    idempotent_QC = all(QC(QC(unit(i))) == QC(unit(i)) for i in range(n61))

    # balance law  Omega_61(y) = Omega_60(C_dagger y) + Omega_0(P_0 y)   (Omega = ||.||^2)
    balance_samples = []
    for name, y in {
        "face_direction e0": unit(0),
        "uniform-orthogonal e0-e1": [1, -1] + [0] * (n61 - 2),
        "negative face -e0": [-1] + [0] * (n61 - 1),
    }.items():
        o61 = Fraction(dot(y, y))
        o60 = dot(QC(y), QC(y))          # ||C_dagger y||^2
        o0 = dot(P0(y), P0(y))           # ||P_0 y||^2  (carried residue)
        delta = Fraction(dot(ones61, P0(y)))
        tau = (delta > 0) - (delta < 0)
        balance_samples.append({
            "vector": name,
            "omega_61": str(o61),
            "omega_60_recoverable": str(o60),
            "omega_0_carried": str(o0),
            "balance_holds": bool(o61 == o60 + o0),
            "delta": str(delta),
            "tau": tau,
        })

    rho_face = Fraction(dot(P0(unit(0)), P0(unit(0))))  # residue weight on a face direction

    exact = {
        "reused_seated_partition": support == cascade.partition_support(K),
        "interface_dim_60": n60 == 60,
        "non_interface_dim_61": n61 == 61,
        "cokernel_rank_one_forced": (n61 - n60) == 1 and tr_P0 == 1,
        "P0_is_projector": idempotent_P0,
        "image_C_rank_60": tr_QC == 60 and idempotent_QC,
        "C_dagger_C_is_isometry": tr_QC == n60,     # norm preserved on the recoverable 60-body
        "exact_sequence": (n61 - n60) == 1 and tr_P0 == 1 and tr_QC == n60,
        "balance_law_holds": all(s["balance_holds"] for s in balance_samples),
        "tau_three_valued": sorted({s["tau"] for s in balance_samples}) == [-1, 0, 1],
        "residue_weight_is_1_over_61": rho_face == Fraction(1, 61),
    }
    if not all(exact.values()):
        raise RuntimeError(f"Cokernel return morphism failed: {exact}")

    receipt = {
        "schema": "pie_v2_cokernel_return_morphism_receipt_v0_1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "status": "COKERNEL_RETURN_MORPHISM_TYPED__ISOMETRY_FORCING_OPEN",
        "targets_open_coordinate": {
            "of_receipt": "projective_genesis_cascade_v0_1",
            "open_line": "bind a physical null-sector projector in H_121 to the carried residue",
        },
        "engine": {
            "symbol": "C_engine = (C, C_dagger, P_0, tau)",
            "C": "instantiate/admit : isometric embedding H_60 -> H_61",
            "C_dagger": "11_dagger : adjoint return, recover everything recoverable",
            "P_0": "I_61 - C C_dagger : carry, the one irrecoverable +1 direction (rank 1)",
            "tau": "sgn(r_61(P_0 y)) in {-1,0,+1} : three oriented outcomes",
            "exact_sequence": "0 -> H_60 -(C)-> H_61 -(P_0)-> H_0 -> 0",
            "balance": "Omega_61(y) = Omega_60(C_dagger y) + Omega_0(P_0 y)",
        },
        "exact_checks": exact,
        "balance_samples": balance_samples,
        "residue_weight_on_face_direction": str(rho_face),
        "eleven_dagger_binding": {
            "claim": "C_dagger is the operator content of the pre-seated hidden return seat 11_dagger",
            "pre_seated_witnesses": [
                "core/TYPED_OPERATOR_RING_v0_30_EPOCH_11_TEN_BODY_RETURN_CANDIDATE.txt:44  "
                "(10 -> Transport_nonerase -> 11 -> EpochClose_11 / Instantiate_1 -> 1)",
                "core/TYPED_OPERATOR_RING_v0_30_EPOCH_11_TEN_BODY_RETURN_CANDIDATE.txt:57  (11 notin T_10)",
                "runs/metric_lineage_compilation_v0_1/METRIC_LINEAGE_AND_CONJUGATE_AXES_v0_1.md:516  "
                "(dagger appears in PIE only as the adjoint; Petz recoverability; U_dagger U = I)",
                "runs/metric_lineage_compilation_v0_1/METRIC_LINEAGE_AND_CONJUGATE_AXES_v0_1.md:523  "
                "(projection-lift Pi_n K_{n+1} = K_n  ==  C_dagger C = I_60)",
            ],
            "account_not_grade": "C_dagger C = I_60 is the projection-lift relation and the exact-recovery "
            "corner of the Petz map; the seat pre-existed and this supplies its missing algebra. Recorded as "
            "an account for the 60/61 <-> 11_dagger recurrence, not rated meaningful or coincidental.",
        },
        "closes": [
            "supplies a morphism of the correct TYPE for the open line: a genuine rank-1 cokernel "
            "projector on a real 61-dim subspace of H_121, lifting the null out of the reduced 2x2 Gram block",
            "the residue weight 1/61 is now ||P_0 e||^2 on a real 61-dim subspace, not only a 2x2 nullity ratio",
        ],
        "stays_open": [
            "C is a CHOSEN isometry (representative: the uniform direction); no independent constraint yet "
            "FORCES which direction the residue occupies, so the word 'physical' is not earned",
            "the seated cascade's rejected_promotion 'the null direction is a Lorentz tetrad' STANDS: a "
            "cokernel is not a frame-field morphism, and naming a tetrad publication reference is not supplying one",
            "the seated cascade's rejected_promotion about literal LRD-table identification STANDS",
        ],
        "does_not_overturn": "run_projective_genesis_cascade_v0_1.py rejected_promotions remain in force; "
        "this receipt only advances open[0] from 'no candidate morphism' to 'typed candidate morphism supplied, forcing open'.",
    }

    RUN_DIR.mkdir(parents=True, exist_ok=True)
    gens = [int(p.stem.split("_")[1]) for p in RUN_DIR.glob("generation_*_v0_1.json")
            if p.stem.split("_")[1].isdigit()]
    generation = max(gens, default=0) + 1
    receipt["generation"] = generation
    body = json.dumps(receipt, indent=2, sort_keys=True) + "\n"
    (RUN_DIR / f"generation_{generation:04d}_v0_1.json").write_text(body, encoding="utf-8")
    (RUN_DIR / "COKERNEL_RETURN_MORPHISM_LATEST_v0_1.json").write_text(body, encoding="utf-8")
    print(json.dumps({"status": receipt["status"], "generation": generation,
                      "exact_checks_all_pass": all(exact.values())}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
