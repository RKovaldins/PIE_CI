from __future__ import annotations

import math
from typing import Any

import torch
from torch import nn


ACTION_DIM = 14


def _finite(value: Any) -> float:
    number = float(value or 0.0)
    return number if math.isfinite(number) else 0.0


def encode_actions(cat: dict[str, Any], observation: dict[str, Any], radius: float | None = None) -> torch.Tensor:
    """Encode only faces already enumerated by Cat; it cannot manufacture actions."""
    actions = cat.get("actions")
    if not isinstance(actions, list) or not actions:
        raise ValueError("Cat surface has no actions")
    aperture_radius = max(1.0, float(radius or observation.get("radius", 1.0)))
    center = observation.get("position", {})
    entity_count = float(observation.get("entity_count", 0))
    structure_count = float(len(observation.get("structures", [])))
    edge_count = float(observation.get("predestined_edge_count", 0))
    rows: list[list[float]] = []
    for action in actions:
        kind = action.get("kind")
        position = action.get("position", center)
        cells = action.get("cells", [])
        if cells:
            position = cells[0].get("position", center)
        direction = _finite(action.get("direction", 0.0)) * math.pi / 8.0
        rows.append([
            1.0 if kind == "YIELD" else 0.0,
            1.0 if kind == "ROTATE" else 0.0,
            1.0 if kind == "PLACE" else 0.0,
            1.0 if kind == "BLUEPRINT" else 0.0,
            min(1.0, len(cells) / 16.0),
            1.0 if action.get("blueprint_name") == "transfer-cell" else 0.0,
            math.sin(direction),
            math.cos(direction),
            (_finite(position.get("x")) - _finite(center.get("x"))) / aperture_radius,
            (_finite(position.get("y")) - _finite(center.get("y"))) / aperture_radius,
            math.log1p(entity_count) / 8.0,
            math.log1p(structure_count) / 5.0,
            math.log1p(edge_count) / 10.0,
            min(1.0, _finite(observation.get("generation")) / 1000.0),
        ])
    return torch.tensor(rows, dtype=torch.float32)


class ActionScorer(nn.Module):
    """Replaceable PyTorch proposer. It scores Cat faces and owns no transition law."""

    def __init__(self, hidden_dim: int = 48) -> None:
        super().__init__()
        self.network = nn.Sequential(
            nn.Linear(ACTION_DIM, hidden_dim),
            nn.Tanh(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.Tanh(),
            nn.Linear(hidden_dim, 1),
        )

    def forward(self, faces: torch.Tensor) -> torch.Tensor:
        if faces.ndim != 2 or faces.shape[1] != ACTION_DIM:
            raise ValueError(f"expected [faces, {ACTION_DIM}] tensor")
        return self.network(faces).squeeze(1)

    @torch.no_grad()
    def choose(
        self,
        cat: dict[str, Any],
        observation: dict[str, Any],
        generator: torch.Generator | None = None,
    ) -> tuple[dict[str, Any], float]:
        features = encode_actions(cat, observation)
        probabilities = torch.softmax(self(features), dim=0)
        chosen = int(torch.multinomial(probabilities, 1, generator=generator).item())
        return cat["actions"][chosen], float(probabilities[chosen])
