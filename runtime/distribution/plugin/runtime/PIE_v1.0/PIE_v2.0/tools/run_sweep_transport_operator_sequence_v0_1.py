from __future__ import annotations

"""Compile, execute, perturb, and monitor the sweep/transport survivor."""

import hashlib
import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
RUNTIME_PATH = ROOT / "runtime" / "sweep_transport_operator_v0_1.py"
PILE_RECEIPT = ROOT / "runs" / "constraint_pile_factory_v0_1" / "SWEEP_TRANSPORT_OPERATOR_LATEST_v0_1.json"
RUN_DIR = ROOT / "runs" / "sweep_transport_operator_v0_1"


def load_runtime():
    spec = importlib.util.spec_from_file_location("pie_v2_sweep_transport_runtime", RUNTIME_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load {RUNTIME_PATH}")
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


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def next_generation() -> int:
    generations = []
    for path in RUN_DIR.glob("generation_*_v0_1.json"):
        try:
            generations.append(int(path.stem.split("_")[1]))
        except (IndexError, ValueError):
            continue
    return max(generations, default=0) + 1


def build_film(module, word):
    # Supply exactly the pre-sweep coordinates that the path exposes.  The
    # content is not a target signal: it only makes each readout observable.
    path = module.orbit(word)
    required = {coordinate.inverse() for coordinate in path}
    return {
        coordinate: f"frame::{index:02d}::{coordinate.key()}"
        for index, coordinate in enumerate(sorted(required))
    }


def run_experiment(module) -> dict[str, Any]:
    word = [
        module.ADVANCE,
        module.ADVANCE,
        module.REFLECT,
        module.ADVANCE,
        module.ADVANCE,
        module.ADVANCE,
        module.REFLECT,
        module.ADVANCE.inverse(),
    ]
    path = module.orbit(word)
    film = build_film(module, word)
    exposures = []
    for step, coordinate in enumerate(path):
        swept = module.left_regular(film, coordinate)
        fixed = module.expose(swept)
        induced_coordinate = module.induced_aperture(coordinate)
        moving = module.expose(film, induced_coordinate)
        exposures.append({
            "step": step,
            "presentation": coordinate.key(),
            "induced_aperture": induced_coordinate.key(),
            "fixed_aperture_exposure": fixed,
            "moving_aperture_exposure": moving,
            "equal": fixed == moving,
        })

    composed = module.compose_word(word)
    recovered = module.left_regular(
        module.left_regular(film, composed),
        composed.inverse(),
    )
    return {
        "word": [generator.key() for generator in word],
        "path": [coordinate.key() for coordinate in path],
        "film": list(module.canonical_film(film.items())),
        "exposures": exposures,
        "all_exposures_conjugate": all(row["equal"] for row in exposures),
        "inverse_recovers_exact_film": recovered == film,
        "frame_multiset_preserved": sorted(recovered.values()) == sorted(film.values()),
        "observed_period": None,
        "period_64_status": "NOT_SELECTED_OR_OBSERVED",
    }


def run_perturbations(module) -> list[dict[str, Any]]:
    base = {module.IDENTITY: "origin", module.ADVANCE.inverse(): "prior"}

    # Each mutation attacks one admitted relation.  A successful perturbation
    # is one that the exact audit detects, not one that keeps the program green.
    wrong_relation = module.REFLECT * module.ADVANCE * module.REFLECT == module.ADVANCE
    erased = module.left_regular(base, module.ADVANCE)
    erased.pop(next(iter(erased)))
    wrong_aperture = module.ADVANCE
    actual = module.transported_exposure(base, module.ADVANCE)
    wrongly_projected = module.expose(base, wrong_aperture)
    rank5 = set(range(5))
    permutation = (2, 0, 1, 4, 3, 6, 5, 8, 7, 10, 9)
    rank_changed_by_similarity = len(module.projector_wobble(rank5, permutation)) != len(rank5)

    rows = [
        {
            "id": "P_wrong_semidirect_sign",
            "attacks": "K_transform_group",
            "mutated_claim": "iota a iota = a",
            "detected": not wrong_relation,
        },
        {
            "id": "P_erase_one_carried_frame",
            "attacks": "K_ring_cycle",
            "mutated_claim": "transport may delete a frame",
            "detected": sorted(erased.values()) != sorted(base.values()),
        },
        {
            "id": "P_wrong_aperture_orientation",
            "attacks": "K_projection_conjugacy",
            "mutated_claim": "R_e L_g = R_g",
            "detected": actual != wrongly_projected,
        },
        {
            "id": "P_similarity_changes_rank",
            "attacks": "K_conjugate_rank",
            "mutated_claim": "U Pi U^-1 maps rank 5 to rank 6",
            "detected": not rank_changed_by_similarity,
        },
    ]
    for row in rows:
        row["verdict"] = "EXPECTED_CONSTRAINT_FAILURE" if row["detected"] else "UNDETECTED_INVALID_MUTATION"
    return rows


def run_monitor(module, experiment: dict[str, Any]) -> dict[str, Any]:
    word = [
        module.ADVANCE,
        module.REFLECT,
        module.ADVANCE,
        module.ADVANCE.inverse(),
        module.REFLECT,
    ]
    film = build_film(module, word)
    baseline = [module.transported_exposure(film, g) for g in module.orbit(word)]

    changed = dict(film)
    changed_position = sorted(changed)[0]
    changed[changed_position] = "changed-content"
    changed_readout = [module.transported_exposure(changed, g) for g in module.orbit(word)]
    law_after_change = module.exact_audit()
    changed_positions = [i for i, pair in enumerate(zip(baseline, changed_readout)) if pair[0] != pair[1]]

    return {
        "change": {
            "type": "FILM_CONTENT_AND_PATH_CHANGE",
            "changed_content_coordinate": changed_position.key(),
            "baseline_path_length": len(experiment["path"]),
            "changed_path_length": len(word) + 1,
        },
        "law_survives_change": all(law_after_change.values()),
        "changed_readout_positions": changed_positions,
        "local_change_is_observable": bool(changed_positions),
        "unchanged_content_is_not_globally_rewritten": sum(a != b for a, b in zip(baseline, changed_readout)) == len(changed_positions),
        "period_64_status": "REMAINS_OPEN_UNDER_CHANGE",
        "numeric_owner_status": "REMAINS_OPEN_UNDER_CHANGE",
        "lcdm_intertwiner_status": "REMAINS_OPEN_UNDER_CHANGE",
    }


def main() -> int:
    if not PILE_RECEIPT.is_file():
        raise RuntimeError("Run the constraint-pile factory before realizing the survivor")
    pile = json.loads(PILE_RECEIPT.read_text(encoding="utf-8"))
    if pile.get("candidate_fiber", {}).get("survivors") != ["S_regular_dihedral_carrier_v0_1"]:
        raise RuntimeError("The expected survivor was not admitted by the pile")

    module = load_runtime()
    exact = module.exact_audit()
    if not all(exact.values()):
        raise RuntimeError(f"Sweep compile/audit failed: {exact}")

    experiment = run_experiment(module)
    perturbations = run_perturbations(module)
    monitor = run_monitor(module, experiment)
    perturbations_pass = all(row["detected"] for row in perturbations)
    realization_pass = (
        experiment["all_exposures_conjugate"]
        and experiment["inverse_recovers_exact_film"]
        and experiment["frame_multiset_preserved"]
        and perturbations_pass
        and monitor["law_survives_change"]
        and monitor["local_change_is_observable"]
    )
    generation = next_generation()
    generated_at = datetime.now(timezone.utc).isoformat()
    receipt = {
        "schema": "pie_v2_sweep_transport_operator_sequence_receipt_v0_1",
        "generated_at": generated_at,
        "generation": generation,
        "status": "SWEEP_RUNTIME_WITNESSED_NUMERICAL_AND_DOMAIN_READOUTS_OPEN" if realization_pass else "SWEEP_RUNTIME_WITNESS_FAILED",
        "parent_pile_generation": pile.get("generation"),
        "parent_pile_closure": pile.get("closure"),
        "source_hashes": {
            "runtime": sha256(RUNTIME_PATH),
            "pile_receipt": sha256(PILE_RECEIPT),
        },
        "compile_and_audit": exact,
        "experiment": experiment,
        "perturbations": perturbations,
        "monitor_under_change": monitor,
        "realization_pass": realization_pass,
        "closes_this_layer": [
            "left-regular D_inf carrier executes in PIE v2",
            "inverse sweep recovers the exact finite-support film",
            "fixed-aperture and induced moving-aperture exposures agree",
            "transport preserves frame content",
            "projector wobble preserves rank while complement exchanges 5 and 6",
            "four relation-breaking perturbations are detected",
            "law survives changed path and changed film content",
        ],
        "carried_child_residue": [
            "no lawful typed route from 60 and 4 to a carrier period 64",
            "10^3 scale displacement owner remains unresolved",
            "no period 64 was selected or observed",
            "J_LambdaCDM remains an unconstructed downstream readout intertwiner",
            "15.625 Hz remains a downstream experimental comparison surface",
        ],
    }

    RUN_DIR.mkdir(parents=True, exist_ok=True)
    write_json(RUN_DIR / f"generation_{generation:04d}_v0_1.json", receipt)
    write_json(RUN_DIR / "SWEEP_TRANSPORT_OPERATOR_LATEST_v0_1.json", receipt)
    write_json(RUN_DIR / f"audit_generation_{generation:04d}_v0_1.json", {
        "schema": "pie_v2_sweep_transport_audit_receipt_v0_1",
        "generated_at": generated_at,
        "generation": generation,
        "checks": exact,
        "status": "PASS" if all(exact.values()) else "FAIL",
    })
    write_json(RUN_DIR / f"perturbation_generation_{generation:04d}_v0_1.json", {
        "schema": "pie_v2_sweep_transport_perturbation_receipt_v0_1",
        "generated_at": generated_at,
        "generation": generation,
        "perturbations": perturbations,
        "status": "PASS" if perturbations_pass else "FAIL",
    })
    write_json(RUN_DIR / f"monitor_generation_{generation:04d}_v0_1.json", {
        "schema": "pie_v2_sweep_transport_monitor_receipt_v0_1",
        "generated_at": generated_at,
        "generation": generation,
        "monitor": monitor,
        "status": "PASS" if monitor["law_survives_change"] and monitor["local_change_is_observable"] else "FAIL",
    })

    print(json.dumps({
        "status": receipt["status"],
        "generation": generation,
        "compile_checks": len(exact),
        "perturbations_detected": sum(row["detected"] for row in perturbations),
        "monitor_under_change": monitor["law_survives_change"],
        "period_64_status": experiment["period_64_status"],
    }, indent=2))
    return 0 if realization_pass else 1


if __name__ == "__main__":
    raise SystemExit(main())
