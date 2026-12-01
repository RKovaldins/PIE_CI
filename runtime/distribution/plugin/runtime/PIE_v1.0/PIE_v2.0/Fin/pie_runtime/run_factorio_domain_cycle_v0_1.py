from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


FIN = Path(__file__).resolve().parents[1]
PIE_V1 = FIN.parents[1]
ORCHESTRATOR = PIE_V1 / "orchestrator"
DEFAULT_INTAKE = FIN / "intake" / "factorio_play_v0_1" / "source_register.json"
DEFAULT_DEMAND = FIN / "intake" / "factorio_play_v0_1" / "demand.txt"
DEFAULT_OUTPUT = FIN / "runs" / "factorio_pie_v1_domain_cycle_v0_1"


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load PIE v1 runtime: {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def dump(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def source_audit(register: dict[str, Any]) -> dict[str, Any]:
    sources = list(register.get("sources") or [])
    allowed = {"FACTORIO_MECHANIC", "DEVELOPER_INTERPRETATION", "PLAYER_ANCESTRY"}
    ids = [str(row.get("id") or "") for row in sources]
    failures: list[dict[str, str]] = []
    for row in sources:
        source_id = str(row.get("id") or "<missing>")
        if row.get("authority") not in allowed:
            failures.append({"source": source_id, "residue": "untyped_authority"})
        if not str(row.get("url") or "").startswith("https://"):
            failures.append({"source": source_id, "residue": "missing_recoverable_url"})
        if not row.get("claims"):
            failures.append({"source": source_id, "residue": "claimless_source"})
        if not row.get("mechanisms"):
            failures.append({"source": source_id, "residue": "mechanismless_source"})
    duplicates = sorted({source_id for source_id in ids if ids.count(source_id) > 1})
    failures.extend({"source": item, "residue": "duplicate_identity"} for item in duplicates)
    counts = {authority: sum(row.get("authority") == authority for row in sources) for authority in sorted(allowed)}
    return {
        "schema": "fin-factorio-intake-audit-v0.1",
        "source_count": len(sources),
        "authority_counts": counts,
        "failures": failures,
        "ancestry_not_law": all(
            row.get("authority") != "PLAYER_ANCESTRY" or row.get("mechanisms")
            for row in sources
        ),
        "verdict": "ACCEPTED" if not failures else "OPEN_WITH_RESIDUE",
    }


def mechanism_surface(register: dict[str, Any]) -> dict[str, Any]:
    mechanisms: dict[str, dict[str, Any]] = {}
    for source in register.get("sources") or []:
        for name in source.get("mechanisms") or []:
            row = mechanisms.setdefault(name, {"mechanism": name, "sources": [], "authorities": []})
            row["sources"].append(source["id"])
            row["authorities"].append(source["authority"])
    rows = []
    for name in sorted(mechanisms):
        row = mechanisms[name]
        row["sources"] = sorted(set(row["sources"]))
        row["authorities"] = sorted(set(row["authorities"]))
        row["state"] = (
            "CALIBRATED_DOMAIN_LAW"
            if "FACTORIO_MECHANIC" in row["authorities"]
            else "RECOVERABLE_ANCESTRY"
            if "PLAYER_ANCESTRY" in row["authorities"]
            else "INTERPRETIVE_BRIDGE"
        )
        rows.append(row)
    return {
        "schema": "fin-factorio-generate-2-surface-v0.1",
        "operator": "Sort_2 -> Generate_2",
        "candidate_count": len(rows),
        "candidates": rows,
        "law": "shared mechanisms may merge; authority classes may not",
    }


def run_cycle(demand: str, register: dict[str, Any]) -> dict[str, Any]:
    translator = load_module(
        "fin_import_pie_v1_translation",
        ORCHESTRATOR / "run_operational_demand_translation_v0_1.py",
    )
    aperture_runtime = load_module(
        "fin_import_pie_v1_request_aperture",
        ORCHESTRATOR / "run_pie_request_aperture_v0_1.py",
    )
    honest_runtime = load_module(
        "fin_import_pie_v1_honest_harness",
        ORCHESTRATOR / "run_honest_self_improvement_harness_v0_1.py",
    )
    actuation_runtime = load_module(
        "fin_import_pie_v1_actuation",
        ORCHESTRATOR / "run_pie_actuation_bridge_v0_1.py",
    )
    curvature_runtime = load_module(
        "fin_import_pie_v1_curvature",
        ORCHESTRATOR / "run_pie_curvature_field_v0_1.py",
    )

    translation = translator.build_receipt(demand)
    request_aperture = aperture_runtime.instantiate(demand, translation)
    bound_translation = aperture_runtime.bind_translation(translation, request_aperture)
    honest = honest_runtime.build_receipt(demand, bound_translation)
    failure = honest.get("failure_reintegrate_receipt") or translation.get("failure_reintegrate_receipt") or {}
    action_class = str(failure.get("next_action_class") or "close")
    actuation = actuation_runtime.build_receipt(action_class, bound_translation)

    audit = source_audit(register)
    generated = mechanism_surface(register)
    cue = {axis: "seated" for axis in curvature_runtime.AXES}
    memory = dict(cue)
    if audit["failures"]:
        cue["primary_obstruction"] = "intake_residue"
        cue["next_action_class"] = "source_recovery"
    else:
        cue["primary_obstruction"] = "none"
        cue["next_action_class"] = "close"
    memory["primary_obstruction"] = "none"
    memory["next_action_class"] = "close"
    mismatch = curvature_runtime.mismatch_vector(cue, memory)
    matrix = curvature_runtime.seed_matrix()
    matrix = curvature_runtime.bend(matrix, mismatch)
    curvature = curvature_runtime.field(matrix)
    closure = (
        "SEATED_DOMAIN_DESCRIPTION_AND_IMPLEMENTATION_PRESSURE"
        if audit["verdict"] == "ACCEPTED"
        else "OPEN_CARRIED"
    )
    return {
        "schema": "fin-factorio-pie-v1-domain-cycle-v0.1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "pie_v1_root": str(PIE_V1),
        "immutability": "PIE_v1 imported read-only; descendant receipts are written under Fin",
        "chain_1": {
            "expand": {"source_count": audit["source_count"]},
            "select": audit,
            "project": generated,
            "close": closure,
        },
        "chain_2": {
            "sort_2": generated,
            "generate_2": {"description_target": "Fin/spec/FIN_FACTORIO_CAUSAL_PLAY_MODEL_v0_1.md"},
            "audit": audit,
            "close": closure,
        },
        "v1_runtimes": {
            "operational_demand_translation": translation,
            "request_aperture": request_aperture,
            "honest_failure_reintegration": honest,
            "actuation_bridge": actuation,
            "curvature_field": curvature,
        },
        "monitor": {
            "source_failures": audit["failures"],
            "mechanism_candidates": generated["candidate_count"],
            "next_pressure": (
                "run the upgraded Fin world and compare time-separated causal observations"
                if closure.startswith("SEATED")
                else "repair typed intake residue"
            ),
        },
        "verdict": closure,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run PIE v1 intake/audit machinery on the Factorio domain aperture.")
    parser.add_argument("--intake", type=Path, default=DEFAULT_INTAKE)
    parser.add_argument("--demand", type=Path, default=DEFAULT_DEMAND)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    register = json.loads(args.intake.read_text(encoding="utf-8"))
    receipt = run_cycle(args.demand.read_text(encoding="utf-8"), register)
    dump(args.output_dir / "FIN_FACTORIO_PIE_V1_DOMAIN_CYCLE_v0_1.json", receipt)
    dump(args.output_dir / "FIN_FACTORIO_INTAKE_AUDIT_v0_1.json", receipt["chain_1"]["select"])
    dump(args.output_dir / "FIN_FACTORIO_MECHANISM_SURFACE_v0_1.json", receipt["chain_1"]["project"])
    print(json.dumps({
        "verdict": receipt["verdict"],
        "source_count": receipt["chain_1"]["select"]["source_count"],
        "mechanism_candidates": receipt["monitor"]["mechanism_candidates"],
        "output": str(args.output_dir),
    }, indent=2))


if __name__ == "__main__":
    main()
