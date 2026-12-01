from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from typing import Any


def _digest_items(items: list[str]) -> str:
    digest = hashlib.sha256()
    for item in items:
        digest.update(item.encode("utf-8"))
        digest.update(b"\0")
    return digest.hexdigest()


def _bool_value(value: Any) -> bool | None:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        if value.lower() == "true":
            return True
        if value.lower() == "false":
            return False
    return None


def _get_path(payload: Any, path: list[str]) -> Any:
    current = payload
    for key in path:
        if not isinstance(current, dict) or key not in current:
            return None
        current = current[key]
    return current


class PIECockpitMonitor:
    """Live MCP-Solver telemetry plus read-only inherited PIE monitor channels."""

    def __init__(
        self,
        model_manager: Any,
        projection_path: str,
        registry_path: str | None = None,
        history_limit: int = 64,
    ) -> None:
        self.projection_path = Path(projection_path)
        self.registry_path = Path(registry_path) if registry_path else None
        self.projection = json.loads(self.projection_path.read_text(encoding="utf-8"))
        self.registry = (
            json.loads(self.registry_path.read_text(encoding="utf-8"))
            if self.registry_path and self.registry_path.exists()
            else {"channels": []}
        )
        self.history_limit = history_limit
        self.history: list[dict[str, Any]] = []
        self.revision = 0
        self.last_solved_revision: int | None = None
        self.bootstrap_items = list(model_manager.code_items)
        self.bootstrap_digest = _digest_items(self.bootstrap_items)
        self.record("bootstrap", model_manager)

    def record(self, event: str, model_manager: Any) -> dict[str, Any]:
        if event in {"add_item", "replace_item", "delete_item", "clear_model"}:
            self.revision += 1
        if event == "solve_model":
            self.last_solved_revision = self.revision
        row = {
            "event": event,
            "timestamp_unix": time.time(),
            "revision": self.revision,
            "item_count": len(model_manager.code_items),
            "model_digest": _digest_items(list(model_manager.code_items)),
            "solve_status": (model_manager.last_result or {}).get("status")
            if hasattr(model_manager, "last_result")
            else None,
            "satisfiable": (model_manager.last_solution or {}).get("satisfiable")
            if hasattr(model_manager, "last_solution")
            else None,
        }
        self.history.append(row)
        self.history = self.history[-self.history_limit :]
        return row

    def _channel_summary(self, channel: dict[str, Any]) -> dict[str, Any]:
        path = Path(channel["path"])
        summary = {
            "id": channel["id"],
            "role": channel["role"],
            "feeds_constraints": False,
            "path": str(path),
            "available": path.exists(),
        }
        if not path.exists() or path.suffix.lower() != ".json":
            return summary
        try:
            payload = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, json.JSONDecodeError) as exc:
            summary["read_error"] = str(exc)
            return summary
        summary["schema"] = payload.get("schema")
        for output_name, source_path in channel.get("selectors", {}).items():
            summary[output_name] = _get_path(payload, source_path)
        return summary

    def snapshot(self, model_manager: Any) -> dict[str, Any]:
        items = list(model_manager.code_items)
        current_digest = _digest_items(items)
        baseline_hashes = [hashlib.sha256(item.encode("utf-8")).hexdigest() for item in self.bootstrap_items]
        current_hashes = [hashlib.sha256(item.encode("utf-8")).hexdigest() for item in items]
        changed_indices = [
            index
            for index in range(max(len(baseline_hashes), len(current_hashes)))
            if (baseline_hashes[index] if index < len(baseline_hashes) else None)
            != (current_hashes[index] if index < len(current_hashes) else None)
        ]
        result = model_manager.last_result or {}
        solution = model_manager.last_solution or {}
        values = solution.get("values", {}) if isinstance(solution, dict) else {}
        closure = _bool_value(values.get("Close_I"))
        residue = _bool_value(values.get("rho_I"))
        reality_ok = _bool_value(values.get("RealityOK"))
        channels = [self._channel_summary(row) for row in self.registry.get("channels", [])]

        guidance: list[dict[str, Any]] = []
        if self.projection.get("silent_loss"):
            guidance.append(
                {
                    "source": "live_projection",
                    "next_operator": "RestoreTranslationAccounting",
                    "reason": "projection contains silent loss",
                }
            )
        if self.last_solved_revision != self.revision:
            guidance.append(
                {
                    "source": "live_projection",
                    "next_operator": "SolveCurrentProjection",
                    "reason": "current revision has not been solved",
                }
            )
        elif result.get("status") in {"error", "timeout"}:
            guidance.append(
                {
                    "source": "live_projection",
                    "next_operator": "InspectSolverExecution",
                    "reason": result.get("error") or result.get("status"),
                }
            )
        elif solution and solution.get("satisfiable") is False:
            guidance.append(
                {
                    "source": "live_projection",
                    "next_operator": "LocateConstraintConflict",
                    "reason": "current constraint set is unsatisfiable",
                }
            )
        elif residue is True:
            guidance.append(
                {
                    "source": "live_projection",
                    "next_operator": "CarryTypedResidue",
                    "reason": "PIE close-or-carry readout selected rho_I",
                }
            )
        elif closure is True:
            guidance.append(
                {
                    "source": "live_projection",
                    "next_operator": "ContinueFromLawfulClosure",
                    "reason": "PIE close-or-carry readout selected Close_I",
                }
            )

        for channel in channels:
            for key in ("dominant_next_operator", "best_next_move"):
                if channel.get(key):
                    guidance.append(
                        {
                            "source": channel["id"],
                            "next_operator": channel[key],
                            "reason": "inherited monitor guidance; not automatically applied",
                        }
                    )

        total_chars = sum(len(item) for item in items)
        return {
            "schema": "pie_mcp_cockpit_monitor_snapshot_v0_1",
            "boundary": {
                "monitor_role": "instrumentation_and_guidance",
                "feeds_constraints_automatically": False,
                "promotion_rule": (
                    "a monitor output affects PIE only when a named output is explicitly "
                    "reintroduced as route pressure or a solver constraint"
                ),
            },
            "live_model": {
                "revision": self.revision,
                "last_solved_revision": self.last_solved_revision,
                "solved_current_revision": self.last_solved_revision == self.revision,
                "item_count": len(items),
                "total_chars": total_chars,
                "max_item_chars": max((len(item) for item in items), default=0),
                "bootstrap_digest": self.bootstrap_digest,
                "current_digest": current_digest,
                "bootstrap_unchanged": current_digest == self.bootstrap_digest,
                "changed_indices": changed_indices,
                "solve_status": result.get("status"),
                "solve_time_seconds": result.get("execution_time"),
                "satisfiable": solution.get("satisfiable") if solution else None,
            },
            "pie_readout": {
                "RealityOK": reality_ok,
                "Close_I": closure,
                "rho_I": residue,
                "round_trip_accounted": self.projection.get("round_trip_accounted"),
                "direct_equation_count": self.projection.get("direct_equation_count"),
                "runtime_owned_route_contract_count": self.projection.get(
                    "runtime_owned_route_contract_count"
                ),
                "solver_residue_count": self.projection.get("residue_count"),
                "silent_loss": self.projection.get("silent_loss", []),
            },
            "inherited_channels": channels,
            "guidance": guidance,
            "history_size": len(self.history),
        }

    def history_snapshot(self, limit: int = 20) -> dict[str, Any]:
        bounded = max(1, min(int(limit), self.history_limit))
        return {
            "schema": "pie_mcp_cockpit_monitor_history_v0_1",
            "event_count": len(self.history),
            "returned": min(bounded, len(self.history)),
            "events": self.history[-bounded:],
        }
