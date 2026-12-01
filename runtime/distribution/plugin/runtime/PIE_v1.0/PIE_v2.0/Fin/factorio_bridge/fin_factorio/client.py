from __future__ import annotations

import json
import re
import secrets
from typing import Any

from .rcon import Rcon


PROTOCOL = "fin-factorio-v0.1"


class FinClient:
    """Typed boundary around the mod's Cat/Ferment/Close RPC."""

    def __init__(self, rcon: Rcon, session: str | None = None) -> None:
        self.rcon = rcon
        self.session = session or secrets.token_hex(16)
        self._frames: dict[int, dict[str, Any]] = {}
        self._frame_heads: dict[int, int] = {}
        self._catalogues: dict[int, dict[str, Any]] = {}
        self.transport_metrics = {"full_frames": 0, "delta_frames": 0, "resyncs": 0, "catalogue_reads": 0}
        if not re.fullmatch(r"[a-f0-9]{32}", self.session):
            raise ValueError("session must be 32 lower-case hexadecimal characters")

    def _rpc(self, op: str, **fields: Any) -> dict[str, Any]:
        request = {"op": op, "session": self.session, **fields}
        wire = json.dumps(request, separators=(",", ":"), ensure_ascii=True)
        result = json.loads(self.rcon.command("/fin-universe " + wire))
        if not isinstance(result, dict) or result.get("protocol") != PROTOCOL:
            raise ValueError("response is not Fin protocol v0.1")
        if result.get("error"):
            raise RuntimeError(result["error"])
        return result

    def connect(self) -> dict[str, Any]:
        return self._rpc("connect")

    def apertures(self) -> list[dict[str, Any]]:
        return self._rpc("apertures")["apertures"]

    def observe(self, terminal_unit: int) -> dict[str, Any]:
        envelope = self._rpc("observe_frame", terminal_unit=terminal_unit, parent_head=self._frame_heads.get(terminal_unit))
        if envelope.get("mode") == "DELTA" and envelope.get("parent_head") != self._frame_heads.get(terminal_unit):
            self.transport_metrics["resyncs"] += 1
            envelope = self._rpc("observe_frame", terminal_unit=terminal_unit, parent_head=None)
        return self._consume_frame(terminal_unit, envelope)

    def _consume_frame(self, terminal_unit: int, envelope: dict[str, Any]) -> dict[str, Any]:
        if envelope.get("schema") != "fin-observation-frame-v0.1":
            raise ValueError("unsupported observation frame")
        if envelope.get("mode") == "FULL":
            frame = envelope["frame"]
            self.transport_metrics["full_frames"] += 1
            if envelope.get("resync_reason") == "PARENT_HEAD_MISMATCH":
                self.transport_metrics["resyncs"] += 1
        elif envelope.get("mode") == "DELTA":
            if terminal_unit not in self._frames or envelope.get("parent_head") != self._frame_heads.get(terminal_unit):
                raise ValueError("delta parent mismatch; explicit full resync required")
            frame = json.loads(json.dumps(self._frames[terminal_unit]))
            frame.update(envelope.get("changed") or {})
            for key in envelope.get("removed") or ():
                frame.pop(key, None)
            entities = {row["unit_number"]: row for row in frame.get("world_entities") or ()}
            for unit in envelope.get("entity_removals") or ():
                entities.pop(unit, None)
            for row in envelope.get("entity_upserts") or ():
                entities[row["unit_number"]] = row
            frame["world_entities"] = [entities[unit] for unit in sorted(entities)]
            self.transport_metrics["delta_frames"] += 1
        else:
            raise ValueError("unknown observation mode")
        if frame.get("terminal_unit") != terminal_unit or type(envelope.get("head")) is not int:
            raise ValueError("observation identity/head mismatch")
        self._frames[terminal_unit] = json.loads(json.dumps(frame))
        self._frame_heads[terminal_unit] = envelope["head"]
        return frame

    def bind_task(self, terminal_unit: int, task: dict[str, Any]) -> dict[str, Any]:
        return self._rpc("bind_task", terminal_unit=terminal_unit, task=task)

    def task_status(self, terminal_unit: int) -> dict[str, Any]:
        return self._rpc("task_status", terminal_unit=terminal_unit)

    def suspend_task(self, terminal_unit: int, task_id: str) -> dict[str, Any]:
        return self._rpc("suspend_task", terminal_unit=terminal_unit, task_id=task_id)

    def execute_operation(self, terminal_unit: int, operation: dict[str, Any]) -> dict[str, Any]:
        return self._rpc("operation", terminal_unit=terminal_unit, operation=operation)

    def operation_status(self, terminal_unit: int, operation_id: str) -> dict[str, Any]:
        return self._rpc("operation_status", terminal_unit=terminal_unit, operation_id=operation_id)

    def cat(self, terminal_unit: int) -> dict[str, Any]:
        result = self._rpc("cat", terminal_unit=terminal_unit)
        actions = result.get("actions")
        if not isinstance(actions, list) or not actions:
            raise ValueError("carrier returned an empty or invalid Cat surface")
        return result

    def catalog(self, terminal_unit: int, names: list[str] | None = None) -> dict[str, Any]:
        """Read Factorio's actual placement, recipe, and local resource laws."""
        if names:
            if len(names) > 64:
                raise ValueError("catalogue names require bounded batches; none are silently dropped")
            return self._rpc("catalog", terminal_unit=terminal_unit, names=list(names))
        dynamic = self._rpc("catalog_state", terminal_unit=terminal_unit)
        cached = self._catalogues.get(terminal_unit)
        if not cached or cached.get("definition_identity") != dynamic.get("definition_identity"):
            cached = self._rpc("catalog", terminal_unit=terminal_unit, names=[])
            self._catalogues[terminal_unit] = cached
            self.transport_metrics["catalogue_reads"] += 1
        result = json.loads(json.dumps(cached))
        result.update({"tick": dynamic["tick"], "research": dynamic["research"]})
        for recipe in result.get("recipes") or ():
            recipe["enabled"] = dynamic["recipe_enabled"].get(recipe["name"], False)
        for technology in result.get("technologies") or ():
            technology.update(dynamic["technology_state"].get(technology["name"], {}))
        # Resource deposits are dynamic. Retain their observed sampling tick
        # explicitly rather than pretending the prototype cache is fresh stock.
        result["resource_sample_tick"] = cached.get("tick")
        return result

    def propose(
        self,
        terminal_unit: int,
        generation: int,
        action_id: str,
        proposal_id: str | None = None,
    ) -> dict[str, Any]:
        return self._rpc(
            "propose",
            terminal_unit=terminal_unit,
            expected_generation=generation,
            action_id=action_id,
            proposal_id=proposal_id or secrets.token_hex(16),
        )

    def project_blueprint(
        self,
        terminal_unit: int,
        generation: int,
        blueprint: dict[str, Any],
        proposal_id: str | None = None,
    ) -> dict[str, Any]:
        return self._rpc(
            "blueprint",
            terminal_unit=terminal_unit,
            expected_generation=generation,
            proposal_id=proposal_id or secrets.token_hex(16),
            blueprint=blueprint,
        )

    def deconstruct(
        self,
        terminal_unit: int,
        generation: int,
        unit_numbers: list[int],
        *,
        reason: str = "REPLACE_FAILED_DESCENDANT",
        proposal_id: str | None = None,
    ) -> dict[str, Any]:
        """Order robot removal of Fin-authored cells; never script-delete ancestry."""
        if not 1 <= len(unit_numbers) <= 64:
            raise ValueError("deconstruction requires 1..64 unit numbers")
        return self._rpc(
            "deconstruct",
            terminal_unit=terminal_unit,
            expected_generation=generation,
            proposal_id=proposal_id or secrets.token_hex(16),
            unit_numbers=[int(unit) for unit in unit_numbers],
            reason=str(reason)[:256],
        )

    def start_research(self, terminal_unit: int, technology: str) -> dict[str, Any]:
        """Choose an admitted force technology; Factorio still consumes its science."""
        if not technology or len(technology) > 256:
            raise ValueError("invalid technology")
        return self._rpc("research", terminal_unit=terminal_unit, technology=technology)
