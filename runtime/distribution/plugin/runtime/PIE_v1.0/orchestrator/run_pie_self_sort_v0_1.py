from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import sys
from collections import defaultdict
from dataclasses import asdict, dataclass, replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable


PIE_ROOT = Path(__file__).resolve().parents[1]
CONTRACT_PATH = Path(__file__).with_name("PIE_SELF_SORT_EXECUTION_CONTRACT_v0_1.json")
OPERATOR_PATH = PIE_ROOT / "operators" / "pie_main_operator_v1_9.py"
VERSION_RE = re.compile(
    r"^(?P<family>.*?)(?:_v(?P<major>\d+)_(?P<minor>\d+))(?P<suffix>\.[^.]+)$",
    re.IGNORECASE,
)
TEXT_SUFFIXES = {
    ".py", ".md", ".txt", ".json", ".jsonl", ".yaml", ".yml",
    ".toml", ".ps1", ".html", ".css", ".js", ".ts", ".tsx", ".jsx",
}


def load_module(path: Path, name: str) -> Any:
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


OPERATOR_MODULE = load_module(OPERATOR_PATH, "pie_main_operator_v1_9_self_sort")
PIE_OPERATOR = OPERATOR_MODULE.PIEMainOperatorV19
SelfSortDecision = OPERATOR_MODULE.SelfSortDecision


@dataclass(frozen=True)
class Seat:
    id: str
    path: str
    role: str
    materialize_if_missing: bool


@dataclass(frozen=True)
class ArtifactRecord:
    path: str
    name: str
    size: int
    sha256: str | None
    hash_status: str
    current_seat: str | None


@dataclass(frozen=True)
class Decision:
    artifact: str
    operative_class: str
    lineage: str
    current_seat: str | None
    recovered_fiber: tuple[str, ...]
    pressure: str
    resolution_direction: str
    dispatch: str
    target_path: str | None
    witnesses: tuple[str, ...]
    residue: tuple[str, ...]


def stable_json(value: Any) -> str:
    return json.dumps(value, indent=2, ensure_ascii=False, sort_keys=True) + "\n"


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def relative_text(path: Path) -> str:
    return path.relative_to(PIE_ROOT).as_posix()


def is_excluded(relative: Path, contract: dict[str, Any]) -> bool:
    exclusions = contract["exclusions"]
    if any(part in set(exclusions["path_parts"]) for part in relative.parts):
        return True
    if len(relative.parts) >= 2 and relative.parts[0].lower() == "runs":
        run_name = relative.parts[1].lower()
        if any(run_name.startswith(prefix.lower()) for prefix in exclusions["run_prefixes"]):
            return True
    return False


def iter_artifacts(contract: dict[str, Any]) -> Iterable[Path]:
    for path in sorted(PIE_ROOT.rglob("*"), key=lambda item: item.as_posix().lower()):
        relative = path.relative_to(PIE_ROOT)
        if is_excluded(relative, contract):
            continue
        if path.is_file():
            yield path


def digest_file(path: Path, limit: int = 16 * 1024 * 1024) -> tuple[str | None, str]:
    size = path.stat().st_size
    if size > limit:
        return None, "over_hash_limit"
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest(), "hashed"


def seats_from_contract(contract: dict[str, Any]) -> list[Seat]:
    return [
        Seat(
            id=item["id"],
            path=item["path"].strip("/"),
            role=item["role"],
            materialize_if_missing=bool(item["materialize_if_missing"]),
        )
        for item in contract["declared_seats"]
    ]


def declared_seat(relative: Path, seats: list[Seat]) -> Seat | None:
    text = relative.as_posix()
    matches = [
        seat for seat in seats
        if text == seat.path or text.startswith(seat.path + "/")
    ]
    return max(matches, key=lambda seat: len(seat.path)) if matches else None


def freeze_generation(contract: dict[str, Any], seats: list[Seat]) -> tuple[list[ArtifactRecord], str]:
    records: list[ArtifactRecord] = []
    generation_hash = hashlib.sha256()
    for path in iter_artifacts(contract):
        relative = path.relative_to(PIE_ROOT)
        digest, hash_status = digest_file(path)
        seat = declared_seat(relative, seats)
        record = ArtifactRecord(
            path=relative.as_posix(),
            name=path.name,
            size=path.stat().st_size,
            sha256=digest,
            hash_status=hash_status,
            current_seat=seat.id if seat else None,
        )
        records.append(record)
        generation_hash.update(record.path.encode("utf-8"))
        generation_hash.update(str(record.size).encode("ascii"))
        generation_hash.update((record.sha256 or record.hash_status).encode("ascii"))
    return records, generation_hash.hexdigest()


def load_lawful_mirrors() -> set[str]:
    manifest_path = PIE_ROOT / "tools" / "TOOLS_EPOCH_SPLIT_MANIFEST_v0_1.json"
    if not manifest_path.exists():
        return set()
    manifest = load_json(manifest_path)
    mirrors: set[str] = set()
    for item in manifest.get("root_main_tool_duplicates", []):
        duplicate = Path(item["duplicate_path"])
        try:
            mirrors.add(duplicate.resolve().relative_to(PIE_ROOT.resolve()).as_posix())
        except (OSError, ValueError):
            continue
    return mirrors


def verify_active_bindings(contract: dict[str, Any]) -> dict[str, dict[str, Any]]:
    path = PIE_ROOT / contract["active_binding_manifest"]
    if not path.exists():
        return {}
    manifest = load_json(path)
    bindings: dict[str, dict[str, Any]] = {}
    for item in manifest.get("bindings", []):
        target_text = Path(item["path"]).as_posix()
        target = PIE_ROOT / Path(item["path"])
        consumers: list[str] = []
        for consumer_text in item.get("verified_consumers", []):
            consumer = PIE_ROOT / Path(consumer_text)
            if not consumer.is_file():
                continue
            try:
                source = consumer.read_text(encoding="utf-8-sig")
            except (OSError, UnicodeError):
                continue
            if target_text in source or Path(target_text).name in source:
                consumers.append(Path(consumer_text).as_posix())
        if target.is_file() and consumers:
            bindings[target_text] = {
                "role": item["role"],
                "verified_consumers": sorted(consumers),
                "placement_consequence": item.get("placement_consequence"),
            }
    return bindings


def expected_epoch_path(filename: str, epoch: int) -> str:
    if filename.startswith(f"run_epoch_{epoch}_to_epoch_"):
        return f"EPOCH {epoch}/specialized tools/transitions/{filename}"
    return f"EPOCH {epoch}/specialized tools/{filename}"


def base_decision(
    record: ArtifactRecord,
    contract: dict[str, Any],
    active_bindings: dict[str, dict[str, Any]],
    lawful_mirrors: set[str],
) -> Decision:
    relative = Path(record.path)
    rules = contract["role_rules"]
    witnesses: list[str] = []
    operative_class = record.sha256 or f"unhashed:{record.path}:{record.size}"

    epoch_name = re.match(rules["epoch_tool_pattern"], record.name, re.IGNORECASE)
    epoch_home = (
        re.match(r"^EPOCH (\d+)$", relative.parts[0], re.IGNORECASE)
        if relative.parts else None
    )
    if epoch_home:
        containing_epoch = int(epoch_home.group(1))
        witnesses.append(f"epoch_container:EPOCH {containing_epoch}")
        if epoch_name and int(epoch_name.group(1)) != containing_epoch:
            claimed_epoch = int(epoch_name.group(1))
            target = expected_epoch_path(record.name, claimed_epoch)
            return Decision(
                artifact=record.path,
                operative_class=operative_class,
                lineage=record.path,
                current_seat=record.current_seat,
                recovered_fiber=(f"epoch_{claimed_epoch}",),
                pressure="conflict",
                resolution_direction="UP",
                dispatch="MOVE",
                target_path=target,
                witnesses=tuple(witnesses + [f"filename_epoch_claim:EPOCH {claimed_epoch}"]),
                residue=(),
            )
        return Decision(
            artifact=record.path,
            operative_class=operative_class,
            lineage=record.path,
            current_seat=f"epoch_{containing_epoch}_local",
            recovered_fiber=(f"epoch_{containing_epoch}_local",),
            pressure="closure",
            resolution_direction="IN",
            dispatch="KEEP",
            target_path=record.path,
            witnesses=tuple(witnesses + ["epoch local role outranks filename resemblance"]),
            residue=(),
        )

    lower = record.path.lower()
    if lower.startswith(rules["theorem_evidence_prefix"].lower()):
        return Decision(
            record.path, operative_class, record.path, record.current_seat,
            ("theorem_evidence",), "closure", "IN", "KEEP", record.path,
            ("declared theorem evidence subseat", "evidence names inputs rather than claiming a main theorem seat"), (),
        )

    if lower.startswith(rules["theorem_provenance_prefix"].lower()):
        return Decision(
            record.path, operative_class, record.path, record.current_seat,
            ("theorem_provenance",), "closure", "IN", "KEEP", record.path,
            ("canonical theorem provenance lineage",), (),
        )

    binding = active_bindings.get(record.path)
    if binding is not None:
        return Decision(
            record.path, operative_class, record.path, record.current_seat,
            ("active_root_binding",), "dependency", "OUT", "KEEP", record.path,
            tuple([binding["role"]] + binding["verified_consumers"]), (),
        )

    if len(relative.parts) == 1 and record.name in set(contract["root_contract_files"]):
        return Decision(
            record.path, operative_class, record.path, "root_contract",
            ("root_contract",), "closure", "IN", "KEEP", record.path,
            ("declared root contract",), (),
        )

    if epoch_name:
        epoch = int(epoch_name.group(1))
        target = expected_epoch_path(record.name, epoch)
        if record.path in lawful_mirrors:
            return Decision(
                record.path, operative_class, record.path, record.current_seat,
                ("lawful_recurring_root_mirror",), "closure", "IN", "KEEP", record.path,
                (f"canonical_epoch_target:{target}", "declared recurring root mirror"), (),
            )
        return Decision(
            record.path, operative_class, record.path, record.current_seat,
            (f"epoch_{epoch}_specialized_tool",), "conflict", "UP", "MOVE", target,
            (f"filename_epoch_claim:EPOCH {epoch}",), (),
        )

    theorem_match = re.match(rules["main_theorem_pattern"], record.name, re.IGNORECASE)
    if theorem_match:
        target = f"theorems/{record.name}"
        if record.path == target:
            return Decision(
                record.path, operative_class, record.path, "theorems",
                ("main_theorem",), "closure", "IN", "KEEP", record.path,
                ("authoritative main theorem seat",), (),
            )
        return Decision(
            record.path, operative_class, record.path, record.current_seat,
            ("main_theorem",), "conflict", "UP", "MOVE", target,
            ("numbered theorem outside evidence/provenance apertures",), (),
        )

    if re.match(rules["core_ring_pattern"], record.name, re.IGNORECASE):
        target = f"core/{record.name}"
        if record.path == target:
            return Decision(
                record.path, operative_class, record.path, "core", ("core",),
                "closure", "IN", "KEEP", record.path, ("typed operator ring core seat",), (),
            )
        return Decision(
            record.path, operative_class, record.path, record.current_seat, ("core",),
            "conflict", "UP", "MOVE", target, ("typed operator ring role",), (),
        )

    if re.match(rules["main_operator_pattern"], record.name, re.IGNORECASE):
        target = f"operators/{record.name}"
        if record.path == target:
            return Decision(
                record.path, operative_class, record.path, "operators", ("operators",),
                "closure", "IN", "KEEP", record.path, ("main operator owner seat",), (),
            )
        return Decision(
            record.path, operative_class, record.path, record.current_seat, ("operators",),
            "conflict", "UP", "MOVE", target, ("main operator ownership role",), (),
        )

    if record.current_seat is not None:
        return Decision(
            record.path, operative_class, record.path, record.current_seat,
            (record.current_seat,), "closure", "IN", "KEEP", record.path,
            ("current declared seat survives every recovered structural separator",), (),
        )

    return Decision(
        record.path, operative_class, record.path, None, (), "boundary", "OUT", "CARRY", None,
        ("no description-independent singleton seat fiber recovered",),
        ("open seat fiber",),
    )


def find_consumers(target: Decision, records: list[ArtifactRecord]) -> list[str]:
    needles = {target.artifact, Path(target.artifact).name}
    consumers: list[str] = []
    for record in records:
        if record.path == target.artifact or Path(record.path).suffix.lower() not in TEXT_SUFFIXES:
            continue
        if record.size > 2 * 1024 * 1024:
            continue
        path = PIE_ROOT / Path(record.path)
        try:
            text = path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeError):
            continue
        if any(needle in text for needle in needles):
            consumers.append(record.path)
    return sorted(consumers)


def compose_decisions(decisions: list[Decision], records: list[ArtifactRecord]) -> list[Decision]:
    occupied = {record.path for record in records}
    targets: dict[str, list[str]] = defaultdict(list)
    for decision in decisions:
        if decision.dispatch == "MOVE" and decision.target_path:
            targets[decision.target_path].append(decision.artifact)

    composed: list[Decision] = []
    for decision in decisions:
        if decision.dispatch != "MOVE" or decision.target_path is None:
            composed.append(decision)
            continue

        residue = list(decision.residue)
        witnesses = list(decision.witnesses)
        if decision.target_path in occupied:
            residue.append(f"target occupied:{decision.target_path}")
        if len(targets[decision.target_path]) > 1:
            residue.append(f"target collision:{decision.target_path}")
        consumers = find_consumers(decision, records)
        if consumers:
            residue.append("consumer transport unavailable in initial compiler")
            witnesses.extend(f"consumer:{item}" for item in consumers)

        if residue:
            composed.append(
                replace(
                    decision,
                    pressure="dependency" if consumers else "conflict",
                    resolution_direction="OUT",
                    dispatch="CARRY",
                    target_path=None,
                    witnesses=tuple(witnesses),
                    residue=tuple(residue),
                )
            )
        else:
            composed.append(decision)
    return composed


def same_operation_classes(records: list[ArtifactRecord]) -> list[dict[str, Any]]:
    by_hash: dict[str, list[str]] = defaultdict(list)
    for record in records:
        if record.sha256:
            by_hash[record.sha256].append(record.path)
    return [
        {"operative_signature": digest, "lineages": sorted(paths)}
        for digest, paths in sorted(by_hash.items())
        if len(paths) > 1
    ]


def real_separators(records: list[ArtifactRecord]) -> list[dict[str, Any]]:
    by_name: dict[str, list[ArtifactRecord]] = defaultdict(list)
    for record in records:
        by_name[record.name.lower()].append(record)
    result = []
    for name, group in sorted(by_name.items()):
        hashes = {record.sha256 for record in group if record.sha256}
        if len(group) > 1 and len(hashes) > 1:
            result.append(
                {
                    "shared_presentation": name,
                    "separated_lineages": [
                        {"path": record.path, "operative_signature": record.sha256}
                        for record in sorted(group, key=lambda item: item.path)
                    ],
                }
            )
    return result


def ancestry_edges(records: list[ArtifactRecord]) -> list[dict[str, Any]]:
    families: dict[tuple[str, str], dict[tuple[int, int], set[str]]] = defaultdict(
        lambda: defaultdict(set)
    )
    for record in records:
        match = VERSION_RE.match(record.name)
        if not match:
            continue
        key = (match.group("family").lower(), match.group("suffix").lower())
        version = (int(match.group("major")), int(match.group("minor")))
        families[key][version].add(record.path)

    edges = []
    for (family, suffix), paths_by_version in sorted(families.items()):
        versions = sorted(paths_by_version)
        for left, right in zip(versions, versions[1:]):
            edges.append(
                {
                    "family": family + suffix,
                    "from_version": list(left),
                    "from_lineages": sorted(paths_by_version[left]),
                    "to_version": list(right),
                    "to_lineages": sorted(paths_by_version[right]),
                }
            )
    return edges


def seat_absences(seats: list[Seat]) -> list[dict[str, Any]]:
    result = []
    for seat in seats:
        path = PIE_ROOT / Path(seat.path)
        if not path.exists() and seat.materialize_if_missing:
            result.append(
                {
                    "seat_id": seat.id,
                    "path": seat.path,
                    "role": seat.role,
                    "pressure": "recovery",
                    "resolution_direction": "UP",
                    "dispatch": "MATERIALIZE_SEAT",
                    "witnesses": ["declared role", "absent path realization"],
                }
            )
    return result


def seat_contract_text(seat: dict[str, Any], generation_id: str) -> str:
    return "\n".join(
        [
            f"# PIE Seat: {seat['seat_id']}",
            "",
            f"Role: {seat['role']}",
            "",
            "Status: `RECOVERED EMPTY SEAT`",
            "",
            f"Materialized by generation: `{generation_id}`",
            "",
            "The directory is intentionally empty apart from this role contract.",
            "Its absence is now readable without inventing an occupant.",
            "",
            "Quite evidently cabbage.",
            "",
        ]
    )


def compile_once(
    generation_id: str,
    seat_plan: list[dict[str, Any]],
    decisions: list[Decision],
) -> list[dict[str, Any]]:
    mutations: list[dict[str, Any]] = []

    for seat in seat_plan:
        target = PIE_ROOT / Path(seat["path"])
        if target.exists():
            continue
        target.mkdir(parents=True, exist_ok=False)
        marker = target / "_SEAT.md"
        marker.write_text(seat_contract_text(seat, generation_id), encoding="utf-8")
        mutations.append(
            {
                "kind": "materialize_seat",
                "seat_id": seat["seat_id"],
                "path": seat["path"],
                "role": seat["role"],
                "lineage_event": f"{generation_id}:materialize:{seat['path']}",
            }
        )

    for decision in decisions:
        if decision.dispatch != "MOVE" or decision.target_path is None:
            continue
        source = PIE_ROOT / Path(decision.artifact)
        target = PIE_ROOT / Path(decision.target_path)
        if not source.is_file():
            raise RuntimeError(f"sealed source disappeared before compile: {decision.artifact}")
        if target.exists():
            raise RuntimeError(f"compile target became occupied: {decision.target_path}")
        target.parent.mkdir(parents=True, exist_ok=True)
        source.replace(target)
        mutations.append(
            {
                "kind": "move_artifact",
                "from": decision.artifact,
                "to": decision.target_path,
                "operative_class": decision.operative_class,
                "witnesses": list(decision.witnesses),
                "lineage_event": f"{generation_id}:move:{decision.artifact}->{decision.target_path}",
            }
        )
    return mutations


def main() -> int:
    contract = load_json(CONTRACT_PATH)
    seats = seats_from_contract(contract)

    # The generation is sealed before the current cycle creates any descendant.
    records, generation_id = freeze_generation(contract, seats)
    active_bindings = verify_active_bindings(contract)
    lawful_mirrors = load_lawful_mirrors()

    decisions = [
        base_decision(record, contract, active_bindings, lawful_mirrors)
        for record in records
    ]
    decisions = compose_decisions(decisions, records)
    seat_plan = seat_absences(seats)

    operation_classes = same_operation_classes(records)
    separators = real_separators(records)
    ancestry = ancestry_edges(records)
    residue = [asdict(item) for item in decisions if item.dispatch == "CARRY"]
    move_plan = [asdict(item) for item in decisions if item.dispatch == "MOVE"]

    out_dir = PIE_ROOT / contract["output_path"]
    out_dir.mkdir(parents=True, exist_ok=True)

    pre_receipt = {
        "schema": "pie_self_sort_precompile_v0_1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "generation_id": generation_id,
        "root": str(PIE_ROOT),
        "design": contract["design"],
        "operator_owner": contract["operator_owner"],
        "target_role": contract["target_role"],
        "theorem_program": PIE_OPERATOR.self_sort_theorem_program(),
        "bounded_contract": PIE_OPERATOR.self_sort_bounded_contract(len(records), len(seats)),
        "generate": {
            "artifact_count": len(records),
            "seat_count": len(seats),
            "active_bindings": active_bindings,
        },
        "sort_2": {
            "same_operation_classes": operation_classes,
            "real_separators": separators,
            "ancestry_edges": ancestry,
            "carried_residue": residue,
        },
        "recover": {
            "decisions": [asdict(item) for item in decisions],
            "dispatch_counts": {
                name: sum(item.dispatch == name for item in decisions)
                for name in ("KEEP", "MOVE", "CARRY")
            },
        },
        "compose": {
            "move_plan": move_plan,
            "seat_materialization_plan": seat_plan,
            "minimal_cut_size": len(move_plan) + len(seat_plan),
        },
    }
    (out_dir / "pie_self_sort_precompile_v0_1.json").write_text(
        stable_json(pre_receipt), encoding="utf-8"
    )

    # One compile. No test pass, watch loop, self-call, or automatic reseed follows.
    mutations = compile_once(generation_id, seat_plan, decisions)

    operator_decisions = [
        SelfSortDecision(
            artifact=item.artifact,
            operative_class=item.operative_class,
            lineage=item.lineage,
            current_seat=item.current_seat,
            recovered_fiber=item.recovered_fiber,
            pressure=item.pressure,
            resolution_direction=item.resolution_direction,
            dispatch=item.dispatch,
            witnesses=item.witnesses,
            residue=item.residue,
        )
        for item in decisions
    ]
    compile_packet = PIE_OPERATOR.self_sort_compile_packet(
        generation_id=generation_id,
        decisions=operator_decisions,
        move_count=len(move_plan),
        materialize_count=len(seat_plan),
        residue_count=len(residue),
        artifact_count=len(records),
        seat_count=len(seats),
    )
    runtime_closure = PIE_OPERATOR.self_sort_runtime_closure(
        generation_id=generation_id,
        descendants=(
            f"artifacts:{len(records)}",
            f"declared_seats:{len(seats)}",
            f"active_bindings:{len(active_bindings)}",
        ),
        same_operation_classes=(f"classes:{len(operation_classes)}",),
        real_separators=(f"separators:{len(separators)}",),
        ancestry_edges=(f"edges:{len(ancestry)}",),
        carried_residue=(f"fibers:{len(residue)}",),
        recovered_class="PIE repository role-and-seat operative class",
        executable_state=f"mutations:{len(mutations)}",
        next_routes=("deliberate future reseed only",),
    )

    closure = {
        "schema": "pie_self_sort_closure_v0_1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "generation_id": generation_id,
        "status": compile_packet.closure_read,
        "compile_packet": asdict(compile_packet),
        "runtime_closure": asdict(runtime_closure),
        "mutations": mutations,
        "carried_residue": residue,
        "heredity_packet": {
            "E": "artifact descendant export",
            "T": "active binding, ancestry, and temporal-pullback transport",
            "S": "Sort_2",
            "R": "target-indexed operative seat-fiber recovery",
            "C": "whole-repository placement composition",
            "K": "one-shot filesystem realization",
            "P": "design + operator + contract + orchestrator remain recoverable",
            "Prov": "precompile receipt + mutation lineage",
            "rho": "carried_residue",
        },
        "reseed": {
            "exported_as_route": True,
            "invoked": False,
        },
    }
    (out_dir / "pie_self_sort_closure_v0_1.json").write_text(
        stable_json(closure), encoding="utf-8"
    )
    (out_dir / "pie_self_sort_mutation_ledger_v0_1.json").write_text(
        stable_json(mutations), encoding="utf-8"
    )
    (out_dir / "pie_self_sort_residue_v0_1.json").write_text(
        stable_json(residue), encoding="utf-8"
    )
    summary = {
        "generation_id": generation_id,
        "status": compile_packet.closure_read,
        "artifact_count": len(records),
        "seat_count": len(seats),
        "materialized_seat_count": sum(item["kind"] == "materialize_seat" for item in mutations),
        "moved_artifact_count": sum(item["kind"] == "move_artifact" for item in mutations),
        "carried_residue_count": len(residue),
        "automatic_reseed": False,
    }
    print(stable_json(summary), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
