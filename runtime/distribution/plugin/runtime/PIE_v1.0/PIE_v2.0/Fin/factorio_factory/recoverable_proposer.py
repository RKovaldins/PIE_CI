from __future__ import annotations

"""Recoverable Factorio continuation of the local scratch PIE proposer.

The 617,600-parameter parent is an immutable source of generator inference.
Factorio capability is kept in a small, removable adapter.  The observed
Factorio reservoir/world is the zero chart.  Two nonzero, conjugate faces are
transported around it: one is locally read as the inferred generator PiXPi and
the other as the multi-part interface product I_X, but their signs and labels
may exchange with observer orientation.  Removing this module's adapter state
recovers the exact parent checkpoint; no averaged or silently fine-tuned parent
weights exist.
"""

import hashlib
import sys
from pathlib import Path
from typing import Any, Iterable

import torch
from torch import nn


V2_ROOT = Path(__file__).resolve().parents[2]
SCRATCH_ROOT = V2_ROOT / "experiments" / "scratch_proposer_v0_1"
PARENT_CHECKPOINT = SCRATCH_ROOT / "loop_run_v0_1" / "proposer_after_loop.pt"
PARENT_RECEIPT = SCRATCH_ROOT / "loop_run_v0_1" / "LOOP_RECEIPT_v0_1.json"
CONTINUATION_SCHEMA = "fin-recoverable-factorio-continuation-v0.1"
PARENT_PARAMETER_COUNT = 617_600
FEATURE_DIM = 12
CANDIDATE_FEATURE_DIM = 6
WORLD_FEATURE_DIM = FEATURE_DIM - CANDIDATE_FEATURE_DIM
EMBEDDING_DIM = 128


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tensor_state_sha256(state: dict[str, torch.Tensor]) -> str:
    digest = hashlib.sha256()
    for name, value in sorted(state.items()):
        digest.update(name.encode("utf-8"))
        digest.update(value.detach().to(device="cpu").contiguous().numpy().tobytes())
    return digest.hexdigest()


def _load_parent_type() -> tuple[type[nn.Module], list[str], dict[str, int], int]:
    path = str(SCRATCH_ROOT)
    if path not in sys.path:
        sys.path.insert(0, path)
    from construction_mold_v0_1 import TOKEN_IDS, VOCABULARY  # type: ignore
    from train_scratch_proposer_v0_1 import BLOCK, TinyGPT  # type: ignore

    return TinyGPT, VOCABULARY, TOKEN_IDS, BLOCK


class RecoverableFactorioProposer(nn.Module):
    """A thin Factorio interface around the immutable scratch PIE generator.

    ``forward`` is invariant to exchanging its internal +1/-1 transports.  The
    only learned Factorio state lives in ``feature_cut`` and ``selection``.
    ``parent`` remains frozen but differentiable with respect to the interface
    input, allowing the adapter to learn how to use its existing topology.
    """

    def __init__(
        self,
        *,
        parent_checkpoint: Path = PARENT_CHECKPOINT,
        feature_dim: int = FEATURE_DIM,
        hidden: int = 48,
        seed: int = 11,
    ) -> None:
        super().__init__()
        TinyGPT, vocabulary, token_ids, block = _load_parent_type()
        self.parent_checkpoint = Path(parent_checkpoint).resolve(strict=True)
        self.parent_checkpoint_sha256 = file_sha256(self.parent_checkpoint)
        self.feature_dim = int(feature_dim)
        self.hidden = int(hidden)
        self.parent = TinyGPT(len(vocabulary), block)
        parent_state = torch.load(self.parent_checkpoint, map_location="cpu", weights_only=True)
        self.parent.load_state_dict(parent_state, strict=True)
        parent_parameters = sum(parameter.numel() for parameter in self.parent.parameters())
        if parent_parameters != PARENT_PARAMETER_COUNT:
            raise ValueError(
                f"scratch parent has {parent_parameters} parameters; expected {PARENT_PARAMETER_COUNT}"
            )
        self.parent_weight_sha256 = tensor_state_sha256(self.parent.state_dict())
        for parameter in self.parent.parameters():
            parameter.requires_grad_(False)
        self.parent.eval()

        # A seated algebraic prompt provides a fixed parent chart.  Factorio's
        # continuous face enters only at <answer>, the invariant recovery cut.
        anchor = ["<bos>", "<task>", "partition", "<target>", "60", "<forbid>", "none", "<answer>"]
        self.register_buffer(
            "anchor_ids",
            torch.tensor([token_ids[token] for token in anchor], dtype=torch.long),
            persistent=False,
        )
        with torch.random.fork_rng():
            torch.manual_seed(seed)
            self.world_chart = nn.Sequential(
                nn.Linear(WORLD_FEATURE_DIM, EMBEDDING_DIM),
                nn.Tanh(),
                nn.Linear(EMBEDDING_DIM, EMBEDDING_DIM),
            )
            self.proposal_chart = nn.Sequential(
                nn.Linear(CANDIDATE_FEATURE_DIM, EMBEDDING_DIM),
                nn.Tanh(),
                nn.Linear(EMBEDDING_DIM, EMBEDDING_DIM),
            )
            self.orientation = nn.Linear(EMBEDDING_DIM, EMBEDDING_DIM, bias=False)
            # A symmetric readout is unchanged when observer orientation swaps
            # which nonzero face is called PiXPi and which is called I_X.
            self.selection = nn.Sequential(
                nn.LayerNorm(2 * EMBEDDING_DIM),
                nn.Linear(2 * EMBEDDING_DIM, self.hidden),
                nn.Tanh(),
                nn.Linear(self.hidden, 1),
            )

    def train(self, mode: bool = True) -> "RecoverableFactorioProposer":
        super().train(mode)
        # nn.Module.train propagates to children; force the immutable parent
        # back to deterministic evaluation so dropout cannot counterfeit tax.
        self.parent.eval()
        return self

    def trainable_parameters(self) -> Iterable[nn.Parameter]:
        yield from self.world_chart.parameters()
        yield from self.proposal_chart.parameters()
        yield from self.orientation.parameters()
        yield from self.selection.parameters()

    def _transport(
        self,
        world_zero: torch.Tensor,
        oriented_displacement: torch.Tensor,
        sign: float,
    ) -> torch.Tensor:
        batch = world_zero.shape[0]
        ids = self.anchor_ids.unsqueeze(0).expand(batch, -1)
        positions = torch.arange(ids.shape[1], device=world_zero.device)
        x = self.parent.tok(ids) + self.parent.pos(positions).unsqueeze(0)
        x = x.clone()
        # QXQ is the shared observed world at zero.  The nonzero faces are
        # equal-and-opposite transports around that common world chart.
        x[:, -1, :] = x[:, -1, :] + world_zero + float(sign) * oriented_displacement
        mask = torch.triu(
            torch.ones(ids.shape[1], ids.shape[1], device=world_zero.device), diagonal=1
        ).bool()
        for layer in self.parent.layers:
            x = layer(x, src_mask=mask)
        return self.parent.ln(x[:, -1, :])

    def holonomy_faces(self, features: torch.Tensor) -> dict[str, torch.Tensor]:
        if features.ndim != 2 or features.shape[1] != self.feature_dim:
            raise ValueError(f"expected [candidates, {self.feature_dim}]")
        proposal_features = features[:, :CANDIDATE_FEATURE_DIM]
        world_features = features[:, CANDIDATE_FEATURE_DIM:]
        world_zero = self.world_chart(world_features)
        proposal = self.proposal_chart(proposal_features)
        displacement = self.orientation(proposal)
        face_a = self._transport(world_zero, displacement, +1.0)
        face_b = self._transport(world_zero, displacement, -1.0)
        observer_invariant = 0.5 * (face_a + face_b)
        taxed_twist = 0.25 * (face_a - face_b).square()
        # Cut, not average. Symmetric part = recovered invariant; antisymmetric
        # part = the cut product. identifiability -> 1 when the faces agree
        # (full rank, commit the invariant), -> 0 when they disagree
        # (rank-deficient, carry the OR). Commit policy is the caller's.
        signal = observer_invariant.square().mean(dim=-1)
        disagreement = taxed_twist.mean(dim=-1)
        identifiability = signal / (signal + disagreement + 1e-6)
        return {
            "world_zero": world_zero,
            "face_a": face_a,
            "face_b": face_b,
            "observer_invariant": observer_invariant,
            "taxed_twist": taxed_twist,
            "identifiability": identifiability,
        }

    def forward(self, features: torch.Tensor) -> torch.Tensor:
        faces = self.holonomy_faces(features)
        readout = torch.cat((faces["observer_invariant"], faces["taxed_twist"]), dim=-1)
        return self.selection(readout).squeeze(-1)

    @torch.no_grad()
    def holonomy_receipt(self, features: torch.Tensor, selected_index: int | None = None) -> dict[str, Any]:
        faces = self.holonomy_faces(features)
        invariant = faces["observer_invariant"]
        twist = faces["taxed_twist"]
        # Explicitly perform the +1/-1 swap.  A lawful comparison based on the
        # shared world-zero chart must return the same invariant readout/tax.
        swapped_invariant = 0.5 * (faces["face_b"] + faces["face_a"])
        swapped_twist = 0.25 * (faces["face_b"] - faces["face_a"]).square()
        index = int(selected_index or 0)
        return {
            "schema": "fin-multi-faceted-holonomy-readout-v0.1",
            "roles": {
                "0": "QXQ_observed_factorio_reservoir_world",
                "+1_or_-1_face_a": "locally_PiXPi_or_I_X",
                "-1_or_+1_face_b": "locally_I_X_or_PiXPi",
            },
            "cut_status": "inferred from the relation among QXQ, PiXPi, and I_X; not installed as an occupant",
            "generator_status": "PiXPi is the residue-bearing generator sufficient for this observation, never absolute truth",
            "interface_status": "I_X is the multi-part product of the cut, not the cut itself",
            "selected_index": index,
            "world_zero_norm": float(torch.linalg.vector_norm(faces["world_zero"][index]).cpu()),
            "observer_invariant_norm": float(torch.linalg.vector_norm(invariant[index]).cpu()),
            "taxed_twist": float(twist[index].mean().cpu()),
            "conjugate_swap_error": float(
                torch.max(torch.abs(invariant - swapped_invariant)).cpu()
                + torch.max(torch.abs(twist - swapped_twist)).cpu()
            ),
            "comparison_law": "align both nonzero faces on the same observed world-zero chart; never globally pin their signs or roles",
        }

    def adapter_state_dict(self) -> dict[str, torch.Tensor]:
        state: dict[str, torch.Tensor] = {}
        for prefix, module in (
            ("world_chart", self.world_chart),
            ("proposal_chart", self.proposal_chart),
            ("orientation", self.orientation),
            ("selection", self.selection),
        ):
            for name, value in module.state_dict().items():
                state[f"{prefix}.{name}"] = value.detach().cpu()
        return state

    def load_adapter_state_dict(self, state: dict[str, torch.Tensor]) -> None:
        world = {key.removeprefix("world_chart."): value for key, value in state.items() if key.startswith("world_chart.")}
        proposal = {key.removeprefix("proposal_chart."): value for key, value in state.items() if key.startswith("proposal_chart.")}
        orientation = {key.removeprefix("orientation."): value for key, value in state.items() if key.startswith("orientation.")}
        selection = {key.removeprefix("selection."): value for key, value in state.items() if key.startswith("selection.")}
        self.world_chart.load_state_dict(world, strict=True)
        self.proposal_chart.load_state_dict(proposal, strict=True)
        self.orientation.load_state_dict(orientation, strict=True)
        self.selection.load_state_dict(selection, strict=True)

    def recoverability_receipt(self) -> dict[str, Any]:
        parent_state = self.parent.state_dict()
        current_hash = tensor_state_sha256(parent_state)
        frozen = all(not parameter.requires_grad for parameter in self.parent.parameters())
        trainable = sum(parameter.numel() for parameter in self.trainable_parameters())
        return {
            "schema": "fin-factorio-parent-recovery-v0.1",
            "status": "EXACT_PARENT_RECOVERABLE" if current_hash == self.parent_weight_sha256 and frozen else "OPEN",
            "parent_checkpoint": str(self.parent_checkpoint),
            "parent_checkpoint_sha256": self.parent_checkpoint_sha256,
            "parent_weight_sha256": current_hash,
            "parent_parameters": sum(parameter.numel() for parameter in self.parent.parameters()),
            "parent_frozen": frozen,
            "factorio_adapter_parameters": trainable,
            "projection": "delete world_chart + proposal_chart + orientation + selection; recover byte-identical scratch parent",
            "orientation": "PiXPi/I_X signs and roles conjugate around QXQ world-zero",
        }

    def save_continuation(
        self,
        path: Path,
        *,
        optimizer: torch.optim.Optimizer | None = None,
        lineage: dict[str, Any] | None = None,
        residue: list[str] | None = None,
    ) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        payload: dict[str, Any] = {
            "schema": CONTINUATION_SCHEMA,
            "parent": self.recoverability_receipt(),
            "adapter_state_dict": self.adapter_state_dict(),
            "config": {"feature_dim": self.feature_dim, "hidden": self.hidden},
            "lineage": lineage or {},
            "residue": residue or [],
        }
        if optimizer is not None:
            payload["optimizer_state_dict"] = optimizer.state_dict()
        torch.save(payload, path)

    def load_continuation(
        self,
        path: Path,
        *,
        optimizer: torch.optim.Optimizer | None = None,
    ) -> dict[str, Any]:
        payload = torch.load(path, map_location="cpu", weights_only=True)
        if payload.get("schema") != CONTINUATION_SCHEMA:
            raise ValueError("checkpoint is not a recoverable Fin Factorio continuation")
        parent = payload.get("parent") or {}
        if parent.get("parent_checkpoint_sha256") != self.parent_checkpoint_sha256:
            raise ValueError("Factorio adapter belongs to a different scratch parent")
        if parent.get("parent_weight_sha256") != self.parent_weight_sha256:
            raise ValueError("Factorio adapter parent state does not recover this scratch parent")
        self.load_adapter_state_dict(payload["adapter_state_dict"])
        if optimizer is not None and payload.get("optimizer_state_dict"):
            optimizer.load_state_dict(payload["optimizer_state_dict"])
        return payload
