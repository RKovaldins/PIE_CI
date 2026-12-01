from __future__ import annotations

"""Hash-addressed active lineage for Fin's resident Q_sys/Q_dom pair.

The manifest is the single binding between a resident factory process and the
two removable Qwen descendants it is meant to use.  It does not qualify a
model, train a model, or move the fixed PIE structure.  It only makes the
chosen representation explicit and refuses silent checkpoint/corpus drift.
"""

import hashlib
import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping


ROLES = ("Q_sys", "Q_dom")
ACTIVE_SCHEMA = "fin-resident-dual-qwen-active-v0.1"


def file_sha256(path: Path) -> str:
    result = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def record_sha256(value: Mapping[str, Any]) -> str:
    return hashlib.sha256(canonical(value).encode("utf-8")).hexdigest()


def _relative_to_fin(path: Path, fin_root: Path) -> str:
    resolved = path.resolve(strict=True)
    root = fin_root.resolve(strict=True)
    try:
        relative = resolved.relative_to(root)
    except ValueError as exc:
        raise ValueError(f"active Qwen artifact escaped Fin root: {resolved}") from exc
    return relative.as_posix()


def _resolve_fin_path(fin_root: Path, value: object, *, kind: str) -> Path:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"active Qwen manifest omitted {kind}")
    root = fin_root.resolve(strict=True)
    candidate = Path(value)
    if not candidate.is_absolute():
        candidate = root / candidate
    candidate = candidate.resolve(strict=True)
    try:
        candidate.relative_to(root)
    except ValueError as exc:
        raise ValueError(f"active Qwen {kind} escaped Fin root: {candidate}") from exc
    return candidate


def _expect_hash(path: Path, expected: object, *, label: str) -> str:
    if not isinstance(expected, str) or len(expected) != 64:
        raise ValueError(f"active Qwen manifest has no valid {label} hash")
    actual = file_sha256(path)
    if actual != expected:
        raise ValueError(f"active Qwen {label} changed after activation: {path}")
    return actual


@dataclass(frozen=True)
class ActiveDualQwenPair:
    manifest_path: Path
    manifest_sha256: str
    generation_id: str
    base_model: Path
    model_root: Path
    training_root: Path
    role_artifacts: Mapping[str, Mapping[str, str]]
    world_certified_trajectory_ids: Mapping[str, tuple[str, ...]]
    qualification: str


def resolve_active_dual_qwen_pair(
    manifest_path: str | Path,
    *,
    fin_root: str | Path,
) -> ActiveDualQwenPair:
    """Resolve and verify the exact active pair without loading either model."""
    path = Path(manifest_path).resolve(strict=True)
    root = Path(fin_root).resolve(strict=True)
    raw = json.loads(path.read_text(encoding="utf-8"))
    if raw.get("schema") != ACTIVE_SCHEMA:
        raise ValueError("unsupported resident dual-Qwen active manifest schema")
    generation_id = str(raw.get("generation_id") or "")
    if not generation_id:
        raise ValueError("active Qwen manifest has no generation_id")

    base_model = _resolve_fin_path(root, raw.get("base_model"), kind="base_model")
    model_root = _resolve_fin_path(root, raw.get("model_root"), kind="model_root")
    training_root = _resolve_fin_path(root, raw.get("training_root"), kind="training_root")
    _expect_hash(
        base_model / "model.safetensors",
        raw.get("base_weight_sha256"),
        label="base weights",
    )

    raw_roles = raw.get("roles")
    if not isinstance(raw_roles, dict) or set(raw_roles) != set(ROLES):
        raise ValueError("active Qwen manifest must identify exactly Q_sys and Q_dom")
    artifacts: dict[str, Mapping[str, str]] = {}
    adapter_hashes: set[str] = set()
    manifest_hashes: set[str] = set()
    for role in ROLES:
        row = raw_roles[role]
        if not isinstance(row, dict):
            raise ValueError(f"active Qwen {role} identity is malformed")
        adapter = _resolve_fin_path(root, row.get("adapter"), kind=f"{role} adapter")
        training_manifest = _resolve_fin_path(
            root, row.get("training_manifest"), kind=f"{role} training manifest",
        )
        training_receipt = _resolve_fin_path(
            root, row.get("training_receipt"), kind=f"{role} training receipt",
        )
        adapter_hash = _expect_hash(adapter, row.get("adapter_sha256"), label=f"{role} adapter")
        manifest_hash = _expect_hash(
            training_manifest,
            row.get("training_manifest_sha256"),
            label=f"{role} training manifest",
        )
        receipt_hash = _expect_hash(
            training_receipt,
            row.get("training_receipt_sha256"),
            label=f"{role} training receipt",
        )
        receipt = json.loads(training_receipt.read_text(encoding="utf-8"))
        lineage = receipt.get("lineage") or {}
        if receipt.get("role") != role:
            raise ValueError(f"active Qwen {role} receipt declares another role")
        if lineage.get("adapter_model_sha256") != adapter_hash:
            raise ValueError(f"active Qwen {role} adapter is not bound by its receipt")
        if lineage.get("training_manifest_sha256") != manifest_hash:
            raise ValueError(f"active Qwen {role} corpus is not bound by its receipt")
        adapter_hashes.add(adapter_hash)
        manifest_hashes.add(manifest_hash)
        artifacts[role] = {
            "adapter": str(adapter),
            "adapter_sha256": adapter_hash,
            "training_manifest": str(training_manifest),
            "training_manifest_sha256": manifest_hash,
            "training_receipt": str(training_receipt),
            "training_receipt_sha256": receipt_hash,
        }
    if len(adapter_hashes) != 2:
        raise ValueError("active Qwen pair collapsed to identical adapter weights")
    if len(manifest_hashes) != 2:
        raise ValueError("active Qwen pair collapsed to identical training manifests")

    consumed_raw = raw.get("world_certified_trajectory_ids") or {}
    consumed: dict[str, tuple[str, ...]] = {}
    for role in ROLES:
        values = consumed_raw.get(role) or []
        if not isinstance(values, list) or any(not isinstance(value, str) for value in values):
            raise ValueError(f"active Qwen {role} certified trajectory index is malformed")
        consumed[role] = tuple(sorted(set(values)))

    return ActiveDualQwenPair(
        manifest_path=path,
        manifest_sha256=file_sha256(path),
        generation_id=generation_id,
        base_model=base_model,
        model_root=model_root,
        training_root=training_root,
        role_artifacts=artifacts,
        world_certified_trajectory_ids=consumed,
        qualification=str(raw.get("qualification") or "UNDECLARED"),
    )


def make_active_dual_qwen_manifest(
    *,
    fin_root: str | Path,
    generation_id: str,
    base_model: str | Path,
    model_root: str | Path,
    training_root: str | Path,
    world_certified_trajectory_ids: Mapping[str, list[str] | tuple[str, ...]],
    qualification: str,
    parent_active_manifest_sha256: str | None = None,
) -> dict[str, Any]:
    """Construct a manifest from already-written, receipt-bound artifacts."""
    root = Path(fin_root).resolve(strict=True)
    base = Path(base_model).resolve(strict=True)
    models = Path(model_root).resolve(strict=True)
    training = Path(training_root).resolve(strict=True)
    roles: dict[str, Any] = {}
    for role in ROLES:
        adapter = models / role / "adapter_model.safetensors"
        training_manifest = training / role / "face_manifest.json"
        receipt_path = models / role / "training-receipt.json"
        receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
        lineage = receipt.get("lineage") or {}
        adapter_hash = file_sha256(adapter)
        manifest_hash = file_sha256(training_manifest)
        if receipt.get("role") != role:
            raise ValueError(f"successor {role} receipt declares another role")
        if lineage.get("adapter_model_sha256") != adapter_hash:
            raise ValueError(f"successor {role} adapter is not receipt-bound")
        if lineage.get("training_manifest_sha256") != manifest_hash:
            raise ValueError(f"successor {role} corpus is not receipt-bound")
        roles[role] = {
            "adapter": _relative_to_fin(adapter, root),
            "adapter_sha256": adapter_hash,
            "training_manifest": _relative_to_fin(training_manifest, root),
            "training_manifest_sha256": manifest_hash,
            "training_receipt": _relative_to_fin(receipt_path, root),
            "training_receipt_sha256": file_sha256(receipt_path),
        }
    if roles["Q_sys"]["adapter_sha256"] == roles["Q_dom"]["adapter_sha256"]:
        raise ValueError("successor guards have identical adapter weights")
    if roles["Q_sys"]["training_manifest_sha256"] == roles["Q_dom"]["training_manifest_sha256"]:
        raise ValueError("successor guards have identical training manifests")
    return {
        "schema": ACTIVE_SCHEMA,
        "generation_id": generation_id,
        "qualification": qualification,
        "authority": (
            "This file selects the resident Qwen representation only. Factorio remains "
            "the independent world witness and the deterministic PIE warden remains fixed."
        ),
        "base_model": _relative_to_fin(base, root),
        "base_weight_sha256": file_sha256(base / "model.safetensors"),
        "model_root": _relative_to_fin(models, root),
        "training_root": _relative_to_fin(training, root),
        "roles": roles,
        "world_certified_trajectory_ids": {
            role: sorted(set(world_certified_trajectory_ids.get(role) or ()))
            for role in ROLES
        },
        "parent_active_manifest_sha256": parent_active_manifest_sha256,
        "gradient_owners": ["Q_sys.theta", "Q_dom.theta"],
        "fixed_non_gradient_structure": [
            "Pi", "tau", "Cut", "B", "P0", "warden", "world_ledger",
        ],
    }


def write_active_dual_qwen_manifest(path: str | Path, manifest: Mapping[str, Any]) -> None:
    """Atomically activate an already-validated pair."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_suffix(target.suffix + ".tmp")
    temporary.write_text(json.dumps(dict(manifest), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(temporary, target)

