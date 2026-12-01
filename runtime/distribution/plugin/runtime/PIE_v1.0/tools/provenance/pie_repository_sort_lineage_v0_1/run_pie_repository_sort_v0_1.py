from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any, Iterable


VERSION_RE = re.compile(r"^(?P<family>.*?)(?:_v(?P<major>\d+)_(?P<minor>\d+))(?P<suffix>\.[^.]+)$", re.IGNORECASE)


@dataclass(frozen=True)
class Seat:
    id: str
    path: str
    role: str
    required: bool


def stable_json(payload: Any) -> str:
    return json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=True) + "\n"


def rel_text(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def load_policy(path: Path) -> tuple[dict[str, Any], list[Seat]]:
    policy = load_json(path)
    seats = [
        Seat(
            id=item["id"],
            path=item["path"].strip("/"),
            role=item["role"],
            required=bool(item.get("required", False)),
        )
        for item in policy["declared_seats"]
    ]
    return policy, seats


def should_ignore(relative: Path, ignore_names: set[str]) -> bool:
    return any(part in ignore_names for part in relative.parts)


def iter_artifacts(root: Path, ignore_names: set[str]) -> Iterable[Path]:
    for path in sorted(root.rglob("*"), key=lambda item: item.as_posix().lower()):
        relative = path.relative_to(root)
        if should_ignore(relative, ignore_names):
            continue
        if path.is_file():
            yield path


def declared_seat_for(relative: Path, seats: list[Seat]) -> Seat | None:
    relative_text = relative.as_posix()
    matches = [
        seat
        for seat in seats
        if relative_text == seat.path or relative_text.startswith(seat.path + "/")
    ]
    if not matches:
        return None
    return max(matches, key=lambda seat: len(seat.path))


def mirror_paths(root: Path, registry_relative: str) -> set[str]:
    registry = root / registry_relative
    if not registry.exists():
        return set()
    data = load_json(registry)
    result: set[str] = set()
    for item in data.get("root_main_tool_duplicates", []):
        duplicate = Path(item["duplicate_path"])
        try:
            result.add(rel_text(duplicate, root))
        except ValueError:
            continue
    return result


def expected_epoch_tool_path(filename: str, epoch: int) -> str:
    if filename.startswith(f"run_epoch_{epoch}_to_epoch_"):
        return f"EPOCH {epoch}/specialized tools/transitions/{filename}"
    return f"EPOCH {epoch}/specialized tools/{filename}"


def recover_canonical_seat(
    relative: Path,
    policy: dict[str, Any],
    seats: list[Seat],
    lawful_mirrors: set[str],
) -> dict[str, Any]:
    relative_text = relative.as_posix()
    filename = relative.name
    rules = policy["dynamic_rules"]
    provenance = any(
        relative_text == prefix or relative_text.startswith(prefix.rstrip("/") + "/")
        for prefix in policy.get("provenance_prefixes", [])
    )

    epoch_match = re.match(rules["epoch_tool_pattern"], filename, re.IGNORECASE)
    theorem_match = re.match(rules["theorem_pattern"], filename, re.IGNORECASE)

    if epoch_match:
        epoch = int(epoch_match.group(1))
        canonical = expected_epoch_tool_path(filename, epoch)
        if relative_text == canonical:
            return {"status": "seated", "canonical_path": canonical, "reason": "epoch-specialized canonical tool home"}
        if relative_text in lawful_mirrors:
            return {"status": "lawful_mirror", "canonical_path": canonical, "reason": "declared recurring root mirror"}
        return {"status": "misplaced", "canonical_path": canonical, "reason": "epoch-specialized tool outside its canonical epoch home"}

    if theorem_match:
        theorem_number = int(theorem_match.group(1))
        canonical = f"theorems/{filename}"
        if relative_text == canonical:
            return {"status": "seated", "canonical_path": canonical, "reason": "main numbered theorem seat"}
        if provenance:
            return {"status": "provenance", "canonical_path": canonical, "reason": "retained theorem derivation/provenance artifact"}
        if theorem_number <= 3 and relative_text.startswith("CABBAGE UNIVERSE/theory/"):
            return {"status": "canonical_source", "canonical_path": relative_text, "reason": "Theorem 1-3 canonical source lineage"}
        return {"status": "misplaced", "canonical_path": canonical, "reason": "numbered theorem outside the main seat"}

    if re.match(rules["core_pattern"], filename, re.IGNORECASE):
        canonical = f"core/{filename}"
        return {
            "status": "seated" if relative_text == canonical else "misplaced",
            "canonical_path": canonical,
            "reason": "typed operator ring belongs to core",
        }

    if re.match(rules["operator_pattern"], filename, re.IGNORECASE):
        canonical = f"operators/{filename}"
        return {
            "status": "seated" if relative_text == canonical else "misplaced",
            "canonical_path": canonical,
            "reason": "main operator implementation belongs to operators",
        }

    seat = declared_seat_for(relative, seats)
    if seat is not None:
        return {
            "status": "seated_by_surface",
            "canonical_path": relative_text,
            "seat_id": seat.id,
            "reason": seat.role,
        }

    if len(relative.parts) == 1 and filename in set(policy.get("allowed_root_files", [])):
        return {"status": "root_contract", "canonical_path": relative_text, "reason": "declared root contract file"}

    if relative.parts and re.match(r"^EPOCH \d+$", relative.parts[0], re.IGNORECASE):
        return {
            "status": "epoch_local_residue",
            "canonical_path": relative_text,
            "reason": "artifact remains inside its pressure-specific epoch workspace",
        }

    return {
        "status": "unclassified_residue",
        "canonical_path": None,
        "reason": "no declared seat or high-confidence dynamic rule",
    }


def file_digest(path: Path, limit: int) -> tuple[str | None, str]:
    size = path.stat().st_size
    if size > limit:
        return None, "over_hash_limit"
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest(), "hashed"


def content_and_name_classes(records: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    by_hash: dict[str, list[dict[str, Any]]] = defaultdict(list)
    by_name: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for record in records:
        if record["sha256"]:
            by_hash[record["sha256"]].append(record)
        by_name[record["name"].lower()].append(record)

    exact = [
        {
            "sha256": digest,
            "paths": sorted(item["path"] for item in group),
            "statuses": sorted({item["placement"]["status"] for item in group}),
        }
        for digest, group in by_hash.items()
        if len(group) > 1
    ]
    exact.sort(key=lambda item: item["paths"])

    distinctions = []
    for name, group in by_name.items():
        hashes = {item["sha256"] for item in group if item["sha256"]}
        if len(group) > 1 and len(hashes) > 1:
            distinctions.append(
                {
                    "name": name,
                    "presentations": [
                        {"path": item["path"], "sha256": item["sha256"]}
                        for item in sorted(group, key=lambda row: row["path"])
                    ],
                }
            )
    distinctions.sort(key=lambda item: item["name"])
    return exact, distinctions


def ancestry_edges(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    families: dict[tuple[str, str], list[tuple[tuple[int, int], str]]] = defaultdict(list)
    for record in records:
        match = VERSION_RE.match(record["name"])
        if not match:
            continue
        family = match.group("family").lower()
        suffix = match.group("suffix").lower()
        version = (int(match.group("major")), int(match.group("minor")))
        families[(family, suffix)].append((version, record["path"]))

    edges: list[dict[str, Any]] = []
    for (family, suffix), items in families.items():
        ordered = sorted(set(items))
        for left, right in zip(ordered, ordered[1:]):
            edges.append(
                {
                    "family": family + suffix,
                    "from_version": list(left[0]),
                    "from_path": left[1],
                    "to_version": list(right[0]),
                    "to_path": right[1],
                }
            )
    return edges


def seat_inventory(root: Path, seats: list[Seat]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    inventory = []
    empty = []
    for seat in seats:
        path = root / seat.path
        if not path.exists():
            state = "missing"
            occupant_count = 0
        else:
            occupants = [
                item
                for item in path.iterdir()
                if item.name != "_SEAT.md" and item.name not in {"__pycache__", ".pytest_cache"}
            ]
            occupant_count = len(occupants)
            state = "empty" if occupant_count == 0 else "occupied"
        item = {
            "id": seat.id,
            "path": seat.path,
            "role": seat.role,
            "required": seat.required,
            "state": state,
            "occupant_count": occupant_count,
        }
        inventory.append(item)
        if state != "occupied":
            empty.append(item)
    return inventory, empty


def render_intent_surface(receipt: dict[str, Any]) -> str:
    lines = [
        "# PIE Repository Intent Surface v0.1",
        "",
        receipt["policy_intent"]["system"],
        "",
        "## Sorting contract",
        "",
        receipt["policy_intent"]["sorting"],
        "",
        "## Declared seats",
        "",
    ]
    for seat in receipt["seat_inventory"]:
        lines.append(
            f"- `{seat['path']}/` -> {seat['role']} "
            f"[`{seat['state']}`, occupants={seat['occupant_count']}]"
        )
    lines.extend(["", "## Visible empty seats", ""])
    if receipt["empty_seats"]:
        for seat in receipt["empty_seats"]:
            lines.append(f"- `{seat['path']}/` -> {seat['role']} (`{seat['state']}`)")
    else:
        lines.append("- none")
    lines.extend(["", "## Placement summary", ""])
    for status, count in sorted(receipt["summary"]["placement_counts"].items()):
        lines.append(f"- `{status}`: {count}")
    lines.extend(["", "## Next lawful actions", ""])
    if receipt["move_plan"]:
        lines.append("- Review `move_plan` before any physical relocation.")
    if receipt["empty_seats"]:
        lines.append("- Decide which visible empty seats should be materialized or explicitly refused.")
    if receipt["sort_residue"]:
        lines.append("- Classify carried `sort_residue`; do not guess or delete it.")
    if not receipt["move_plan"] and not receipt["empty_seats"] and not receipt["sort_residue"]:
        lines.append("- Seat map is operatively closed on the declared policy.")
    return "\n".join(lines) + "\n"


def build_receipt(root: Path, policy_path: Path) -> dict[str, Any]:
    policy, seats = load_policy(policy_path)
    ignore_names = set(policy.get("ignore", []))
    lawful_mirrors = mirror_paths(root, policy.get("mirror_registry", ""))
    hash_limit = int(policy.get("large_file_hash_limit_bytes", 16 * 1024 * 1024))

    records: list[dict[str, Any]] = []
    placement_counts: dict[str, int] = defaultdict(int)
    for path in iter_artifacts(root, ignore_names):
        relative = path.relative_to(root)
        digest, hash_status = file_digest(path, hash_limit)
        placement = recover_canonical_seat(relative, policy, seats, lawful_mirrors)
        placement_counts[placement["status"]] += 1
        records.append(
            {
                "name": path.name,
                "path": relative.as_posix(),
                "size": path.stat().st_size,
                "sha256": digest,
                "hash_status": hash_status,
                "placement": placement,
            }
        )

    exact_classes, distinctions = content_and_name_classes(records)
    ancestry = ancestry_edges(records)
    inventory, empty = seat_inventory(root, seats)
    misplaced = [record for record in records if record["placement"]["status"] == "misplaced"]
    residue = [
        record
        for record in records
        if record["placement"]["status"] in {"unclassified_residue", "epoch_local_residue"}
    ]
    move_plan = [
        {
            "from": record["path"],
            "to": record["placement"]["canonical_path"],
            "reason": record["placement"]["reason"],
            "blocked_if_target_exists": True,
        }
        for record in misplaced
    ]

    return {
        "schema": "pie_repository_sort_receipt_v0_1",
        "date": str(date.today()),
        "root": str(root),
        "policy": rel_text(policy_path, root),
        "policy_intent": policy["intent"],
        "sort_2": {
            "same_operation_classes": exact_classes,
            "real_distinctions": distinctions,
            "ancestry_edges": ancestry,
            "sort_residue_count": len(residue),
        },
        "seat_inventory": inventory,
        "empty_seats": empty,
        "misplaced_artifacts": misplaced,
        "sort_residue": residue,
        "move_plan": move_plan,
        "summary": {
            "artifact_count": len(records),
            "placement_counts": dict(sorted(placement_counts.items())),
            "exact_content_class_count": len(exact_classes),
            "real_same_name_distinction_count": len(distinctions),
            "ancestry_edge_count": len(ancestry),
            "empty_seat_count": len(empty),
            "misplaced_count": len(misplaced),
            "sort_residue_count": len(residue),
        },
        "compile_boundary": "audit_and_plan_only_no_moves_or_deletes",
    }


def write_outputs(receipt: dict[str, Any], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "pie_repository_sort_receipt_v0_1.json").write_text(stable_json(receipt), encoding="utf-8")
    (out_dir / "empty_seats_v0_1.json").write_text(stable_json(receipt["empty_seats"]), encoding="utf-8")
    (out_dir / "misplaced_artifacts_v0_1.json").write_text(
        stable_json(receipt["misplaced_artifacts"]), encoding="utf-8"
    )
    (out_dir / "move_plan_v0_1.json").write_text(stable_json(receipt["move_plan"]), encoding="utf-8")
    (out_dir / "PIE_REPOSITORY_INTENT_SURFACE_v0_1.md").write_text(
        render_intent_surface(receipt), encoding="utf-8"
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Recover PIE artifact seats and expose repository holes.")
    default_root = Path(__file__).resolve().parents[1]
    parser.add_argument("--root", type=Path, default=default_root)
    parser.add_argument(
        "--policy",
        type=Path,
        default=Path(__file__).with_name("PIE_REPOSITORY_SORT_POLICY_v0_1.json"),
    )
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--check", action="store_true", help="Return nonzero when high-confidence misplacements exist.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    root = args.root.resolve()
    policy_path = args.policy.resolve()
    out_dir = args.out.resolve() if args.out else root / "runs" / "pie_repository_sort_v0_1"
    receipt = build_receipt(root, policy_path)
    write_outputs(receipt, out_dir)
    print(stable_json(receipt["summary"]), end="")
    if args.check and receipt["misplaced_artifacts"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
