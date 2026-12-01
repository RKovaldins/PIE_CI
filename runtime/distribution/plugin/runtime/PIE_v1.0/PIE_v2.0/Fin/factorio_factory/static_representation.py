from __future__ import annotations

"""Static recovery map for one represented dual-Qwen output.

Unlike ``guard_array.pre_world_cut``, this map does not calculate a changing
history rank. It realizes the already-fixed authority/gauge decomposition of
``A0`` and preserves both generated facets in one action-bearing record.
"""

from dataclasses import asdict, dataclass
from typing import Any, Mapping, Sequence

from .guard_array import CellProblem, GuardFace, canonical, digest
from .static_operator_algebra import WORLD_GAUGE, fixed_algebra


@dataclass(frozen=True)
class StaticRecoveredOutput:
    face_id: str
    cell_id: str
    gauge: str
    proposal: Mapping[str, Any]
    predicted_world: Mapping[str, Any]
    source_face_ids: tuple[str, str]
    source_faces: Mapping[str, Mapping[str, Any]]
    source_residue: tuple[str, ...]
    algebra_sha256: str


def _factorio_action(proposal: Mapping[str, Any]) -> bool:
    kind = str(proposal.get("kind") or "").upper()
    if kind in {"YIELD", "OBSERVE", "INTERVENE"}:
        return True
    blueprint = proposal.get("blueprint")
    return bool(
        kind == "BLUEPRINT"
        and isinstance(blueprint, Mapping)
        and isinstance(blueprint.get("cells"), list)
        and blueprint["cells"]
    )


def recover_static_output(
    cell: CellProblem,
    faces: Sequence[GuardFace],
    *,
    tau_paths: Mapping[str, Any],
) -> StaticRecoveredOutput:
    """Realize fixed ``A0`` without learning/recomputing its discrete objects."""
    if len(faces) != 2 or {face.guard_role for face in faces} != {"Q_sys", "Q_dom"}:
        raise ValueError("static recovery requires one Q_sys and one Q_dom facet")
    by_role = {face.guard_role: face for face in faces}
    system = by_role["Q_sys"]
    domain = by_role["Q_dom"]
    for face in faces:
        if face.cell_id != cell.cell_id:
            raise ValueError("facet belongs to a different represented cell")
        if face.gauge != WORLD_GAUGE and not tau_paths.get(f"{face.gauge}->{WORLD_GAUGE}"):
            raise ValueError(f"missing fixed tau route {face.gauge}->{WORLD_GAUGE}")
    if _factorio_action(system.proposal):
        raise ValueError("Q_sys crossed into Factorio action authority")
    if not _factorio_action(domain.proposal):
        raise ValueError("Q_dom supplied no Factorio action")
    if set(system.predicted_world) - set(cell.world_discriminable_keys):
        raise ValueError("Q_sys predicted outside S_W")
    if set(domain.predicted_world) - set(cell.world_discriminable_keys):
        raise ValueError("Q_dom predicted outside S_W")
    predicted = dict(system.predicted_world)
    for key, value in domain.predicted_world.items():
        if key in predicted and canonical(predicted[key]) != canonical(value):
            raise ValueError(f"generated facets disagree on world coordinate {key}")
        predicted[key] = value
    missing = set(cell.world_discriminable_keys) - set(predicted)
    if missing:
        raise ValueError(f"represented output omitted world coordinates: {sorted(missing)}")

    algebra = fixed_algebra()
    source_faces = {"Q_sys": asdict(system), "Q_dom": asdict(domain)}
    body = {
        "algebra_sha256": algebra.sha256,
        "cell_id": cell.cell_id,
        "source_faces": source_faces,
        "proposal": dict(domain.proposal),
        "predicted_world": predicted,
    }
    return StaticRecoveredOutput(
        face_id=f"R_A0::{digest(body)[:24]}",
        cell_id=cell.cell_id,
        gauge=WORLD_GAUGE,
        proposal=dict(domain.proposal),
        predicted_world=predicted,
        source_face_ids=(system.face_id, domain.face_id),
        source_faces=source_faces,
        source_residue=tuple(dict.fromkeys((*system.residue, *domain.residue))),
        algebra_sha256=algebra.sha256,
    )
