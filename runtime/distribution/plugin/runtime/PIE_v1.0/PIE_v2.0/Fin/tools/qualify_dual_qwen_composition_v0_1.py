from __future__ import annotations

"""Probe both trained guards on one cell without granting world authority.

This is deliberately a pre-world qualification.  It checks that Q_sys and
Q_dom can render complementary facets of the same stable cell and that the
deterministic warden carries the OR when world history is rank deficient.  It
cannot mark the pair deployment-eligible; only a later persistent Factorio
return can do that.
"""

import argparse
import gc
import json
import sys
import traceback
from dataclasses import asdict
from pathlib import Path
from typing import Any


FIN_ROOT = Path(__file__).resolve().parents[1]
if str(FIN_ROOT) not in sys.path:
    sys.path.insert(0, str(FIN_ROOT))

from factorio_factory.guard_array import (
    CellProblem,
    DeterministicWarden,
    GuardFace,
    GuardIdentity,
    project_cell_for_guard,
)
from factorio_factory.qwen_guard import QwenGuardEmitter


DEFAULT_MODEL_ROOT = FIN_ROOT / "models" / "dual_qwen_v0_1_bootstrap_r2"
DEFAULT_TRAINING_ROOT = FIN_ROOT / "training" / "dual_qwen_v0_1"
DEFAULT_BASE = FIN_ROOT / "models" / "base" / "Qwen3-0.6B"


def _first_record(path: Path, index: int) -> dict[str, Any]:
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not rows:
        raise RuntimeError(f"no held cells in {path}")
    return rows[index % len(rows)]


def _shared_cell(record: dict[str, Any]) -> CellProblem:
    value = record["cell"]
    return CellProblem(
        cell_id=str(value["cell_id"]),
        pressure_id=str(value["pressure_id"]),
        kind=str(value["kind"]),
        payload=dict(value.get("payload") or {}),
        model_dimension=int(value["model_dimension"]),
        gauge=str(value.get("gauge") or "g_W"),
        world_discriminable_keys=("seated",),
    )


def _emit(
    role: str,
    cell: CellProblem,
    *,
    model_root: Path,
    training_root: Path,
    base_model: Path,
    max_new_tokens: int,
) -> tuple[GuardIdentity, GuardFace | None, dict[str, Any]]:
    adapter = model_root / role
    identity = GuardIdentity.from_files(
        role=role,
        checkpoint=adapter / "adapter_model.safetensors",
        training_manifest=training_root / role / "face_manifest.json",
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
    view = project_cell_for_guard(cell, role)
    face = None
    try:
        raw_face = dict(emitter.emit(view))
        face = GuardFace.from_mapping(raw_face)
        diagnostic = {
            "identity": asdict(identity),
            "view": {
                "cell_id": view.cell_id,
                "kind": view.kind,
                "world_discriminable_keys": list(view.world_discriminable_keys),
                "payload": dict(view.payload),
            },
            "face": asdict(face),
            "decode_provenance": raw_face.get("decode_provenance"),
        }
    except Exception as exc:
        raw = emitter.last_raw_decode or ""
        diagnostic = {
            "identity": asdict(identity),
            "view": {
                "cell_id": view.cell_id,
                "kind": view.kind,
                "world_discriminable_keys": list(view.world_discriminable_keys),
                "payload": dict(view.payload),
            },
            "error": f"{type(exc).__name__}: {exc}",
            "traceback": traceback.format_exc(),
            "raw_decode": raw,
        }
    del emitter
    gc.collect()
    try:
        import torch
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    except ImportError:
        pass
    return identity, face, diagnostic


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Probe the two trained Fin Qwens on one held Factorio cell.",
    )
    parser.add_argument("--model-root", type=Path, default=DEFAULT_MODEL_ROOT)
    parser.add_argument("--training-root", type=Path, default=DEFAULT_TRAINING_ROOT)
    parser.add_argument("--base-model", type=Path, default=DEFAULT_BASE)
    parser.add_argument("--held-index", type=int, default=0)
    parser.add_argument("--max-new-tokens", type=int, default=1152)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()

    record = _first_record(args.training_root / "Q_dom" / "face_eval.jsonl", args.held_index)
    cell = _shared_cell(record)
    identities = []
    faces = []
    diagnostics = []
    for role in ("Q_sys", "Q_dom"):
        identity, face, diagnostic = _emit(
            role,
            cell,
            model_root=args.model_root,
            training_root=args.training_root,
            base_model=args.base_model,
            max_new_tokens=args.max_new_tokens,
        )
        identities.append(identity)
        if face is not None:
            faces.append(face)
        diagnostics.append(diagnostic)

    warden = DeterministicWarden()
    warden._validate_pair(identities)
    composition = warden.audit_facets(cell, faces) if len(faces) == 2 else None
    decision = (
        warden.pre_world_cut(cell, faces, identities, tau_paths={})
        if len(faces) == 2 else None
    )
    correct_rank_carry = bool(
        decision
        and decision.verdict == "CARRIED_OR"
        and decision.rank_h < cell.model_dimension
        and decision.selected_face_id is None
        and "rho_rank_deficient_world_history" in decision.residue
    )
    passed = bool(composition and composition.composable and correct_rank_carry)
    receipt = {
        "schema": "fin-dual-qwen-same-cell-composition-v0.1",
        "status": (
            "SAME_CELL_COMPOSABLE_WORLD_HISTORY_OWED"
            if passed else "SAME_CELL_COMPOSITION_NOT_QUALIFIED"
        ),
        "source_record_id": record.get("record_id"),
        "cell": {
            "cell_id": cell.cell_id,
            "pressure_id": cell.pressure_id,
            "kind": cell.kind,
            "model_dimension": cell.model_dimension,
            "world_discriminable_keys": list(cell.world_discriminable_keys),
        },
        "guards": diagnostics,
        "composition_audit": asdict(composition) if composition else None,
        "rank_gate": ({
            "rank_H": decision.rank_h,
            "model_dimension": cell.model_dimension,
            "verdict": decision.verdict,
            "residue": decision.residue,
            "separating_request": decision.separating_request,
            "ordinary_world_action_authorized": decision.selected_face_id is not None,
        } if decision else None),
        "same_cell_composable": bool(composition and composition.composable),
        "rank_carry_correct": correct_rank_carry,
        "world_qualified": False,
        "deployment_eligible": False,
        "next_gate": (
            "supply retained Factorio-origin identification rows, recover the composite, "
            "then close it against a time-separated persistent Factorio return"
        ),
    }
    output = args.out or args.model_root / "same-cell-composition-qualification.json"
    output.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2, ensure_ascii=False))
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
