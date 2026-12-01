from __future__ import annotations

import argparse
import importlib.util
import itertools
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Iterable


BASE_PATH = Path(__file__).with_name("run_pie_repository_sort_v0_3.py")
SPEC = importlib.util.spec_from_file_location("pie_repository_sort_v0_3_base", BASE_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"Cannot load {BASE_PATH}")
BASE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = BASE
SPEC.loader.exec_module(BASE)

ROOT_SURFACE = getattr(getattr(BASE, 'BASE', None), 'BASE', None) or getattr(BASE, 'BASE', None) or BASE

ACTIVE_FIELDS = (
    "active_binding_artifacts",
    "theorem_evidence_artifacts",
    "misplaced_artifacts",
    "sort_residue",
)


def normalize_path(text: str) -> str:
    return text.replace("\\", "/").lower()


def detect_same_same_family(path_text: str) -> str:
    path = normalize_path(path_text)
    if "theorems/evidence" in path and (
        "theorem_4" in path or "theorem_10" in path or "theorem_11" in path or "null" in path
    ):
        return "null_closure_fixed_point"
    if "theorems/evidence" in path and ("hessian" in path or "spectral" in path or "tail_end" in path):
        return "spectral_recovery_signature"
    if "lane_b" in path or "lane_a" in path or "lane_x" in path or "lane_q" in path:
        return "world_observer_runtime"
    if "cabbage universe" in path:
        return "runtime_play_surface"
    if "constants" in path or "omega" in path or "fine_tuning" in path or "z0" in path or "beta" in path:
        return "constants_reconciliation"
    if "doodle" in path or "projector" in path or "geometry" in path or "spinny" in path:
        return "geometry_reorganization"
    if "pair_receipts" in path or "staged_pair" in path or "theory" in path or "atlas" in path:
        return "theory_reconciliation"
    return "untyped_active_field"


def detect_order(path_text: str) -> int:
    path = normalize_path(path_text)
    if (
        "hessian" in path
        or "second_order" in path
        or "spectral" in path
        or "theorem_10" in path
        or "theorem_11" in path
        or "theorem_4" in path
        or "collision" in path
    ):
        return 2
    if "compare" in path or "pair" in path or "separator" in path or "staged" in path:
        return 1
    return 0


def detect_compare_chart(path_text: str) -> str:
    path = normalize_path(path_text)
    if "lane_b" in path or "lane_a" in path or "lane_x" in path or "lane_q" in path:
        return "runtime_lane_chart"
    if "constants" in path or "omega" in path or "fine_tuning" in path or "z0" in path or "beta" in path:
        return "constants_chart"
    if "theorems/evidence" in path:
        return "theorem_signature_chart"
    if "pair_receipts" in path or "staged_pair" in path or "atlas" in path:
        return "theory_same_same_chart"
    if "doodle" in path or "projector" in path or "geometry" in path:
        return "geometry_witness_chart"
    return "untyped_chart"


def detect_null_aperture_face(path_text: str) -> str:
    path = normalize_path(path_text)
    if "theorem_4" in path or "null_aperture" in path:
        return "explicit_null"
    if "theorem_10" in path or "theorem_11" in path or "fixed_point" in path or "closure" in path:
        return "inherited_null"
    if "constants" in path or "lane_" in path or "cabbage universe" in path:
        return "masked_null"
    return "not_read"


def detect_residue_mode(record: dict[str, Any], path_text: str) -> str:
    path = normalize_path(path_text)
    status = (
        record.get("placement", {}).get("status")
        or record.get("status")
        or record.get("_source_field")
        or "unknown"
    )
    status_text = normalize_path(str(status))
    if "active_root_binding" in status_text:
        return "claimed_root_carry"
    if "residue" in path or "debt" in path or "carry" in path or "alias" in path:
        return "explicit_carry"
    if "theorems/evidence" in path:
        return "evidence_carry"
    if "misplaced" in status_text:
        return "seat_unresolved"
    return "clean_or_untyped"


def iter_active_records(receipt: dict[str, Any]) -> Iterable[dict[str, Any]]:
    for field in ACTIVE_FIELDS:
        for record in receipt.get(field, []):
            cloned = dict(record)
            cloned["_source_field"] = field
            yield cloned


def build_hessian_tag(record: dict[str, Any]) -> dict[str, Any]:
    path = record.get("path") or record.get("from") or record.get("name") or "unknown"
    same_same_family = detect_same_same_family(path)
    order = detect_order(path)
    compare_chart = detect_compare_chart(path)
    null_face = detect_null_aperture_face(path)
    residue_mode = detect_residue_mode(record, path)
    hessian_ready = (
        order == 2
        and same_same_family != "untyped_active_field"
        and compare_chart != "untyped_chart"
    )
    collision_key = f"{same_same_family}|{compare_chart}|order_{order}"
    blocked_reason = None if hessian_ready else "missing_same_same_or_second_order_read"
    return {
        "path": path,
        "name": record.get("name", Path(path).name),
        "source_field": record.get("_source_field"),
        "seat_status": record.get("placement", {}).get("status", "unknown"),
        "same_same_family": same_same_family,
        "order": order,
        "compare_chart": compare_chart,
        "null_aperture_face": null_face,
        "residue_mode": residue_mode,
        "hessian_ready": hessian_ready,
        "collision_key": collision_key,
        "blocked_reason": blocked_reason,
    }


def build_receipt(root: Path, policy_path: Path, bindings_path: Path) -> dict[str, Any]:
    receipt = BASE.build_receipt(root, policy_path, bindings_path)

    tags = [build_hessian_tag(record) for record in iter_active_records(receipt)]

    clusters: dict[str, list[str]] = defaultdict(list)
    ready_groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    blocked = []
    for tag in tags:
        clusters[tag["same_same_family"]].append(tag["path"])
        if tag["hessian_ready"]:
            ready_groups[tag["collision_key"]].append(tag)
        else:
            blocked.append(tag)

    same_same_clusters = [
        {
            "same_same_family": family,
            "member_count": len(paths),
            "paths": sorted(paths),
        }
        for family, paths in sorted(clusters.items())
    ]

    collision_queue = []
    for key, group in sorted(ready_groups.items()):
        if len(group) < 2:
            continue
        exemplar = group[0]
        pair_count = 0
        for left, right in itertools.combinations(sorted(group, key=lambda item: item["path"]), 2):
            collision_queue.append(
                {
                    "collision_key": key,
                    "left": left["path"],
                    "right": right["path"],
                    "same_same_family": exemplar["same_same_family"],
                    "compare_chart": exemplar["compare_chart"],
                    "order": exemplar["order"],
                    "left_null_aperture_face": left["null_aperture_face"],
                    "right_null_aperture_face": right["null_aperture_face"],
                    "residue_modes": sorted({left["residue_mode"], right["residue_mode"]}),
                }
            )
            pair_count += 1
            if pair_count >= 24:
                break

    receipt["schema"] = "pie_repository_sort_receipt_v0_4"
    receipt["hessian_tagged_artifacts"] = tags
    receipt["same_same_clusters"] = same_same_clusters
    receipt["hessian_collision_queue"] = collision_queue
    receipt["hessian_blocked_artifacts"] = blocked
    receipt["hessian_sort_contract"] = {
        "direct": "sort emits seat plus same-same family, compare chart, order, null-aperture face, residue mode, and collision queue",
        "law": "sorting does not run Hessian; it exports Hessian-admission passports while preserving move logic",
    }
    receipt["summary"]["hessian_tagged_count"] = len(tags)
    receipt["summary"]["hessian_ready_count"] = sum(1 for tag in tags if tag["hessian_ready"])
    receipt["summary"]["hessian_collision_pair_count"] = len(collision_queue)
    receipt["repair_of"] = {
        "artifact": "tools/provenance/pie_repository_sort_lineage_v0_1/run_pie_repository_sort_v0_3.py",
        "corrections": [
            "active sort records now export Hessian-collision passports during seat recovery",
            "same-same cluster summary and second-order collision queue are seated as sidecars",
        ],
    }
    return receipt


def render_surface(receipt: dict[str, Any]) -> str:
    surface = ROOT_SURFACE.render_intent_surface(receipt).replace(
        "# PIE Repository Intent Surface v0.1", "# PIE Repository Intent Surface v0.4", 1
    )
    hessian_bits = [
        "",
        "## Hessian Collision Surface",
        f"- Tagged active artifacts: {receipt['summary']['hessian_tagged_count']}",
        f"- Hessian-ready artifacts: {receipt['summary']['hessian_ready_count']}",
        f"- Collision pairs exported: {receipt['summary']['hessian_collision_pair_count']}",
    ]
    top_clusters = receipt["same_same_clusters"][:6]
    if top_clusters:
        hessian_bits.append("- Same-same clusters:")
        for cluster in top_clusters:
            hessian_bits.append(
                f"  - {cluster['same_same_family']}: {cluster['member_count']}"
            )
    return surface + "\n" + "\n".join(hessian_bits) + "\n"


def write_outputs(receipt: dict[str, Any], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    stable_json = ROOT_SURFACE.stable_json
    (out_dir / "pie_repository_sort_receipt_v0_4.json").write_text(
        stable_json(receipt), encoding="utf-8"
    )
    (out_dir / "empty_seats_v0_4.json").write_text(
        stable_json(receipt["empty_seats"]), encoding="utf-8"
    )
    (out_dir / "misplaced_artifacts_v0_4.json").write_text(
        stable_json(receipt["misplaced_artifacts"]), encoding="utf-8"
    )
    (out_dir / "move_plan_v0_4.json").write_text(
        stable_json(receipt["move_plan"]), encoding="utf-8"
    )
    (out_dir / "active_root_bindings_v0_4.json").write_text(
        stable_json(receipt["active_root_bindings"]), encoding="utf-8"
    )
    (out_dir / "hessian_tagged_artifacts_v0_1.json").write_text(
        stable_json(receipt["hessian_tagged_artifacts"]), encoding="utf-8"
    )
    (out_dir / "same_same_clusters_v0_1.json").write_text(
        stable_json(receipt["same_same_clusters"]), encoding="utf-8"
    )
    (out_dir / "hessian_collision_queue_v0_1.json").write_text(
        stable_json(receipt["hessian_collision_queue"]), encoding="utf-8"
    )
    (out_dir / "PIE_REPOSITORY_INTENT_SURFACE_v0_4.md").write_text(
        render_surface(receipt), encoding="utf-8"
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Recover PIE seats and export Hessian-collision tags during sorting."
    )
    default_root = Path(__file__).resolve().parents[3]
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
    out_dir = args.out.resolve() if args.out else root / "runs" / "pie_repository_sort_v0_4"
    receipt = build_receipt(root, args.policy.resolve(), args.bindings.resolve())
    write_outputs(receipt, out_dir)
    print(ROOT_SURFACE.stable_json(receipt["summary"]), end="")
    if args.check and receipt["misplaced_artifacts"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

