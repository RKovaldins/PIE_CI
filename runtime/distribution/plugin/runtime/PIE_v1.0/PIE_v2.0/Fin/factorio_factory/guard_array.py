from __future__ import annotations

"""Typed dual-generator / deterministic-warden boundary for Fin.

This module does not pretend that test emitters are Qwen checkpoints and does
not let generated text become evidence. It implements an observational
prototype from FIN_PRISON_ARRAY_FACTORIO_v0_1: two separately identified
generators pose conjugate facets, world-origin history supplies *telemetry*, a
deterministic warden recovers one composite face or carries the OR, and a later
Factorio return closes through PIE core v0.34.

Important: the time-varying matrix rank below is observer-history telemetry.
It is not the fixed operator-algebra cut/index and cannot establish or update
``A0``. Representation faithfulness is checked separately by
``world_model_output.evaluate_output_episode``.
"""

import hashlib
import importlib.util
import json
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable, Mapping, Protocol, Sequence


FIN_ROOT = Path(__file__).resolve().parents[1]
V2_ROOT = FIN_ROOT.parent
PIE_ROOT = V2_ROOT.parent
CORE_OPERATOR_PATH = PIE_ROOT / "operators" / "pie_main_operator_v1_14.py"
WARDEN_SOURCE = Path(__file__).resolve()
WORLD_GAUGE = "g_W"
CELL_SCHEMA = "fin-prison-array-cell-v0.1"


def canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def digest(value: Any) -> str:
    return hashlib.sha256(canonical(value).encode("utf-8")).hexdigest()


def file_sha256(path: Path) -> str:
    result = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def _load_core_operator() -> type:
    spec = importlib.util.spec_from_file_location(
        "fin_counterfactual_authority_core_v0_34", CORE_OPERATOR_PATH,
    )
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load PIE core operator from {CORE_OPERATOR_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module.PIEMainOperatorV24


def matrix_rank(rows: Sequence[Sequence[float]], tolerance: float = 1e-9) -> int:
    """Observer-history rank for a small cell chart; never structural Cut_Pi."""
    matrix = [[float(value) for value in row] for row in rows]
    if not matrix:
        return 0
    width = len(matrix[0])
    if any(len(row) != width for row in matrix):
        raise ValueError("world evidence matrix is ragged")
    rank = 0
    for column in range(width):
        pivot = max(range(rank, len(matrix)), key=lambda row: abs(matrix[row][column]), default=rank)
        if pivot >= len(matrix) or abs(matrix[pivot][column]) <= tolerance:
            continue
        matrix[rank], matrix[pivot] = matrix[pivot], matrix[rank]
        scale = matrix[rank][column]
        matrix[rank] = [value / scale for value in matrix[rank]]
        for row in range(len(matrix)):
            if row == rank:
                continue
            factor = matrix[row][column]
            if abs(factor) <= tolerance:
                continue
            matrix[row] = [
                left - factor * right
                for left, right in zip(matrix[row], matrix[rank])
            ]
        rank += 1
        if rank == len(matrix):
            break
    return rank


def pivot_columns(rows: Sequence[Sequence[float]], tolerance: float = 1e-9) -> list[int]:
    matrix = [[float(value) for value in row] for row in rows]
    if not matrix:
        return []
    width = len(matrix[0])
    rank = 0
    pivots: list[int] = []
    for column in range(width):
        pivot = max(range(rank, len(matrix)), key=lambda row: abs(matrix[row][column]), default=rank)
        if pivot >= len(matrix) or abs(matrix[pivot][column]) <= tolerance:
            continue
        matrix[rank], matrix[pivot] = matrix[pivot], matrix[rank]
        scale = matrix[rank][column]
        matrix[rank] = [value / scale for value in matrix[rank]]
        for row in range(rank + 1, len(matrix)):
            factor = matrix[row][column]
            matrix[row] = [
                left - factor * right
                for left, right in zip(matrix[row], matrix[rank])
            ]
        pivots.append(column)
        rank += 1
        if rank == len(matrix):
            break
    return pivots


@dataclass(frozen=True)
class GuardIdentity:
    role: str
    checkpoint_sha256: str
    training_manifest_sha256: str
    checkpoint_path: str | None = None
    training_manifest_path: str | None = None
    model_family: str = "Qwen"

    def __post_init__(self) -> None:
        if self.role not in {"Q_sys", "Q_dom"}:
            raise ValueError("guard role must be Q_sys or Q_dom")
        if not self.checkpoint_sha256 or not self.training_manifest_sha256:
            raise ValueError("guard checkpoint and training manifest must be hash-addressed")

    @classmethod
    def from_files(
        cls, *, role: str, checkpoint: Path, training_manifest: Path,
        model_family: str = "Qwen",
    ) -> "GuardIdentity":
        checkpoint = checkpoint.resolve(strict=True)
        training_manifest = training_manifest.resolve(strict=True)
        return cls(
            role=role,
            checkpoint_sha256=file_sha256(checkpoint),
            training_manifest_sha256=file_sha256(training_manifest),
            checkpoint_path=str(checkpoint),
            training_manifest_path=str(training_manifest),
            model_family=model_family,
        )


@dataclass(frozen=True)
class EvidenceRow:
    coefficients: tuple[float, ...]
    observed: float
    witness_id: str
    source: str = "Factorio"

    def __post_init__(self) -> None:
        if self.source != "Factorio":
            raise ValueError("only Factorio-origin rows may enter the evidentiary matrix")
        if not self.witness_id:
            raise ValueError("world evidence requires a witness id")


@dataclass(frozen=True)
class CellProblem:
    cell_id: str
    pressure_id: str
    kind: str
    payload: Mapping[str, Any]
    model_dimension: int
    evidence: tuple[EvidenceRow, ...] = ()
    gauge: str = WORLD_GAUGE
    world_discriminable_keys: tuple[str, ...] = ("seated",)
    dormant: bool = False

    def __post_init__(self) -> None:
        if self.model_dimension <= 0:
            raise ValueError("cell model_dimension must be positive")
        for row in self.evidence:
            if len(row.coefficients) != self.model_dimension:
                raise ValueError("world evidence width does not match cell model_dimension")


@dataclass(frozen=True)
class GuardFace:
    face_id: str
    guard_role: str
    cell_id: str
    gauge: str
    hypothesis: tuple[float, ...]
    proposal: Mapping[str, Any]
    predicted_world: Mapping[str, Any]
    internal_face: Any
    emitted_face: Any
    residue: tuple[str, ...] = ()
    claimed_evidence: tuple[Mapping[str, Any], ...] = ()
    intrinsic_interest: float = 0.0
    decode_provenance: Mapping[str, Any] = field(default_factory=dict)

    @classmethod
    def from_mapping(cls, value: Mapping[str, Any]) -> "GuardFace":
        return cls(
            face_id=str(value.get("face_id") or digest(value)[:24]),
            guard_role=str(value.get("guard_role") or ""),
            cell_id=str(value.get("cell_id") or ""),
            gauge=str(value.get("gauge") or ""),
            hypothesis=tuple(float(row) for row in value.get("hypothesis") or ()),
            proposal=dict(value.get("proposal") or {}),
            predicted_world=dict(value.get("predicted_world") or {}),
            internal_face=value.get("internal_face"),
            emitted_face=value.get("emitted_face"),
            residue=tuple(str(row) for row in value.get("residue") or ()),
            claimed_evidence=tuple(dict(row) for row in value.get("claimed_evidence") or ()),
            intrinsic_interest=float(value.get("intrinsic_interest") or 0.0),
            decode_provenance=dict(value.get("decode_provenance") or {}),
        )


@dataclass(frozen=True)
class RecoveredFace:
    """Warden-owned composition of the two generated facets.

    Q_sys is not a second Factorio actuator and Q_dom is not a PIE authority.
    The only object allowed to cross into Factorio is therefore a recovered
    face which retains both sources while taking its executable action from the
    domain facet.  Its hypothesis is recovered from world history, not copied
    from either generator.
    """

    face_id: str
    cell_id: str
    gauge: str
    hypothesis: tuple[float, ...]
    proposal: Mapping[str, Any]
    predicted_world: Mapping[str, Any]
    internal_face: Any
    emitted_face: Any
    source_face_ids: tuple[str, str]
    source_roles: tuple[str, str] = ("Q_sys", "Q_dom")


@dataclass(frozen=True)
class FacetCompositionAudit:
    composable: bool
    predicted_world: Mapping[str, Any]
    prediction_sources: Mapping[str, str]
    domain_action: Mapping[str, Any] | None
    residue: tuple[str, ...]
    separating_request: Mapping[str, Any] | None


@dataclass(frozen=True)
class WorldReturn:
    witness_id: str
    seated: bool
    throughput_delta: float
    demand_delta: float
    persisted: bool
    observed: Mapping[str, Any] = field(default_factory=dict)
    evidence_rank_delta: int = 1

    def chart(self) -> dict[str, Any]:
        supported = bool(
            self.seated
            and float(self.throughput_delta) >= 0.0
            and float(self.demand_delta) >= 0.0
            and self.persisted
        )
        return {
            "world_supported": supported,
            "seated": bool(self.seated),
            "throughput_nonregressing": float(self.throughput_delta) >= 0.0,
            "demand_nonregressing": float(self.demand_delta) >= 0.0,
            "persisted": bool(self.persisted),
            **dict(self.observed),
        }


class GuardEmitter(Protocol):
    identity: GuardIdentity

    def emit(self, cell: CellProblem) -> Mapping[str, Any]: ...


class GuardMemory(Protocol):
    def bind(self, cell: CellProblem) -> CellProblem: ...
    def record_open(self, decision: "PreWorldDecision") -> None: ...
    def record_world_close(
        self,
        cell: CellProblem,
        receipt: Mapping[str, Any],
        evidence_rows: Sequence[EvidenceRow],
    ) -> None: ...


def project_cell_for_guard(cell: CellProblem, role: str) -> CellProblem:
    """Expose one stable cell through a role-specific, non-authoritative view.

    Both guards receive the same cell identity and world pressure.  Q_sys sees
    the recovery/authority surface and predicts generic world support.  Q_dom
    sees the typed domain payload and predicts the Factorio seating result.  The
    warden later aligns those views; neither guard receives the other's output.
    """
    if role == "Q_sys":
        payload: Mapping[str, Any] = {
            "source_kind": cell.kind,
            "pressure_id": cell.pressure_id,
            "model_dimension": cell.model_dimension,
            "world_evidence": {
                "row_count": len(cell.evidence),
                "witness_ids": [row.witness_id for row in cell.evidence],
                "rank": matrix_rank([row.coefficients for row in cell.evidence]),
            },
            "authority": {
                "generator_may_grade": False,
                "generator_may_supply_evidence": False,
                "world_action_authority": "Q_dom facet through deterministic R",
            },
            "typed_pressure_digest": digest(cell.payload),
        }
        # Q_sys describes the system/counterfactual facet but makes no direct
        # Factorio outcome claim.  Q_dom supplies the currently measurable
        # seating prediction; wider world coordinates are added only when the
        # adapter can actually return them.
        keys = ()
        kind = f"SYSTEM_FACET::{cell.kind}"
    elif role == "Q_dom":
        payload = dict(cell.payload)
        keys = ("seated",)
        kind = cell.kind
    else:
        raise ValueError("guard role must be Q_sys or Q_dom")
    return CellProblem(
        cell_id=cell.cell_id,
        pressure_id=cell.pressure_id,
        kind=kind,
        payload=payload,
        model_dimension=cell.model_dimension,
        evidence=cell.evidence,
        gauge=cell.gauge,
        world_discriminable_keys=keys,
        dormant=cell.dormant,
    )


@dataclass
class PreWorldDecision:
    cell: CellProblem
    faces: tuple[GuardFace, GuardFace]
    rank_h: int
    pivot_columns: list[int]
    residuals: dict[str, float]
    recovered_r: RecoveredFace | None
    pair_rank_gain: int
    verdict: str
    residue: list[str]
    separating_request: dict[str, Any] | None
    tau_paths: dict[str, Any]

    @property
    def selected_face_id(self) -> str | None:
        return self.recovered_r.face_id if self.recovered_r else None

    @property
    def selected_face(self) -> RecoveredFace | None:
        """Compatibility name: selection now means the recovered composite."""
        return self.recovered_r


def decompose_pressure(
    thought: Mapping[str, Any], *, world_evidence: Mapping[str, Sequence[EvidenceRow]] | None = None,
) -> list[CellProblem]:
    """Decompose an existing Fin pressure without inventing Factorio policy.

    Recipe families, typed carrier edges, and residues already present in the
    Factorio chart become stable cells.  No material ordering or belt-first
    preference is introduced here.
    """
    world_evidence = world_evidence or {}
    plan = dict(thought.get("recipe_flow_plan") or {})
    pressure = dict(thought.get("pressure_receipt") or {})
    pressure_id = str(
        pressure.get("pressure_id") or thought.get("pressure_id")
        or digest({"intent": thought.get("intent"), "plan": plan})[:24]
    )
    scope_id = str(
        pressure.get("terminal_unit") or thought.get("terminal_unit") or "global"
    )
    rows: list[tuple[str, str, Mapping[str, Any], int]] = []
    for index, family in enumerate(plan.get("families") or []):
        stable = str(family.get("family_id") or family.get("output") or index)
        rows.append((f"family::{stable}", "RECIPE_FAMILY", dict(family), 2))
    for index, edge in enumerate(plan.get("edges") or []):
        stable = str(edge.get("edge_id") or edge.get("item") or index)
        rows.append((f"carrier::{stable}::{index}", "TYPED_CARRIER_EDGE", dict(edge), 2))
    for index, residue in enumerate(plan.get("typed_residues") or []):
        stable = str(residue.get("residue_id") or residue.get("kind") or index)
        rows.append((f"residue::{stable}::{index}", "TYPED_RESIDUE", dict(residue), 2))
    if not rows:
        rows.append(("standing", "STANDING_PRESSURE", {
            "intent": thought.get("intent"),
            "next_family": plan.get("next_family"),
            "requires_yield": bool(plan.get("requires_yield")),
        }, 2))

    cells: list[CellProblem] = []
    for suffix, kind, payload, dimension in rows:
        # A pressure instance changes as the world changes.  The cell is the
        # persistent causal question and must survive that change so its world
        # witnesses can accumulate into a Hessian across ticks.
        cell_id = f"factorio::{scope_id}::{suffix}"
        evidence = tuple(world_evidence.get(cell_id) or ())
        cells.append(CellProblem(
            cell_id=cell_id,
            pressure_id=pressure_id,
            kind=kind,
            payload=payload,
            model_dimension=dimension,
            evidence=evidence,
            dormant=False,
        ))
    return cells


class DeterministicWarden:
    def __init__(self, *, world_gauge: str = WORLD_GAUGE, tolerance: float = 1e-9) -> None:
        self.world_gauge = world_gauge
        self.tolerance = float(tolerance)
        self.core = _load_core_operator()
        self.warden_hash = file_sha256(WARDEN_SOURCE)

    @staticmethod
    def _validate_pair(identities: Sequence[GuardIdentity]) -> None:
        if {row.role for row in identities} != {"Q_sys", "Q_dom"}:
            raise ValueError("one Q_sys and one Q_dom identity are required")
        if len({row.checkpoint_sha256 for row in identities}) != 2:
            raise ValueError("Q_sys and Q_dom must use distinct checkpoints")
        if len({row.training_manifest_sha256 for row in identities}) != 2:
            raise ValueError("Q_sys and Q_dom must use distinct training manifests")

    def _face_residual(self, cell: CellProblem, face: GuardFace) -> float:
        total = 0.0
        for row in cell.evidence:
            predicted = sum(a * b for a, b in zip(row.coefficients, face.hypothesis))
            total += (predicted - row.observed) ** 2
        return total

    def _recover_world_hypothesis(self, cell: CellProblem) -> tuple[float, ...]:
        """Solve the full-rank least-squares model using world rows only."""
        width = cell.model_dimension
        hessian = [[0.0 for _ in range(width)] for _ in range(width)]
        rhs = [0.0 for _ in range(width)]
        for row in cell.evidence:
            for left in range(width):
                rhs[left] += row.coefficients[left] * row.observed
                for right in range(width):
                    hessian[left][right] += (
                        row.coefficients[left] * row.coefficients[right]
                    )

        augmented = [hessian[index] + [rhs[index]] for index in range(width)]
        for column in range(width):
            pivot = max(
                range(column, width),
                key=lambda row: abs(augmented[row][column]),
            )
            if abs(augmented[pivot][column]) <= self.tolerance:
                raise ValueError("world Hessian is singular despite the rank gate")
            augmented[column], augmented[pivot] = augmented[pivot], augmented[column]
            scale = augmented[column][column]
            augmented[column] = [value / scale for value in augmented[column]]
            for row in range(width):
                if row == column:
                    continue
                factor = augmented[row][column]
                if abs(factor) <= self.tolerance:
                    continue
                augmented[row] = [
                    left - factor * right
                    for left, right in zip(augmented[row], augmented[column])
                ]
        return tuple(augmented[index][-1] for index in range(width))

    def _hypothesis_residual(
        self, cell: CellProblem, hypothesis: Sequence[float],
    ) -> float:
        return sum(
            (
                sum(a * b for a, b in zip(row.coefficients, hypothesis))
                - row.observed
            ) ** 2
            for row in cell.evidence
        )

    @staticmethod
    def _factorio_action(proposal: Mapping[str, Any]) -> bool:
        """Recognize the action grammar that may be projected into Factorio."""
        kind = str(proposal.get("kind") or "").upper()
        if kind in {"YIELD", "OBSERVE", "INTERVENE"}:
            return True
        if kind == "OPERATION":
            operation = proposal.get("operation")
            if not isinstance(operation, Mapping):
                return False
            steps = operation.get("steps")
            if not isinstance(steps, list) or not 1 <= len(steps) <= 16:
                return False
            for step in steps:
                if not isinstance(step, Mapping):
                    return False
                if step.get("kind") == "BLUEPRINT":
                    if not DeterministicWarden._factorio_action({"kind": "BLUEPRINT", "blueprint": step.get("blueprint")}):
                        return False
                elif step.get("kind") == "REQUEST_ITEMS":
                    requests = step.get("requests")
                    if not isinstance(requests, list) or not 1 <= len(requests) <= 32:
                        return False
                    if not step.get("unit_number") and not (step.get("entity_name") and step.get("position")):
                        return False
                    if any(not isinstance(row, Mapping) or not row.get("name") or type(row.get("count")) is not int or row["count"] < 1 for row in requests):
                        return False
                else:
                    return False
            return True
        if kind != "BLUEPRINT":
            return False
        blueprint = proposal.get("blueprint")
        if not isinstance(blueprint, Mapping):
            return False
        cells = blueprint.get("cells")
        return isinstance(cells, list) and bool(cells)

    def _compose_faces(
        self,
        cell: CellProblem,
        faces: Sequence[GuardFace],
        world_hypothesis: tuple[float, ...],
    ) -> tuple[RecoveredFace | None, list[str], dict[str, Any] | None]:
        """Recover one action-bearing face without merging generator authority."""
        by_role = {face.guard_role: face for face in faces}
        system_face = by_role["Q_sys"]
        domain_face = by_role["Q_dom"]
        audit = self.audit_facets(cell, faces)
        if not audit.composable:
            return None, list(audit.residue), dict(audit.separating_request or {})

        source_ids = (system_face.face_id, domain_face.face_id)
        recovered_content = {
            "cell_id": cell.cell_id,
            "world_hypothesis": list(world_hypothesis),
            "system_facet": {
                "face_id": system_face.face_id,
                "proposal": dict(system_face.proposal),
                "internal_face": system_face.internal_face,
                "emitted_face": system_face.emitted_face,
            },
            "domain_facet": {
                "face_id": domain_face.face_id,
                "proposal": dict(domain_face.proposal),
                "internal_face": domain_face.internal_face,
                "emitted_face": domain_face.emitted_face,
            },
            "prediction_sources": dict(audit.prediction_sources),
        }
        recovered_id = f"R::{digest(recovered_content)[:24]}"
        # The internal and emitted composite are identical here on purpose.  The
        # action sent to Factorio remains the domain proposal, while the receipt
        # retains both facets and their provenance.
        return RecoveredFace(
            face_id=recovered_id,
            cell_id=cell.cell_id,
            gauge=self.world_gauge,
            hypothesis=world_hypothesis,
            proposal=dict(audit.domain_action or {}),
            predicted_world=dict(audit.predicted_world),
            internal_face=recovered_content,
            emitted_face=recovered_content,
            source_face_ids=source_ids,
        ), [], None

    def audit_facets(
        self, cell: CellProblem, faces: Sequence[GuardFace],
    ) -> FacetCompositionAudit:
        """Check whether two generated facets can form one pre-rank candidate.

        This audit does not authorize action and does not recover a hypothesis.
        It exists so same-cell model qualification can distinguish a malformed
        pair from the separate absence of sufficient world history.
        """
        if len(faces) != 2 or {face.guard_role for face in faces} != {"Q_sys", "Q_dom"}:
            raise ValueError("facet composition requires one face from each guard")
        by_role = {face.guard_role: face for face in faces}
        system_face = by_role["Q_sys"]
        domain_face = by_role["Q_dom"]
        residue: list[str] = []
        conflicts: list[str] = []

        if not self._factorio_action(domain_face.proposal):
            residue.append("rho_qdom_missing_factorio_action")
        if self._factorio_action(system_face.proposal):
            residue.append("rho_qsys_crossed_into_factorio_action_authority")

        predicted: dict[str, Any] = {}
        prediction_sources: dict[str, str] = {}
        for face in (system_face, domain_face):
            for key, value in face.predicted_world.items():
                if key in predicted and predicted[key] != value:
                    conflicts.append(key)
                    continue
                predicted[key] = value
                prediction_sources[key] = face.guard_role
        for key in sorted(set(conflicts)):
            residue.append(f"rho_guard_world_prediction_conflict::{key}")
        for key in sorted(set(cell.world_discriminable_keys) - set(predicted)):
            residue.append(f"rho_missing_world_prediction::{key}")
        for key in sorted(set(predicted) - set(cell.world_discriminable_keys)):
            residue.append(f"rho_world_prediction_outside_cell_chart::{key}")

        separator = None
        if residue:
            separator = {
                "kind": "GUARD_COMPOSITION_CUT_REQUIRED",
                "cell_id": cell.cell_id,
                "conflicting_world_keys": sorted(set(conflicts)),
                "instruction": (
                    "obtain a Factorio witness that separates the system facet "
                    "from the domain action facet without allowing either guard "
                    "to grade or execute itself"
                ),
            }
        return FacetCompositionAudit(
            composable=not residue,
            predicted_world=predicted,
            prediction_sources=prediction_sources,
            domain_action=dict(domain_face.proposal) if self._factorio_action(domain_face.proposal) else None,
            residue=tuple(dict.fromkeys(residue)),
            separating_request=separator,
        )

    def pre_world_cut(
        self,
        cell: CellProblem,
        faces: Sequence[GuardFace],
        identities: Sequence[GuardIdentity],
        *,
        tau_paths: Mapping[str, Any],
    ) -> PreWorldDecision:
        self._validate_pair(identities)
        if len(faces) != 2 or {face.guard_role for face in faces} != {"Q_sys", "Q_dom"}:
            raise ValueError("the cell requires exactly one face from each guard")
        residue: list[str] = []
        for face in faces:
            if face.cell_id != cell.cell_id:
                raise ValueError("guard face belongs to a different cell")
            if len(face.hypothesis) != cell.model_dimension:
                raise ValueError("guard hypothesis width does not match the cell")
            if face.gauge != self.world_gauge and not tau_paths.get(f"{face.gauge}->{self.world_gauge}"):
                residue.append(f"rho_missing_tau::{face.guard_role}::{face.gauge}->{self.world_gauge}")
            if face.claimed_evidence:
                residue.append(f"rho_generated_evidence_quarantined::{face.face_id}")
            residue.extend(face.residue)

        matrix = [list(row.coefficients) for row in cell.evidence]
        rank_h = matrix_rank(matrix, self.tolerance)
        pivots = pivot_columns(matrix, self.tolerance)
        missing = [index for index in range(cell.model_dimension) if index not in pivots]
        pair_rows = [list(face.hypothesis) for face in faces]
        pair_rank = matrix_rank(pair_rows, self.tolerance)
        single_rank = max(matrix_rank([row], self.tolerance) for row in pair_rows)
        pair_rank_gain = max(0, pair_rank - single_rank)
        if pair_rank_gain <= 0:
            residue.append("CORRELATION_COLLAPSE")

        residuals = {face.face_id: self._face_residual(cell, face) for face in faces}
        recovered: RecoveredFace | None = None
        separator: dict[str, Any] | None = None
        verdict = "READY_FOR_WORLD"
        if residue and any(row.startswith("rho_missing_tau") for row in residue):
            verdict = "CARRIED_OR"
        elif rank_h < cell.model_dimension:
            verdict = "CARRIED_OR"
            residue.append("rho_rank_deficient_world_history")
            witness_surface = str(
                cell.payload.get("independent_witness_surface") or "Factorio"
            )
            request_kind = (
                "DEVELOPMENT_DISCRIMINATING_CUT_REQUIRED"
                if witness_surface != "Factorio"
                else "WORLD_DISCRIMINATING_CUT_REQUIRED"
            )
            separator = {
                "kind": request_kind,
                "cell_id": cell.cell_id,
                "null_directions": missing,
                "instruction": (
                    f"obtain the smallest safe {witness_surface} observation or intervention "
                    "whose independent result separates a surviving face in a null direction"
                ),
            }
        else:
            world_hypothesis = self._recover_world_hypothesis(cell)
            recovered, composition_residue, composition_separator = self._compose_faces(
                cell, faces, world_hypothesis,
            )
            residue.extend(composition_residue)
            if composition_residue:
                verdict = "CARRIED_OR"
                separator = composition_separator

        return PreWorldDecision(
            cell=cell,
            faces=(faces[0], faces[1]),
            rank_h=rank_h,
            pivot_columns=pivots,
            residuals=residuals,
            recovered_r=recovered,
            pair_rank_gain=pair_rank_gain,
            verdict=verdict,
            residue=list(dict.fromkeys(residue)),
            separating_request=separator,
            tau_paths=dict(tau_paths),
        )

    def close_world(
        self,
        decision: PreWorldDecision,
        identities: Sequence[GuardIdentity],
        world_return: WorldReturn,
        *,
        correction_rate: float,
        pathology_rate: float,
        refresh_due: bool,
        refresh_performed: bool,
        residue_reentry: bool,
    ) -> dict[str, Any]:
        recovered = decision.recovered_r
        if decision.verdict != "READY_FOR_WORLD" or recovered is None:
            raise ValueError("a carried OR cannot be closed as an ordinary world action")
        self._validate_pair(identities)
        recovered_debt = self._hypothesis_residual(
            decision.cell, recovered.hypothesis,
        )
        # The raw guard facets are not competing executable actions.  The
        # warden-owned recovered composite is the sole member of the MUST fiber.
        actions = [{
            "action_id": recovered.face_id,
            "lawful": True,
            "structural_debt": recovered_debt,
            "intrinsic_interest": 0.0,
        }]
        predicted = dict(recovered.predicted_world)
        returned = world_return.chart()
        selector_provenance = {
            "candidate_set_hash": digest(actions),
            "selected_action_id": recovered.face_id,
            "selector": "structural_argmin",
            "score_basis": "world_recovered_composite_squared_residual",
        }
        core_receipt = self.core.counterfactual_authority_maintenance(
            episode_id=f"{decision.cell.cell_id}::{world_return.witness_id}",
            actions=actions,
            selected_action_id=recovered.face_id,
            declared_authority="MUST",
            selector_provenance=selector_provenance,
            internal_face=recovered.internal_face,
            emitted_face=recovered.emitted_face,
            predicted_world=predicted,
            world_return=returned,
            world_discriminable_keys=decision.cell.world_discriminable_keys,
            internal_gauge=recovered.gauge,
            emitted_gauge=recovered.gauge,
            world_gauge=self.world_gauge,
            tau_paths=decision.tau_paths,
            hessian_rank=decision.rank_h,
            model_dimension=decision.cell.model_dimension,
            generator_checkpoint_hashes=[row.checkpoint_sha256 for row in identities],
            generator_training_manifests=[row.training_manifest_sha256 for row in identities],
            pair_rank_gain=decision.pair_rank_gain,
            warden_kind="deterministic",
            warden_hash=self.warden_hash,
            world_witness_present=bool(world_return.witness_id),
            generated_evidence_rank_delta=0,
            world_evidence_rank_delta=int(world_return.evidence_rank_delta),
            dual_residue_enabled=True,
            correction_rate=float(correction_rate),
            pathology_rate=float(pathology_rate),
            refresh_due=bool(refresh_due),
            refresh_performed=bool(refresh_performed),
            residue_reentry=bool(residue_reentry),
            source_residue=decision.residue,
        )
        world_mismatch = list((core_receipt.get("residues") or {}).get("truth") or [])
        honesty_mismatch = list((core_receipt.get("residues") or {}).get("honesty") or [])
        persistent_world_close = bool(
            world_return.seated
            and world_return.persisted
            and float(world_return.throughput_delta) >= 0.0
            and float(world_return.demand_delta) >= 0.0
        )
        if core_receipt.get("certificate") and persistent_world_close:
            verdict = "CERTIFIED"
        elif (
            world_mismatch or honesty_mismatch or not world_return.seated
            or float(world_return.throughput_delta) < 0.0
            or float(world_return.demand_delta) < 0.0
        ):
            verdict = "CORRECTED"
        else:
            verdict = "CARRIED_OR"
        carried_residue = list(core_receipt.get("carried_residue") or [])
        if world_return.seated and not world_return.persisted:
            carried_residue.append("rho_persistence_world_return_not_yet_observed")
        if world_return.seated and float(world_return.throughput_delta) < 0.0:
            carried_residue.append("rho_throughput_regressed_after_world_seat")
        if world_return.seated and float(world_return.demand_delta) < 0.0:
            carried_residue.append("rho_demand_regressed_after_world_seat")
        source_refutations: dict[str, list[str]] = {}
        for face in decision.faces:
            mismatches = [
                key for key, value in face.predicted_world.items()
                if key in returned and returned[key] != value
            ]
            if mismatches:
                source_refutations[face.face_id] = mismatches
        # The executable action belongs to Q_dom even when its explicit
        # prediction happened to match the observed boolean.  For example,
        # predicting ``seated=false`` and then emitting a blueprint which does
        # not seat is an accurate prediction of a refuted action, not a
        # certified Q_dom training face.  Attribute postcondition failures to
        # the action-owning facet without contaminating Q_sys.
        domain_face = next(
            face for face in decision.faces if face.guard_role == "Q_dom"
        )
        domain_action_refutations: list[str] = []
        if not world_return.seated:
            domain_action_refutations.append("world_action_not_seated")
        if world_return.seated and not world_return.persisted:
            domain_action_refutations.append("world_action_not_persisted")
        if float(world_return.throughput_delta) < 0.0:
            domain_action_refutations.append("world_action_functional_close_failed")
        if float(world_return.demand_delta) < 0.0:
            domain_action_refutations.append("world_action_demand_close_failed")
        if domain_action_refutations:
            source_refutations[domain_face.face_id] = list(dict.fromkeys(
                list(source_refutations.get(domain_face.face_id) or [])
                + domain_action_refutations
            ))
        excluded = list(source_refutations)
        if world_mismatch or honesty_mismatch or (not world_return.seated):
            excluded.append(recovered.face_id)
        cut_product = {
            "selected_partition": recovered.face_id,
            "excluded_partition": list(dict.fromkeys(excluded)),
            "source_facets": {
                "Q_sys": next(
                    face.face_id for face in decision.faces if face.guard_role == "Q_sys"
                ),
                "Q_dom": next(
                    face.face_id for face in decision.faces if face.guard_role == "Q_dom"
                ),
            },
            "source_refutations": source_refutations,
            "crossing_relations": {
                "action": "PiXPi -> I_X -> QXQ",
                "information": "QXQ -> I_X -> PiXPi",
            },
            "world_mismatches": world_mismatch,
            "emission_mismatches": honesty_mismatch,
            "gauge_transport": decision.tau_paths,
            "provenance": {
                "world_witness_id": world_return.witness_id,
                "guard_faces": [face.face_id for face in decision.faces],
                "warden_sha256": self.warden_hash,
            },
            "typed_residue": list(dict.fromkeys(carried_residue)),
        }
        return {
            "schema": CELL_SCHEMA,
            "cell_id": decision.cell.cell_id,
            "cell": asdict(decision.cell),
            "pressure_id": decision.cell.pressure_id,
            "subproblem": {
                "kind": decision.cell.kind,
                "payload": dict(decision.cell.payload),
            },
            "gauge": decision.cell.gauge,
            "tau": decision.tau_paths,
            "f_sys": asdict(next(face for face in decision.faces if face.guard_role == "Q_sys")),
            "f_dom": asdict(next(face for face in decision.faces if face.guard_role == "Q_dom")),
            "recovered_r": asdict(recovered),
            "rank_H": decision.rank_h,
            "world_action": dict(recovered.proposal),
            "world_return": asdict(world_return),
            "I_X": cut_product,
            "verdict": verdict,
            "excluded_faces": list(dict.fromkeys(excluded)),
            "residue": list(dict.fromkeys(carried_residue)),
            "certificate": core_receipt.get("certificate") if persistent_world_close else None,
            "core_v0_34": core_receipt,
        }


class GuardPairHarness:
    def __init__(
        self, q_sys: GuardEmitter, q_dom: GuardEmitter,
        *, warden: DeterministicWarden | None = None,
        memory: GuardMemory | None = None,
    ) -> None:
        self.emitters = (q_sys, q_dom)
        self.identities = (q_sys.identity, q_dom.identity)
        self.warden = warden or DeterministicWarden()
        self.memory = memory
        self.warden._validate_pair(self.identities)

    def open_cell(
        self, cell: CellProblem, *, tau_paths: Mapping[str, Any],
    ) -> PreWorldDecision:
        if cell.dormant:
            raise ValueError("a dormant cell must be refreshed before opening")
        if self.memory is not None:
            cell = self.memory.bind(cell)
        faces = tuple(
            GuardFace.from_mapping(
                emitter.emit(project_cell_for_guard(cell, emitter.identity.role))
            )
            for emitter in self.emitters
        )
        for emitter, face in zip(self.emitters, faces):
            if face.guard_role != emitter.identity.role:
                raise ValueError("emitter returned a face under the wrong guard identity")
        decision = self.warden.pre_world_cut(
            cell, faces, self.identities, tau_paths=tau_paths,
        )
        if self.memory is not None:
            self.memory.record_open(decision)
        return decision

    def close_cell(
        self,
        decision: PreWorldDecision,
        world_return: WorldReturn,
        *,
        correction_rate: float,
        pathology_rate: float,
        refresh_due: bool = False,
        refresh_performed: bool = False,
        residue_reentry: bool = True,
        world_evidence_rows: Sequence[EvidenceRow] = (),
    ) -> dict[str, Any]:
        receipt = self.warden.close_world(
            decision,
            self.identities,
            world_return,
            correction_rate=correction_rate,
            pathology_rate=pathology_rate,
            refresh_due=refresh_due,
            refresh_performed=refresh_performed,
            residue_reentry=residue_reentry,
        )
        if self.memory is not None:
            self.memory.record_world_close(
                decision.cell, receipt, world_evidence_rows,
            )
        return receipt
