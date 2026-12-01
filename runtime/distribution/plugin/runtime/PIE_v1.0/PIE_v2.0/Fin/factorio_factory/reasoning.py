from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
RUN_DIR = ROOT / "runs" / "factorio_factory_v0_1"
CAPABILITY_PATH = RUN_DIR / "capability-registry.json"
RESIDUE_PATH = RUN_DIR / "reasoning-residue.jsonl"

BOOTSTRAP_ENTITIES = {
    "transport-belt", "inserter", "wooden-chest", "small-electric-pole"
}


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def _append(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(_canonical(value) + "\n")


class ReasoningBoundary:
    """Turns an unmodeled Factorio encounter into a typed LLM task.

    Factorio exports the law.  This class does not guess a semantic mapping and
    does not pretend the small Torch ranker is an LLM.  It preserves unresolved
    residue until a separately bound reasoner proposes an interpretation that
    can be tested by shadow audit and then by the world itself.
    """

    def __init__(
        self,
        client: Any,
        *,
        capability_path: Path = CAPABILITY_PATH,
        residue_path: Path = RESIDUE_PATH,
    ) -> None:
        self.client = client
        self.capability_path = capability_path
        self.residue_path = residue_path
        self.reasoner_command = os.environ.get("FIN_REASONER_COMMAND")
        if capability_path.exists():
            self.registry = json.loads(capability_path.read_text(encoding="utf-8"))
        else:
            self.registry = {
                "schema": "fin-factorio-capability-registry-v0.1",
                "resolved_entities": {
                    name: {"status": "BOOTSTRAP_GRAMMAR"} for name in sorted(BOOTSTRAP_ENTITIES)
                },
                "unresolved": {},
                "seen_residue": [],
            }

    def _save(self) -> None:
        self.capability_path.parent.mkdir(parents=True, exist_ok=True)
        self.capability_path.write_text(json.dumps(self.registry, indent=2) + "\n", encoding="utf-8")

    def _binding(self) -> dict[str, Any]:
        return (
            {"state": "COMMAND_DECLARED_NOT_EXECUTED", "command": self.reasoner_command}
            if self.reasoner_command
            else {
                "state": "UNBOUND_REASONER",
                "reason": "no optional external semantic reasoner is currently connected",
            }
        )

    def inspect_tear(
        self,
        terminal_unit: int,
        observation: dict[str, Any],
        tear: dict[str, Any] | None,
    ) -> dict[str, Any] | None:
        """Seat a localized curvature tear as a typed correction packet."""
        if not tear:
            return None
        signature_body = {
            "terminal_unit": terminal_unit,
            "generation": observation.get("generation"),
            "unit_number": tear.get("unit_number"),
            "kind": tear.get("kind"),
            "axis": tear.get("axis"),
            "owner_proposal_id": tear.get("owner_proposal_id"),
        }
        signature = hashlib.sha256(_canonical(signature_body).encode("utf-8")).hexdigest()
        seen = self.registry.setdefault("seen_tears", [])
        if signature in set(seen):
            return None
        entity_name = str(tear.get("entity_name") or "")
        packet = {
            "schema": "fin-factorio-curvature-correction-v0.1",
            "created_unix": time.time(),
            "signature": signature,
            "terminal_unit": terminal_unit,
            "generation": observation.get("generation"),
            "tear": tear,
            "factorio_law": self.client.catalog(terminal_unit, [entity_name] if entity_name else []),
            "reasoner_binding": self._binding(),
            "question": (
                "Propose birth, descendant-only death, or yield that could reduce this typed "
                "curvature. Do not declare success; later game-time delta_F under the credited-"
                "throughput floor is the only metabolic close."
            ),
            "storage_law": "the localized tear remains ledger evidence; it is not written into weights as a fact",
        }
        seen.append(signature)
        if len(seen) > 4096:
            del seen[:-4096]
        self._save()
        _append(self.residue_path, packet)
        return packet

    def inspect(
        self,
        terminal_unit: int,
        observation: dict[str, Any],
        *,
        unavailable: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any] | None:
        resolved = self.registry.get("resolved_entities") or {}
        encountered = {
            str(row.get("name")) for row in observation.get("world_entities") or [] if row.get("name")
        }
        encountered.update(
            str(row.get("name")) for row in observation.get("reservoir") or [] if row.get("name")
        )
        encountered.update(str(row.get("name")) for row in unavailable or [] if row.get("name"))
        unknown = sorted(name for name in encountered if name not in resolved)
        if not unknown:
            return None

        law = self.client.catalog(terminal_unit, unknown)
        unavailable = list(unavailable or [])
        signature_body = {
            "terminal_unit": terminal_unit,
            "unknown": unknown,
            "unavailable": unavailable,
            "placeables": law.get("placeables") or [],
            "recipes": law.get("recipes") or [],
            "resources": law.get("resources") or [],
            "resource_laws": law.get("resource_laws") or [],
        }
        signature = hashlib.sha256(_canonical(signature_body).encode("utf-8")).hexdigest()
        if signature in set(self.registry.get("seen_residue") or []):
            return None

        binding = self._binding()
        packet = {
            "schema": "fin-factorio-reasoning-residue-v0.1",
            "created_unix": time.time(),
            "signature": signature,
            "terminal_unit": terminal_unit,
            "generation": observation.get("generation"),
            "encounter": {"unmodeled_names": unknown, "unavailable_materials": unavailable},
            "factorio_law": law,
            "world_context": {
                "position": observation.get("position"),
                "radius": observation.get("radius"),
                "structures": observation.get("structures"),
                "reservoir": observation.get("reservoir"),
            },
            "reasoner_binding": binding,
            "question": (
                "Infer a candidate functional role and connected blueprint using only these "
                "Factorio prototypes, force recipes, resources, and current world state. Return "
                "a proposal; do not declare it lawful. Factorio Close retains final authority."
            ),
            "storage_law": (
                "semantic residue and promoted capabilities live in this registry/ledger; "
                "Torch weights store only selection pressure"
            ),
        }
        for name in unknown:
            self.registry.setdefault("unresolved", {})[name] = {
                "status": "AWAITING_REASONER_AND_WORLD_CLOSE",
                "last_signature": signature,
                "generation": observation.get("generation"),
            }
        seen = self.registry.setdefault("seen_residue", [])
        seen.append(signature)
        if len(seen) > 4096:
            del seen[:-4096]
        self._save()
        _append(self.residue_path, packet)
        return packet
