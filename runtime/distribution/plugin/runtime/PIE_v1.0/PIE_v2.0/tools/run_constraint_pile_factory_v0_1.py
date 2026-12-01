from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
CONTRACT_PATH = ROOT / "architecture" / "ratio_construendi_workspace_contract_v0_1.json"
REGISTRY_PATH = ROOT / "piles" / "registry" / "constraint_pile_registry_v0_1.json"
SOURCE_SNAPSHOT_PATH = ROOT / "provenance" / "constraint_pile_source_snapshot_v0_1.json"
RUN_DIR = ROOT / "runs" / "constraint_pile_factory_v0_1"

REQUIRED_STAGES = [
    "intake",
    "admit",
    "attach",
    "intersect",
    "classify_fiber",
    "recover_minimal_basis",
    "compile",
    "execute",
    "bind",
    "perturb",
    "carry",
]
REQUIRED_CANDIDATE_PARTS = {"dynamics", "readout_maps", "construction_procedure", "residue"}
REQUIRED_TRIAD = {"actor", "actionable_surface", "action"}
REQUIRED_CONSTITUENT_FIELDS = {
    "id",
    "label",
    "reference",
    "source_contribution",
    "pie_inference",
    "user_cross_connection",
    "attribution_boundary",
    "maps_to_residents",
    "maps_to_hyperedges",
    "provenance_class",
    "intake_status",
}


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def digest(path: Path) -> str | None:
    if not path.is_file():
        return None
    value = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1048576), b""):
            value.update(block)
    return value.hexdigest()


def validate_source_snapshot(snapshot: dict[str, Any]) -> list[dict[str, Any]]:
    failures = []
    for source in snapshot.get("sources", []):
        path = Path(source["absolute_path"])
        actual = digest(path)
        if actual != source.get("sha256"):
            failures.append(
                {
                    "source_id": source.get("source_id"),
                    "expected": source.get("sha256"),
                    "actual": actual,
                }
            )
    return failures


def load_structural_family(spec: dict[str, Any], *, root=None) -> dict[str, Any] | None:
    """Structural context is checked independently of historical provenance."""
    if "structural_family_source" not in spec:
        return None
    path = ROOT / "Fin/pie_runtime/primitive_family_construction.py"
    module_spec = importlib.util.spec_from_file_location("pie_family_construction", path)
    module = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(module)
    return module.load_construction(spec["structural_family_source"], root=root or ROOT.parent)


def validate_spec(spec: dict[str, Any], source_ids: set[str], *, root=None) -> list[str]:
    failures = []
    if not spec.get("pile_id"):
        failures.append("missing pile_id")
    if not spec.get("unknown"):
        failures.append("missing unknown")
    family = None
    try:
        family = load_structural_family(spec, root=root)
    except (ValueError, OSError, TypeError, KeyError) as error:
        failures.append("invalid structural_family_source: " + str(error))
    if "historical_parent_epoch" not in spec or (not spec.get("historical_parent_epoch") and
            not (spec.get("historical_parent_epoch") is None and family is not None)):
        failures.append("missing historical_parent_epoch; bind historical ancestry or a checked structural_family_source with explicit null ancestry")
    if set(spec.get("construction_triad", {})) != REQUIRED_TRIAD:
        failures.append("construction triad is incomplete")
    if set(spec.get("candidate_contract", {}).get("required_parts", [])) != REQUIRED_CANDIDATE_PARTS:
        failures.append("candidate contract is incomplete")
    if spec.get("execution_order") != REQUIRED_STAGES:
        failures.append("execution order does not match Ratio Construendi")

    residents = spec.get("residents", [])
    resident_ids = [resident.get("id") for resident in residents]
    if not residents or None in resident_ids or len(resident_ids) != len(set(resident_ids)):
        failures.append("resident ids are missing or non-unique")
    for resident in residents:
        for field in ("relation", "scope", "independence_family", "aptitudo", "valentia", "obligations"):
            if not resident.get(field):
                failures.append(f"{resident.get('id')}: missing {field}")
        unknown_sources = sorted(set(resident.get("source_ids", [])) - source_ids)
        if unknown_sources:
            failures.append(f"{resident.get('id')}: unknown sources {unknown_sources}")

    known_residents = set(resident_ids)
    edges = spec.get("hyperedges", [])
    edge_ids = [edge.get("id") for edge in edges]
    if not edges or None in edge_ids or len(edge_ids) != len(set(edge_ids)):
        failures.append("hyperedge ids are missing or non-unique")
    known_edges = set(edge_ids)
    for edge in edges:
        unknown_members = sorted(set(edge.get("members", [])) - known_residents)
        if unknown_members:
            failures.append(f"{edge.get('id')}: unknown members {unknown_members}")
        if len(edge.get("members", [])) < 2:
            failures.append(f"{edge.get('id')}: hyperedge must be multi-resident")
        if not edge.get("joint_obligations"):
            failures.append(f"{edge.get('id')}: no joint obligations")

    constituents = spec.get("constituents", [])
    constituent_ids = [item.get("id") for item in constituents]
    if not constituents or None in constituent_ids or len(constituent_ids) != len(set(constituent_ids)):
        failures.append("constituent ids are missing or non-unique")
    supported_residents: set[str] = set()
    for item in constituents:
        missing_fields = sorted(REQUIRED_CONSTITUENT_FIELDS - set(item))
        if missing_fields:
            failures.append(f"{item.get('id')}: missing constituent fields {missing_fields}")
        if item.get("intake_status") != "RECORDED_NOT_COMPILED_DIRECTLY":
            failures.append(f"{item.get('id')}: invalid intake status")
        mapped_residents = set(item.get("maps_to_residents", []))
        mapped_edges = set(item.get("maps_to_hyperedges", []))
        if not mapped_residents:
            failures.append(f"{item.get('id')}: constituent has no resident attachment")
        unknown_residents = sorted(mapped_residents - known_residents)
        unknown_edges = sorted(mapped_edges - known_edges)
        if unknown_residents:
            failures.append(f"{item.get('id')}: unknown resident attachments {unknown_residents}")
        if unknown_edges:
            failures.append(f"{item.get('id')}: unknown hyperedge attachments {unknown_edges}")
        supported_residents.update(mapped_residents)
    unsupported = sorted(known_residents - supported_residents)
    if unsupported:
        failures.append(f"residents without constituent support {unsupported}")
    return failures


def candidate_fiber(spec: dict[str, Any]) -> dict[str, Any]:
    constraint_ids = {resident["id"] for resident in spec["residents"]}
    candidates = spec.get("candidates", [])
    if not candidates:
        return {
            "state": "UNINSTANTIATED_CANDIDATE_FIBER",
            "evaluated_count": 0,
            "survivors": [],
            "open_by_candidate": {},
            "rejected": [],
            "minimal_sufficient_pile": None,
        }

    survivors = []
    open_by_candidate: dict[str, list[dict[str, Any]]] = {}
    rejected = []
    for candidate in candidates:
        results = candidate.get("constraint_results", {})
        missing = sorted(constraint_ids - set(results))
        failed = []
        open_realizations = []
        for constraint_id, result in results.items():
            if result is True:
                continue
            if not isinstance(result, dict) or result.get("structural_pass") is not True:
                failed.append(constraint_id)
                continue
            if result.get("physical_witness") is not True:
                open_realizations.append(
                    {
                        "constraint_id": constraint_id,
                        "status": result.get("status", "STRUCTURALLY_SATISFIED_WITNESS_OPEN"),
                        "residue": result.get("residue", []),
                    }
                )
        failed.sort()
        if not missing and not failed:
            survivors.append(candidate["id"])
            if open_realizations:
                open_by_candidate[candidate["id"]] = sorted(
                    open_realizations,
                    key=lambda item: item["constraint_id"],
                )
        else:
            rejected.append({"candidate_id": candidate["id"], "missing": missing, "failed": failed})

    if not survivors:
        state = "EMPTY_SURVIVOR_FIBER"
    elif len(survivors) > 1:
        state = "OPEN_SURVIVOR_FIBER"
    elif open_by_candidate.get(survivors[0]):
        state = "STRUCTURAL_SURVIVOR_WITH_OPEN_REALIZATION"
    else:
        state = "IDENTIFIED_SURVIVOR"
    return {
        "state": state,
        "evaluated_count": len(candidates),
        "survivors": survivors,
        "open_by_candidate": open_by_candidate,
        "rejected": rejected,
        "minimal_sufficient_pile": "ABLATION_REQUIRED" if survivors else None,
    }


def structural_valere(spec: dict[str, Any]) -> list[dict[str, Any]]:
    obligation_counts = Counter(
        obligation
        for resident in spec["residents"]
        for obligation in resident.get("obligations", [])
    )
    rows = []
    for resident in spec["residents"]:
        resident_id = resident["id"]
        unique = sorted(
            obligation
            for obligation in resident.get("obligations", [])
            if obligation_counts[obligation] == 1
        )
        shared = sorted(
            obligation
            for obligation in resident.get("obligations", [])
            if obligation_counts[obligation] > 1
        )
        broken_edges = sorted(
            edge["id"]
            for edge in spec.get("hyperedges", [])
            if resident_id in edge.get("members", [])
        )
        load_bearing = bool(unique or broken_edges)
        rows.append(
            {
                "resident_id": resident_id,
                "structural_state": "LOAD_BEARING_PRESSURE" if load_bearing else "REDUNDANT_OR_DEPENDENT",
                "unique_obligations_removed_by_ablation": unique,
                "shared_obligations_touched": shared,
                "hyperedges_broken_by_ablation": broken_edges,
                "physical_discrimination": "OPEN_UNTIL_CANDIDATES_AND_DOMAIN_WITNESSES",
            }
        )
    return rows


def build_receipt(spec: dict[str, Any], source_snapshot: dict[str, Any], *, root=None) -> dict[str, Any]:
    source_ids = {source["source_id"] for source in source_snapshot["sources"]}
    source_failures = validate_source_snapshot(source_snapshot)
    spec_failures = validate_spec(spec, source_ids, root=root)
    valere = structural_valere(spec) if not spec_failures else []
    fiber = candidate_fiber(spec) if not spec_failures else {
        "state": "SPECIFICATION_INVALID",
        "evaluated_count": 0,
        "survivors": [],
        "open_by_candidate": {},
        "rejected": [],
        "minimal_sufficient_pile": None,
    }
    valid = not source_failures and not spec_failures
    constituents = spec.get("constituents", [])
    constituent_intake = {
        "state": "CONSTITUENT_EXACT_COVER_ADMITTED" if valid else "CONSTITUENT_INTAKE_REJECTED",
        "count": len(constituents),
        "ids": [item.get("id") for item in constituents],
        "direct_compile_forbidden": all(item.get("intake_status") == "RECORDED_NOT_COMPILED_DIRECTLY" for item in constituents),
        "resident_support_complete": not any(failure.startswith("residents without constituent support") for failure in spec_failures),
    }
    closure = (
        "CONSTRAINT_PILE_COMPILED_CANDIDATE_FIBER_OPEN"
        if valid and fiber["state"] == "UNINSTANTIATED_CANDIDATE_FIBER"
        else "CONSTRAINT_PILE_STRUCTURAL_G_CONSTRUCTED_REALIZATION_OPEN"
        if valid and fiber["state"] == "STRUCTURAL_SURVIVOR_WITH_OPEN_REALIZATION"
        else "CONSTRAINT_PILE_EXECUTED_WITH_TYPED_FIBER"
        if valid
        else "CONSTRAINT_PILE_REJECTED"
    )
    open_realization_residue = [
        residue
        for candidate_open in fiber.get("open_by_candidate", {}).values()
        for result in candidate_open
        for residue in result.get("residue", [])
    ]
    if fiber["state"] == "STRUCTURAL_SURVIVOR_WITH_OPEN_REALIZATION":
        next_pressure = "instantiate and test the open physical coordinates of the structurally forced G; do not generate another parent architecture"
    elif fiber["state"] == "IDENTIFIED_SURVIVOR":
        next_pressure = spec.get(
            "next_pressure",
            "close the current layer; carry only the declared residue into explicitly registered child inquiries",
        )
    elif fiber["state"] == "UNINSTANTIATED_CANDIDATE_FIBER":
        next_pressure = "generate candidate with dynamics, readout maps, construction procedure, and residue; then execute and perturb it"
    else:
        next_pressure = spec.get(
            "next_pressure",
            "resolve the typed candidate-fiber residue before compilation or promotion",
        )
    return {
        "schema": "pie_v2_constraint_pile_factory_receipt_v0_1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "pile_id": spec.get("pile_id"),
        "historical_parent_epoch": spec.get("historical_parent_epoch"),
        "structural_family_source": spec.get("structural_family_source"),
        "unknown": spec.get("unknown"),
        "source_integrity": {"status": "VALID" if not source_failures else "FAILED", "failures": source_failures},
        "specification": {"status": "VALID" if not spec_failures else "FAILED", "failures": spec_failures},
        "execution_order": spec.get("execution_order", []),
        "candidate_fiber": fiber,
        "constituent_intake": constituent_intake,
        "valere": valere,
        "joint_edges": spec.get("hyperedges", []),
        "residue": spec.get("initial_residue", [])
        + (["candidate realizations not yet supplied"] if not spec.get("candidates") else [])
        + open_realization_residue,
        "next_pressure": next_pressure,
        "closure": closure,
    }


def render_read(spec: dict[str, Any], receipt: dict[str, Any]) -> str:
    rows = [
        f"# {spec['label']}",
        "",
        f"- historical parent: {spec['historical_parent_epoch']}",
        f"- pile id: {spec['pile_id']}",
        f"- closure: {receipt['closure']}",
        f"- survivor state: {receipt['candidate_fiber']['state']}",
        "",
        "## Unknown",
        "",
        spec["unknown"],
        "",
        "## Constituent Intake",
        "",
        f"- state: {receipt['constituent_intake']['state']}",
        f"- count: {receipt['constituent_intake']['count']}",
        "- compiler boundary: constituents preserve ancestry; only normalized residents and hyperedges compile",
        "",
        "| constituent | provenance class | resident attachments |",
        "|---|---|---|",
    ]
    for item in spec["constituents"]:
        rows.append(f"| {item['id']} | {item['provenance_class']} | {', '.join(item['maps_to_residents'])} |")
    rows.extend(
        [
        "",
        "## Constraint Residents",
        "",
            "| resident | pressure | relation | structural valere |",
            "|---|---|---|---|",
        ]
    )
    valere_by_id = {row["resident_id"]: row["structural_state"] for row in receipt["valere"]}
    for resident in spec["residents"]:
        rows.append(
            f"| {resident['id']} | {resident['pressure']} | {resident['relation']} | {valere_by_id.get(resident['id'], 'NOT_EVALUATED')} |"
        )
    rows.extend(
        [
            "",
            "## Joint Intersection",
            "",
            spec["intersection"],
            "",
            "## Coupled Construction Target",
            "",
            spec["coupled_target"],
            "",
            "## Current Residue",
            "",
            *[f"- {item}" for item in receipt["residue"]],
            "",
            "## Next Pressure",
            "",
            receipt["next_pressure"],
        ]
    )
    return "\n".join(rows).rstrip() + "\n"


def run_registry(registry_path: Path = REGISTRY_PATH) -> list[dict[str, Any]]:
    registry = load_json(registry_path)
    source_snapshot = load_json(SOURCE_SNAPSHOT_PATH)
    receipts = []
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    for entry in registry.get("piles", []):
        spec_path = ROOT / entry["spec_path"]
        spec = load_json(spec_path)
        receipt = build_receipt(spec, source_snapshot)

        history_dir = RUN_DIR / spec["pile_id"]
        history_dir.mkdir(parents=True, exist_ok=True)
        prior_paths = sorted(history_dir.glob("generation_*_v0_1.json"))
        generation = len(prior_paths) + 1
        history_path = history_dir / f"generation_{generation:04d}_v0_1.json"
        receipt["generation"] = generation
        receipt["parent_receipt"] = str(prior_paths[-1].resolve()) if prior_paths else None
        receipt["history_path"] = str(history_path.resolve())
        history_path.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8")

        latest_path = ROOT / entry["receipt_path"]
        latest_path.parent.mkdir(parents=True, exist_ok=True)
        latest_path.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        read_path = ROOT / entry["read_path"]
        read_path.parent.mkdir(parents=True, exist_ok=True)
        read_path.write_text(render_read(spec, receipt), encoding="utf-8")
        receipts.append(receipt)
    return receipts


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--registry", type=Path, default=REGISTRY_PATH)
    args = parser.parse_args()
    contract = load_json(CONTRACT_PATH)
    if contract.get("normative") is not True or contract.get("execution_order") != REQUIRED_STAGES:
        raise RuntimeError("Ratio Construendi workspace contract is not active")
    receipts = run_registry(args.registry)
    failed = [receipt for receipt in receipts if receipt["closure"] == "CONSTRAINT_PILE_REJECTED"]
    print(json.dumps({"pile_count": len(receipts), "failed_count": len(failed), "closures": [receipt["closure"] for receipt in receipts]}, indent=2))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
