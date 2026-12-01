#!/usr/bin/env python3
"""Typed external-model carrier for the analytical virtual system.

The module never substitutes reduced Python equations for the pinned GC,
HITRAN/HAPI, or ICARION implementations.  Each adapter either executes its
named source/runtime or returns an explicit UNAVAILABLE/BLOCKED receipt.
"""

from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


V2_ROOT = Path(__file__).resolve().parents[1]
EXTERNAL_ROOT = V2_ROOT / "external_sources" / "analytical_virtual_validation"
GC_ROOT = EXTERNAL_ROOT / "GasChromatographySimulator.jl-53a0750bb5fbc3ff089d3f69bb967427c605e06f"
HAPI_ROOT = EXTERNAL_ROOT / "hapi-5353f4021d4b344eb9dd3484feeab9d483f30faa"
ICARION_ROOT = EXTERNAL_ROOT / "ICARION-6cdf5a8173398f2904f084492facb9ae905eb3ab"
GC_DRIVER = Path(__file__).with_name("run_gcs_adapter_v0_1.jl")
REQUIRED_CARRIER_FIELDS = (
    "run_id", "sample_id", "injection_id", "fraction_id", "species_id",
    "timestamp", "configuration_hash", "uncertainty",
)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def canonical_sha256(value: Any) -> str:
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


@dataclass(frozen=True)
class CarrierIdentity:
    run_id: str
    sample_id: str
    injection_id: str
    fraction_id: str
    species_id: str
    timestamp: str
    configuration_hash: str
    uncertainty: float

    @classmethod
    def from_mapping(cls, value: dict[str, Any]) -> "CarrierIdentity":
        missing = [key for key in REQUIRED_CARRIER_FIELDS if key not in value]
        if missing:
            raise ValueError(f"carrier identity missing: {missing}")
        if float(value["uncertainty"]) < 0:
            raise ValueError("carrier uncertainty must be non-negative")
        return cls(**{key: value[key] for key in REQUIRED_CARRIER_FIELDS})


def receipt(
    adapter: str,
    status: str,
    carrier: CarrierIdentity,
    *,
    source: Path,
    result: dict[str, Any] | None = None,
    residue: list[str] | None = None,
) -> dict[str, Any]:
    payload = {
        "schema": "analytical-adapter-receipt-v0.1",
        "adapter": adapter,
        "status": status,
        "carrier": asdict(carrier),
        "source_root": str(source.resolve()),
        "source_identity": source.name,
        "observed_at": utc_now(),
        "result": result or {},
        "residue": residue or [],
    }
    payload["receipt_sha256"] = canonical_sha256(payload)
    return payload


def runtime_capabilities(config: dict[str, Any] | None = None) -> dict[str, Any]:
    config = config or {}
    gc_config = config.get("gc", config)
    ms_config = config.get("ms", config)
    julia = gc_config.get("julia_executable") or shutil.which("julia")
    icarion = ms_config.get("executable") or ms_config.get("icarion_executable") or shutil.which("icarion_main")
    line_db = config.get("hapi", {}).get("line_database")
    return {
        "schema": "analytical-runtime-capabilities-v0.1",
        "gc": {
            "source_present": GC_ROOT.is_dir(),
            "driver_present": GC_DRIVER.is_file(),
            "julia_executable": julia,
        },
        "ftir": {
            "source_present": (HAPI_ROOT / "hapi" / "hapi.py").is_file(),
            "line_database": str(Path(line_db).resolve()) if line_db else None,
            "line_database_present": bool(line_db and Path(line_db).is_dir()),
        },
        "ms": {
            "source_present": ICARION_ROOT.is_dir(),
            "icarion_executable": icarion,
            "h5py_available": importlib.util.find_spec("h5py") is not None,
        },
    }


def run_gc_adapter(
    carrier: CarrierIdentity,
    config: dict[str, Any],
    output_dir: Path,
) -> dict[str, Any]:
    julia = config.get("julia_executable") or shutil.which("julia")
    database = Path(config["database_path"]) if config.get("database_path") else None
    analytes = list(config.get("analytes", []))
    missing = []
    if not GC_ROOT.is_dir():
        missing.append("pinned GasChromatographySimulator.jl source is absent")
    if not GC_DRIVER.is_file():
        missing.append("GC adapter driver is absent")
    if not julia:
        missing.append("Julia runtime is absent")
    if database is None or not database.is_file():
        missing.append("admitted GC solute database is absent")
    if not analytes:
        missing.append("GC analyte list is empty")
    if missing:
        return receipt("gc", "UNAVAILABLE", carrier, source=GC_ROOT, residue=missing)

    assert database is not None
    output_dir.mkdir(parents=True, exist_ok=True)
    request_path = output_dir / "gc_request.toml"
    peak_path = output_dir / "gc_peaklist.csv"
    request_path.write_text(_gc_toml(config, database, analytes), encoding="utf-8")
    process = subprocess.run(
        [str(julia), f"--project={GC_ROOT}", str(GC_DRIVER), str(request_path), str(peak_path)],
        cwd=GC_ROOT,
        text=True,
        capture_output=True,
        timeout=int(config.get("timeout_s", 900)),
        check=False,
    )
    if process.returncode != 0 or not peak_path.is_file():
        return receipt(
            "gc", "FAILED", carrier, source=GC_ROOT,
            result={"exit_code": process.returncode, "stdout": process.stdout[-4000:], "stderr": process.stderr[-4000:]},
            residue=["pinned GC simulation did not produce a peak list"],
        )
    with peak_path.open("r", encoding="utf-8-sig", newline="") as stream:
        peaks = list(csv.DictReader(stream))
    fractions = []
    for index, peak in enumerate(peaks, 1):
        fractions.append({
            **asdict(carrier),
            "fraction_id": f"{carrier.fraction_id}.gc.{index:04d}",
            "species_id": peak.get("CAS") or peak.get("Name") or carrier.species_id,
            "retention_time_s": _number(peak.get("tR")),
            "peak_width_s": _number(
                peak.get("tauR") or peak.get("τR") or peak.get("sigmaR") or peak.get("σR")
            ),
            "gc_peak": peak,
        })
    return receipt(
        "gc", "COMPLETE", carrier, source=GC_ROOT,
        result={
            "fractions": fractions,
            "peaklist_sha256": file_sha256(peak_path),
            "peak_count": len(fractions),
            "database_path": str(database.resolve()),
            "database_sha256": file_sha256(database),
            "driver_path": str(GC_DRIVER.resolve()),
            "driver_sha256": file_sha256(GC_DRIVER),
        },
    )


def _number(value: Any) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _toml_string(value: Any) -> str:
    return json.dumps(str(value), ensure_ascii=False)


def _gc_toml(config: dict[str, Any], database: Path, analytes: list[str]) -> str:
    # GasChromatographySimulator's conventional notation is
    # [T1_degC, hold1_s, ramp1_degC_s, T2_degC, hold2_s, ...].
    temperature = config.get("temperature_program_conventional", [40.0, 60.0, 10.0, 200.0, 60.0])
    return "\n".join([
        f"database_path = {_toml_string(database.resolve())}",
        f"stationary_phase = {_toml_string(config.get('stationary_phase', 'DB-5'))}",
        f"carrier_gas = {_toml_string(config.get('carrier_gas', 'He'))}",
        f"column_length_m = {float(config.get('column_length_m', 30.0))}",
        f"column_diameter_m = {float(config.get('column_diameter_m', 0.00025))}",
        f"film_thickness_m = {float(config.get('film_thickness_m', 2.5e-7))}",
        f"inlet_pressure_pa = {float(config.get('inlet_pressure_pa', 150000.0))}",
        f"outlet_pressure_pa = {float(config.get('outlet_pressure_pa', 101325.0))}",
        "analytes = [" + ", ".join(_toml_string(item) for item in analytes) + "]",
        "temperature_program_conventional = [" + ", ".join(str(float(value)) for value in temperature) + "]",
        "",
    ])


def run_hapi_adapter(
    carrier: CarrierIdentity,
    config: dict[str, Any],
    output_dir: Path,
) -> dict[str, Any]:
    module_path = HAPI_ROOT / "hapi" / "hapi.py"
    line_db = Path(config["line_database"]) if config.get("line_database") else None
    table = config.get("table_name")
    missing = []
    if not module_path.is_file():
        missing.append("pinned HAPI source is absent")
    if line_db is None or not line_db.is_dir():
        missing.append("admitted HITRAN/HAPI line database is absent")
    if not table:
        missing.append("HAPI source table name is absent")
    if missing:
        return receipt("ftir", "UNAVAILABLE", carrier, source=HAPI_ROOT, residue=missing)

    spec = importlib.util.spec_from_file_location("pie_pinned_hapi", module_path)
    if spec is None or spec.loader is None:
        return receipt("ftir", "FAILED", carrier, source=HAPI_ROOT, residue=["could not load pinned HAPI module"])
    hapi = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(hapi)
    try:
        hapi.db_begin(str(line_db))
        nu, coef = hapi.absorptionCoefficient_Voigt(
            SourceTables=table,
            Environment={"p": float(config.get("pressure_atm", 1.0)), "T": float(config.get("temperature_k", 296.0))},
            WavenumberRange=tuple(config.get("wavenumber_range_cm_1", [400.0, 4000.0])),
            WavenumberStep=float(config.get("wavenumber_step_cm_1", 0.1)),
            HITRAN_units=False,
        )
        nu_t, trans = hapi.transmittanceSpectrum(
            nu, coef, Environment={"l": float(config.get("path_length_cm", 10.0))}
        )
    except Exception as exc:  # HAPI exposes domain/data failures as ordinary exceptions.
        return receipt("ftir", "FAILED", carrier, source=HAPI_ROOT, residue=[f"HAPI execution failed: {type(exc).__name__}: {exc}"])
    output_dir.mkdir(parents=True, exist_ok=True)
    spectrum = {
        "wavenumber_cm_1": [float(x) for x in nu_t],
        "transmittance": [float(x) for x in trans],
    }
    spectrum_path = output_dir / "ftir_spectrum.json"
    spectrum_path.write_text(json.dumps(spectrum, separators=(",", ":")), encoding="utf-8")
    table_data = line_db / f"{table}.data"
    table_header = line_db / f"{table}.header"
    return receipt(
        "ftir", "COMPLETE", carrier, source=HAPI_ROOT,
        result={
            "spectrum_path": str(spectrum_path),
            "spectrum_sha256": file_sha256(spectrum_path),
            "point_count": len(spectrum["wavenumber_cm_1"]),
            "hapi_module_sha256": file_sha256(module_path),
            "line_table": table,
            "line_data_sha256": file_sha256(table_data) if table_data.is_file() else None,
            "line_header_sha256": file_sha256(table_header) if table_header.is_file() else None,
        },
    )


def run_icarion_adapter(
    carrier: CarrierIdentity,
    config: dict[str, Any],
    output_dir: Path,
) -> dict[str, Any]:
    executable = config.get("executable") or shutil.which("icarion_main")
    config_path = Path(config["config_path"]) if config.get("config_path") else None
    output_path = Path(config.get("output_hdf5", output_dir / "icarion_output.h5"))
    missing = []
    if not ICARION_ROOT.is_dir():
        missing.append("pinned ICARION source is absent")
    if not executable or not Path(executable).is_file():
        missing.append("separately built icarion_main executable is absent")
    if config_path is None or not config_path.is_file():
        missing.append("admitted ICARION JSON configuration is absent")
    runtime_dll_dir = Path(config["runtime_dll_dir"]) if config.get("runtime_dll_dir") else None
    if runtime_dll_dir is not None and not runtime_dll_dir.is_dir():
        missing.append("declared ICARION runtime DLL directory is absent")
    if importlib.util.find_spec("h5py") is None:
        missing.append("h5py is absent for HDF5 result admission")
    if missing:
        return receipt("ms", "UNAVAILABLE", carrier, source=ICARION_ROOT, residue=missing)
    output_dir.mkdir(parents=True, exist_ok=True)
    environment = os.environ.copy()
    if runtime_dll_dir is not None:
        environment["PATH"] = str(runtime_dll_dir) + os.pathsep + environment.get("PATH", "")
    process = subprocess.run(
        [str(executable), str(config_path)], cwd=output_dir, text=True,
        capture_output=True, timeout=int(config.get("timeout_s", 1800)), check=False,
        env=environment, encoding="utf-8", errors="replace",
    )
    if process.returncode != 0 or not output_path.is_file():
        return receipt(
            "ms", "FAILED", carrier, source=ICARION_ROOT,
            result={"exit_code": process.returncode, "stdout": process.stdout[-4000:], "stderr": process.stderr[-4000:]},
            residue=["ICARION did not produce the declared HDF5 result"],
        )
    import h5py  # type: ignore
    with h5py.File(output_path, "r") as handle:
        datasets: list[str] = []
        handle.visititems(lambda name, obj: datasets.append(name) if isinstance(obj, h5py.Dataset) else None)
    return receipt(
        "ms", "COMPLETE", carrier, source=ICARION_ROOT,
        result={
            "hdf5_path": str(output_path),
            "hdf5_sha256": file_sha256(output_path),
            "datasets": datasets,
            "executable_sha256": file_sha256(Path(executable)),
            "configuration_sha256": file_sha256(config_path),
        },
    )


def run_adapter_chain(request: dict[str, Any], output_dir: Path) -> dict[str, Any]:
    carrier = CarrierIdentity.from_mapping(request["carrier"])
    config = request.get("adapters", {})
    gc = run_gc_adapter(carrier, config.get("gc", {}), output_dir / "gc")
    ftir = run_hapi_adapter(carrier, config.get("ftir", {}), output_dir / "ftir")
    ms = run_icarion_adapter(carrier, config.get("ms", {}), output_dir / "ms")
    result = {
        "schema": "analytical-co-simulation-carrier-v0.1",
        "carrier": asdict(carrier),
        "capabilities": runtime_capabilities(config),
        "adapters": [gc, ftir, ms],
        "status": "COMPLETE" if all(row["status"] == "COMPLETE" for row in (gc, ftir, ms)) else "CLOSED_WITH_RESIDUE",
    }
    result["carrier_sha256"] = canonical_sha256(result)
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "co_simulation_receipt.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def h_avs_compare(
    *, modelica: dict[str, Any], z3_face: dict[str, Any], visual: dict[str, Any], carrier: dict[str, Any]
) -> dict[str, Any]:
    required = set(REQUIRED_CARRIER_FIELDS)
    required_adapters = {"gc", "ftir", "ms"}
    carrier_keys = set(carrier.get("carrier", {}))
    adapters = carrier.get("adapters", [])
    comparison = {
        "schema": "H_AVS-comparison-v0.1",
        "modelica_executed": modelica.get("status") == "simulation_passed",
        "z3_closed": (z3_face.get("status") or z3_face.get("base_status")) == "sat",
        "visual_projection_present": bool(visual.get("nodes")),
        "carrier_complete": required <= carrier_keys,
        "adapter_status": {row.get("adapter"): row.get("status") for row in adapters},
        "configuration_hashes": sorted({row.get("carrier", {}).get("configuration_hash") for row in adapters if row.get("carrier")}),
    }
    comparison["adapter_set_complete"] = required_adapters <= set(comparison["adapter_status"])
    comparison["identity_consistent"] = len(comparison["configuration_hashes"]) <= 1
    comparison["status"] = (
        "CLOSED_EXACT" if comparison["modelica_executed"] and comparison["z3_closed"]
        and comparison["visual_projection_present"] and comparison["carrier_complete"]
        and comparison["adapter_set_complete"] and comparison["identity_consistent"]
        and all(value == "COMPLETE" for value in comparison["adapter_status"].values())
        else "CLOSED_WITH_RESIDUE"
    )
    comparison["comparison_sha256"] = canonical_sha256(comparison)
    return comparison


def main() -> int:
    if len(sys.argv) != 3:
        raise SystemExit("usage: analytical_virtual_system_runtime_v0_1.py REQUEST.json OUTPUT_DIR")
    request = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    print(json.dumps(run_adapter_chain(request, Path(sys.argv[2]).resolve()), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
