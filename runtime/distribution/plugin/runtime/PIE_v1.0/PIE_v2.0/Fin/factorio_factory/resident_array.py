from __future__ import annotations

"""Resident typed-field -> dual-Qwen -> warden -> Factorio recurrence.

The legacy FactorioCortex is intentionally absent from this decision path.  It
remains an ancestry/training source elsewhere in the repository; it neither
generates nor selects a resident world action here.
"""

import hashlib
import json
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

from .factorio_field import (
    FactorioFieldChart,
    compare_world_output_metrics,
    decompose_factorio_field,
    encode_factorio_field,
    world_output_metrics,
    validate_assist_task,
    assist_proposal_check,
)
from .guard_array import (
    CellProblem,
    EvidenceRow,
    GuardFace,
    GuardPairHarness,
    PreWorldDecision,
    RecoveredFace,
    WorldReturn,
    digest,
)
from .guard_memory import GuardWorldLedger


ARRAY_SCHEMA = "fin-resident-dual-qwen-array-v0.1"
RUN_ROOT = Path(__file__).resolve().parents[1] / "runs" / "factorio_factory_v0_1"
DEFAULT_STATE_PATH = RUN_ROOT / "resident-array-state.json"
DEFAULT_LEDGER_PATH = RUN_ROOT / "guard-world-ledger.json"
DEFAULT_RECEIPT_PATH = RUN_ROOT / "resident-array-receipts.jsonl"
DEFAULT_TRAJECTORY_ROOT = RUN_ROOT / "dual-qwen-trajectories"
DEFAULT_PERSISTENCE_PROOF_PATH = (
    Path(__file__).resolve().parents[1]
    / "factorio" / "runtime" / "supervisor-qec-state.json"
)


def _append_jsonl(path: Path, value: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(dict(value), sort_keys=True, ensure_ascii=False) + "\n")


def _file_sha256(path: Path) -> str:
    result = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def _cell_from_mapping(value: Mapping[str, Any]) -> CellProblem:
    return CellProblem(
        cell_id=str(value["cell_id"]),
        pressure_id=str(value["pressure_id"]),
        kind=str(value["kind"]),
        payload=dict(value.get("payload") or {}),
        model_dimension=int(value["model_dimension"]),
        evidence=tuple(
            EvidenceRow(
                coefficients=tuple(float(item) for item in row.get("coefficients") or ()),
                observed=float(row.get("observed") or 0.0),
                witness_id=str(row.get("witness_id") or ""),
                source=str(row.get("source") or "Factorio"),
            )
            for row in value.get("evidence") or ()
        ),
        gauge=str(value.get("gauge") or "g_W"),
        world_discriminable_keys=tuple(str(row) for row in value.get("world_discriminable_keys") or ("seated",)),
        dormant=bool(value.get("dormant")),
    )


def _recovered_from_mapping(value: Mapping[str, Any] | None) -> RecoveredFace | None:
    if not value:
        return None
    return RecoveredFace(
        face_id=str(value["face_id"]),
        cell_id=str(value["cell_id"]),
        gauge=str(value["gauge"]),
        hypothesis=tuple(float(row) for row in value.get("hypothesis") or ()),
        proposal=dict(value.get("proposal") or {}),
        predicted_world=dict(value.get("predicted_world") or {}),
        internal_face=value.get("internal_face"),
        emitted_face=value.get("emitted_face"),
        source_face_ids=tuple(str(row) for row in value.get("source_face_ids") or ()),  # type: ignore[arg-type]
        source_roles=tuple(str(row) for row in value.get("source_roles") or ("Q_sys", "Q_dom")),  # type: ignore[arg-type]
    )


def _decision_from_mapping(value: Mapping[str, Any]) -> PreWorldDecision:
    faces = tuple(GuardFace.from_mapping(row) for row in value.get("faces") or ())
    if len(faces) != 2:
        raise ValueError("resident pending decision lost a guard face")
    return PreWorldDecision(
        cell=_cell_from_mapping(value["cell"]),
        faces=faces,  # type: ignore[arg-type]
        rank_h=int(value.get("rank_h") or 0),
        pivot_columns=[int(row) for row in value.get("pivot_columns") or ()],
        residuals={str(key): float(item) for key, item in (value.get("residuals") or {}).items()},
        recovered_r=_recovered_from_mapping(value.get("recovered_r")),
        pair_rank_gain=int(value.get("pair_rank_gain") or 0),
        verdict=str(value.get("verdict") or "CARRIED_OR"),
        residue=[str(row) for row in value.get("residue") or ()],
        separating_request=dict(value["separating_request"]) if value.get("separating_request") else None,
        tau_paths=dict(value.get("tau_paths") or {}),
    )


@dataclass
class ResidentArrayPending:
    terminal_unit: int
    proposal_id: str
    opened_tick: int
    field_sha256: str
    decision: PreWorldDecision
    projection: Mapping[str, Any]
    opened_metrics: Mapping[str, Any]
    construction_close: Mapping[str, Any] | None = None
    functional_not_before_tick: int | None = None

    def mapping(self) -> dict[str, Any]:
        return {
            "terminal_unit": self.terminal_unit,
            "proposal_id": self.proposal_id,
            "opened_tick": self.opened_tick,
            "field_sha256": self.field_sha256,
            "decision": asdict(self.decision),
            "projection": dict(self.projection),
            "opened_metrics": dict(self.opened_metrics),
            "construction_close": (
                dict(self.construction_close) if self.construction_close else None
            ),
            "functional_not_before_tick": self.functional_not_before_tick,
        }

    @classmethod
    def from_mapping(cls, value: Mapping[str, Any]) -> "ResidentArrayPending":
        return cls(
            terminal_unit=int(value["terminal_unit"]),
            proposal_id=str(value["proposal_id"]),
            opened_tick=int(value.get("opened_tick") or 0),
            field_sha256=str(value.get("field_sha256") or ""),
            decision=_decision_from_mapping(value["decision"]),
            projection=dict(value.get("projection") or {}),
            opened_metrics=dict(value.get("opened_metrics") or {}),
            construction_close=(
                dict(value["construction_close"])
                if value.get("construction_close") else None
            ),
            functional_not_before_tick=(
                int(value["functional_not_before_tick"])
                if value.get("functional_not_before_tick") is not None else None
            ),
        )


class ResidentDualQwenArray:
    """One persistent array instance sharing the live Factorio client."""

    def __init__(
        self,
        client: Any,
        q_sys: Any,
        q_dom: Any,
        *,
        state_path: Path = DEFAULT_STATE_PATH,
        ledger_path: Path = DEFAULT_LEDGER_PATH,
        receipt_path: Path = DEFAULT_RECEIPT_PATH,
        trajectory_root: Path = DEFAULT_TRAJECTORY_ROOT,
        persistence_proof_path: Path = DEFAULT_PERSISTENCE_PROOF_PATH,
        refresh_period_ticks: int = 60 * 30,
        functional_observation_ticks: int = 60 * 30,
        correction_rate: float = 1.0,
        pathology_rate: float = 0.1,
    ) -> None:
        self.client = client
        self.state_path = Path(state_path)
        self.receipt_path = Path(receipt_path)
        self.trajectory_root = Path(trajectory_root)
        self.persistence_proof_path = Path(persistence_proof_path)
        self.refresh_period_ticks = int(refresh_period_ticks)
        self.functional_observation_ticks = int(functional_observation_ticks)
        self.correction_rate = float(correction_rate)
        self.pathology_rate = float(pathology_rate)
        self.memory = GuardWorldLedger(Path(ledger_path))
        self.harness = GuardPairHarness(q_sys, q_dom, memory=self.memory)
        self.pending: dict[str, ResidentArrayPending] = {}
        self.cell_cursor: dict[str, int] = {}
        self.tasks: dict[str, dict[str, Any]] = {}
        self.task_actions: dict[str, int] = {}
        self.native_pending: dict[str, dict[str, Any]] = {}
        self.task_returns: dict[str, dict[str, Any]] = {}
        self.last_terminal_returns: dict[str, dict[str, Any] | None] = {}
        self.completed_world_dispositions: dict[str, str] = {}
        self.target_function_returns: dict[str, dict[str, Any]] = {}
        self._load_state()

    def _load_state(self) -> None:
        if not self.state_path.exists():
            return
        value = json.loads(self.state_path.read_text(encoding="utf-8"))
        if value.get("schema") != ARRAY_SCHEMA:
            raise ValueError("unsupported resident array state")
        self.pending = {
            str(key): ResidentArrayPending.from_mapping(row)
            for key, row in (value.get("pending") or {}).items()
        }
        self.cell_cursor = {str(key): int(row) for key, row in (value.get("cell_cursor") or {}).items()}
        self.tasks = {str(key): validate_assist_task(row) for key, row in (value.get("tasks") or {}).items()}
        self.task_actions = {str(key): int(row) for key, row in (value.get("task_actions") or {}).items()}
        self.native_pending = {str(key): dict(row) for key, row in (value.get("native_pending") or {}).items()}
        self.task_returns = {str(key): dict(row) for key, row in (value.get("task_returns") or {}).items()}
        self.completed_world_dispositions = dict(value.get("completed_world_dispositions") or {})
        self.target_function_returns = dict(value.get("target_function_returns") or {})
        if value.get("client_session") and hasattr(self.client, "session"):
            self.client.session = value["client_session"]

    def bind_task(self, terminal: int, task: Mapping[str, Any]) -> None:
        value = validate_assist_task(task)
        if value["world"]["terminal_unit"] != terminal:
            raise ValueError("task terminal mismatch")
        key = str(terminal)
        previous = self.tasks.get(key)
        if previous and previous["task_id"] == value["task_id"]:
            if {k: v for k, v in previous.items() if k != "status"} != {k: v for k, v in value.items() if k != "status"}:
                raise ValueError("task identity is immutable; use a successor with parent_task_id")
        if previous and previous["task_id"] != value["task_id"] and value.get("parent_task_id") != previous["task_id"]:
            raise ValueError("replacement task must retain parent_task_id")
        if previous and previous["task_id"] != value["task_id"]:
            if key in self.native_pending or key in self.pending:
                raise ValueError("replacement task cannot take over an owned pending operation")
            self.completed_world_dispositions.pop(key, None)
        if previous and previous["task_id"] == value["task_id"] and previous["status"] == "COMPLETE":
            # A stale ACTIVE world binding cannot revoke an observed close.
            # A new authorized task needs a new identity and the retained parent.
            return
        self.tasks[key] = value
        self.task_actions.setdefault(value["task_id"], 0)
        self._save_state()

    def _save_state(self) -> None:
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.state_path.with_suffix(".tmp")
        temporary.write_text(json.dumps({
            "schema": ARRAY_SCHEMA,
            "pending": {key: row.mapping() for key, row in self.pending.items()},
            "cell_cursor": self.cell_cursor,
            "tasks": self.tasks,
            "task_actions": self.task_actions,
            "native_pending": self.native_pending,
            "task_returns": self.task_returns,
            "completed_world_dispositions": self.completed_world_dispositions,
            "target_function_returns": self.target_function_returns,
            "client_session": getattr(self.client, "session", None),
            "guard_identities": [asdict(row) for row in self.harness.identities],
            "warden_sha256": self.harness.warden.warden_hash,
        }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        temporary.replace(self.state_path)

    @staticmethod
    def _assist_metrics(chart: FactorioFieldChart, units: Sequence[int]) -> dict[str, Any]:
        nodes = {row["unit_number"]: row for row in chart.value["nodes"]}
        metrics = {"tick": int(chart.value["world"]["tick"]), "units": {}}
        for unit in units:
            node = nodes.get(unit)
            if not node:
                continue
            stock: dict[str, float] = {}
            for item in node.get("inventories") or ():
                stock[item["name"]] = stock.get(item["name"], 0.0) + float(item["amount"])
            feeder_units = []
            for edge in chart.value["typed_edges"]:
                if edge.get("relation") != "material-drop" or unit not in (edge.get("from"), edge.get("to")):
                    continue
                other = edge["to"] if edge["from"] == unit else edge["from"]
                if (nodes.get(other) or {}).get("entity_type") == "inserter":
                    feeder_units.append(other)
            metrics["units"][str(unit)] = {"configuration": node.get("configuration"),
                "player_event": (node.get("player_authorship") or {}).get("event_sequence"),
                "products_finished": float(node.get("products_finished") or 0), "stock": stock,
                "ingredients": node.get("recipe_ingredients") or [], "products": node.get("recipe_products") or [],
                "feeders": sorted(feeder_units), "active": node.get("active")}
        return metrics

    def _function_return(self, key: str, chart: FactorioFieldChart) -> dict[str, Any]:
        row, task = self.native_pending[key], self.tasks[key]
        operation_id = row["operation"]["operation_id"]
        actual = self._assist_metrics(chart, row["target_units"])
        if not row.get("functional_baseline"):
            row["functional_baseline"] = actual
            self._save_state()
            return {"verdict": "TASK_FUNCTIONAL_WITNESS_PENDING", "operation_id": operation_id}
        before = row["functional_baseline"]
        interval = actual["tick"] - before["tick"]
        if interval < task["completion"]["observation_ticks"]:
            return {"verdict": "TASK_FUNCTIONAL_WITNESS_PENDING", "operation_id": operation_id, "observed_ticks": interval}
        output = 0.0
        residue = []
        for unit, start in before["units"].items():
            end = actual["units"].get(unit)
            if not end or start["configuration"] != end["configuration"] or start["player_event"] != end["player_event"]:
                residue.append(f"player_target_changed::{unit}")
                continue
            crafts = end["products_finished"] - start["products_finished"]
            if crafts < 0 or not end["feeders"] or end["active"] is False:
                residue.append(f"no_continuous_input_witness::{unit}")
                continue
            arrivals = {item["name"]: crafts * float(item.get("amount") or 0) + end["stock"].get(item["name"], 0) - start["stock"].get(item["name"], 0)
                        for item in start["ingredients"] if item.get("type", "item") == "item"}
            if not arrivals or any(amount <= 0 for amount in arrivals.values()):
                residue.append(f"finite_batch_or_unwitnessed_supply::{unit}")
                continue
            product = next((item for item in start["products"] if item["name"] == task["completion"]["output_item"]), None)
            if not product or product.get("probability", 1) != 1 or product.get("amount") is None:
                residue.append(f"output_requires_exact_product_witness::{unit}")
                continue
            output += crafts * float(product["amount"])
        passed = not residue and output >= task["completion"]["minimum_output_count"]
        progress = self.target_function_returns.setdefault(task["task_id"], {})
        if passed:
            for unit, metric in actual["units"].items():
                progress[unit] = {"operation_id": operation_id, "world_witness_id": chart.witness_id,
                                  "tick": actual["tick"], "configuration": metric["configuration"],
                                  "player_event": metric["player_event"], "feeders": metric["feeders"]}
        required = set(task.get("target_units") or ()) | {target["unit_number"] for target in chart.value.get("player_targets") or ()}
        remaining = sorted(unit for unit in required if str(unit) not in progress)
        task_complete = passed and bool(required) and not remaining
        proof = self._persistence_proof(operation_id)
        persisted = bool(proof and proof.get("status") == "PASS" and proof.get("operation_id") == operation_id)
        decision = _decision_from_mapping(row["decision"])
        closed = self.harness.close_cell(decision, WorldReturn(
            witness_id=chart.witness_id, seated=passed, throughput_delta=output if passed else 0.0,
            demand_delta=0.0, persisted=persisted,
            observed={"operation_id": operation_id, "before": before, "after": actual, "residue": residue},
            evidence_rank_delta=0), correction_rate=self.correction_rate, pathology_rate=self.pathology_rate,
            refresh_due=False, refresh_performed=True, residue_reentry=not passed)
        result = {"verdict": ("TASK_FUNCTION_OBSERVED" if task_complete else "TASK_TARGET_FUNCTION_OBSERVED") if passed else "TASK_FUNCTION_RETURNED_UNRESOLVED",
            "operation_id": operation_id, "output": output, "observed_ticks": interval, "residue": residue,
            "world_witness_id": chart.witness_id, "persistence_qualified": persisted, "guard_close": closed}
        result["remaining_target_units"] = remaining
        self.task_returns[operation_id] = result
        if task_complete:
            task["status"] = "COMPLETE"
        del self.native_pending[key]
        self._save_state()
        _append_jsonl(self.receipt_path, result)
        if task_complete:
            self._sync_completed_world_task(key)
            result["world_task_disposition"] = self.completed_world_dispositions.get(key, "NOT_CONNECTED")
        return result

    def _sync_completed_world_task(self, key: str) -> None:
        """Stop world authority durably; do not claim server-certified function.

        COMPLETE is an observer's witnessed task result. The world is suspended
        through its existing port, so a new observer cannot restart that task.
        On a lost reply the local COMPLETE head survives and retries suspension,
        not the operation/resource debit. It is not a persistence certificate.
        """
        if self.completed_world_dispositions.get(key) == "SUSPENDED_AFTER_LOCAL_FUNCTION_WITNESS":
            return
        suspend = getattr(self.client, "suspend_task", None)
        if suspend:
            suspend(int(key), self.tasks[key]["task_id"])
            self.completed_world_dispositions[key] = "SUSPENDED_AFTER_LOCAL_FUNCTION_WITNESS"
            self._save_state()

    def _operation_return(self, key: str) -> dict[str, Any]:
        row = self.native_pending[key]
        operation = row["operation"]
        terminal = int(key)
        try:
            if row["phase"] == "SUBMITTING":
                actual = self.client.execute_operation(terminal, operation)
            elif row["phase"] == "FUNCTIONAL_WITNESS":
                return {"verdict": "TASK_FUNCTIONAL_WITNESS_PENDING", "operation_id": operation["operation_id"]}
            else:
                actual = self.client.operation_status(terminal, operation["operation_id"])
        except RuntimeError as error:
            # _rpc raises RuntimeError only for an explicit world refusal.
            # It is a returned consequence, not a missing transport reply.
            result = {"verdict": "ASSIST_OPERATION_REFUSED", "operation_id": operation["operation_id"], "residue": [str(error)]}
            self.task_returns[operation["operation_id"]] = result
            del self.native_pending[key]
            self._save_state()
            _append_jsonl(self.receipt_path, result)
            return result
        except (OSError, ValueError) as error:
            # Preserve the exact write-ahead identity. Retry resolves the same
            # server operation; a lost reply must not become a second action.
            row["transport_residue"] = str(error)
            self._save_state()
            return {"verdict": "OPERATION_RETURN_PENDING", "operation_id": operation["operation_id"], "residue": [str(error)]}
        row["actual_return"] = actual
        if actual.get("decision") == "CONFIGURED":
            row["phase"] = "FUNCTIONAL_WITNESS"
            result = {"verdict": "TASK_FUNCTIONAL_WITNESS_PENDING", "operation_id": operation["operation_id"], "actual_return": actual}
        elif actual.get("decision") in {"CONFLICT", "PARTIAL_OR_REFUSED"}:
            result = {"verdict": "ASSIST_OPERATION_RETURNED", "operation_id": operation["operation_id"], "actual_return": actual}
            self.task_returns[operation["operation_id"]] = result
            del self.native_pending[key]
        else:
            row["phase"] = "PENDING"
            result = {"verdict": "ASSIST_OPERATION_PENDING", "operation_id": operation["operation_id"], "actual_return": actual}
        self._save_state()
        _append_jsonl(self.receipt_path, result)
        return result

    def _submit_assistance(self, terminal: int, chart: FactorioFieldChart, cell: CellProblem,
                           decision: PreWorldDecision, proposal: Mapping[str, Any]) -> dict[str, Any]:
        task = self.tasks[str(terminal)]
        if proposal.get("kind") == "BLUEPRINT":
            blueprint = dict(proposal["blueprint"])
            operation = {"assist_target_units": blueprint["assist_target_units"], "assist_purpose": blueprint["assist_purpose"],
                         "steps": [{"kind": "BLUEPRINT", "blueprint": blueprint}]}
        else:
            operation = json.loads(json.dumps(proposal.get("operation") or {}))
        operation.setdefault("schema", "fin-bounded-operation-v0.1")
        operation.setdefault("operation_id", digest({"task": task["task_id"], "field": chart.sha256, "face": decision.recovered_r.face_id})[:32])
        operation.setdefault("task_id", task["task_id"])
        if operation["task_id"] != task["task_id"]:
            return {"verdict": "ASSIST_POLICY_REFUSED", "residue": ["operation_task_mismatch"]}
        units = set(operation.get("assist_target_units") or ())
        units.update(step["unit_number"] for step in operation.get("steps") or () if step.get("unit_number"))
        nodes = {row["unit_number"]: row for row in chart.value["nodes"]}
        if any(unit not in nodes or not nodes[unit].get("configuration") for unit in units):
            return {"verdict": "ASSIST_POLICY_REFUSED", "residue": ["exact_native_configuration_precondition_missing"]}
        # This is a deterministic world binding, not an LLM-authored predicate.
        operation["read_set"] = [{"unit_number": unit, "configuration": nodes[unit]["configuration"]} for unit in sorted(units)]
        self.native_pending[str(terminal)] = {"operation": operation, "phase": "SUBMITTING",
            "opened_tick": chart.value["world"]["tick"], "field_sha256": chart.sha256,
            "decision": asdict(decision), "target_units": operation["assist_target_units"]}
        self.task_actions[task["task_id"]] += 1
        self._save_state()  # Must precede the possibly successful, lost RPC.
        return self._operation_return(str(terminal))

    def _record_observation(self, chart: FactorioFieldChart, cells: Sequence[CellProblem]) -> None:
        # Retain actual bytes, not only the digest which names them. Model views
        # may be paged; these source fields and their original chart remain exact.
        source_root = self.receipt_path.parent / "field-sources"
        source_root.mkdir(parents=True, exist_ok=True)
        source_path = source_root / (chart.sha256 + ".json")
        if not source_path.exists():
            source_path.write_text(json.dumps({"field_sha256": chart.sha256, "world_witness_id": chart.witness_id,
                                               "field": chart.value}, ensure_ascii=False), encoding="utf-8")
        for cell in cells:
            self.memory.record_world_observation(
                cell,
                cell.evidence,
                witness_id=chart.witness_id,
                field_sha256=chart.sha256,
            )

    def _retained_pressure(self, terminal: int) -> dict[str, Any]:
        """Return the array's own carried cut products without inventing policy."""
        snapshot = self.memory.snapshot()
        prefix = f"factorio::{terminal}::"
        carried: list[dict[str, Any]] = []
        for cell_id, row in sorted((snapshot.get("cells") or {}).items()):
            if not str(cell_id).startswith(prefix):
                continue
            residue = [str(value) for value in row.get("residue") or ()]
            exclusions = [str(value) for value in row.get("exclusions") or ()]
            if not residue and not exclusions:
                continue
            carried.append({
                "cell_id": cell_id,
                "residue": residue[-16:],
                "excluded_faces": exclusions[-16:],
                "last_close": (row.get("closes") or [None])[-1],
            })
        return {
            "schema": "fin-resident-array-pressure-v0.1",
            "governing_pressure": "THE FACTORY MUST GROW",
            "ledger_revision": snapshot.get("revision"),
            "carried_residue": carried[-64:],
        }

    def _next_cell(self, terminal: int, cells: Sequence[CellProblem]) -> CellProblem:
        if not cells:
            raise ValueError("typed Factorio field produced no cells")
        key = str(terminal)
        cursor = self.cell_cursor.get(key, 0) % len(cells)
        self.cell_cursor[key] = cursor + 1
        return cells[cursor]

    def _route_trajectories(self, receipt: Mapping[str, Any]) -> None:
        verdict = str(receipt.get("verdict") or "CARRIED_OR")
        source_refutations = dict(
            ((receipt.get("I_X") or {}).get("source_refutations") or {})
        )
        for role, key in (("Q_sys", "f_sys"), ("Q_dom", "f_dom")):
            face = dict(receipt.get(key) or {})
            face_id = str(face.get("face_id") or "")
            bucket = (
                "certified" if verdict == "CERTIFIED" else
                "refuted" if face_id and face_id in source_refutations else
                "unresolved"
            )
            _append_jsonl(self.trajectory_root / role / f"{bucket}.jsonl", {
                "schema": "fin-dual-qwen-world-trajectory-v0.1",
                "guard_role": role,
                "cell_id": receipt.get("cell_id"),
                "cell": receipt.get("cell"),
                "pressure_id": receipt.get("pressure_id"),
                "subproblem": receipt.get("subproblem"),
                "face": face,
                "recovered_r": receipt.get("recovered_r"),
                "world_action": receipt.get("world_action"),
                "world_return": receipt.get("world_return"),
                "I_X": receipt.get("I_X"),
                "verdict": verdict,
                "training_authority": (
                    "WORLD_CERTIFIED" if bucket == "certified" else
                    "WORLD_REFUTED" if bucket == "refuted" else
                    "CARRY_NO_OPTIMIZER_UPDATE"
                ),
                "role_refutation": source_refutations.get(face_id),
            })

    def _persistence_proof(self, proposal_id: str) -> dict[str, Any] | None:
        """Read the supervisor's independent save/reload result for this action."""
        if not self.persistence_proof_path.is_file():
            return None
        try:
            proof = json.loads(self.persistence_proof_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        if str(proof.get("proposal_id") or "") != proposal_id:
            return None
        proof["proof_file"] = str(self.persistence_proof_path.resolve())
        proof["proof_file_sha256"] = _file_sha256(self.persistence_proof_path)
        return proof

    def _close_persistence(
        self,
        key: str,
        pending: ResidentArrayPending,
        proof: Mapping[str, Any],
        chart: FactorioFieldChart,
        cells: Sequence[CellProblem],
    ) -> dict[str, Any]:
        persisted = str(proof.get("status") or "") == "PASS"
        after_metrics = world_output_metrics(chart, pending.proposal_id)
        functional = compare_world_output_metrics(pending.opened_metrics, after_metrics)
        functional_close = bool(functional.get("functional_close"))
        witness_id = (
            f"factorio-persistence::{pending.proposal_id}::"
            f"{proof.get('proof_file_sha256')}"
        )
        world_return = WorldReturn(
            witness_id=witness_id,
            seated=bool(
                pending.construction_close
                and str(pending.construction_close.get("decision") or "") == "SEATED"
            ),
            throughput_delta=(
                float(functional.get("causal_progress_per_tick") or 0.0)
                if persisted and functional_close else -1.0
            ),
            demand_delta=(
                max(0.0, float(functional.get("reaction_residual_reduction") or 0.0))
                if persisted and functional_close else -1.0
            ),
            persisted=persisted,
            observed={
                "construction_close": dict(pending.construction_close or {}),
                "persistence_proof": dict(proof),
                "field_sha256": chart.sha256,
                "opened_metrics": dict(pending.opened_metrics),
                "functional_metrics": after_metrics,
                "functional_comparison": functional,
            },
            evidence_rank_delta=1,
        )
        current_cell = next(
            (row for row in cells if row.cell_id == pending.decision.cell.cell_id), None,
        )
        evidence_rows = tuple(
            EvidenceRow(row.coefficients, row.observed, witness_id, source="Factorio")
            for row in (current_cell.evidence if current_cell else ())
        )
        receipt = self.harness.close_cell(
            pending.decision,
            world_return,
            correction_rate=self.correction_rate,
            pathology_rate=self.pathology_rate,
            refresh_due=False,
            refresh_performed=False,
            residue_reentry=True,
            world_evidence_rows=evidence_rows,
        )
        receipt["resident_array"] = {
            "opened_field_sha256": pending.field_sha256,
            "persistence_field_sha256": chart.sha256,
            "projection": dict(pending.projection),
            "construction_close": dict(pending.construction_close or {}),
            "persistence_proof_sha256": proof.get("proof_file_sha256"),
            "functional_not_before_tick": pending.functional_not_before_tick,
            "functional_close": functional_close,
        }
        _append_jsonl(self.receipt_path, receipt)
        self._route_trajectories(receipt)
        del self.pending[key]
        self._save_state()
        return receipt

    def _close_pending(
        self,
        key: str,
        pending: ResidentArrayPending,
        observation: Mapping[str, Any],
        chart: FactorioFieldChart,
        cells: Sequence[CellProblem],
    ) -> dict[str, Any] | None:
        final = dict(observation.get("last_ferment") or {})
        if final.get("proposal_id") != pending.proposal_id:
            authored = {
                int(unit): dict(metadata or {})
                for unit, metadata in (observation.get("authored_units") or {}).items()
                if str((metadata or {}).get("proposal_id") or "") == pending.proposal_id
            }
            if authored:
                # `last_ferment` is a one-slot view and may have been replaced
                # by a later world transaction.  Proposal authorship is the
                # stronger recoverable identity for an already-materialized
                # descendant.
                final = {
                    "proposal_id": pending.proposal_id,
                    "decision": "SEATED",
                    "built_units": sorted(authored),
                    "tick": observation.get("tick"),
                    "recovered_from": "LIVE_FACTORIO_AUTHORSHIP",
                }
            else:
                opened_generation = int(
                    ((pending.decision.cell.payload.get("world") or {}).get("generation"))
                    or 0
                )
                current_generation = int(observation.get("generation") or 0)
                residue = (
                    "rho_world_frame_changed_rebase_without_candidate_debit"
                    if current_generation != opened_generation
                    else "rho_world_receipt_not_recoverable_for_open_array_cell"
                )
                receipt = {
                    "schema": ARRAY_SCHEMA,
                    "terminal_unit": pending.terminal_unit,
                    "proposal_id": pending.proposal_id,
                    "verdict": "CARRIED_OR",
                    "residue": [residue],
                    "world_last_ferment": final,
                    "transaction": (
                        "CLOSED_BY_WORLD_FRAME_REBASE"
                        if current_generation != opened_generation else "OPEN_AWAITING_PROPOSAL_IDENTITY"
                    ),
                }
                _append_jsonl(self.receipt_path, receipt)
                if current_generation != opened_generation:
                    del self.pending[key]
                    self._save_state()
                return receipt

        seated = str(final.get("decision") or "") == "SEATED"
        if seated:
            pending.construction_close = final
            pending.functional_not_before_tick = int(
                observation.get("tick") or final.get("tick") or 0
            ) + self.functional_observation_ticks
            self._save_state()
            receipt = {
                "schema": "fin-resident-dual-qwen-construction-close-v0.1",
                "terminal_unit": pending.terminal_unit,
                "proposal_id": pending.proposal_id,
                "cell_id": pending.decision.cell.cell_id,
                "subproblem": {
                    "kind": pending.decision.cell.kind,
                    "payload": dict(pending.decision.cell.payload),
                },
                "f_sys": asdict(next(
                    row for row in pending.decision.faces if row.guard_role == "Q_sys"
                )),
                "f_dom": asdict(next(
                    row for row in pending.decision.faces if row.guard_role == "Q_dom"
                )),
                "recovered_r": (
                    asdict(pending.decision.recovered_r)
                    if pending.decision.recovered_r else None
                ),
                "world_action": (
                    dict(pending.decision.recovered_r.proposal)
                    if pending.decision.recovered_r else None
                ),
                "world_close": final,
                "opened_field_sha256": pending.field_sha256,
                "construction_field_sha256": chart.sha256,
                "functional_not_before_tick": pending.functional_not_before_tick,
                "verdict": "PERSISTENCE_CANARY_PENDING",
                "residue": [
                    "rho_persistence_world_return_not_yet_observed",
                    "rho_delayed_functional_world_return_not_yet_observed",
                ],
                "transaction": "OPEN_ACROSS_SAVE_RELOAD",
            }
            _append_jsonl(self.receipt_path, receipt)
            return receipt

        witness_id = "factorio-close::{}::{}::{}".format(
            pending.proposal_id, observation.get("generation"), observation.get("tick")
        )
        world_return = WorldReturn(
            witness_id=witness_id,
            seated=seated,
            throughput_delta=0.0 if seated else -1.0,
            demand_delta=0.0 if seated else -1.0,
            # A construction close is not a save/reload persistence witness.
            # Keep the output unresolved until the QEC canary supplies one.
            persisted=False,
            observed={
                "factorio_close": final,
                "field_sha256": chart.sha256,
                "persistence_state": "SAVE_RELOAD_WITNESS_PENDING" if seated else "NOT_SEATED",
            },
            evidence_rank_delta=1,
        )
        current_cell = next((row for row in cells if row.cell_id == pending.decision.cell.cell_id), None)
        evidence_rows = tuple(
            EvidenceRow(row.coefficients, row.observed, witness_id, source="Factorio")
            for row in (current_cell.evidence if current_cell else ())
        )
        receipt = self.harness.close_cell(
            pending.decision,
            world_return,
            correction_rate=self.correction_rate,
            pathology_rate=self.pathology_rate,
            refresh_due=False,
            refresh_performed=False,
            residue_reentry=True,
            world_evidence_rows=evidence_rows,
        )
        receipt["resident_array"] = {
            "opened_field_sha256": pending.field_sha256,
            "closed_field_sha256": chart.sha256,
            "projection": dict(pending.projection),
            "construction_close_is_not_persistence_close": True,
        }
        _append_jsonl(self.receipt_path, receipt)
        self._route_trajectories(receipt)
        del self.pending[key]
        self._save_state()
        return receipt

    def task_stop_reason(self) -> str | None:
        """An unresolved current cut requests a report, not another model spin."""
        if not self.tasks or self.native_pending or self.pending:
            return None
        active = [key for key, task in self.tasks.items() if task["status"] == "ACTIVE"]
        if not active:
            return "TASKS_INACTIVE"
        results = [self.last_terminal_returns.get(key) for key in active]
        if all(result and (result.get("transaction") == "NO_WORLD_ACTION" or
                           result.get("verdict") in {"ASSIST_OPERATION_REFUSED", "ASSIST_OPERATION_RETURNED",
                                                     "TASK_FUNCTION_RETURNED_UNRESOLVED"}) for result in results):
            return "TASK_NEEDS_BINDING_EVIDENCE_OR_REBASE"
        return None

    def cycle_terminal(self, terminal: int, observation: Mapping[str, Any], catalog: Mapping[str, Any],
                       thought: Mapping[str, Any] | None = None) -> dict[str, Any] | None:
        result = self._cycle_terminal(terminal, observation, catalog, thought)
        self.last_terminal_returns[str(terminal)] = result
        return result

    def _cycle_terminal(
        self,
        terminal: int,
        observation: Mapping[str, Any],
        catalog: Mapping[str, Any],
        thought: Mapping[str, Any] | None = None,
    ) -> dict[str, Any] | None:
        # `thought` exists only for explicit ancestry/replay callers.  The live
        # resident loop passes none; its pressure is the array's persisted
        # residue plus the current Factorio field.
        if observation.get("task"):
            self.bind_task(terminal, observation["task"])
        pressure = dict(thought) if thought is not None else self._retained_pressure(terminal)
        task = self.tasks.get(str(terminal))
        if task:
            if task["world"]["surface"] != observation.get("surface"):
                return {"verdict": "TASK_WORLD_MISMATCH", "transaction": "NO_WORLD_ACTION"}
            pressure["task"] = task
            pressure["governing_pressure"] = task["mode"]
        chart = encode_factorio_field(observation, catalog, pressure)
        cells = decompose_factorio_field(chart)
        if task and task["status"] == "ACTIVE":
            progress = self.target_function_returns.setdefault(task["task_id"], {})
            current = self._assist_metrics(chart, [int(unit) for unit in progress])["units"]
            for unit, retained in list(progress.items()):
                actual = current.get(unit)
                if not actual or any(actual[name] != retained[name] for name in ("configuration", "player_event", "feeders")):
                    del progress[unit]  # Only the incident target witness reopens.
            cells = [cell for cell in cells if str((cell.payload.get("target") or {}).get("unit_number")) not in progress]
            self._save_state()
        self._record_observation(chart, cells)
        key = str(terminal)

        if task and task["status"] != "ACTIVE":
            # Retain the recoverable pending identity without dispatching any
            # further world mutation after suspension or observed completion.
            if task["status"] == "COMPLETE":
                self._sync_completed_world_task(key)
            return {"verdict": "TASK_" + task["status"], "task_id": task["task_id"], "transaction": "NO_WORLD_ACTION"}
        if key in self.native_pending:
            if self.native_pending[key]["phase"] == "FUNCTIONAL_WITNESS":
                return self._function_return(key, chart)
            return self._operation_return(key)

        pending = self.pending.get(key)
        if pending is not None:
            if pending.construction_close is not None:
                proof = self._persistence_proof(pending.proposal_id)
                if proof is not None:
                    if (
                        str(proof.get("status") or "") == "PASS"
                        and int(observation.get("tick") or 0)
                        < int(pending.functional_not_before_tick or 0)
                    ):
                        return {
                            "verdict": "FUNCTIONAL_WORLD_RETURN_PENDING",
                            "proposal_id": pending.proposal_id,
                            "functional_not_before_tick": pending.functional_not_before_tick,
                        }
                    return self._close_persistence(key, pending, proof, chart, cells)
                return {
                    "verdict": "PERSISTENCE_CANARY_PENDING",
                    "proposal_id": pending.proposal_id,
                }
            if int(observation.get("pending_structures") or 0) == 0:
                return self._close_pending(key, pending, observation, chart, cells)
            return {"verdict": "WORLD_FERMENT_OPEN", "proposal_id": pending.proposal_id}
        if int(observation.get("pending_structures") or 0) != 0:
            return {"verdict": "WORLD_TRANSACTION_OWNED_ELSEWHERE"}

        if task:
            if task["status"] != "ACTIVE":
                return {"verdict": "TASK_" + task["status"], "task_id": task["task_id"], "transaction": "NO_WORLD_ACTION"}
            if self.task_actions[task["task_id"]] >= task["max_actions"]:
                return {"verdict": "TASK_BUDGET_REACHED", "task_id": task["task_id"], "transaction": "NO_WORLD_ACTION"}
            if not cells:
                return {"verdict": "TASK_AWAITING_FUNCTION_WITNESS_OR_BINDING", "task_id": task["task_id"],
                        "targets": chart.value.get("player_targets"), "transaction": "NO_WORLD_ACTION"}

        cell = self._next_cell(terminal, cells)
        refresh_due = self.memory.refresh_due(cell, int(observation.get("tick") or 0), self.refresh_period_ticks)
        try:
            decision = self.harness.open_cell(cell, tau_paths={})
        except (RuntimeError, ValueError) as error:
            receipt = {
                "schema": ARRAY_SCHEMA,
                "terminal_unit": terminal,
                "cell_id": cell.cell_id,
                "field_sha256": chart.sha256,
                "verdict": "CARRIED_OR",
                "residue": [f"rho_guard_emission_or_composition::{error}"],
                "transaction": "NO_WORLD_ACTION",
            }
            _append_jsonl(self.receipt_path, receipt)
            self.memory.mark_refresh(cell, int(observation.get("tick") or 0))
            return receipt

        self.memory.mark_refresh(cell, int(observation.get("tick") or 0))
        if decision.verdict != "READY_FOR_WORLD" or decision.recovered_r is None:
            receipt = {
                "schema": ARRAY_SCHEMA,
                "terminal_unit": terminal,
                "cell_id": cell.cell_id,
                "field_sha256": chart.sha256,
                "rank_H": decision.rank_h,
                "faces": [asdict(row) for row in decision.faces],
                "verdict": decision.verdict,
                "residue": decision.residue,
                "separating_request": decision.separating_request,
                "refresh_due": refresh_due,
                "transaction": "NO_WORLD_ACTION",
            }
            _append_jsonl(self.receipt_path, receipt)
            return receipt

        proposal = dict(decision.recovered_r.proposal)
        policy_residue = assist_proposal_check(cell, proposal)
        if policy_residue:
            receipt = {"schema": ARRAY_SCHEMA, "terminal_unit": terminal, "cell_id": cell.cell_id,
                       "verdict": "ASSIST_POLICY_REFUSED", "residue": policy_residue, "transaction": "NO_WORLD_ACTION"}
            _append_jsonl(self.receipt_path, receipt)
            return receipt
        if task:
            return self._submit_assistance(terminal, chart, cell, decision, proposal)
        kind = str(proposal.get("kind") or "").upper()
        if kind != "BLUEPRINT":
            receipt = {
                "schema": ARRAY_SCHEMA,
                "terminal_unit": terminal,
                "cell_id": cell.cell_id,
                "field_sha256": chart.sha256,
                "rank_H": decision.rank_h,
                "faces": [asdict(row) for row in decision.faces],
                "recovered_r": asdict(decision.recovered_r),
                "verdict": "CARRIED_OR",
                "residue": [f"rho_non_blueprint_domain_action::{kind or 'MISSING'}"],
                "transaction": "NO_WORLD_ACTION",
            }
            _append_jsonl(self.receipt_path, receipt)
            return receipt

        blueprint = dict(proposal.get("blueprint") or {})
        proposal_id = digest({
            "cell": cell.cell_id,
            "pressure": cell.pressure_id,
            "face": decision.recovered_r.face_id,
            "generation": observation.get("generation"),
            "time": time.time_ns(),
        })[:32]
        try:
            projection = self.client.project_blueprint(
                terminal,
                int(observation.get("generation") or 0),
                blueprint,
                proposal_id,
            )
        except RuntimeError as error:
            witness = f"factorio-projection::{proposal_id}"
            receipt = self.harness.close_cell(
                decision,
                WorldReturn(
                    witness_id=witness,
                    seated=False,
                    throughput_delta=-1.0,
                    demand_delta=-1.0,
                    persisted=False,
                    observed={"projection_error": str(error), "field_sha256": chart.sha256},
                    evidence_rank_delta=0,
                ),
                correction_rate=self.correction_rate,
                pathology_rate=self.pathology_rate,
                refresh_due=refresh_due,
                refresh_performed=True,
                residue_reentry=True,
            )
            _append_jsonl(self.receipt_path, receipt)
            self._route_trajectories(receipt)
            return receipt

        self.pending[key] = ResidentArrayPending(
            terminal_unit=terminal,
            proposal_id=proposal_id,
            opened_tick=int(observation.get("tick") or 0),
            field_sha256=chart.sha256,
            decision=decision,
            projection=projection,
            opened_metrics=world_output_metrics(chart, proposal_id),
        )
        if task:
            self.task_actions[task["task_id"]] += 1
        self._save_state()
        receipt = {
            "schema": ARRAY_SCHEMA,
            "terminal_unit": terminal,
            "cell_id": cell.cell_id,
            "pressure_id": cell.pressure_id,
            "field_sha256": chart.sha256,
            "rank_H": decision.rank_h,
            "f_sys": asdict(next(row for row in decision.faces if row.guard_role == "Q_sys")),
            "f_dom": asdict(next(row for row in decision.faces if row.guard_role == "Q_dom")),
            "recovered_r": asdict(decision.recovered_r),
            "world_action": proposal,
            "projection": projection,
            "proposal_id": proposal_id,
            "verdict": "WORLD_FERMENT_OPEN",
            "transaction": "OPEN",
        }
        _append_jsonl(self.receipt_path, receipt)
        return receipt
