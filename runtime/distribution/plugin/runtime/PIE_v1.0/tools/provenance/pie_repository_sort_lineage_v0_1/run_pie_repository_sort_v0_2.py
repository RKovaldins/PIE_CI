from __future__ import annotations

import argparse
import importlib.util
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path
from typing import Any


BASE_PATH = Path(__file__).with_name("run_pie_repository_sort_v0_1.py")
SPEC = importlib.util.spec_from_file_location("pie_repository_sort_v0_1_base", BASE_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"Cannot load {BASE_PATH}")
BASE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = BASE
SPEC.loader.exec_module(BASE)


def recover_canonical_seat(
    relative: Path,
    policy: dict[str, Any],
    seats: list[Any],
    lawful_mirrors: set[str],
) -> dict[str, Any]:
    """Recover placement with container role taking precedence over name shape."""
    relative_text = relative.as_posix()
    rules = policy["dynamic_rules"]
    epoch_name_match = BASE.re.match(rules["epoch_tool_pattern"], relative.name, BASE.re.IGNORECASE)
    epoch_home_match = (
        BASE.re.match(r"^EPOCH (\d+)$", relative.parts[0], BASE.re.IGNORECASE)
        if relative.parts
        else None
    )

    if epoch_home_match:
        containing_epoch = int(epoch_home_match.group(1))
        if epoch_name_match and int(epoch_name_match.group(1)) != containing_epoch:
            claimed_epoch = int(epoch_name_match.group(1))
            return {
                "status": "misplaced",
                "canonical_path": BASE.expected_epoch_tool_path(relative.name, claimed_epoch),
                "reason": (
                    f"filename claims EPOCH {claimed_epoch} while artifact is seated "
                    f"inside EPOCH {containing_epoch}"
                ),
            }

        local_role = relative.parts[1].lower() if len(relative.parts) > 1 else "epoch root"
        return {
            "status": "epoch_local",
            "canonical_path": relative_text,
            "reason": f"lawful {local_role} role inside pressure-specific EPOCH {containing_epoch}",
        }

    return BASE.recover_canonical_seat(relative, policy, seats, lawful_mirrors)


def ancestry_edges(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Connect adjacent versions without inventing ancestry between mirrors."""
    families: dict[tuple[str, str], dict[tuple[int, int], set[str]]] = defaultdict(
        lambda: defaultdict(set)
    )
    for record in records:
        match = BASE.VERSION_RE.match(record["name"])
        if not match:
            continue
        key = (match.group("family").lower(), match.group("suffix").lower())
        version = (int(match.group("major")), int(match.group("minor")))
        families[key][version].add(record["path"])

    edges: list[dict[str, Any]] = []
    for (family, suffix), paths_by_version in families.items():
        versions = sorted(paths_by_version)
        for left, right in zip(versions, versions[1:]):
            edges.append(
                {
                    "family": family + suffix,
                    "from_version": list(left),
                    "from_paths": sorted(paths_by_version[left]),
                    "to_version": list(right),
                    "to_paths": sorted(paths_by_version[right]),
                }
            )
    return edges


def build_receipt(root: Path, policy_path: Path) -> dict[str, Any]:
    policy, seats = BASE.load_policy(policy_path)
    ignore_names = set(policy.get("ignore", []))
    lawful_mirrors = BASE.mirror_paths(root, policy.get("mirror_registry", ""))
    hash_limit = int(policy.get("large_file_hash_limit_bytes", 16 * 1024 * 1024))

    records: list[dict[str, Any]] = []
    placement_counts: dict[str, int] = defaultdict(int)
    for path in BASE.iter_artifacts(root, ignore_names):
        relative = path.relative_to(root)
        digest, hash_status = BASE.file_digest(path, hash_limit)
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

    exact_classes, distinctions = BASE.content_and_name_classes(records)
    ancestry = ancestry_edges(records)
    inventory, empty = BASE.seat_inventory(root, seats)
    misplaced = [record for record in records if record["placement"]["status"] == "misplaced"]
    residue = [
        record
        for record in records
        if record["placement"]["status"] == "unclassified_residue"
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
        "schema": "pie_repository_sort_receipt_v0_2",
        "date": str(date.today()),
        "root": str(root),
        "policy": BASE.rel_text(policy_path, root),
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
        "repair_of": {
            "artifact": "tools/run_pie_repository_sort_v0_1.py",
            "failure": "filename resemblance outranked lawful epoch-local role",
            "correction": "container role first; filename only separates a cross-epoch contradiction",
        },
    }


def write_outputs(receipt: dict[str, Any], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "pie_repository_sort_receipt_v0_2.json").write_text(
        BASE.stable_json(receipt), encoding="utf-8"
    )
    (out_dir / "empty_seats_v0_2.json").write_text(
        BASE.stable_json(receipt["empty_seats"]), encoding="utf-8"
    )
    (out_dir / "misplaced_artifacts_v0_2.json").write_text(
        BASE.stable_json(receipt["misplaced_artifacts"]), encoding="utf-8"
    )
    (out_dir / "move_plan_v0_2.json").write_text(
        BASE.stable_json(receipt["move_plan"]), encoding="utf-8"
    )
    surface = BASE.render_intent_surface(receipt).replace(
        "# PIE Repository Intent Surface v0.1", "# PIE Repository Intent Surface v0.2", 1
    )
    (out_dir / "PIE_REPOSITORY_INTENT_SURFACE_v0_2.md").write_text(surface, encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Recover PIE artifact seats, preserve epoch roles, and expose repository holes."
    )
    default_root = Path(__file__).resolve().parents[1]
    parser.add_argument("--root", type=Path, default=default_root)
    parser.add_argument(
        "--policy",
        type=Path,
        default=Path(__file__).with_name("PIE_REPOSITORY_SORT_POLICY_v0_1.json"),
    )
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Return nonzero when high-confidence misplacements exist.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    root = args.root.resolve()
    policy_path = args.policy.resolve()
    out_dir = args.out.resolve() if args.out else root / "runs" / "pie_repository_sort_v0_2"
    receipt = build_receipt(root, policy_path)
    write_outputs(receipt, out_dir)
    print(BASE.stable_json(receipt["summary"]), end="")
    if args.check and receipt["misplaced_artifacts"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
