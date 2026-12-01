from __future__ import annotations

"""Prepare, train, validate, and explicitly promote resident Qwen successors.

Only role-local ``WORLD_CERTIFIED`` trajectories may enter continuous Qwen
training.  Refuted faces remain discrete QEC/exclusion evidence; unresolved ORs
retain zero optimizer authority.  The active pair is changed only by an
explicit ``--promote`` transaction after both role descendants validate.
"""

import argparse
import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Mapping


FIN_ROOT = Path(__file__).resolve().parents[1]
if str(FIN_ROOT) not in sys.path:
    sys.path.insert(0, str(FIN_ROOT))

from factorio_factory.dual_qwen_lineage import (  # noqa: E402
    ROLES,
    canonical,
    file_sha256,
    make_active_dual_qwen_manifest,
    record_sha256,
    resolve_active_dual_qwen_pair,
    write_active_dual_qwen_manifest,
)


DEFAULT_ACTIVE_MANIFEST = FIN_ROOT / "models" / "resident-dual-qwen-active.json"
DEFAULT_TRAJECTORY_ROOT = FIN_ROOT / "runs" / "factorio_factory_v0_1" / "dual-qwen-trajectories"
DEFAULT_CORPUS_PARENT = FIN_ROOT / "training" / "resident_dual_qwen"
DEFAULT_MODEL_PARENT = FIN_ROOT / "models" / "resident_dual_qwen"
BUILD_TOOL = FIN_ROOT / "tools" / "build_dual_qwen_face_sft_v0_1.py"
TRAIN_TOOL = FIN_ROOT / "tools" / "train_qwen_guard_face_sft_v0_1.py"
VALIDATE_TOOL = FIN_ROOT / "tools" / "validate_dual_qwen_pair_v0_1.py"


BUCKET_AUTHORITY = {
    "certified": "WORLD_CERTIFIED",
    "refuted": "WORLD_REFUTED",
    "unresolved": "CARRY_NO_OPTIMIZER_UPDATE",
}


def _load_tool(name: str, path: Path) -> Any:
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load Fin tool: {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            value = json.loads(line)
            if not isinstance(value, dict):
                raise ValueError(f"non-object trajectory at {path}:{line_number}")
            rows.append(value)
    return rows


def _write_jsonl(path: Path, rows: list[Mapping[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(canonical(row) + "\n")


def scan_trajectory_ledgers(trajectory_root: Path) -> dict[str, Any]:
    """Classify each immutable face by authority without assigning new authority."""
    result: dict[str, Any] = {"roles": {}, "violations": []}
    for role in ROLES:
        role_result: dict[str, Any] = {}
        for bucket, authority in BUCKET_AUTHORITY.items():
            path = trajectory_root / role / f"{bucket}.jsonl"
            rows = _read_jsonl(path)
            admitted: list[dict[str, Any]] = []
            ids: list[str] = []
            for index, row in enumerate(rows, start=1):
                problems = []
                if row.get("schema") != "fin-dual-qwen-world-trajectory-v0.1":
                    problems.append("schema")
                if row.get("guard_role") != role:
                    problems.append("guard_role")
                if row.get("training_authority") != authority:
                    problems.append("training_authority")
                if bucket == "certified" and row.get("verdict") != "CERTIFIED":
                    problems.append("certified_verdict")
                if bucket == "refuted" and not row.get("role_refutation"):
                    problems.append("role_refutation")
                if bucket == "unresolved" and row.get("verdict") == "CERTIFIED":
                    problems.append("unresolved_verdict")
                if problems:
                    result["violations"].append({
                        "role": role,
                        "bucket": bucket,
                        "path": str(path.resolve()),
                        "line": index,
                        "problems": problems,
                    })
                    continue
                admitted.append(row)
                ids.append(record_sha256(row))
            role_result[bucket] = {
                "path": str(path.resolve()),
                "present": path.is_file(),
                "file_sha256": file_sha256(path) if path.is_file() else None,
                "records": len(rows),
                "authority_valid_records": len(admitted),
                "record_ids": ids,
                "rows": admitted,
                "optimizer_authority": bucket == "certified",
            }
        result["roles"][role] = role_result
    return result


def plan_successor(
    *,
    active_manifest: Path = DEFAULT_ACTIVE_MANIFEST,
    trajectory_root: Path = DEFAULT_TRAJECTORY_ROOT,
    corpus_parent: Path = DEFAULT_CORPUS_PARENT,
    model_parent: Path = DEFAULT_MODEL_PARENT,
    fin_root: Path = FIN_ROOT,
) -> dict[str, Any]:
    active = resolve_active_dual_qwen_pair(active_manifest, fin_root=fin_root)
    scan = scan_trajectory_ledgers(trajectory_root)
    new_ids: dict[str, list[str]] = {}
    for role in ROLES:
        consumed = set(active.world_certified_trajectory_ids.get(role) or ())
        observed = scan["roles"][role]["certified"]["record_ids"]
        new_ids[role] = [value for value in observed if value not in consumed]

    if scan["violations"]:
        status = "TRAJECTORY_AUTHORITY_VIOLATION"
    elif not any(new_ids.values()):
        status = "NO_NEW_WORLD_CERTIFIED_ROWS"
    elif not all(new_ids.values()):
        status = "CARRY_ASYMMETRIC_WORLD_CERTIFICATION"
    else:
        status = "READY_TO_PREPARE_CERTIFIED_SUCCESSOR"

    identity = {
        "active_manifest_sha256": active.manifest_sha256,
        "new_world_certified_trajectory_ids": new_ids,
    }
    generation_digest = hashlib.sha256(canonical(identity).encode("utf-8")).hexdigest()
    generation_id = f"resident_{generation_digest[:16]}"
    return {
        "schema": "fin-resident-dual-qwen-successor-plan-v0.1",
        "status": status,
        "fin_root": str(Path(fin_root).resolve()),
        "active": {
            "generation_id": active.generation_id,
            "manifest": str(active.manifest_path),
            "manifest_sha256": active.manifest_sha256,
            "model_root": str(active.model_root),
            "training_root": str(active.training_root),
        },
        "trajectory_root": str(trajectory_root.resolve()),
        "trajectory_scan": {
            "roles": {
                role: {
                    bucket: {
                        key: value for key, value in scan["roles"][role][bucket].items()
                        if key != "rows"
                    }
                    for bucket in BUCKET_AUTHORITY
                }
                for role in ROLES
            },
            "violations": scan["violations"],
        },
        "new_world_certified_trajectory_ids": new_ids,
        "generation_id": generation_id,
        "corpus_root": str((corpus_parent / generation_id).resolve()),
        "model_root": str((model_parent / generation_id).resolve()),
        "optimizer_authority": {
            "certified": "CONTINUOUS_QWEN_SFT",
            "refuted": "DISCRETE_SCOPED_EXCLUSION_AND_QEC_ONLY",
            "unresolved": "CARRY_NO_OPTIMIZER_UPDATE",
        },
    }


def prepare_successor(plan: Mapping[str, Any]) -> dict[str, Any]:
    if plan.get("status") != "READY_TO_PREPARE_CERTIFIED_SUCCESSOR":
        return {
            "schema": "fin-resident-dual-qwen-successor-prepare-v0.1",
            "status": plan.get("status"),
            "changed": False,
            "reason": "continuous Qwen weights require new certified rows for both roles",
            "plan": dict(plan),
        }

    active = resolve_active_dual_qwen_pair(
        plan["active"]["manifest"], fin_root=Path(str(plan.get("fin_root") or FIN_ROOT)),
    )
    corpus_root = Path(str(plan["corpus_root"]))
    model_root = Path(str(plan["model_root"]))
    receipt_path = corpus_root / "successor-prepare-receipt.json"
    if corpus_root.exists() or model_root.exists():
        if receipt_path.is_file():
            existing = json.loads(receipt_path.read_text(encoding="utf-8"))
            if existing.get("generation_id") == plan.get("generation_id"):
                return existing
        raise FileExistsError("refusing to overwrite a partial or different resident successor generation")

    builder = _load_tool("fin_successor_face_builder", BUILD_TOOL)
    scan = scan_trajectory_ledgers(Path(str(plan["trajectory_root"])))
    new_id_sets = {
        role: set(plan["new_world_certified_trajectory_ids"][role]) for role in ROLES
    }
    manifests: dict[str, Any] = {}
    source_snapshots: dict[str, Any] = {}
    for role in ROLES:
        role_root = corpus_root / role
        role_root.mkdir(parents=True, exist_ok=True)
        shutil.copy2(active.training_root / role / "manifest.json", role_root / "manifest.json")
        prior_rows = (
            _read_jsonl(active.training_root / role / "face_train.jsonl")
            + _read_jsonl(active.training_root / role / "face_eval.jsonl")
        )
        new_trajectories = [
            row
            for row in scan["roles"][role]["certified"]["rows"]
            if record_sha256(row) in new_id_sets[role]
        ]
        snapshot = corpus_root / "world-trajectories" / role / "certified.jsonl"
        _write_jsonl(snapshot, new_trajectories)
        new_face_rows = builder.resident_certified_face_records(role, snapshot)
        by_id = {str(row["record_id"]): row for row in prior_rows + new_face_rows}
        source_manifest = [
            {
                "path": str((active.training_root / role / "face_manifest.json").resolve()),
                "sha256": file_sha256(active.training_root / role / "face_manifest.json"),
                "authority": "ACTIVE_PARENT_TYPED_FACE_CORPUS",
            },
            {
                "path": str(snapshot.resolve()),
                "sha256": file_sha256(snapshot),
                "authority": "NEW_FACTORIO_PERSISTED_WORLD_CERTIFIED_ONLY",
            },
        ]
        manifests[role] = builder.write_role(
            role,
            list(by_id.values()),
            corpus_root,
            source_manifest=source_manifest,
        )
        source_snapshots[role] = {
            "path": str(snapshot.resolve()),
            "sha256": file_sha256(snapshot),
            "records": len(new_trajectories),
        }

    receipt = {
        "schema": "fin-resident-dual-qwen-successor-prepare-v0.1",
        "status": "CERTIFIED_SUCCESSOR_CORPUS_PREPARED",
        "changed": True,
        "generation_id": plan["generation_id"],
        "active_parent_manifest": str(active.manifest_path),
        "active_parent_manifest_sha256": active.manifest_sha256,
        "corpus_root": str(corpus_root.resolve()),
        "model_root": str(model_root.resolve()),
        "new_world_certified_trajectory_ids": plan["new_world_certified_trajectory_ids"],
        "source_snapshots": source_snapshots,
        "face_manifests": {
            role: {
                "path": str((corpus_root / role / "face_manifest.json").resolve()),
                "sha256": file_sha256(corpus_root / role / "face_manifest.json"),
                "records": manifests[role]["records"],
            }
            for role in ROLES
        },
        "excluded_from_continuous_optimizers": {
            role: {
                "refuted_records": scan["roles"][role]["refuted"]["authority_valid_records"],
                "unresolved_records": scan["roles"][role]["unresolved"]["authority_valid_records"],
            }
            for role in ROLES
        },
    }
    receipt_path.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return receipt


def train_successor(
    receipt: Mapping[str, Any],
    *,
    steps: int,
    seed: int,
) -> dict[str, Any]:
    if receipt.get("status") != "CERTIFIED_SUCCESSOR_CORPUS_PREPARED":
        raise ValueError("successor training requires a prepared certified corpus")
    active = resolve_active_dual_qwen_pair(receipt["active_parent_manifest"], fin_root=FIN_ROOT)
    corpus_root = Path(str(receipt["corpus_root"]))
    model_root = Path(str(receipt["model_root"]))
    for role in ROLES:
        command = [
            sys.executable,
            str(TRAIN_TOOL),
            "--role", role,
            "--base-model", str(active.base_model),
            "--corpus-root", str(corpus_root),
            "--start-root", str(active.model_root),
            "--output-root", str(model_root),
            "--steps", str(steps),
            "--seed", str(seed),
            "--run-kind", "TRAIN",
            "--max-length", "1024" if role == "Q_sys" else "2048",
        ]
        subprocess.run(command, cwd=FIN_ROOT, check=True)

    validation_path = model_root / "pair-validation.json"
    subprocess.run(
        [
            sys.executable,
            str(VALIDATE_TOOL),
            "--root", str(model_root),
            "--out", str(validation_path),
        ],
        cwd=FIN_ROOT,
        check=True,
    )
    validation = json.loads(validation_path.read_text(encoding="utf-8"))
    if not validation.get("structurally_separate"):
        raise RuntimeError("trained resident successor pair collapsed or failed lineage validation")
    return {
        "schema": "fin-resident-dual-qwen-successor-training-v0.1",
        "status": "SUCCESSOR_PAIR_TRAINED_AND_STRUCTURALLY_VALIDATED",
        "generation_id": receipt["generation_id"],
        "model_root": str(model_root.resolve()),
        "corpus_root": str(corpus_root.resolve()),
        "pair_validation": str(validation_path.resolve()),
        "pair_validation_sha256": file_sha256(validation_path),
        "deployment_eligible": bool(validation.get("deployment_eligible")),
    }


def activation_candidate(
    prepare_receipt: Mapping[str, Any],
    training_receipt: Mapping[str, Any],
) -> dict[str, Any]:
    active = resolve_active_dual_qwen_pair(
        prepare_receipt["active_parent_manifest"], fin_root=FIN_ROOT,
    )
    consumed = {
        role: sorted(set(active.world_certified_trajectory_ids.get(role) or ()) | set(
            prepare_receipt["new_world_certified_trajectory_ids"][role]
        ))
        for role in ROLES
    }
    qualification = (
        "PAIR_DEPLOYABLE"
        if training_receipt.get("deployment_eligible")
        else "STRUCTURALLY_SEPARATE_WORLD_SUCCESSOR_REQUIRES_QUALIFICATION"
    )
    return make_active_dual_qwen_manifest(
        fin_root=FIN_ROOT,
        generation_id=str(prepare_receipt["generation_id"]),
        base_model=active.base_model,
        model_root=Path(str(training_receipt["model_root"])),
        training_root=Path(str(training_receipt["corpus_root"])),
        world_certified_trajectory_ids=consumed,
        qualification=qualification,
        parent_active_manifest_sha256=active.manifest_sha256,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Maintain Fin's resident dual-Qwen world-trained lineage.")
    parser.add_argument("--active-manifest", type=Path, default=DEFAULT_ACTIVE_MANIFEST)
    parser.add_argument("--trajectory-root", type=Path, default=DEFAULT_TRAJECTORY_ROOT)
    parser.add_argument("--corpus-parent", type=Path, default=DEFAULT_CORPUS_PARENT)
    parser.add_argument("--model-parent", type=Path, default=DEFAULT_MODEL_PARENT)
    parser.add_argument("--train", action="store_true", help="train Q_sys then Q_dom from a prepared certified corpus")
    parser.add_argument("--promote", action="store_true", help="atomically replace the active manifest after validation")
    parser.add_argument("--steps", type=int, default=20)
    parser.add_argument("--seed", type=int, default=11)
    args = parser.parse_args()
    if args.promote and not args.train:
        parser.error("--promote requires --train")

    plan = plan_successor(
        active_manifest=args.active_manifest,
        trajectory_root=args.trajectory_root,
        corpus_parent=args.corpus_parent,
        model_parent=args.model_parent,
    )
    prepared = prepare_successor(plan)
    result: dict[str, Any] = {"plan": plan, "prepare": prepared}
    if args.train and prepared.get("status") == "CERTIFIED_SUCCESSOR_CORPUS_PREPARED":
        trained = train_successor(prepared, steps=args.steps, seed=args.seed)
        candidate = activation_candidate(prepared, trained)
        candidate_path = Path(str(trained["model_root"])) / "activation-candidate.json"
        candidate_path.write_text(json.dumps(candidate, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        result["training"] = trained
        result["activation_candidate"] = {
            "path": str(candidate_path.resolve()),
            "sha256": file_sha256(candidate_path),
            "qualification": candidate["qualification"],
        }
        if args.promote:
            write_active_dual_qwen_manifest(args.active_manifest, candidate)
            resolved = resolve_active_dual_qwen_pair(args.active_manifest, fin_root=FIN_ROOT)
            result["promotion"] = {
                "status": "ACTIVE_PAIR_PROMOTED",
                "generation_id": resolved.generation_id,
                "active_manifest": str(resolved.manifest_path),
                "active_manifest_sha256": resolved.manifest_sha256,
            }
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
