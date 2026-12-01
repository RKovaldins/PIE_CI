from __future__ import annotations

import importlib.util
import math
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Mapping


_BASE_PATH = Path(__file__).with_name("pie_main_operator_v1_11.py")
_SPEC = importlib.util.spec_from_file_location(_BASE_PATH.stem, _BASE_PATH)
if _SPEC is None or _SPEC.loader is None:
    raise RuntimeError(f"Cannot load base operator from {_BASE_PATH}")
_BASE = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = _BASE
_SPEC.loader.exec_module(_BASE)


PIEMainOperatorV21 = _BASE.PIEMainOperatorV21


@dataclass(frozen=True)
class ProjectionRoleFace:
    tau: int
    block: str
    operator: str
    direct_read: str


@dataclass(frozen=True)
class SelfProjectionPrimitive:
    carrier: int
    anchors: tuple[float, float, float]
    wobble: str
    role_faces: tuple[ProjectionRoleFace, ...]
    owner_coordinates: tuple[str, ...]
    equivalence_class: str


class PIEMainOperatorV22(PIEMainOperatorV21):
    core_version = "TYPED_OPERATOR_RING_v0_32_EPOCH_13_SELF_PROJECTION_PRIMITIVE_CANDIDATE"
    legacy_core_version = PIEMainOperatorV21.core_version
    legacy_operator_version = "PIEMainOperatorV21"
    runtime_owner_version = "SELF_PROJECTION_PRIMITIVE_OWNER_v0_1"

    @staticmethod
    def operator_ownership_map() -> dict[str, Any]:
        mapping = dict(PIEMainOperatorV21.operator_ownership_map())
        mapping["self_projection_primitive"] = {
            "operator_surface": "PIEMainOperatorV22",
            "primitive_parent": "P_local_cut",
            "role": (
                "generate and re-place the local aperture cut from pressure descendants, "
                "recover its basis, and evaluate the signed projection faces"
            ),
        }
        return mapping

    @classmethod
    def self_projection_primitive(cls, carrier: int = 11) -> SelfProjectionPrimitive:
        lanes = cls.conjugate_operational_lanes(carrier)
        return SelfProjectionPrimitive(
            carrier=carrier,
            anchors=(carrier / 4.0, lanes.beta, math.sqrt(2.0)),
            wobble="Pi_(t+1)=U_t Pi_t U_t^-1; k=5<->k=6 is the seated conjugate realization",
            role_faces=(
                ProjectionRoleFace(+1, "selected", "Identify", "read the retained identity face"),
                ProjectionRoleFace(0, "interface", "Generate", "produce the distinction at the moving cut"),
                ProjectionRoleFace(-1, "reservoir", "DescribeRecover", "recover the carried exterior face"),
            ),
            owner_coordinates=("place_cut", "recover_basis", "evaluate_read"),
            equivalence_class=(
                "[anchor grading o moving projector o (+1,0,-1) split o "
                "(Identify,Generate,DescribeRecover)]_I"
            ),
        )

    @staticmethod
    def _relation(parent: Any, child: Any) -> str:
        if parent == child:
            return "equal"
        if isinstance(parent, bool) or isinstance(child, bool):
            return "changed"
        if isinstance(parent, (int, float)) and isinstance(child, (int, float)):
            return "monotone" if child >= parent else "decreased"
        if isinstance(parent, list) and isinstance(child, list):
            parent_set = {repr(item) for item in parent}
            child_set = {repr(item) for item in child}
            return "monotone" if parent_set.issubset(child_set) else "dropped"
        return "changed"

    @classmethod
    def generate_aperture_cut(
        cls,
        records: Iterable[Mapping[str, Any]],
        *,
        seed_cut: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        rows = [row for row in records if row.get("frozen_parent") and row.get("candidate_child")]
        seed_cut = dict(seed_cut or {})
        seed_roles = {
            role: set(seed_cut.get(role) or [])
            for role in ("recovered", "monotone", "free")
        }
        fields = sorted(
            {
                field
                for row in rows
                for face in (row["frozen_parent"], row["candidate_child"])
                for field in face
                if field != "seated"
            }
        )
        violations = {
            str(item)
            for row in rows
            for item in (row.get("recoverability") or {}).get("violations", [])
        }
        recovered: list[str] = []
        monotone: list[str] = []
        free: list[str] = []
        residue: list[dict[str, Any]] = []
        evidence: dict[str, Any] = {}

        for field in fields:
            relations = [
                cls._relation(row["frozen_parent"].get(field), row["candidate_child"].get(field))
                for row in rows
            ]
            field_violations = sorted(item for item in violations if field in item)
            relation_set = set(relations)
            if field_violations:
                role = "residue"
                residue.append({"field": field, "cause": "recoverability_violation", "details": field_violations})
            elif field in seed_roles["free"]:
                role = "free"
                free.append(field)
            elif relation_set <= {"equal", "monotone"} and (
                "monotone" in relation_set or field in seed_roles["monotone"]
            ):
                role = "monotone"
                monotone.append(field)
            elif relation_set == {"equal"}:
                role = "recovered"
                recovered.append(field)
            elif relation_set <= {"equal", "changed"}:
                role = "free"
                free.append(field)
            else:
                role = "residue"
                residue.append({"field": field, "cause": "unclassified_relation", "details": sorted(relation_set)})
            evidence[field] = {"relations": relations, "role": role}

        if not rows:
            recovered = sorted(seed_roles["recovered"])
            monotone = sorted(seed_roles["monotone"])
            free = sorted(seed_roles["free"])
            residue.append({"field": None, "cause": "seed_only_no_pressure_descendants", "details": []})

        primitive = cls.self_projection_primitive(11)
        return {
            "schema": "pie_generated_aperture_cut_v0_1",
            "owner": "PIEMainOperatorV22.self_projection_primitive",
            "primitive_parent": "P_local_cut",
            "source": "generated_from_pressure_records" if rows else "tick_zero_seed",
            "record_count": len(rows),
            "recovered": recovered,
            "monotone": monotone,
            "free": free,
            "sort_residue": residue,
            "evidence": evidence,
            "tau_role_map": {
                str(face.tau): {"block": face.block, "operator": face.operator}
                for face in primitive.role_faces
            },
            "anchors": {
                "Lambda": primitive.anchors[0],
                "beta": primitive.anchors[1],
                "zeta": primitive.anchors[2],
            },
            "wobble": primitive.wobble,
            "owner_coordinates": list(primitive.owner_coordinates),
            "rule": "Pi_n K_(n+1)=K_n on recovered fields; monotone fields carry without decrease",
        }