from __future__ import annotations

"""Persistent cell/evidence memory for the dual-Qwen Factorio array.

The ledger is not a generator checkpoint and is not a replacement for the
Factorio world.  It is Fin's retained identification state: stable questions,
world-origin rows, generated facets, carried ORs, closures, and refresh clocks.
Only explicit ``EvidenceRow(source="Factorio")`` objects can alter Hessian rank.
"""

import json
from dataclasses import asdict
from pathlib import Path
from typing import Any, Iterable, Mapping

from .guard_array import (
    CellProblem,
    EvidenceRow,
    PreWorldDecision,
    canonical,
    digest,
)


LEDGER_SCHEMA = "fin-guard-world-ledger-v0.1"


class GuardWorldLedger:
    def __init__(
        self,
        path: Path,
        *,
        max_evidence_per_cell: int = 256,
        max_history_per_cell: int = 128,
    ) -> None:
        self.path = Path(path)
        self.max_evidence_per_cell = int(max_evidence_per_cell)
        self.max_history_per_cell = int(max_history_per_cell)
        self.state = self._load()

    def _empty(self) -> dict[str, Any]:
        return {
            "schema": LEDGER_SCHEMA,
            "revision": 0,
            "cells": {},
        }

    def _load(self) -> dict[str, Any]:
        if not self.path.exists():
            return self._empty()
        value = json.loads(self.path.read_text(encoding="utf-8"))
        if not isinstance(value, dict) or value.get("schema") != LEDGER_SCHEMA:
            raise ValueError(f"unsupported guard ledger at {self.path}")
        if not isinstance(value.get("cells"), dict):
            raise ValueError("guard ledger cells must be an object")
        return value

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix(self.path.suffix + ".tmp")
        temporary.write_text(
            json.dumps(self.state, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        temporary.replace(self.path)

    def _cell_state(self, cell: CellProblem) -> dict[str, Any]:
        cells = self.state["cells"]
        row = cells.get(cell.cell_id)
        if row is None:
            row = {
                "cell_id": cell.cell_id,
                "kind": cell.kind,
                "model_dimension": cell.model_dimension,
                "gauge": cell.gauge,
                "pressure_ids": [],
                "payload_digests": [],
                "world_evidence": [],
                "opens": [],
                "closes": [],
                "residue": [],
                "exclusions": [],
                "last_refresh_tick": None,
            }
            cells[cell.cell_id] = row
        if int(row.get("model_dimension") or 0) != cell.model_dimension:
            raise ValueError("persistent cell model dimension changed without migration")
        if str(row.get("kind")) != cell.kind:
            raise ValueError("persistent cell kind changed without migration")
        return row

    @staticmethod
    def _evidence_key(row: Mapping[str, Any]) -> str:
        return digest({
            "coefficients": row.get("coefficients"),
            "observed": row.get("observed"),
            "witness_id": row.get("witness_id"),
            "source": row.get("source"),
        })

    def bind(self, cell: CellProblem) -> CellProblem:
        """Attach retained world rows to the current rendering of a cell."""
        state = self._cell_state(cell)
        pressure_ids = state["pressure_ids"]
        if cell.pressure_id not in pressure_ids:
            pressure_ids.append(cell.pressure_id)
            del pressure_ids[:-32]
        payload_digest = digest(cell.payload)
        if payload_digest not in state["payload_digests"]:
            state["payload_digests"].append(payload_digest)
            del state["payload_digests"][:-32]

        evidence = list(cell.evidence)
        known = {self._evidence_key(asdict(row)) for row in evidence}
        for raw in state["world_evidence"]:
            if self._evidence_key(raw) in known:
                continue
            evidence.append(EvidenceRow(
                coefficients=tuple(float(value) for value in raw["coefficients"]),
                observed=float(raw["observed"]),
                witness_id=str(raw["witness_id"]),
                source=str(raw["source"]),
            ))
        self.state["revision"] = int(self.state.get("revision") or 0) + 1
        self._save()
        return CellProblem(
            cell_id=cell.cell_id,
            pressure_id=cell.pressure_id,
            kind=cell.kind,
            payload=cell.payload,
            model_dimension=cell.model_dimension,
            evidence=tuple(evidence),
            gauge=cell.gauge,
            world_discriminable_keys=cell.world_discriminable_keys,
            dormant=cell.dormant,
        )

    def record_open(self, decision: PreWorldDecision) -> None:
        """Retain generated facets and the warden decision; add no evidence."""
        state = self._cell_state(decision.cell)
        state["opens"].append({
            "open_id": digest({
                "cell": decision.cell.cell_id,
                "pressure": decision.cell.pressure_id,
                "faces": [face.face_id for face in decision.faces],
                "rank": decision.rank_h,
            }),
            "pressure_id": decision.cell.pressure_id,
            "rank_H": decision.rank_h,
            "pivot_columns": list(decision.pivot_columns),
            "faces": [asdict(face) for face in decision.faces],
            "recovered_r": asdict(decision.recovered_r) if decision.recovered_r else None,
            "verdict": decision.verdict,
            "residue": list(decision.residue),
            "separating_request": decision.separating_request,
        })
        del state["opens"][:-self.max_history_per_cell]
        state["residue"] = list(dict.fromkeys(
            list(state["residue"]) + list(decision.residue)
        ))[-self.max_history_per_cell:]
        self.state["revision"] = int(self.state.get("revision") or 0) + 1
        self._save()

    def record_world_observation(
        self,
        cell: CellProblem,
        evidence_rows: Iterable[EvidenceRow],
        *,
        witness_id: str,
        field_sha256: str,
    ) -> None:
        """Persist a passive Factorio observation without pretending it is a close.

        A cell may obtain sufficient independent world coordinates before it
        proposes an action.  That is an observation crossing, not generated
        evidence and not a successful proposal.  Keeping it separate prevents
        world-history rank from depending on a Qwen having already acted.
        """
        if not witness_id:
            raise ValueError("world observation requires a witness id")
        if not field_sha256:
            raise ValueError("world observation requires a field hash")
        state = self._cell_state(cell)
        known = {self._evidence_key(row) for row in state["world_evidence"]}
        admitted: list[str] = []
        for evidence in evidence_rows:
            if evidence.source != "Factorio":
                raise ValueError("generated evidence cannot enter the persistent world ledger")
            if evidence.witness_id != witness_id:
                raise ValueError("evidence row is not bound to the observation witness")
            if len(evidence.coefficients) != cell.model_dimension:
                raise ValueError("world evidence width does not match the persistent cell")
            raw = asdict(evidence)
            key = self._evidence_key(raw)
            if key in known:
                continue
            state["world_evidence"].append(raw)
            known.add(key)
            admitted.append(key)
        del state["world_evidence"][:-self.max_evidence_per_cell]
        state.setdefault("observations", []).append({
            "witness_id": witness_id,
            "field_sha256": field_sha256,
            "admitted_evidence_keys": admitted,
        })
        del state["observations"][:-self.max_history_per_cell]
        self.state["revision"] = int(self.state.get("revision") or 0) + 1
        self._save()

    def record_world_close(
        self,
        cell: CellProblem,
        receipt: Mapping[str, Any],
        evidence_rows: Iterable[EvidenceRow],
    ) -> None:
        """Admit only encoded, witnessed Factorio returns into model history."""
        state = self._cell_state(cell)
        world_return = dict(receipt.get("world_return") or {})
        witness_id = str(world_return.get("witness_id") or "")
        if not witness_id:
            raise ValueError("world close receipt has no witness id")

        admitted = []
        known = {self._evidence_key(row) for row in state["world_evidence"]}
        for evidence in evidence_rows:
            if evidence.source != "Factorio":
                raise ValueError("generated evidence cannot enter the persistent world ledger")
            if evidence.witness_id != witness_id:
                raise ValueError("evidence row is not bound to the closing world witness")
            if len(evidence.coefficients) != cell.model_dimension:
                raise ValueError("world evidence width does not match the persistent cell")
            raw = asdict(evidence)
            key = self._evidence_key(raw)
            if key in known:
                continue
            state["world_evidence"].append(raw)
            known.add(key)
            admitted.append(key)
        del state["world_evidence"][:-self.max_evidence_per_cell]

        state["closes"].append({
            "close_id": digest(receipt),
            "world_witness_id": witness_id,
            "verdict": receipt.get("verdict"),
            "recovered_face_id": (receipt.get("recovered_r") or {}).get("face_id"),
            "I_X": receipt.get("I_X"),
            "admitted_evidence_keys": admitted,
        })
        del state["closes"][:-self.max_history_per_cell]
        if not admitted:
            state["residue"] = list(dict.fromkeys(
                list(state["residue"]) + ["rho_world_return_not_encoded_for_identification"]
            ))[-self.max_history_per_cell:]
        state["exclusions"] = list(dict.fromkeys(
            list(state["exclusions"]) + list(receipt.get("excluded_faces") or [])
        ))[-self.max_history_per_cell:]
        self.state["revision"] = int(self.state.get("revision") or 0) + 1
        self._save()

    def mark_refresh(self, cell: CellProblem, tick: int) -> None:
        state = self._cell_state(cell)
        state["last_refresh_tick"] = int(tick)
        self.state["revision"] = int(self.state.get("revision") or 0) + 1
        self._save()

    def refresh_due(self, cell: CellProblem, tick: int, period: int) -> bool:
        state = self._cell_state(cell)
        previous = state.get("last_refresh_tick")
        return previous is None or int(tick) - int(previous) >= int(period)

    def snapshot(self) -> dict[str, Any]:
        return json.loads(canonical(self.state))
