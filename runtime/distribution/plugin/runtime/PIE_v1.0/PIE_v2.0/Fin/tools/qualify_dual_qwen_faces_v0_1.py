from __future__ import annotations

"""Run real held-cell decode probes against both trained guard descendants."""

import argparse
import gc
import json
import sys
from pathlib import Path
from typing import Any


FIN_ROOT = Path(__file__).resolve().parents[1]
if str(FIN_ROOT) not in sys.path:
    sys.path.insert(0, str(FIN_ROOT))

from factorio_factory.guard_array import CellProblem, GuardIdentity, file_sha256
from factorio_factory.qwen_guard import QwenGuardEmitter


DEFAULT_MODEL_ROOT = FIN_ROOT / "models" / "dual_qwen_v0_1_bootstrap"
DEFAULT_TRAINING_ROOT = FIN_ROOT / "training" / "dual_qwen_v0_1"
DEFAULT_BASE = FIN_ROOT / "models" / "base" / "Qwen3-0.6B"


def read_eval(path: Path, limit: int) -> list[dict[str, Any]]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
        if len(rows) >= limit:
            break
    return rows


def cell_from_record(record: dict[str, Any]) -> CellProblem:
    value = record["cell"]
    return CellProblem(
        cell_id=str(value["cell_id"]),
        pressure_id=str(value["pressure_id"]),
        kind=str(value["kind"]),
        payload=dict(value.get("payload") or {}),
        model_dimension=int(value["model_dimension"]),
        gauge=str(value.get("gauge") or "g_W"),
        world_discriminable_keys=tuple(value.get("world_discriminable_keys") or ()),
    )


def qualify_role(
    role: str, *, model_root: Path, training_root: Path,
    base_model: Path, limit: int, max_new_tokens: int,
) -> dict[str, Any]:
    adapter = model_root / role
    weights = adapter / "adapter_model.safetensors"
    manifest = training_root / role / "face_manifest.json"
    identity = GuardIdentity.from_files(
        role=role, checkpoint=weights, training_manifest=manifest,
        model_family="Qwen3-0.6B+LoRA",
    )
    emitter = QwenGuardEmitter.from_pretrained(
        identity,
        base_model=base_model,
        adapter_checkpoint=adapter,
        local_files_only=True,
        max_new_tokens=max_new_tokens,
        temperature=0.0,
        allow_unqualified=True,
    )
    records = read_eval(training_root / role / "face_eval.jsonl", limit)
    probes = []
    for record in records:
        cell = cell_from_record(record)
        try:
            face = dict(emitter.emit(cell))
            reference = dict(record.get("assistant_face") or {})
            probes.append({
                "record_id": record.get("record_id"),
                "cell_id": cell.cell_id,
                "typed_face_valid": True,
                "emitted_face_id": face.get("face_id"),
                "predicted_world": face.get("predicted_world"),
                "reference_predicted_world": reference.get("predicted_world"),
                "prediction_matches_historical_return": (
                    face.get("predicted_world") == reference.get("predicted_world")
                ),
                "proposal_kind": (face.get("proposal") or {}).get("kind")
                    or (face.get("proposal") or {}).get("action_id"),
                "decode_provenance": face.get("decode_provenance"),
            })
        except Exception as exc:
            raw = emitter.last_raw_decode or ""
            probes.append({
                "record_id": record.get("record_id"),
                "cell_id": cell.cell_id,
                "typed_face_valid": False,
                "error": f"{type(exc).__name__}: {exc}",
                "raw_decode_bytes": len(raw.encode("utf-8")),
                "raw_decode_prefix": raw[:1200],
                "raw_decode_suffix": raw[-1200:] if len(raw) > 1200 else raw,
            })
    del emitter
    gc.collect()
    try:
        import torch
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    except ImportError:
        pass
    passed = sum(bool(row["typed_face_valid"]) for row in probes)
    return {
        "role": role,
        "checkpoint_sha256": file_sha256(weights),
        "training_manifest_sha256": file_sha256(manifest),
        "probes": probes,
        "typed_face_passed": passed,
        "typed_face_total": len(probes),
        "typed_face_qualified": bool(probes) and passed == len(probes),
        "world_qualified": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Probe held typed faces from both Fin Qwen guards.")
    parser.add_argument("--model-root", type=Path, default=DEFAULT_MODEL_ROOT)
    parser.add_argument("--training-root", type=Path, default=DEFAULT_TRAINING_ROOT)
    parser.add_argument("--base-model", type=Path, default=DEFAULT_BASE)
    parser.add_argument("--limit", type=int, default=1)
    parser.add_argument("--max-new-tokens", type=int, default=1024)
    parser.add_argument("--role", action="append", choices=("Q_sys", "Q_dom"))
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    roles = args.role or ["Q_sys", "Q_dom"]
    guards = [
        qualify_role(
            role, model_root=args.model_root, training_root=args.training_root,
            base_model=args.base_model, limit=args.limit, max_new_tokens=args.max_new_tokens,
        )
        for role in roles
    ]
    typed = all(row["typed_face_qualified"] for row in guards)
    receipt = {
        "schema": "fin-dual-qwen-typed-face-qualification-v0.1",
        "status": "TYPED_FACE_QUALIFIED_WORLD_CUT_OWED" if typed else "TYPED_FACE_NOT_QUALIFIED",
        "guards": guards,
        "typed_face_qualified": typed,
        "world_qualified": False,
        "deployment_eligible": False,
        "next_gate": "both faces must collide through the deterministic warden with a persistent Factorio world return",
    }
    output = args.out or args.model_root / "typed-face-qualification.json"
    output.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "schema": receipt["schema"],
        "status": receipt["status"],
        "typed_face_qualified": typed,
        "world_qualified": False,
        "deployment_eligible": False,
        "output": str(output.resolve()),
        "guards": [
            {
                "role": row["role"],
                "checkpoint_sha256": row["checkpoint_sha256"],
                "training_manifest_sha256": row["training_manifest_sha256"],
                "typed_face_passed": row["typed_face_passed"],
                "typed_face_total": row["typed_face_total"],
                "typed_face_qualified": row["typed_face_qualified"],
            }
            for row in guards
        ],
    }, indent=2, ensure_ascii=False))
    if not typed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
