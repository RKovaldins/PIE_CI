from __future__ import annotations

"""Build role-separated Qwen continuation data from PIE's derivation atlas only."""

import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any


HERE = Path(__file__).resolve()
FIN_ROOT = HERE.parents[1]
if str(FIN_ROOT) not in sys.path:
    sys.path.insert(0, str(FIN_ROOT))

FACE_BUILDER_PATH = FIN_ROOT / "tools" / "build_dual_qwen_face_sft_v0_1.py"
SPEC = importlib.util.spec_from_file_location("fin_face_builder_for_atlas", FACE_BUILDER_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"cannot load {FACE_BUILDER_PATH}")
FACE_BUILDER = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = FACE_BUILDER
SPEC.loader.exec_module(FACE_BUILDER)

from factorio_factory.guard_array import GuardFace  # noqa: E402


DEFAULT_ATLAS_INDEX = (
    FIN_ROOT / "runs" / "pie_development_assistant_v0_1"
    / "derivation-atlas" / "atlas-index.json"
)
DEFAULT_OUTPUT = FIN_ROOT / "training" / "dual_qwen_derivation_atlas_v0_1"
DEFAULT_ACTIVE_MANIFEST = FIN_ROOT / "models" / "resident-dual-qwen-active.json"


def _sha(path: Path) -> str:
    result = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def _write_role(
    role: str,
    rows: list[dict[str, Any]],
    root: Path,
    *,
    parent_domain_manifest: Path,
) -> dict[str, Any]:
    if not rows:
        raise RuntimeError(f"no derivation-atlas rows for {role}")
    for row in rows:
        GuardFace.from_mapping(row["assistant_face"])
    rows = sorted(rows, key=lambda row: row["record_id"])
    evaluation = [row for row in rows if int(row["record_id"], 16) % 10 == 0]
    training = [row for row in rows if int(row["record_id"], 16) % 10 != 0]
    if not evaluation:
        evaluation = [training.pop()]
    role_root = root / role
    role_root.mkdir(parents=True, exist_ok=True)
    domain_manifest = role_root / "manifest.json"
    domain_manifest.write_bytes(parent_domain_manifest.read_bytes())
    for name, values in (("face_train.jsonl", training), ("face_eval.jsonl", evaluation)):
        with (role_root / name).open("w", encoding="utf-8", newline="\n") as handle:
            for row in values:
                handle.write(json.dumps(
                    row, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                ) + "\n")
    manifest = {
        "schema": "fin-qwen-derivation-atlas-sft-manifest-v0.1",
        "guard_role": role,
        "source_authority": "PIE_DERIVATION_ATLAS_WITNESSED_EDGE",
        "coordinate_authority": (
            "PIE DAG, exact structural incidence, and ancestry pullback; "
            "no semantic embedding labels"
        ),
        "domain_manifest": str(domain_manifest.resolve()),
        "domain_manifest_sha256": _sha(domain_manifest),
        "parent_domain_manifest": str(parent_domain_manifest.resolve()),
        "parent_domain_manifest_sha256": _sha(parent_domain_manifest),
        "records": {
            "train": len(training), "eval": len(evaluation), "total": len(rows),
        },
        "train_sha256": _sha(role_root / "face_train.jsonl"),
        "eval_sha256": _sha(role_root / "face_eval.jsonl"),
    }
    (role_root / "face_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8",
    )
    return manifest


def build(
    atlas_index: Path,
    output: Path,
    *,
    limit: int,
    active_manifest: Path = DEFAULT_ACTIVE_MANIFEST,
    priority_paths: tuple[str, ...] = (),
) -> dict[str, Any]:
    output.mkdir(parents=True, exist_ok=True)
    active = json.loads(active_manifest.read_text(encoding="utf-8"))
    parent_training_root = FIN_ROOT / str(active["training_root"])
    manifests = {
        role: _write_role(
            role,
            FACE_BUILDER.derivation_atlas_face_records(
                role, atlas_index, limit=limit, priority_paths=priority_paths,
            ),
            output,
            parent_domain_manifest=parent_training_root / role / "manifest.json",
        )
        for role in ("Q_sys", "Q_dom")
    }
    receipt = {
        "schema": "fin-dual-qwen-derivation-atlas-build-receipt-v0.1",
        "atlas_index": str(atlas_index.resolve()),
        "atlas_index_sha256": _sha(atlas_index),
        "parent_active_manifest": str(active_manifest.resolve()),
        "parent_active_manifest_sha256": _sha(active_manifest),
        "output": str(output.resolve()),
        "priority_paths": list(priority_paths),
        "roles": manifests,
        "promotion_authorized": False,
        "next_gate": "TRAIN_SUCCESSOR_THEN_TYPED_FACE_QUALIFICATION",
    }
    (output / "build-receipt.json").write_text(
        json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8",
    )
    return receipt


def main() -> None:
    parser = argparse.ArgumentParser(description="Build dual-Qwen PIE derivation-atlas SFT")
    parser.add_argument("--atlas-index", type=Path, default=DEFAULT_ATLAS_INDEX)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--limit", type=int, default=2048)
    parser.add_argument("--active-manifest", type=Path, default=DEFAULT_ACTIVE_MANIFEST)
    parser.add_argument(
        "--context",
        type=Path,
        help="changed_artifacts/affected_interfaces JSON; these witnessed edges enter first",
    )
    args = parser.parse_args()
    context: dict[str, Any] = {}
    if args.context:
        context = json.loads(args.context.read_text(encoding="utf-8"))
        if not isinstance(context, dict):
            raise ValueError("context JSON must be an object")
    priority_paths = tuple(dict.fromkeys(
        str(path).replace("\\", "/").lstrip("/")
        for key in ("changed_artifacts", "affected_interfaces")
        for path in (context.get(key) or ())
    ))
    receipt = build(
        args.atlas_index,
        args.output,
        limit=args.limit,
        active_manifest=args.active_manifest,
        priority_paths=priority_paths,
    )
    print(json.dumps({
        "schema": receipt["schema"],
        "output": receipt["output"],
        "records": {
            role: manifest["records"] for role, manifest in receipt["roles"].items()
        },
        "promotion_authorized": False,
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
