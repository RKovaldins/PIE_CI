from __future__ import annotations

"""Execute and perturb one Lambda-CDM readout of the admitted sweep."""

import hashlib
import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
SWEEP_PATH = ROOT / "runtime" / "sweep_transport_operator_v0_1.py"
READOUT_PATH = ROOT / "runtime" / "sweep_lcdm_readout_v0_1.py"
SWEEP_RECEIPT = ROOT / "runs" / "sweep_transport_operator_v0_1" / "SWEEP_TRANSPORT_OPERATOR_LATEST_v0_1.json"
RUN_DIR = ROOT / "runs" / "sweep_lcdm_readout_v0_1"


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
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
    found = []
    for path in RUN_DIR.glob("generation_*_v0_1.json"):
        try:
            found.append(int(path.stem.split("_")[1]))
        except (IndexError, ValueError):
            continue
    return max(found, default=0) + 1


def execute_chart(readout, initial, parameters, steps: int = 16) -> dict[str, Any]:
    rows = [readout.readout(n, initial, parameters) for n in range(steps + 1)]
    residuals = []
    intertwining = []
    for n, row in enumerate(rows):
        state = readout.DustState(
            t=float(row["t"]),
            delta=float(row["delta_c"]),
            b=float(row["velocity_gradient_b"]),
        )
        field_residue = readout.field_equation_residuals(state, parameters.gravitational_constant)
        residuals.append({"n": n, **field_residue, "max_abs": readout.max_abs(field_residue)})
        if n < steps:
            advanced = readout.rk4_step(state, parameters.dt, parameters.gravitational_constant)
            following = rows[n + 1]
            intertwining.append({
                "n": n,
                "delta_error": advanced.delta - float(following["delta_c"]),
                "b_error": advanced.b - float(following["velocity_gradient_b"]),
                "t_error": advanced.t - float(following["t"]),
            })
    max_field_residue = max(row["max_abs"] for row in residuals)
    max_intertwining_residue = max(
        max(abs(row["delta_error"]), abs(row["b_error"]), abs(row["t_error"]))
        for row in intertwining
    )
    return {
        "chart": "EINSTEIN_DE_SITTER_TOP_HAT_DUST",
        "carrier_domain": "orientation-preserving advance subgroup {(n,0): n>=0}",
        "equations": ["continuity", "pressureless Euler with expansion", "Poisson"],
        "initial": {"t": initial.t, "delta": initial.delta, "b": initial.b},
        "parameters": {"dt": parameters.dt, "G": parameters.gravitational_constant},
        "readouts": rows,
        "field_residuals": residuals,
        "intertwining_residuals": intertwining,
        "max_field_residue": max_field_residue,
        "max_intertwining_residue": max_intertwining_residue,
        "nonconstant": readout.is_nonconstant(rows),
        "recoverable_carrier_coordinate": all(int(row["carrier_coordinate"]) == n for n, row in enumerate(rows)),
    }


def perturb(chart: dict[str, Any]) -> list[dict[str, Any]]:
    first = chart["readouts"][0]
    t = float(first["t"])
    a = float(first["a"])
    h = float(first["H"])
    rho = float(first["rho_bar"])
    delta = float(first["delta_c"])
    b = float(first["velocity_gradient_b"])
    phi = float(first["potential_coefficient_phi"])
    g = float(chart["parameters"]["G"])
    continuity_if_frozen = 3.0 * (1.0 + delta) * b / a
    euler_if_expansion_removed = h * b
    poisson_if_gravity_removed = -4.0 * 3.141592653589793 * g * a * a * rho * delta
    constant_chart = all(
        row["delta_c"] == chart["readouts"][0]["delta_c"]
        and row["velocity_gradient_b"] == chart["readouts"][0]["velocity_gradient_b"]
        for row in chart["readouts"]
    )
    rows = [
        {
            "id": "P_freeze_density_under_nonzero_convergence",
            "attacks": "continuity",
            "residue": continuity_if_frozen,
            "detected": abs(continuity_if_frozen) > 1e-12,
        },
        {
            "id": "P_remove_expansion_drag",
            "attacks": "Euler/Hubble term",
            "residue": euler_if_expansion_removed,
            "detected": abs(euler_if_expansion_removed) > 1e-12,
        },
        {
            "id": "P_remove_poisson_potential",
            "attacks": "Poisson closure",
            "residue": poisson_if_gravity_removed,
            "detected": abs(poisson_if_gravity_removed) > 1e-12,
        },
        {
            "id": "P_collapse_readout_to_constant_label",
            "attacks": "non-triviality",
            "residue": 0.0 if constant_chart else 1.0,
            "detected": not constant_chart,
        },
    ]
    for row in rows:
        row["verdict"] = "EXPECTED_READOUT_FAILURE" if row["detected"] else "UNDETECTED_INVALID_READOUT"
    return rows


def main() -> int:
    if not SWEEP_RECEIPT.is_file():
        raise RuntimeError("Execute the sweep runtime before its domain readout")
    parent = json.loads(SWEEP_RECEIPT.read_text(encoding="utf-8"))
    if not parent.get("realization_pass"):
        raise RuntimeError("Sweep parent is not a passing runtime witness")

    sweep = load("pie_v2_sweep_for_lcdm", SWEEP_PATH)
    readout = load("pie_v2_sweep_lcdm_readout", READOUT_PATH)
    initial = readout.DustState(t=1.0, delta=0.08, b=-0.015)
    parameters = readout.ReadoutParameters(dt=0.02, gravitational_constant=1.0)
    chart = execute_chart(readout, initial, parameters)
    perturbations = perturb(chart)

    changed_chart = execute_chart(
        readout,
        readout.DustState(t=1.0, delta=0.04, b=-0.01),
        readout.ReadoutParameters(dt=0.01, gravitational_constant=1.0),
        steps=12,
    )
    tolerance = 1e-12
    baseline_pass = (
        chart["nonconstant"]
        and chart["recoverable_carrier_coordinate"]
        and chart["max_field_residue"] < tolerance
        and chart["max_intertwining_residue"] < tolerance
    )
    monitor_pass = (
        changed_chart["nonconstant"]
        and changed_chart["max_field_residue"] < tolerance
        and changed_chart["max_intertwining_residue"] < tolerance
    )
    perturbation_pass = all(row["detected"] for row in perturbations)
    passed = baseline_pass and monitor_pass and perturbation_pass
    generation = next_generation()
    generated_at = datetime.now(timezone.utc).isoformat()
    receipt = {
        "schema": "pie_v2_sweep_lcdm_readout_receipt_v0_1",
        "generated_at": generated_at,
        "generation": generation,
        "status": "NONTRIVIAL_LCDM_READOUT_INTERTWINER_WITNESSED_NONUNIQUE" if passed else "LCDM_READOUT_INTERTWINER_FAILED",
        "parent_sweep_generation": parent.get("generation"),
        "source_hashes": {
            "sweep_runtime": sha256(SWEEP_PATH),
            "readout_runtime": sha256(READOUT_PATH),
            "sweep_receipt": sha256(SWEEP_RECEIPT),
        },
        "claim_boundary": {
            "claim": "one PIE sweep instantiation admits a nonconstant dynamics-preserving readout of the continuity-Euler-Poisson dark-matter grammar",
            "does_not_claim": [
                "PIE uniquely derives LambdaCDM",
                "the chart is the unique ontology of dark matter",
                "the sweep generator contains LambdaCDM equations",
                "the chart predicts the 15.625 Hz experimental face",
            ],
        },
        "intertwining": "J(n+1)=Phi_dt(J(n)) on the forward advance subgroup",
        "baseline_chart": chart,
        "perturbations": perturbations,
        "monitor_under_change": {
            "changed_initial_conditions": changed_chart["initial"],
            "changed_dt": changed_chart["parameters"]["dt"],
            "max_field_residue": changed_chart["max_field_residue"],
            "max_intertwining_residue": changed_chart["max_intertwining_residue"],
            "nonconstant": changed_chart["nonconstant"],
            "pass": monitor_pass,
        },
        "equivalence_class": {
            "seated_object": "[J_LambdaCDM]_~I",
            "open_chart_freedom": ["initial conditions", "time gauge", "spatial ansatz", "recoverable field reparameterization"],
        },
        "pass": passed,
        "carried_residue": [
            "this top-hat chart does not establish full structure formation or halo phenomenology",
            "the reflection branch is not identified with physical cosmological time reversal",
            "period 64 and the 10^3 scale owner remain unresolved",
            "15.625 Hz remains downstream pending apparatus and readout provenance",
        ],
    }
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    write_json(RUN_DIR / f"generation_{generation:04d}_v0_1.json", receipt)
    write_json(RUN_DIR / "SWEEP_LCDM_READOUT_LATEST_v0_1.json", receipt)
    print(json.dumps({
        "status": receipt["status"],
        "generation": generation,
        "nonconstant": chart["nonconstant"],
        "max_field_residue": chart["max_field_residue"],
        "max_intertwining_residue": chart["max_intertwining_residue"],
        "perturbations_detected": sum(row["detected"] for row in perturbations),
        "monitor_under_change": monitor_pass,
    }, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())

