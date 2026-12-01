from __future__ import annotations

import argparse
import importlib.util
import sys
from pathlib import Path
from typing import Any, Iterable


BASE_PATH = Path(__file__).with_name("run_pie_repository_sort_v0_2.py")
SPEC = importlib.util.spec_from_file_location("pie_repository_sort_v0_2_base", BASE_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"Cannot load {BASE_PATH}")
BASE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = BASE
SPEC.loader.exec_module(BASE)
ORIGINAL_ITER_ARTIFACTS = BASE.BASE.iter_artifacts


def stable_artifacts(root: Path, ignore_names: set[str]) -> Iterable[Path]:
    """Exclude this tool's own descendant receipts from its candidate field."""
    for path in ORIGINAL_ITER_ARTIFACTS(root, ignore_names):
        relative = path.relative_to(root)
        if (
            len(relative.parts) >= 2
            and relative.parts[0].lower() == "runs"
            and relative.parts[1].lower().startswith("pie_repository_sort_v")
        ):
            continue
        yield path


def verify_active_bindings(root: Path, manifest_path: Path) -> list[dict[str, Any]]:
    manifest = BASE.BASE.load_json(manifest_path)
    verified: list[dict[str, Any]] = []
    for binding in manifest.get("bindings", []):
        target_relative = Path(binding["path"])
        target = root / target_relative
        consumers = []
        for consumer_text in binding.get("verified_consumers", []):
            consumer_relative = Path(consumer_text)
            consumer = root / consumer_relative
            if not consumer.is_file():
                continue
            try:
                source = consumer.read_text(encoding="utf-8-sig")
            except (OSError, UnicodeError):
                continue
            if target_relative.as_posix() in source or target_relative.name in source:
                consumers.append(consumer_relative.as_posix())

        verified.append(
            {
                "path": target_relative.as_posix(),
                "role": binding["role"],
                "target_exists": target.is_file(),
                "declared_consumer_count": len(binding.get("verified_consumers", [])),
                "verified_consumers": sorted(consumers),
                "binding_holds": target.is_file() and bool(consumers),
                "placement_consequence": binding.get("placement_consequence"),
            }
        )
    return verified


def build_receipt(root: Path, policy_path: Path, bindings_path: Path) -> dict[str, Any]:
    original_iter = BASE.BASE.iter_artifacts
    BASE.BASE.iter_artifacts = stable_artifacts
    try:
        receipt = BASE.build_receipt(root, policy_path)
    finally:
        BASE.BASE.iter_artifacts = original_iter

    # Numbered theorem evidence remains evidence. Its filename names the
    # theorem pair it tests; it does not claim a new main-theorem seat.
    evidence_artifacts = []
    remaining_misplaced = []
    for record in receipt["misplaced_artifacts"]:
        if record["path"].lower().startswith("theorems/evidence/"):
            record["placement"] = {
                "status": "seated_evidence",
                "canonical_path": record["path"],
                "reason": "theorem test or collision evidence in the declared evidence subseat",
            }
            evidence_artifacts.append(record)
        else:
            remaining_misplaced.append(record)

    if evidence_artifacts:
        evidence_paths = {record["path"] for record in evidence_artifacts}
        counts = receipt["summary"]["placement_counts"]
        counts["misplaced"] -= len(evidence_artifacts)
        if counts["misplaced"] == 0:
            del counts["misplaced"]
        counts["seated_evidence"] = counts.get("seated_evidence", 0) + len(evidence_artifacts)
        receipt["misplaced_artifacts"] = remaining_misplaced
        receipt["move_plan"] = [
            move for move in receipt["move_plan"] if move["from"] not in evidence_paths
        ]
        receipt["summary"]["misplaced_count"] = len(remaining_misplaced)

    bindings = verify_active_bindings(root, bindings_path)
    binding_by_path = {
        item["path"]: item for item in bindings if item["binding_holds"]
    }
    remaining_residue = []
    promoted = []
    for record in receipt["sort_residue"]:
        binding = binding_by_path.get(record["path"])
        if binding is None:
            remaining_residue.append(record)
            continue
        record["placement"] = {
            "status": "active_root_binding",
            "canonical_path": record["path"],
            "reason": binding["role"],
            "verified_consumers": binding["verified_consumers"],
        }
        promoted.append(record)

    promoted_count = len(promoted)
    counts = receipt["summary"]["placement_counts"]
    if promoted_count:
        counts["unclassified_residue"] -= promoted_count
        if counts["unclassified_residue"] == 0:
            del counts["unclassified_residue"]
        counts["active_root_binding"] = counts.get("active_root_binding", 0) + promoted_count
        receipt["sort_residue"] = remaining_residue
        receipt["sort_2"]["sort_residue_count"] = len(remaining_residue)
        receipt["summary"]["sort_residue_count"] = len(remaining_residue)

    receipt["schema"] = "pie_repository_sort_receipt_v0_3"
    receipt["active_root_bindings"] = bindings
    receipt["active_binding_artifacts"] = promoted
    receipt["theorem_evidence_artifacts"] = evidence_artifacts
    receipt["repair_of"] = {
        "artifact": "tools/run_pie_repository_sort_v0_2.py",
        "corrections": [
            "verified active root bindings close otherwise unclassified root residue",
            "sorter-generated receipts are outside the candidate field",
        ],
    }
    return receipt


def write_outputs(receipt: dict[str, Any], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    stable_json = BASE.BASE.stable_json
    (out_dir / "pie_repository_sort_receipt_v0_3.json").write_text(
        stable_json(receipt), encoding="utf-8"
    )
    (out_dir / "empty_seats_v0_3.json").write_text(
        stable_json(receipt["empty_seats"]), encoding="utf-8"
    )
    (out_dir / "misplaced_artifacts_v0_3.json").write_text(
        stable_json(receipt["misplaced_artifacts"]), encoding="utf-8"
    )
    (out_dir / "move_plan_v0_3.json").write_text(
        stable_json(receipt["move_plan"]), encoding="utf-8"
    )
    (out_dir / "active_root_bindings_v0_3.json").write_text(
        stable_json(receipt["active_root_bindings"]), encoding="utf-8"
    )
    surface = BASE.BASE.render_intent_surface(receipt).replace(
        "# PIE Repository Intent Surface v0.1", "# PIE Repository Intent Surface v0.3", 1
    )
    (out_dir / "PIE_REPOSITORY_INTENT_SURFACE_v0_3.md").write_text(
        surface, encoding="utf-8"
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Recover PIE seats with epoch roles, active bindings, and stable self-exclusion."
    )
    default_root = Path(__file__).resolve().parents[1]
    parser.add_argument("--root", type=Path, default=default_root)
    parser.add_argument(
        "--policy",
        type=Path,
        default=Path(__file__).with_name("PIE_REPOSITORY_SORT_POLICY_v0_1.json"),
    )
    parser.add_argument(
        "--bindings",
        type=Path,
        default=Path(__file__).with_name("PIE_ACTIVE_ROOT_BINDINGS_v0_1.json"),
    )
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--check", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    root = args.root.resolve()
    out_dir = args.out.resolve() if args.out else root / "runs" / "pie_repository_sort_v0_3"
    receipt = build_receipt(root, args.policy.resolve(), args.bindings.resolve())
    write_outputs(receipt, out_dir)
    print(BASE.BASE.stable_json(receipt["summary"]), end="")
    if args.check and receipt["misplaced_artifacts"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
