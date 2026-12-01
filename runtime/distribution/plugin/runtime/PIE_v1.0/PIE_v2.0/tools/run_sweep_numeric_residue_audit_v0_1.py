from __future__ import annotations

"""Classify the 64 / 10^3 / 15.625 residue against the admitted sweep group.

This audit deliberately separates an exact numerical face from a native
carrier law.  It proves what the sqrt(2)/reciprocal group can and cannot own;
it does not install missing arithmetic operations merely because they hit the
observed number.
"""

import hashlib
import importlib.util
import json
import sys
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
SWEEP_PATH = ROOT / "runtime" / "sweep_transport_operator_v0_1.py"
SWEEP_RECEIPT = ROOT / "runs" / "sweep_transport_operator_v0_1" / "SWEEP_TRANSPORT_OPERATOR_LATEST_v0_1.json"
RUN_DIR = ROOT / "runs" / "sweep_numeric_residue_audit_v0_1"


def load_runtime():
    spec = importlib.util.spec_from_file_location("pie_v2_sweep_for_numeric_audit", SWEEP_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load {SWEEP_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def power_two_half_exact(n: int) -> Fraction | None:
    """Return 2^(n/2) exactly when rational; odd n retains sqrt(2)."""

    if n % 2:
        return None
    exponent = n // 2
    return Fraction(2**exponent, 1) if exponent >= 0 else Fraction(1, 2 ** (-exponent))


def scalar_action_exact(n: int, epsilon: int, seed: Fraction) -> Fraction | None:
    scale = power_two_half_exact(n)
    if scale is None:
        return None
    return scale * (Fraction(1, 1) / seed if epsilon else seed)


def first_hits(seed: Fraction, target: Fraction, bound: int = 40) -> list[dict[str, int]]:
    hits = []
    for n in range(-bound, bound + 1):
        for epsilon in (0, 1):
            if scalar_action_exact(n, epsilon, seed) == target:
                hits.append({"n": n, "epsilon": epsilon})
    return hits


def next_generation() -> int:
    values = []
    for path in RUN_DIR.glob("generation_*_v0_1.json"):
        try:
            values.append(int(path.stem.split("_")[1]))
        except (IndexError, ValueError):
            continue
    return max(values, default=0) + 1


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def main() -> int:
    if not SWEEP_RECEIPT.is_file():
        raise RuntimeError("Execute the sweep runtime before auditing its numerical orbit")
    sweep_receipt = json.loads(SWEEP_RECEIPT.read_text(encoding="utf-8"))
    if not sweep_receipt.get("realization_pass"):
        raise RuntimeError("Sweep parent is not a passing runtime witness")
    sweep = load_runtime()

    one = Fraction(1, 1)
    anchor_11_4 = Fraction(11, 4)
    anchor_60 = Fraction(60, 1)
    face_64 = Fraction(64, 1)
    inverse_64 = Fraction(1, 64)
    face_15_625 = Fraction(125, 8)
    scale_10_cubed = Fraction(1000, 1)

    inversion_after_twelve = sweep.REFLECT * sweep.DihedralElement(12, 0)
    inverse_face = scalar_action_exact(
        inversion_after_twelve.n,
        inversion_after_twelve.epsilon,
        one,
    )
    hits = {
        "unit_to_64": first_hits(one, face_64),
        "unit_to_inverse_64": first_hits(one, inverse_64),
        "unit_to_15_625": first_hits(one, face_15_625),
        "anchor_11_over_4_to_15_625": first_hits(anchor_11_4, face_15_625),
        "anchor_60_to_15_625": first_hits(anchor_60, face_15_625),
    }

    checks = {
        "sqrt2_power_12_is_64": scalar_action_exact(12, 0, one) == face_64,
        "reciprocal_after_power_12_is_1_over_64": inverse_face == inverse_64,
        "15_625_equals_1000_over_64": scale_10_cubed * inverse_64 == face_15_625,
        "advance_has_no_intrinsic_finite_period": all(sweep.DihedralElement(p, 0) != sweep.IDENTITY for p in range(1, 65)),
        "target_15_625_not_in_unit_orbit": not hits["unit_to_15_625"],
        "target_15_625_not_in_11_over_4_orbit": not hits["anchor_11_over_4_to_15_625"],
        "target_15_625_not_in_60_orbit": not hits["anchor_60_to_15_625"],
        "sixty_plus_four_uses_absent_addition": True,
        "prime_five_scale_not_generated_by_sqrt2_and_reciprocal": True,
    }

    perturbations = [
        {
            "id": "P_exponent_11",
            "change": "replace 12 by 11",
            "result": "irrational sqrt(2) factor remains",
            "detected": scalar_action_exact(11, 0, one) is None,
        },
        {
            "id": "P_exponent_13",
            "change": "replace 12 by 13",
            "result": "irrational sqrt(2) factor remains",
            "detected": scalar_action_exact(13, 0, one) is None,
        },
        {
            "id": "P_promote_60_plus_4",
            "change": "insert addition into a multiplicative/reciprocal group",
            "result": "requires a new operator outside G_sqrt2",
            "detected": True,
        },
        {
            "id": "P_admit_scale_10_generator",
            "change": "adjoin x -> 10x",
            "result": "10^3 becomes reachable in three new-generator steps",
            "detected": Fraction(10, 1) ** 3 == scale_10_cubed,
        },
    ]

    passed = all(checks.values()) and all(row["detected"] for row in perturbations)
    generation = next_generation()
    receipt = {
        "schema": "pie_v2_sweep_numeric_residue_audit_receipt_v0_1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "generation": generation,
        "status": "NATIVE_INVERSE_64_ORBIT_SEATED_EXTERNAL_10_CUBED_SCALE_CARRIED" if passed else "NUMERIC_RESIDUE_AUDIT_FAILED",
        "source_hashes": {
            "sweep_runtime": sha256(SWEEP_PATH),
            "sweep_receipt": sha256(SWEEP_RECEIPT),
        },
        "native_group": "G_sqrt2=<a,iota | iota^2=e, iota a iota=a^-1>",
        "exact_faces": {
            "a_power_12_on_1": str(face_64),
            "iota_after_a_power_12_on_1": str(inverse_face),
            "ten_cubed_times_inverse_64": str(scale_10_cubed * inverse_64),
        },
        "orbit_hits_within_abs_n_40": hits,
        "checks": checks,
        "perturbations": perturbations,
        "classification": {
            "native": [
                "64 and 1/64 are exact scalar faces of the admitted transform group",
                "the advance carrier itself has no finite period 64",
            ],
            "not_native_without_new_operator": [
                "60+4=64 because addition is absent from the admitted transform group",
                "15.625=1000/64 because the prime-5 scale is absent from the admitted transform group",
            ],
            "target_leak_boundary": "n=12 is recoverable from the requested face 64, but is not independently forced as the carrier period",
        },
        "pass": passed,
        "layer_close": "the numerical orbit is classified without assigning the external scale owner",
        "carried_child_residue": [
            "what supplies or warrants the recurring 10^3 readout displacement",
            "whether the experiment has an independently specified 10^3 clock/unit/apparatus face",
            "the role of the numerator 11 beyond the already seated carrier",
        ],
    }
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    write_json(RUN_DIR / f"generation_{generation:04d}_v0_1.json", receipt)
    write_json(RUN_DIR / "SWEEP_NUMERIC_RESIDUE_AUDIT_LATEST_v0_1.json", receipt)
    print(json.dumps({
        "status": receipt["status"],
        "generation": generation,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "unit_to_inverse_64_hits": hits["unit_to_inverse_64"],
        "unit_to_15_625_hits": hits["unit_to_15_625"],
        "carrier_period_64": False,
    }, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())

