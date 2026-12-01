from __future__ import annotations

"""A trainable, recoverable Factorio-specialist descendant of the PIE potato.

This is deliberately not a feature scorer.  It consumes typed Factorio charts
and complete action programs, learns both an action language and a consequence
value, and can emit new blueprint programs through a constrained grammar.

The original 617,600 parameter scratch proposer remains an immutable ancestor.
Compatible transformer tensors seed this specialist once; subsequent Factorio
weights live in a separate checkpoint.  Deleting the specialist therefore
recovers the byte-identical ancestor rather than silently overwriting it.
"""

import bisect
import hashlib
import json
import math
import random
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Iterable, Sequence

import torch
import torch.nn.functional as F
from torch import nn


V2_ROOT = Path(__file__).resolve().parents[2]
SCRATCH_ROOT = V2_ROOT / "experiments" / "scratch_proposer_v0_1"
PARENT_CHECKPOINT = SCRATCH_ROOT / "loop_run_v0_1" / "proposer_after_loop.pt"
PARENT_PARAMETER_COUNT = 617_600
CORTEX_SCHEMA = "fin-factorio-cortex-v0.1"
BLOCK = 512
MAX_CELLS = 8
COORD_MIN = -32
COORD_MAX = 32

SPECIAL = (
    "<pad>", "<bos>", "<world>", "<cut>", "<answer>", "<birth>",
    "<yield>", "<death>", "<anchor>", "<cell>", "<entity>", "<dx>",
    "<dy>", "<dir>", "<recipe>", "<unit>", "<sep>", "<none>",
    "<end>", "<eos>",
)
COORDS = tuple(f"<n:{value}>" for value in range(COORD_MIN, COORD_MAX + 1))
DIRECTIONS = tuple(f"<d:{value}>" for value in (0, 4, 8, 12))
BYTES = tuple(f"<b:{value}>" for value in range(256))
VOCABULARY = list(SPECIAL + COORDS + DIRECTIONS + BYTES)
TOKEN_IDS = {token: index for index, token in enumerate(VOCABULARY)}


def canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tensor_state_sha256(state: dict[str, torch.Tensor]) -> str:
    result = hashlib.sha256()
    for name, value in sorted(state.items()):
        result.update(name.encode("utf-8"))
        result.update(value.detach().cpu().contiguous().numpy().tobytes())
    return result.hexdigest()


def _load_potato_type() -> tuple[type[nn.Module], list[str]]:
    path = str(SCRATCH_ROOT)
    if path not in sys.path:
        sys.path.insert(0, path)
    from construction_mold_v0_1 import VOCABULARY as PARENT_VOCABULARY  # type: ignore
    from train_scratch_proposer_v0_1 import TinyGPT  # type: ignore

    return TinyGPT, list(PARENT_VOCABULARY)


def _byte_ids(value: str) -> list[int]:
    return [TOKEN_IDS[f"<b:{byte}>"] for byte in value.encode("utf-8", errors="replace")]


def _text(ids: Sequence[int]) -> str:
    payload = bytes(
        int(VOCABULARY[index][3:-1])
        for index in ids
        if 0 <= int(index) < len(VOCABULARY) and VOCABULARY[int(index)].startswith("<b:")
    )
    return payload.decode("utf-8", errors="replace")


def _half_tile(value: float) -> int:
    return max(COORD_MIN, min(COORD_MAX, int(round(float(value) * 2.0))))


def _xy(value: dict[str, Any] | None) -> tuple[float, float]:
    value = value or {}
    return float(value.get("x") or 0.0), float(value.get("y") or 0.0)


def _anchor_ports(
    ledger: dict[str, Any], thought: dict[str, Any] | None = None, *, limit: int = 32,
) -> list[dict[str, Any]]:
    """Expose existing interfaces plus lawful room for independent nucleation."""
    rows = list(ledger.get("open_ports") or [])
    center = _xy(ledger.get("center"))
    radius = max(1.0, float(ledger.get("radius") or 1.0))
    blocked = list(ledger.get("blocked_boxes") or [])

    def clear_cut(position: tuple[float, float], margin: float = 4.5) -> bool:
        if max(abs(position[0] - center[0]), abs(position[1] - center[1])) > max(0.0, radius - margin):
            return False
        return not any(
            position[0] + margin > float(box.get("left") or 0.0)
            and position[0] - margin < float(box.get("right") or 0.0)
            and position[1] + margin > float(box.get("top") or 0.0)
            and position[1] - margin < float(box.get("bottom") or 0.0)
            for box in blocked
        )

    # A free cut is coordinate capacity, not a layout template.  Without it,
    # removing the semantic attachment gate changed no behavior because every
    # neural anchor still originated at an existing factory port.
    # The aperture is 128+ tiles wide, but one materialization has a 600-tick
    # carrier deadline.  Nucleation therefore advances by a local causal step;
    # later structures expose new ports and recursively cover the full square.
    # Reachability alone is insufficient when carrier travel time exceeds the
    # close budget.
    span = min(max(6.0, radius * 0.72), 18.0)
    for x_scale, y_scale in (
        (-1.0, -1.0), (0.0, -1.0), (1.0, -1.0),
        (-1.0, 0.0), (0.0, 0.0), (1.0, 0.0),
        (-1.0, 1.0), (0.0, 1.0), (1.0, 1.0),
        (-0.5, -0.5), (0.5, -0.5), (-0.5, 0.5), (0.5, 0.5),
    ):
        position = (
            round((center[0] + x_scale * span) * 2.0) / 2.0,
            round((center[1] + y_scale * span) * 2.0) / 2.0,
        )
        if clear_cut(position):
            rows.append({
                "owner_unit": None, "owner_name": None,
                "kind": "free-aperture-cut",
                "position": {"x": position[0], "y": position[1]},
                "direction": 0, "declared_items": [], "carried_items": [],
            })

    family = ((thought or {}).get("recipe_flow_plan") or {}).get("next_family") or {}
    target = str(family.get("resource_name") or family.get("output") or "")
    law = (thought or {}).get("factorio_law") or {}
    resource_points = [
        _xy(sample)
        for resource in law.get("resources") or []
        if not target or str(resource.get("name") or "") == target
        for sample in resource.get("samples") or []
    ]
    if resource_points:
        resource_rows = [{
            "owner_unit": None, "owner_name": str(target or "resource"),
            "kind": "resource-sample-cut",
            "position": {"x": point[0], "y": point[1]},
            "direction": 0, "declared_items": [target] if target else [],
            "carried_items": [],
        } for point in resource_points if clear_cut(point, margin=2.5)]
        relevant_ports = sorted(
            list(ledger.get("open_ports") or []),
            key=lambda row: min(math.dist(_xy(row.get("position")), point) for point in resource_points),
        )
        rows = resource_rows + relevant_ports + rows

    if len(rows) <= limit:
        return rows
    # Farthest-point sampling prevents Factorio's stable x/y sort from turning
    # a finite neural aperture into an accidental left-edge-only worldview.
    remaining = list(range(len(rows)))
    seed = min(remaining, key=lambda index: (math.dist(_xy(rows[index].get("position")), center), index))
    cover = [rows[seed]]
    remaining.remove(seed)
    cover_limit = max(1, limit // 2)
    while remaining and len(cover) < cover_limit:
        selected = max(
            remaining,
            key=lambda index: min(
                math.dist(_xy(rows[index].get("position")), _xy(chosen.get("position")))
                for chosen in cover
            ),
        )
        cover.append(rows[selected])
        remaining.remove(selected)

    relevant = []
    if resource_points:
        relevant = sorted(
            rows,
            key=lambda row: min(math.dist(_xy(row.get("position")), point) for point in resource_points),
        )[:limit]
        # For an extraction pressure, a port whose finite action horizon cannot
        # reach the demanded substrate is not a lawful anchor for this cut. Do
        # not let the learned anchor-index habit reintroduce an irrelevant edge
        # merely because the neural aperture has room for it.
        rows = relevant + rows

    result: list[dict[str, Any]] = []
    seen: set[tuple[float, float, str, int]] = set()
    for row in relevant + cover + rows:
        key = (*_xy(row.get("position")), str(row.get("kind") or ""), int(row.get("owner_unit") or 0))
        if key in seen:
            continue
        seen.add(key)
        result.append(row)
        if len(result) >= limit:
            break
    return result


def _trim_row(row: dict[str, Any], keys: Sequence[str]) -> dict[str, Any]:
    return {key: row[key] for key in keys if key in row and row[key] not in (None, [], {}, "")}


def typed_factorio_chart(
    observation: dict[str, Any],
    thought: dict[str, Any] | None,
    ledger: dict[str, Any] | None,
) -> dict[str, Any]:
    """Preserve typed relations while bounding one transformer's aperture.

    No score or preferred entity is computed here.  The bound is a sensory
    window: successive trajectories expose different world cuts and the exact
    typed records remain in the trajectory ledger.
    """
    thought = thought or {}
    ledger = ledger or {}
    center = _xy(observation.get("position"))
    entities = list(observation.get("world_entities") or [])
    entities.sort(key=lambda row: (
        math.dist(_xy(row.get("position")), center),
        int(row.get("unit_number") or 0),
    ))
    entity_keys = (
        "unit_number", "name", "type", "position", "direction", "recipe",
        "source_resource", "status_name", "energy", "electric_buffer_size",
        "fluidbox", "inventories", "transport_lines", "recipe_ingredients",
        "recipe_products", "crafting_speed", "mining_speed",
    )
    ports = [
        _trim_row(row, ("owner_name", "owner_type", "kind", "position", "direction", "declared_items"))
        for row in _anchor_ports(ledger, thought, limit=12)
    ]
    law = thought.get("factorio_law") or {}
    plan = thought.get("recipe_flow_plan") or {}
    recipe_names: set[str] = set()
    for family in plan.get("families") or []:
        if family.get("recipe"):
            recipe_names.add(str(family["recipe"]))
    for demand in plan.get("root_demands") or []:
        if demand.get("item"):
            recipe_names.add(str(demand["item"]))
    recipes = []
    for row in law.get("recipes") or []:
        if str(row.get("category") or "") == "parameters" or not (row.get("products") or []):
            continue
        products = {str(product.get("name")) for product in row.get("products") or []}
        if str(row.get("name")) in recipe_names or products.intersection(recipe_names):
            recipes.append(_trim_row(row, (
                "name", "category", "enabled", "energy", "ingredients", "products",
            )))
    if not recipes:
        recipes = [
            _trim_row(row, ("name", "category", "enabled", "energy", "ingredients", "products"))
            for row in law.get("recipes") or []
            if str(row.get("category") or "") != "parameters"
            and bool(row.get("products") or [])
        ][:12]
    return {
        "world": {
            "generation": observation.get("generation"),
            "tick": observation.get("tick"),
            "center": observation.get("position"),
            "radius": observation.get("radius"),
            "research": observation.get("research") or law.get("research"),
            "reservoir": observation.get("reservoir") or [],
            "entities": [_trim_row(row, entity_keys) for row in entities[:16]],
            "structures": list(observation.get("structures") or [])[:8],
            "ports": ports,
        },
        "pressure": {
            "governing": thought.get("governing_pressure"),
            "intent": thought.get("intent"),
            "roots": list(plan.get("root_demands") or [])[:12],
            "families": list(plan.get("families") or [])[:12],
            "edges": list(plan.get("edges") or [])[:16],
            "residue": list(plan.get("typed_residues") or thought.get("causal_residue") or [])[:12],
            "tear": thought.get("curvature_tear"),
        },
        "law": {
            "recipes": recipes[:16],
            "research": law.get("research"),
            "technologies": list(law.get("technologies") or [])[:8],
            "resources": list(law.get("resources") or [])[:8],
        },
    }


@dataclass
class EncodedTrajectory:
    ids: list[int]
    prompt_length: int
    candidate_id: str | None = None
    label: float | None = None
    source: str | None = None

    def json(self) -> dict[str, Any]:
        return {
            "ids": self.ids,
            "prompt_length": self.prompt_length,
            "candidate_id": self.candidate_id,
            "label": self.label,
            "source": self.source,
        }

    @classmethod
    def from_json(cls, value: dict[str, Any]) -> "EncodedTrajectory":
        return cls(
            ids=[int(row) for row in value["ids"]],
            prompt_length=int(value["prompt_length"]),
            candidate_id=value.get("candidate_id"),
            label=float(value["label"]) if value.get("label") is not None else None,
            source=value.get("source"),
        )


class FactorioCodec:
    pad_id = TOKEN_IDS["<pad>"]

    def prompt(
        self,
        observation: dict[str, Any],
        thought: dict[str, Any] | None,
        ledger: dict[str, Any] | None,
        *,
        reserve: int = 220,
    ) -> list[int]:
        chart = canonical(typed_factorio_chart(observation, thought, ledger))
        room = max(32, BLOCK - int(reserve) - 5)
        payload = _byte_ids(chart)
        # Rotate the deterministic cut with game generation.  Over a trajectory
        # the blob sees the full typed chart instead of one permanently favored
        # prefix.  The cut offset is itself written into the prompt.
        if len(payload) > room:
            generation = int(observation.get("generation") or 0)
            start = (generation * room) % len(payload)
            payload = (payload + payload)[start:start + room]
        return [TOKEN_IDS["<bos>"], TOKEN_IDS["<world>"]] + payload + [TOKEN_IDS["<cut>"], TOKEN_IDS["<answer>"]]

    @staticmethod
    def _anchor_for(candidate: dict[str, Any], ledger: dict[str, Any] | None) -> tuple[int, tuple[float, float]]:
        ports = _anchor_ports(ledger or {}, None, limit=32)
        cells = (candidate.get("blueprint") or {}).get("cells") or []
        first = _xy((cells[0] if cells else {}).get("position"))
        if not ports:
            return 0, first
        index = min(range(len(ports)), key=lambda offset: math.dist(_xy(ports[offset].get("position")), first))
        return index, _xy(ports[index].get("position"))

    @staticmethod
    def _string(value: str) -> list[int]:
        return _byte_ids(str(value)) + [TOKEN_IDS["<sep>"]]

    def action(self, candidate: dict[str, Any], ledger: dict[str, Any] | None = None) -> list[int]:
        move = str(candidate.get("move_type") or "BIRTH").upper()
        if move == "YIELD":
            return [TOKEN_IDS["<yield>"], TOKEN_IDS["<end>"], TOKEN_IDS["<eos>"]]
        if move == "DEATH":
            result = [TOKEN_IDS["<death>"]]
            for unit in list(candidate.get("unit_numbers") or [])[:64]:
                result.extend([TOKEN_IDS["<unit>"]] + self._string(str(int(unit))))
            return result + [TOKEN_IDS["<end>"], TOKEN_IDS["<eos>"]]
        anchor_index, anchor = self._anchor_for(candidate, ledger)
        result = [
            TOKEN_IDS["<birth>"], TOKEN_IDS["<anchor>"],
            TOKEN_IDS[f"<n:{max(0, min(31, anchor_index))}>"],
        ]
        cells = list((candidate.get("blueprint") or {}).get("cells") or [])[:MAX_CELLS]
        for cell in cells:
            position = _xy(cell.get("position"))
            result.extend([
                TOKEN_IDS["<cell>"], TOKEN_IDS["<entity>"],
                *self._string(str(cell.get("entity_name") or "")),
                TOKEN_IDS["<dx>"], TOKEN_IDS[f"<n:{_half_tile(position[0] - anchor[0])}>"],
                TOKEN_IDS["<dy>"], TOKEN_IDS[f"<n:{_half_tile(position[1] - anchor[1])}>"],
                TOKEN_IDS["<dir>"], TOKEN_IDS[f"<d:{int(cell.get('direction') or 0) if int(cell.get('direction') or 0) in (0, 4, 8, 12) else 0}>"],
                TOKEN_IDS["<recipe>"],
            ])
            if cell.get("recipe"):
                result.extend(self._string(str(cell["recipe"])))
            else:
                result.append(TOKEN_IDS["<none>"])
        return result + [TOKEN_IDS["<end>"], TOKEN_IDS["<eos>"]]

    def trajectory(
        self,
        observation: dict[str, Any],
        thought: dict[str, Any] | None,
        ledger: dict[str, Any] | None,
        candidate: dict[str, Any],
        *,
        label: float | None = None,
        source: str | None = None,
    ) -> EncodedTrajectory:
        action = self.action(candidate, ledger)
        prompt = self.prompt(observation, thought, ledger, reserve=len(action))
        ids = (prompt + action)[-BLOCK:]
        # If the left edge was clipped, training begins at the surviving action
        # boundary; this never turns world bytes into target tokens.
        prompt_length = max(1, len(ids) - len(action))
        return EncodedTrajectory(
            ids=ids,
            prompt_length=prompt_length,
            candidate_id=candidate.get("candidate_id"),
            label=label,
            source=source,
        )


class FactorioCortex(nn.Module):
    """PIE-potato topology grown into a separately recoverable domain blob."""

    def __init__(self, *, seed: int = 11, inherit_parent: bool = True) -> None:
        super().__init__()
        TinyGPT, parent_vocabulary = _load_potato_type()
        with torch.random.fork_rng():
            torch.manual_seed(seed)
            self.backbone = TinyGPT(len(VOCABULARY), BLOCK)
            self.value_head = nn.Linear(128, 1)
        self.codec = FactorioCodec()
        self.parent_checkpoint = PARENT_CHECKPOINT.resolve(strict=True)
        self.parent_checkpoint_sha256 = file_sha256(self.parent_checkpoint)
        self.parent_weight_sha256 = ""
        self.transfer_manifest: dict[str, Any] = {}
        if inherit_parent:
            self._inherit_parent(parent_vocabulary)
        self.birth_weight_sha256 = tensor_state_sha256(self.state_dict())

    def _inherit_parent(self, parent_vocabulary: list[str]) -> None:
        TinyGPT, _ = _load_potato_type()
        parent = TinyGPT(len(parent_vocabulary), 14)
        parent_state = torch.load(self.parent_checkpoint, map_location="cpu", weights_only=True)
        parent.load_state_dict(parent_state, strict=True)
        if sum(parameter.numel() for parameter in parent.parameters()) != PARENT_PARAMETER_COUNT:
            raise ValueError("scratch PIE parent topology changed")
        self.parent_weight_sha256 = tensor_state_sha256(parent.state_dict())
        with torch.no_grad():
            self.backbone.layers.load_state_dict(parent.layers.state_dict(), strict=True)
            self.backbone.ln.load_state_dict(parent.ln.state_dict(), strict=True)
            count = min(parent.pos.weight.shape[0], self.backbone.pos.weight.shape[0])
            self.backbone.pos.weight[:count].copy_(parent.pos.weight[:count])
            copied_tokens = []
            parent_ids = {token: index for index, token in enumerate(parent_vocabulary)}
            for token, old_index in parent_ids.items():
                new_index = TOKEN_IDS.get(token)
                if new_index is None:
                    continue
                self.backbone.tok.weight[new_index].copy_(parent.tok.weight[old_index])
                self.backbone.head.weight[new_index].copy_(parent.head.weight[old_index])
                copied_tokens.append(token)
        self.transfer_manifest = {
            "law": "copy only shape-compatible ancestor tensors; new Factorio symbols and value face begin random",
            "copied": ["transformer.layers.*", "layer_norm.*", f"position[0:{count}]"],
            "shared_tokens": copied_tokens,
            "untransferred_parent_tokens": sorted(set(parent_vocabulary) - set(copied_tokens)),
        }

    @property
    def parameter_count(self) -> int:
        return sum(parameter.numel() for parameter in self.parameters())

    def hidden(self, ids: torch.Tensor) -> torch.Tensor:
        length = ids.shape[1]
        if length > BLOCK:
            raise ValueError(f"Factorio cortex sequence exceeds block {BLOCK}")
        positions = torch.arange(length, device=ids.device)
        x = self.backbone.tok(ids) + self.backbone.pos(positions)
        mask = torch.triu(torch.ones(length, length, device=ids.device), diagonal=1).bool()
        for layer in self.backbone.layers:
            x = layer(x, src_mask=mask)
        return self.backbone.ln(x)

    def values(self, trajectories: Sequence[EncodedTrajectory]) -> torch.Tensor:
        if not trajectories:
            return torch.empty(0, device=next(self.parameters()).device)
        device = next(self.parameters()).device
        width = max(len(row.ids) for row in trajectories)
        ids = torch.full((len(trajectories), width), self.codec.pad_id, dtype=torch.long, device=device)
        lengths = []
        for index, row in enumerate(trajectories):
            current = torch.tensor(row.ids, dtype=torch.long, device=device)
            ids[index, :len(row.ids)] = current
            lengths.append(len(row.ids))
        hidden = self.hidden(ids)
        positions = torch.tensor(lengths, device=device) - 1
        return self.value_head(hidden[torch.arange(len(trajectories), device=device), positions]).squeeze(-1)

    def score_candidates(
        self,
        observation: dict[str, Any],
        thought: dict[str, Any] | None,
        ledger: dict[str, Any] | None,
        candidates: Sequence[dict[str, Any]],
    ) -> tuple[torch.Tensor, list[EncodedTrajectory]]:
        traces = [self.codec.trajectory(observation, thought, ledger, row) for row in candidates]
        return self.values(traces), traces

    def learn_trace(
        self,
        traces: Sequence[EncodedTrajectory],
        selected_index: int,
        reward: float,
        optimizer: torch.optim.Optimizer,
    ) -> dict[str, Any]:
        logits = self.values(traces)
        index = int(selected_index)
        bounded_reward = max(-4.0, min(4.0, float(reward)))
        policy = -bounded_reward * torch.log_softmax(logits, dim=0)[index] if len(traces) > 1 else logits[index] * 0.0
        if bounded_reward == 0.0:
            consequence = logits[index] * 0.0
        else:
            target = torch.tensor(1.0 if bounded_reward > 0 else 0.0, device=logits.device)
            consequence = F.binary_cross_entropy_with_logits(logits[index], target)
        loss = policy + consequence
        optimizer.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(self.parameters(), 1.0)
        optimizer.step()
        return {
            "loss": float(loss.detach().cpu()),
            "policy_loss": float(policy.detach().cpu()),
            "consequence_loss": float(consequence.detach().cpu()),
            "reward": float(reward),
            "weight_sha256": tensor_state_sha256(self.state_dict()),
        }

    def learn_certified_trace(
        self,
        trace: EncodedTrajectory,
        optimizer: torch.optim.Optimizer,
    ) -> dict[str, Any]:
        """Teach the generator only a world-certified causal subprogram.

        `learn_trace` trains consequence/value selection among whole proposed
        faces. It does not provide an action-token target. A real material
        event supplies that stronger witness, but only for the connected cells
        which caused it—not for every disconnected cell that happened to share
        the original blueprint.
        """
        certified = EncodedTrajectory(
            ids=list(trace.ids),
            prompt_length=int(trace.prompt_length),
            candidate_id=str(trace.candidate_id),
            label=1.0,
            source="WORLD_CERTIFIED_CAUSAL_COMPONENT",
        )
        loss, parts = self.supervised_loss([certified])
        optimizer.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(self.parameters(), 1.0)
        optimizer.step()
        return {
            "loss": float(loss.detach().cpu()),
            "language_loss": parts["language"],
            "consequence_loss": parts["consequence"],
            "positive_tokens": parts["positive_tokens"],
            "weight_sha256": tensor_state_sha256(self.state_dict()),
            "law": "only a connected world-certified causal component becomes a positive action-language target",
        }

    def supervised_loss(self, batch: Sequence[EncodedTrajectory]) -> tuple[torch.Tensor, dict[str, float]]:
        if not batch:
            raise ValueError("empty Factorio cortex batch")
        device = next(self.parameters()).device
        width = max(len(row.ids) for row in batch)
        data = torch.full((len(batch), width), self.codec.pad_id, dtype=torch.long, device=device)
        target_mask = torch.zeros((len(batch), width - 1), dtype=torch.float32, device=device)
        labels = torch.tensor([float(row.label or 0.0) for row in batch], device=device)
        lengths = []
        for index, row in enumerate(batch):
            data[index, :len(row.ids)] = torch.tensor(row.ids, dtype=torch.long, device=device)
            lengths.append(len(row.ids))
            if float(row.label or 0.0) > 0.5:
                target_mask[index, max(0, row.prompt_length - 1):len(row.ids) - 1] = 1.0
        hidden = self.hidden(data)
        lm_logits = self.backbone.head(hidden[:, :-1])
        targets = data[:, 1:]
        per_token = F.cross_entropy(
            lm_logits.reshape(-1, len(VOCABULARY)), targets.reshape(-1), reduction="none",
        ).view(targets.shape)
        denom = target_mask.sum().clamp_min(1.0)
        language = (per_token * target_mask).sum() / denom
        positions = torch.tensor(lengths, device=device) - 1
        values = self.value_head(hidden[torch.arange(len(batch), device=device), positions]).squeeze(-1)
        consequence = F.binary_cross_entropy_with_logits(values, labels)
        loss = language + consequence
        return loss, {
            "language": float(language.detach().cpu()),
            "consequence": float(consequence.detach().cpu()),
            "positive_tokens": float(target_mask.sum().detach().cpu()),
        }

    @torch.no_grad()
    def _next(self, prefix: list[int], allowed: Sequence[int], temperature: float, generator: torch.Generator) -> int:
        device = next(self.parameters()).device
        prefix = prefix[-BLOCK:]
        ids = torch.tensor([prefix], dtype=torch.long, device=device)
        logits = self.backbone.head(self.hidden(ids))[0, -1]
        allowed_tensor = torch.tensor(list(allowed), dtype=torch.long, device=device)
        probabilities = torch.softmax(logits[allowed_tensor] / max(0.05, float(temperature)), dim=0)
        picked = int(torch.multinomial(probabilities, 1, generator=generator).item())
        return int(allowed_tensor[picked].item())

    @torch.no_grad()
    def _sample_string(
        self,
        prefix: list[int],
        choices: Sequence[str],
        temperature: float,
        generator: torch.Generator,
        *,
        allow_none: bool = False,
    ) -> tuple[str | None, list[int]]:
        byte_choices = sorted({choice.encode("utf-8") for choice in choices if choice})
        current = b""
        emitted: list[int] = []
        while True:
            continuations = [choice for choice in byte_choices if choice.startswith(current)]
            allowed: set[int] = set()
            complete = current in byte_choices
            if complete:
                allowed.add(TOKEN_IDS["<sep>"])
            if not current and allow_none:
                allowed.add(TOKEN_IDS["<none>"])
            for choice in continuations:
                if len(choice) > len(current):
                    allowed.add(TOKEN_IDS[f"<b:{choice[len(current)]}>"])
            if not allowed:
                return None, emitted
            token = self._next(prefix + emitted, sorted(allowed), temperature, generator)
            emitted.append(token)
            if token == TOKEN_IDS["<none>"]:
                return None, emitted
            if token == TOKEN_IDS["<sep>"]:
                return current.decode("utf-8"), emitted
            current += bytes([int(VOCABULARY[token][3:-1])])

    @torch.no_grad()
    def sample_blueprint(
        self,
        observation: dict[str, Any],
        thought: dict[str, Any],
        ledger: dict[str, Any],
        *,
        local_relation: Callable[[dict[str, Any], dict[str, Any]], bool] | None = None,
        partial_audit: Callable[[dict[str, Any]], dict[str, Any]] | None = None,
        anchor_mode: str = "all",
        temperature: float = 0.9,
        generator: torch.Generator | None = None,
    ) -> dict[str, Any] | None:
        ports = _anchor_ports(ledger, thought, limit=32)
        if anchor_mode == "free":
            free_ports = [
                row for row in ports
                if row.get("kind") in {"free-aperture-cut", "resource-sample-cut"}
            ]
            if free_ports:
                ports = free_ports
        if not ports:
            center = _xy(ledger.get("center"))
            ports = [{"position": {"x": center[0], "y": center[1]}, "direction": 0}]
        law = thought.get("factorio_law") or {}
        flow_family = (thought.get("recipe_flow_plan") or {}).get("next_family") or {}
        available = thought.get("available_inventory") or {}
        placeable_rows = {
            str(row.get("entity_name")): row
            for row in law.get("placeables") or [] if row.get("entity_name")
        }
        # This is a Factorio feasibility mask, equivalent to the old potato's
        # grammar mask. It does not rank or prefer a building.
        entities = sorted(
            name for name, row in placeable_rows.items()
            if int(available.get(str(row.get("item_name") or name)) or 0) > 0
        )
        enabled_recipe_rows = [
            row for row in law.get("recipes") or []
            if row.get("name")
            and row.get("enabled")
            and str(row.get("category") or "") != "parameters"
            and bool(row.get("products") or [])
        ]
        if not entities:
            return None
        remaining = {str(name): max(0, int(count or 0)) for name, count in available.items()}
        if generator is None:
            generator = torch.Generator(device=next(self.parameters()).device).manual_seed(11)
        prefix = self.codec.prompt(observation, thought, ledger, reserve=280)
        prefix.append(TOKEN_IDS["<birth>"])
        prefix.append(TOKEN_IDS["<anchor>"])
        anchor_token = self._next(
            prefix,
            [TOKEN_IDS[f"<n:{index}>"] for index in range(len(ports))],
            temperature,
            generator,
        )
        prefix.append(anchor_token)
        anchor_index = int(VOCABULARY[anchor_token][3:-1])
        anchor = _xy(ports[anchor_index].get("position"))
        world_rows = list(ledger.get("entities") or [])
        cells: list[dict[str, Any]] = []
        coord_ids = [TOKEN_IDS[f"<n:{value}>"] for value in range(COORD_MIN, COORD_MAX + 1)]
        direction_ids = [TOKEN_IDS[token] for token in DIRECTIONS]
        used_offsets: set[tuple[int, int]] = set()
        # Positions are half-tile integers.  Each recorded geometry tuple is
        # (x, y, tile_width, tile_height).  This is a grammar boundary, not a
        # layout heuristic: a cell may be emitted only where it neither
        # overlaps the already-emitted body nor falls outside that body's
        # finite local cut.  Which entity and which lawful face wins remains
        # entirely in the learned distribution and Factorio remains the exact
        # collision/reach oracle.
        used_geometry: list[tuple[int, int, int, int]] = []

        def ground_resource(cell: dict[str, Any]) -> dict[str, Any]:
            """Bind a drill to observed substrate, never to a claimed label."""
            name = str(cell.get("entity_name") or "")
            row = placeable_rows.get(name) or {}
            if str(row.get("entity_type") or "") != "mining-drill":
                return cell
            target = str(flow_family.get("resource_name") or flow_family.get("output") or "")
            x, y = _xy(cell.get("position"))
            half_width = max(1.0, float(row.get("tile_width") or 1) / 2.0)
            half_height = max(1.0, float(row.get("tile_height") or 1) / 2.0)
            for resource in law.get("resources") or []:
                resource_name = str(resource.get("name") or "")
                if target and resource_name != target:
                    continue
                if any(
                    abs(_xy(sample)[0] - x) <= half_width
                    and abs(_xy(sample)[1] - y) <= half_height
                    for sample in resource.get("samples") or []
                ):
                    return {**cell, "source_resource": resource_name}
            return cell

        def clear_world_position(name: str, x_value: int, y_value: int) -> bool:
            row = placeable_rows.get(name) or {}
            width = max(1.0, float(row.get("tile_width") or 1))
            height = max(1.0, float(row.get("tile_height") or 1))
            x, y = anchor[0] + x_value / 2.0, anchor[1] + y_value / 2.0
            center = _xy(ledger.get("center"))
            radius = float(ledger.get("radius") or 1.0)
            if max(abs(x - center[0]), abs(y - center[1])) > radius:
                return False
            left, top = x - width / 2.0, y - height / 2.0
            right, bottom = x + width / 2.0, y + height / 2.0
            return not any(
                left < float(box.get("right") or 0.0)
                and right > float(box.get("left") or 0.0)
                and top < float(box.get("bottom") or 0.0)
                and bottom > float(box.get("top") or 0.0)
                for box in ledger.get("blocked_boxes") or []
            )

        def lawful_first_triples(name: str) -> list[tuple[int, int, int]]:
            """Remove overlap/non-relations without ranking the surviving face."""
            if not world_rows:
                return [(0, 0, token) for token in direction_ids]
            nearby = [
                world for world in world_rows
                if math.dist(_xy(world.get("position")), anchor) <= 10.0
            ]
            triples: list[tuple[int, int, int]] = []
            for x_value in range(-8, 9):
                for y_value in range(-8, 9):
                    if not clear_world_position(name, x_value, y_value):
                        continue
                    position = {"x": anchor[0] + x_value / 2.0, "y": anchor[1] + y_value / 2.0}
                    for token in direction_ids:
                        cell = ground_resource({
                            "entity_name": name,
                            "position": position,
                            "direction": int(VOCABULARY[token][3:-1]),
                        })
                        if local_relation is not None and not any(local_relation(cell, world) for world in nearby):
                            continue
                        if partial_audit is not None:
                            guards = partial_audit({
                                "name": "factorio-cortex-first-cell",
                                "cells": [cell],
                                "recipe_flow_family": flow_family or None,
                            }).get("guards") or {}
                            if not guards.get("no_known_overlap") or not guards.get("inside_aperture"):
                                continue
                        triples.append((x_value, y_value, token))
            return triples

        def lawful_pairs_for(name: str) -> list[tuple[int, int]]:
            width = max(1, int(placeable_rows.get(name, {}).get("tile_width") or 1))
            height = max(1, int(placeable_rows.get(name, {}).get("tile_height") or 1))
            local_pairs: set[tuple[int, int]] = set()
            for prior_x, prior_y, prior_width, prior_height in used_geometry:
                x_boundary = width + prior_width
                y_boundary = height + prior_height
                for gap in range(3):
                    for lateral in (-2, 0, 2):
                        local_pairs.add((prior_x - x_boundary - gap, prior_y + lateral))
                        local_pairs.add((prior_x + x_boundary + gap, prior_y + lateral))
                        local_pairs.add((prior_x + lateral, prior_y - y_boundary - gap))
                        local_pairs.add((prior_x + lateral, prior_y + y_boundary + gap))
            lawful: list[tuple[int, int]] = []
            for x_value, y_value in sorted(local_pairs):
                if not (COORD_MIN <= x_value <= COORD_MAX and COORD_MIN <= y_value <= COORD_MAX):
                    continue
                if not clear_world_position(name, x_value, y_value):
                    continue
                if (x_value, y_value) in used_offsets:
                    continue
                overlaps = False
                locally_coupled = False
                for prior_x, prior_y, prior_width, prior_height in used_geometry:
                    x_distance = abs(x_value - prior_x)
                    y_distance = abs(y_value - prior_y)
                    x_boundary = width + prior_width
                    y_boundary = height + prior_height
                    if x_distance < x_boundary and y_distance < y_boundary:
                        overlaps = True
                        break
                    if max(0, x_distance - x_boundary) <= 2 and max(0, y_distance - y_boundary) <= 2:
                        locally_coupled = True
                if overlaps or not locally_coupled:
                    continue
                if local_relation is not None or partial_audit is not None:
                    position = {"x": anchor[0] + x_value / 2.0, "y": anchor[1] + y_value / 2.0}
                    valid_direction = False
                    for direction_token_name in DIRECTIONS:
                        new_cell = ground_resource({
                            "entity_name": name,
                            "position": position,
                            "direction": int(direction_token_name[3:-1]),
                        })
                        if local_relation is not None and not any(
                            local_relation(new_cell, prior) for prior in cells
                        ):
                            continue
                        if partial_audit is not None:
                            partial = {
                                "name": "factorio-cortex-partial",
                                "cells": cells + [new_cell],
                                "recipe_flow_family": flow_family or None,
                            }
                            guards = partial_audit(partial).get("guards") or {}
                            if not guards.get("no_known_overlap") or not guards.get("inside_aperture"):
                                continue
                        valid_direction = True
                        break
                    if not valid_direction:
                        continue
                lawful.append((x_value, y_value))
            return lawful

        while len(cells) < MAX_CELLS:
            prefix.extend([TOKEN_IDS["<cell>"], TOKEN_IDS["<entity>"]])
            entity_choices = [
                name for name in entities
                if remaining.get(str(placeable_rows.get(name, {}).get("item_name") or name), 0) > 0
            ]
            if not entity_choices:
                if len(cells) >= 2:
                    break
                return None
            pair_cache: dict[str, list[tuple[int, int]]] = {}
            first_cache: dict[str, list[tuple[int, int, int]]] = {}
            if not cells:
                first_cache = {
                    name: triples for name in entity_choices
                    if (triples := lawful_first_triples(name))
                }
                if not first_cache:
                    return None
                entity_choices = sorted(first_cache)
            elif cells:
                pair_cache = {
                    name: pairs for name in entity_choices
                    if (pairs := lawful_pairs_for(name))
                }
                if not pair_cache:
                    if len(cells) >= 2:
                        break
                    return None
                entity_choices = sorted(pair_cache)
            entity, emitted = self._sample_string(prefix, entity_choices, temperature, generator)
            prefix.extend(emitted)
            if not entity:
                return None
            width = max(1, int(placeable_rows.get(entity, {}).get("tile_width") or 1))
            height = max(1, int(placeable_rows.get(entity, {}).get("tile_height") or 1))
            prefix.append(TOKEN_IDS["<dx>"])
            if not cells:
                legal_x_values = sorted({row[0] for row in first_cache[entity]})
                dx_token = self._next(
                    prefix,
                    [TOKEN_IDS[f"<n:{value}>"] for value in legal_x_values],
                    temperature,
                    generator,
                )
            else:
                lawful_pairs = pair_cache[entity]
                legal_x_values = sorted({pair[0] for pair in lawful_pairs})
                dx_token = self._next(
                    prefix,
                    [TOKEN_IDS[f"<n:{value}>"] for value in legal_x_values],
                    temperature,
                    generator,
                )
            prefix.append(dx_token)
            prefix.append(TOKEN_IDS["<dy>"])
            dx_value = int(VOCABULARY[dx_token][3:-1])
            if not cells:
                legal_y_values = sorted({
                    row[1] for row in first_cache[entity] if row[0] == dx_value
                })
                dy_token = self._next(
                    prefix,
                    [TOKEN_IDS[f"<n:{value}>"] for value in legal_y_values],
                    temperature,
                    generator,
                )
            else:
                legal_y = [TOKEN_IDS[f"<n:{value}>"] for x_value, value in lawful_pairs if x_value == dx_value]
                dy_token = self._next(prefix, legal_y, temperature, generator)
            prefix.append(dy_token)
            prefix.append(TOKEN_IDS["<dir>"])
            legal_direction_ids = direction_ids
            if cells and (local_relation is not None or partial_audit is not None):
                legal_direction_ids = []
                position = {"x": anchor[0] + dx_value / 2.0, "y": anchor[1] + int(VOCABULARY[dy_token][3:-1]) / 2.0}
                for token in direction_ids:
                    direction = int(VOCABULARY[token][3:-1])
                    new_cell = {
                        "entity_name": entity,
                        "position": position,
                        "direction": direction,
                    }
                    if local_relation is not None and not any(
                        local_relation(new_cell, prior) for prior in cells
                    ):
                        continue
                    if partial_audit is not None:
                        partial = {
                            "name": "factorio-cortex-partial",
                            "cells": cells + [ground_resource(new_cell)],
                            "recipe_flow_family": flow_family or None,
                        }
                        guards = partial_audit(partial).get("guards") or {}
                        if not guards.get("no_known_overlap") or not guards.get("inside_aperture"):
                            continue
                    legal_direction_ids.append(token)
                if not legal_direction_ids:
                    if len(cells) >= 2:
                        break
                    return None
            elif not cells:
                dy_value = int(VOCABULARY[dy_token][3:-1])
                legal_direction_ids = [
                    token for x_value, y_value, token in first_cache[entity]
                    if x_value == dx_value and y_value == dy_value
                ]
            direction_token = self._next(prefix, legal_direction_ids, temperature, generator); prefix.append(direction_token)
            prefix.append(TOKEN_IDS["<recipe>"])
            categories = set(placeable_rows.get(entity, {}).get("crafting_categories") or [])
            recipes = sorted({
                str(row["name"]) for row in enabled_recipe_rows
                if str(row.get("category") or "") in categories
            })
            recipe, emitted = self._sample_string(prefix, recipes, temperature, generator, allow_none=True)
            prefix.extend(emitted)
            dx = int(VOCABULARY[dx_token][3:-1]) / 2.0
            dy = int(VOCABULARY[dy_token][3:-1]) / 2.0
            dy_value = int(VOCABULARY[dy_token][3:-1])
            used_offsets.add((dx_value, dy_value))
            used_geometry.append((dx_value, dy_value, width, height))
            direction = int(VOCABULARY[direction_token][3:-1])
            cell: dict[str, Any] = {
                "entity_name": entity,
                "position": {"x": anchor[0] + dx, "y": anchor[1] + dy},
                "direction": direction,
            }
            if recipe:
                cell["recipe"] = recipe
            cells.append(ground_resource(cell))
            item_name = str(placeable_rows.get(entity, {}).get("item_name") or entity)
            remaining[item_name] = max(0, remaining.get(item_name, 0) - 1)
            if len(cells) >= 2:
                continuation = self._next(
                    prefix,
                    [TOKEN_IDS["<cell>"], TOKEN_IDS["<end>"]],
                    temperature,
                    generator,
                )
                if continuation == TOKEN_IDS["<end>"]:
                    break
                # The loop itself writes <cell>; avoid duplicating it.
        return {
            "name": "factorio-cortex-generated",
            "cells": cells,
            "growth_intent": "LEARNED_FACTORIO_ACTION",
            "anchor_mode": anchor_mode,
            "recipe_flow_family": flow_family or None,
        }

    def generate_candidates(
        self,
        observation: dict[str, Any],
        thought: dict[str, Any],
        ledger: dict[str, Any],
        audit: Callable[[dict[str, Any]], dict[str, Any]],
        *,
        local_relation: Callable[[dict[str, Any], dict[str, Any]], bool] | None = None,
        experiences: Sequence[dict[str, Any]] | None = None,
        attempts: int = 8,
        seed: int = 11,
    ) -> tuple[list[dict[str, Any]], dict[str, Any]]:
        device = next(self.parameters()).device
        generator = torch.Generator(device=device).manual_seed(seed + int(observation.get("generation") or 0))
        admitted: list[dict[str, Any]] = []
        rejected: list[dict[str, Any]] = []
        seen: set[str] = set()

        law = thought.get("factorio_law") or {}
        placeable_rows = {
            str(row.get("entity_name") or ""): row
            for row in law.get("placeables") or []
        }
        family = (thought.get("recipe_flow_plan") or {}).get("next_family") or {}
        target_resource = str(family.get("resource_name") or family.get("output") or "")

        def ground_recovered_resources(blueprint: dict[str, Any]) -> dict[str, Any]:
            grounded = []
            for source in blueprint.get("cells") or []:
                cell = dict(source)
                row = placeable_rows.get(str(cell.get("entity_name") or "")) or {}
                if str(row.get("entity_type") or "") == "mining-drill":
                    x, y = _xy(cell.get("position"))
                    half_width = max(1.0, float(row.get("tile_width") or 1) / 2.0)
                    half_height = max(1.0, float(row.get("tile_height") or 1) / 2.0)
                    for resource in law.get("resources") or []:
                        resource_name = str(resource.get("name") or "")
                        if target_resource and resource_name != target_resource:
                            continue
                        if any(
                            abs(_xy(sample)[0] - x) <= half_width
                            and abs(_xy(sample)[1] - y) <= half_height
                            for sample in resource.get("samples") or []
                        ):
                            cell["source_resource"] = resource_name
                            break
                grounded.append(cell)
            return {**blueprint, "cells": grounded}

        def receive(blueprint: dict[str, Any], authorship: str) -> None:
            blueprint = ground_recovered_resources(blueprint)
            candidate_id = hashlib.sha256(canonical(blueprint).encode("utf-8")).hexdigest()[:24]
            if candidate_id in seen:
                return
            seen.add(candidate_id)
            result = audit(blueprint)
            candidate = {
                "candidate_id": candidate_id,
                "move_type": "BIRTH",
                "blueprint": blueprint,
                "growth_intent": "LEARNED_FACTORIO_ACTION",
                "recipe_flow_family": blueprint.get("recipe_flow_family"),
                "audit": result,
                "cortex_authored": authorship == "NOVEL_ACTION_PROGRAM",
                "cortex_surface": authorship,
            }
            (admitted if result.get("admitted") else rejected).append(candidate)

        for attempt_index in range(max(1, int(attempts))):
            blueprint = self.sample_blueprint(
                observation, thought, ledger,
                local_relation=local_relation,
                # sample_blueprint already masks the aperture, known world
                # bounding boxes, emitted-cell overlap, inventory, and recipe
                # vocabulary.  Calling the complete recipe/world audit while
                # enumerating every entity x position x direction made one
                # proposal execute tens of thousands of duplicate audits.
                # The completed candidate still crosses the exact audit once
                # in receive(), before it can reach Factorio.
                partial_audit=None,
                # Keep both faces live.  A learned attachment prior must not
                # erase the independent-nucleation action class before the
                # world has ever supplied evidence about it.
                anchor_mode="free" if attempt_index % 2 == 1 else "all",
                generator=generator,
            )
            if not blueprint:
                continue
            receive(blueprint, "NOVEL_ACTION_PROGRAM")

        # At birth the action LM has little consequence-grounded geometry.
        # Previously observed player structures are therefore also exposed as
        # recoverable parents. Their shapes are data, not hardcoded templates;
        # the cortex still selects among them and future world consequences
        # train that selection. Novel programs compete on the same surface.
        experience_rows = [row for row in (experiences or []) if len(row.get("cells") or []) >= 2]
        ports = _anchor_ports(ledger, thought, limit=32)
        if not ports:
            center = _xy(ledger.get("center"))
            ports = [{"position": {"x": center[0], "y": center[1]}, "direction": 0}]
        chooser = random.Random(seed)
        # One recovered parent per requested novel attempt is enough to keep
        # lineage on the surface.  Replaying four parents for every novel face
        # slowed world iteration without adding independent world evidence.
        for _ in range(min(max(1, int(attempts)), len(experience_rows) if experience_rows else 0)):
            parent = experience_rows[chooser.randrange(len(experience_rows))]
            port = ports[chooser.randrange(len(ports))]
            turns = chooser.randrange(4)
            relative = rotate_cells(parent.get("cells") or [], turns)
            anchor = _xy(port.get("position"))
            cells = []
            for row in relative:
                position = _xy(row.get("position"))
                cells.append({
                    **row,
                    "position": {"x": anchor[0] + position[0], "y": anchor[1] + position[1]},
                })
            blueprint = {
                "name": "factorio-cortex-recovered-experience",
                "cells": cells,
                "growth_intent": "RECOVER_AND_VARY_TYPED_EXPERIENCE",
                "recipe_flow_family": (thought.get("recipe_flow_plan") or {}).get("next_family"),
            }
            receive(blueprint, "RECOVERED_PLAYER_TRAJECTORY")
        return admitted, {
            "schema": "fin-factorio-cortex-generate-v0.1",
            "attempts": int(attempts),
            "unique": len(seen),
            "shadow_admitted": len(admitted),
            "shadow_rejected": len(rejected),
            "rejected_guards": [row["audit"].get("guards") for row in rejected[:8]],
            "rejected_samples": [row["blueprint"] for row in rejected[:3]],
            "novel_programs": sum(row.get("cortex_surface") == "NOVEL_ACTION_PROGRAM" for row in admitted + rejected),
            "recovered_experience_programs": sum(row.get("cortex_surface") == "RECOVERED_PLAYER_TRAJECTORY" for row in admitted + rejected),
            "authorship": "Factorio cortex action-token distribution plus recoverable player-trajectory parents",
        }

    def recoverability_receipt(self) -> dict[str, Any]:
        return {
            "schema": "fin-factorio-cortex-recovery-v0.1",
            "status": "SPECIALIST_DESCENDANT_SEPARABLE_FROM_EXACT_PARENT",
            "parent_checkpoint": str(self.parent_checkpoint),
            "parent_checkpoint_sha256": self.parent_checkpoint_sha256,
            "parent_weight_sha256": self.parent_weight_sha256,
            "parent_parameters": PARENT_PARAMETER_COUNT,
            "factorio_cortex_parameters": self.parameter_count,
            "factorio_cortex_weight_sha256": tensor_state_sha256(self.state_dict()),
            "birth_weight_sha256": self.birth_weight_sha256,
            "projection": "delete this descendant checkpoint; the immutable scratch PIE parent is byte-identical",
            "transfer": self.transfer_manifest,
        }

    def holonomy_receipt(self, traces: Sequence[EncodedTrajectory], selected_index: int = 0) -> dict[str, Any]:
        return {
            "schema": "fin-factorio-cortex-holonomy-v0.1",
            "q_x_q": "typed Factorio reservoir/world chart at 0",
            "i_x": "the selected world-action coupling and its later consequence product",
            "pi_x_pi": "the learned, residue-bearing generator sufficient for this local prediction; never absolute truth",
            "selected_index": int(selected_index),
            "facets": len(traces),
            "sign_law": "the action/interface and inferred-generator faces may exchange sign with observer orientation",
        }

    def save_checkpoint(
        self,
        path: Path,
        *,
        optimizer: torch.optim.Optimizer | None = None,
        lineage: dict[str, Any] | None = None,
        metrics: dict[str, Any] | None = None,
    ) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        payload: dict[str, Any] = {
            "schema": CORTEX_SCHEMA,
            "model_state_dict": {name: value.detach().cpu() for name, value in self.state_dict().items()},
            "config": {"block": BLOCK, "vocabulary": VOCABULARY, "max_cells": MAX_CELLS},
            "parent": self.recoverability_receipt(),
            "lineage": lineage or {},
            "metrics": metrics or {},
        }
        if optimizer is not None:
            payload["optimizer_state_dict"] = optimizer.state_dict()
        torch.save(payload, path)

    def load_checkpoint(self, path: Path, optimizer: torch.optim.Optimizer | None = None) -> dict[str, Any]:
        payload = torch.load(path, map_location="cpu", weights_only=True)
        if payload.get("schema") != CORTEX_SCHEMA:
            raise ValueError("checkpoint is not a Factorio cortex")
        if (payload.get("parent") or {}).get("parent_checkpoint_sha256") != self.parent_checkpoint_sha256:
            raise ValueError("Factorio cortex descends from a different PIE potato")
        if list((payload.get("config") or {}).get("vocabulary") or []) != VOCABULARY:
            raise ValueError("Factorio cortex vocabulary changed")
        self.load_state_dict(payload["model_state_dict"], strict=True)
        if optimizer is not None and payload.get("optimizer_state_dict"):
            optimizer.load_state_dict(payload["optimizer_state_dict"])
        return payload


def _cell_xy(row: dict[str, Any]) -> tuple[float, float]:
    if isinstance(row.get("position"), dict):
        return _xy(row["position"])
    return float(row.get("x") or 0.0), float(row.get("y") or 0.0)


def order_cells_by_local_relation(cells: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    """Give an unordered observed set a deterministic, spatially causal trace.

    Captured Factorio entities arrive in unit-number order, which has no useful
    spatial meaning.  The cortex needs a sequence, so start at the set's medoid
    and repeatedly expose the nearest remaining face to the already exposed
    body.  This preserves the observed structure exactly and authors no build.
    """
    remaining = [dict(row) for row in cells[:MAX_CELLS]]
    if not remaining:
        return []
    seed = min(
        range(len(remaining)),
        key=lambda index: (
            sum(math.dist(_cell_xy(remaining[index]), _cell_xy(other)) for other in remaining),
            str(remaining[index].get("entity_name") or ""),
            _cell_xy(remaining[index]),
        ),
    )
    ordered = [remaining.pop(seed)]
    while remaining:
        selected = min(
            range(len(remaining)),
            key=lambda index: (
                min(math.dist(_cell_xy(remaining[index]), _cell_xy(parent)) for parent in ordered),
                str(remaining[index].get("entity_name") or ""),
                _cell_xy(remaining[index]),
            ),
        )
        ordered.append(remaining.pop(selected))
    return ordered


def rotate_cells(cells: Sequence[dict[str, Any]], turns: int) -> list[dict[str, Any]]:
    """Law-preserving Factorio square-grid augmentation, not a build template."""
    turns %= 4
    ordered = order_cells_by_local_relation(cells)
    if not ordered:
        return []
    origin = _cell_xy(ordered[0])
    result = []
    for row in ordered:
        source_x, source_y = _cell_xy(row)
        x = source_x - origin[0]
        y = source_y - origin[1]
        for _ in range(turns):
            x, y = -y, x
        direction = (int(row.get("direction") or 0) + 4 * turns) % 16
        result.append({
            "entity_name": str(row.get("entity_name") or ""),
            "position": {"x": x, "y": y},
            "direction": direction,
            **({"recipe": row["recipe"]} if row.get("recipe") else {}),
        })
    return result
