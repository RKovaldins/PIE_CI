from __future__ import annotations

"""Pull the legacy Factorio scorer into a recoverable scratch-model descendant.

The legacy scorer is a temporary behavioral teacher.  Its raw weights are never
merged into the scratch parent.  Training updates only the removable Factorio
adapter and writes an explicit ancestry/recovery packet.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

import torch
import torch.nn.functional as functional
from torch import nn

FIN_ROOT = Path(__file__).resolve().parents[1]
if str(FIN_ROOT) not in sys.path:
    sys.path.insert(0, str(FIN_ROOT))

from factorio_factory.recoverable_proposer import (  # noqa: E402
    FEATURE_DIM,
    PARENT_RECEIPT,
    RecoverableFactorioProposer,
    file_sha256,
    tensor_state_sha256,
)


RUN_ROOT = FIN_ROOT / "runs" / "factorio_factory_v0_1"
DEFAULT_TEACHER = RUN_ROOT / "blueprint-scorer.pt"
DEFAULT_OUTPUT = RUN_ROOT / "recoverable-factorio-proposer.pt"


class LegacyBlueprintTeacher(nn.Module):
    def __init__(self, hidden: int = 48) -> None:
        super().__init__()
        self.network = nn.Sequential(
            nn.Linear(FEATURE_DIM, hidden), nn.Tanh(),
            nn.Linear(hidden, hidden), nn.Tanh(),
            nn.Linear(hidden, 1),
        )

    def forward(self, features: torch.Tensor) -> torch.Tensor:
        return self.network(features).squeeze(-1)


def sample_surface(batch: int, faces: int, generator: torch.Generator, device: torch.device) -> torch.Tensor:
    values = torch.rand(batch, faces, FEATURE_DIM, generator=generator, device=device)
    values[:, :, 0] = torch.randint(1, 17, (batch, faces), generator=generator, device=device) / 16.0
    values[:, :, 1:5] = torch.randint(0, 2, (batch, faces, 4), generator=generator, device=device)
    # Shadow-admitted plans normally carry a nearly complete guard face.
    values[:, :, 5] = 0.75 + 0.25 * values[:, :, 5]
    # QXQ is one observed world shared by every candidate face in the surface.
    world = torch.rand(batch, 1, FEATURE_DIM - 6, generator=generator, device=device)
    values[:, :, 6:] = world.expand(-1, faces, -1)
    return values


@torch.no_grad()
def evaluate(
    student: RecoverableFactorioProposer,
    teacher: LegacyBlueprintTeacher,
    features: torch.Tensor,
    temperature: float,
) -> dict[str, float]:
    teacher_logits = teacher(features.flatten(0, 1)).view(features.shape[:2])
    student_logits = student(features.flatten(0, 1)).view(features.shape[:2])
    teacher_prob = torch.softmax(teacher_logits / temperature, dim=-1)
    student_log_prob = torch.log_softmax(student_logits / temperature, dim=-1)
    kl = functional.kl_div(student_log_prob, teacher_prob, reduction="batchmean")
    agreement = (teacher_logits.argmax(dim=-1) == student_logits.argmax(dim=-1)).float().mean()
    centered_teacher = teacher_logits - teacher_logits.mean()
    centered_student = student_logits - student_logits.mean()
    correlation = (centered_teacher * centered_student).mean() / (
        centered_teacher.square().mean().sqrt() * centered_student.square().mean().sqrt()
    ).clamp_min(1e-12)
    return {
        "kl": float(kl.cpu()),
        "top1_agreement": float(agreement.cpu()),
        "logit_correlation": float(correlation.cpu()),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the recoverable PIE -> Factorio model continuation")
    parser.add_argument("--teacher", type=Path, default=DEFAULT_TEACHER)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--steps", type=int, default=600)
    parser.add_argument("--batch", type=int, default=8)
    parser.add_argument("--faces", type=int, default=32)
    parser.add_argument("--learning-rate", type=float, default=2e-3)
    parser.add_argument("--temperature", type=float, default=1.5)
    parser.add_argument("--seed", type=int, default=11)
    args = parser.parse_args()

    if not args.teacher.is_file():
        raise SystemExit(f"legacy teacher checkpoint is missing: {args.teacher}")
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    torch.manual_seed(args.seed)
    teacher = LegacyBlueprintTeacher().to(device)
    teacher.load_state_dict(torch.load(args.teacher, map_location=device, weights_only=True), strict=True)
    teacher.eval()
    for parameter in teacher.parameters():
        parameter.requires_grad_(False)

    student = RecoverableFactorioProposer(seed=args.seed).to(device)
    parent_before = tensor_state_sha256(student.parent.state_dict())
    optimizer = torch.optim.AdamW(student.trainable_parameters(), lr=args.learning_rate)
    generator = torch.Generator(device=device).manual_seed(args.seed)
    heldout_generator = torch.Generator(device=device).manual_seed(args.seed + 11_000)
    heldout = sample_surface(32, args.faces, heldout_generator, device)
    before = evaluate(student, teacher, heldout, args.temperature)

    student.train()
    last_loss = 0.0
    for _step in range(args.steps):
        surface = sample_surface(args.batch, args.faces, generator, device)
        flat = surface.flatten(0, 1)
        with torch.no_grad():
            teacher_logits = teacher(flat).view(args.batch, args.faces)
            teacher_prob = torch.softmax(teacher_logits / args.temperature, dim=-1)
        student_logits = student(flat).view(args.batch, args.faces)
        student_log_prob = torch.log_softmax(student_logits / args.temperature, dim=-1)
        ranking = functional.kl_div(student_log_prob, teacher_prob, reduction="batchmean")
        centered_teacher = teacher_logits - teacher_logits.mean(dim=-1, keepdim=True)
        centered_student = student_logits - student_logits.mean(dim=-1, keepdim=True)
        scale = functional.mse_loss(centered_student, centered_teacher)
        loss = ranking * (args.temperature ** 2) + 0.25 * scale
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(list(student.trainable_parameters()), 1.0)
        optimizer.step()
        last_loss = float(loss.detach().cpu())

    student.eval()
    after = evaluate(student, teacher, heldout, args.temperature)
    parent_after = tensor_state_sha256(student.parent.state_dict())
    parent_exact = parent_before == parent_after
    if not parent_exact:
        raise RuntimeError("scratch parent changed during Factorio continuation training")
    holonomy = student.holonomy_receipt(heldout[0], 0)
    if holonomy["conjugate_swap_error"] != 0.0:
        raise RuntimeError("candidate score chart is not invariant under the conjugate sign swap")

    lineage = {
        "operation": "description-independent behavioral pull-up through removable Factorio adapter",
        "teacher_checkpoint": str(args.teacher.resolve()),
        "teacher_checkpoint_sha256": file_sha256(args.teacher),
        "teacher_authority": "temporary action-ranking evidence only; not Factorio law and not parent identity",
        "parent_receipt": str(PARENT_RECEIPT),
        "parent_receipt_sha256": file_sha256(PARENT_RECEIPT),
        "training_surface": "bounded 12-feature surfaces matching the live factory selector chart",
    }
    residue = [
        "synthetic chart distillation preserves the legacy scorer surface but does not establish Factorio competence",
        "world-seated trajectories remain required for functional close",
        "the scratch parent grammar still has no native Factorio token vocabulary; the adapter is the current interface",
    ]
    student.save_continuation(
        args.output,
        optimizer=optimizer,
        lineage=lineage,
        residue=residue,
    )
    receipt: dict[str, Any] = {
        "schema": "fin-recoverable-factorio-continuation-training-v0.1",
        "status": "OPEN_CARRIED" if after["top1_agreement"] < 0.95 else "TEACHER_SURFACE_RECOVERED_WITH_RESIDUE",
        "device": str(device),
        "seed": args.seed,
        "steps": args.steps,
        "final_loss": last_loss,
        "teacher_before": before,
        "teacher_after": after,
        "parent_before_weight_sha256": parent_before,
        "parent_after_weight_sha256": parent_after,
        "parent_exactly_recovered": parent_exact,
        "recoverability": student.recoverability_receipt(),
        "multi_faceted_holonomy": holonomy,
        "lineage": lineage,
        "residue": residue,
        "checkpoint": str(args.output.resolve()),
        "checkpoint_sha256": file_sha256(args.output),
    }
    receipt_path = args.output.with_suffix(".receipt.json")
    receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
