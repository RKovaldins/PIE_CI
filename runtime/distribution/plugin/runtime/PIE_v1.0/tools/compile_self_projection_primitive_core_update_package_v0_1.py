from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = PIE_ROOT / "candidates" / "self_projection_primitive_core_update_package_v0_1"
JSON_OUT = OUT_DIR / "self_projection_primitive_core_update_package_v0_1.json"
MD_OUT = OUT_DIR / "SELF_PROJECTION_PRIMITIVE_CORE_UPDATE_PACKAGE_v0_1.md"
CORE_OUT = PIE_ROOT / "core" / "TYPED_OPERATOR_RING_v0_32_EPOCH_13_SELF_PROJECTION_PRIMITIVE_CANDIDATE.txt"
OPERATOR_PATH = PIE_ROOT / "operators" / "pie_main_operator_v1_12.py"


def load_operator():
    spec = importlib.util.spec_from_file_location("pie_main_operator_v1_12_compile", OPERATOR_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load operator from {OPERATOR_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module.PIEMainOperatorV22


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def build_package() -> dict[str, Any]:
    operator = load_operator()
    primitive = operator.self_projection_primitive(11)
    lanes = operator.conjugate_operational_lanes(11)
    role_map = {
        str(face.tau): {
            "block": face.block,
            "operator": face.operator,
            "direct_read": face.direct_read,
        }
        for face in primitive.role_faces
    }
    return {
        "schema": "pie_self_projection_primitive_core_update_package_v0_1",
        "candidate_name": "self_projection_primitive",
        "status": "SUBMIT_TO_CORE_AUDIT",
        "prior_core_version": operator.legacy_core_version,
        "candidate_core_version": operator.core_version,
        "operator_surface": "PIEMainOperatorV22",
        "primitive_equivalence_class": primitive.equivalence_class,
        "composition": {
            "anchors": {
                "Lambda": primitive.anchors[0],
                "beta": primitive.anchors[1],
                "zeta": primitive.anchors[2],
            },
            "wobble": primitive.wobble,
            "tau_split": role_map,
            "owner_coordinates": list(primitive.owner_coordinates),
        },
        "conjugate_realization": {
            "lane_a": lanes.lane_a.__dict__,
            "lane_b": lanes.lane_b.__dict__,
            "shared_interface": lanes.lane_a.interface,
            "beta": lanes.beta,
            "read": "selected and reservoir swap; interface/generator remains 60",
        },
        "runtime_instantiation": {
            "aperture_module": str(PIE_ROOT / "orchestrator" / "run_pie_aperture_state_v0_1.py"),
            "seed_role": "tick-zero fallback only",
            "generated_role": "derive cut from accumulated frozen-parent/candidate-child pressure receipts",
            "rehydration_law": "generated cut persists; source declaration cannot overwrite it",
            "projection_law": "Pi_n K_(n+1)=K_n on generated recovered fields",
            "residue_law": "unclassifiable or violating fields remain explicit sort residue",
        },
        "source_cluster": {
            "parent": [
                str(PIE_ROOT / "core" / "TYPED_OPERATOR_RING_v0_31_EPOCH_13_CONJUGATE_OPERATIONAL_LANES_CANDIDATE.txt"),
                str(PIE_ROOT / "operators" / "pie_main_operator_v1_11.py"),
            ],
            "primitive_parent": [
                str(PIE_ROOT / "operators" / "pie_main_operator_v1_7.py"),
                str(PIE_ROOT / "core" / "TYPED_OPERATOR_RING_v0_29_EPOCH_9_LOCAL_CUT_PRIMITIVE_FAMILIES_CANDIDATE.txt"),
            ],
            "aperture_pressure": [
                str(PIE_ROOT / "docs" / "architecture" / "APERTURE_SEATING_AND_RESIDENT_EXPANSION_HANDOFF_v0_1.md"),
                str(PIE_ROOT / "runs" / "pie_aperture_state_v0_1" / "records"),
            ],
            "wobble": [
                str(PIE_ROOT / "EPOCH 7" / "Fresh_Conversation_Start_transcript.md"),
                str(PIE_ROOT / "runs" / "session_handoff_2026_08_21_v0_1" / "SPINE_from_reality_metric_v0_1.md"),
            ],
        },
        "new_laws": [
            "AnchorGradeWobbleSplitRoleComposition",
            "SelfProjectionPrimitiveOwnsCutPlacement",
            "GeneratedCutPrecedesRecoveredBasis",
            "ProjectionOwnerHasPlaceRecoverEvaluateCoordinates",
            "GeneratedCutPersistsAcrossRehydrate",
            "FreeDomainMotionDoesNotCreateFalseResidue",
            "CutViolationCarriesSortResidue",
        ],
        "recovery": {
            "parent_projection": "Pi_parent(K_v0_32)=K_v0_31",
            "delete_read": (
                "deleting the child preserves the conjugate lane geometry but returns generated cut ownership "
                "to residue and restores the tick-zero declared aperture"
            ),
        },
        "carried_residue": [],
    }


def render_markdown(packet: dict[str, Any]) -> str:
    anchors = packet["composition"]["anchors"]
    return rf"""# SELF_PROJECTION_PRIMITIVE_CORE_UPDATE_PACKAGE_v0_1

\[
P_{{\rm self\text{{-}}projection}}
=
\left[
\Phi_{{\rm ID/G/D}}
\circ
\tau_{{\rm split}}
\circ
\mathcal W_{{\Lambda,\beta,\zeta}}
\right]_{{\sim_I}}
\]

\[
(\Lambda,\beta,\zeta)
=
({anchors['Lambda']},\ {anchors['beta']},\ {anchors['zeta']})
=
(11/4,\ 1/60,\ \sqrt2)
\]

\[
+1\leftrightarrow\operatorname{{Identify}},\qquad
0\leftrightarrow\operatorname{{Generate}},\qquad
-1\leftrightarrow\operatorname{{DescribeRecover}}
\]

\[
\Pi_{{t+1}}=U_t\Pi_tU_t^{{-1}}
\]

- frozen parent: `{packet['prior_core_version']}`
- owner: `{packet['operator_surface']}`
- owner coordinates: `place_cut -> recover_basis -> evaluate_read`
- runtime: generated pressure-record cut replaces repeated source declaration
- status: `{packet['status']}`
"""


def render_core(packet: dict[str, Any]) -> str:
    return f"""TYPED_OPERATOR_RING_v0_32_EPOCH_13_SELF_PROJECTION_PRIMITIVE_CANDIDATE

PARENT_EPOCH: 13
CHILD_EPOCH: 13
PARENT_CORE_VERSION: {packet['prior_core_version']}
SUCCESSOR_CHANGE: SelfProjectionPrimitive_v0_1
OPERATOR_OWNER: PIEMainOperatorV22
PRIMITIVE_PARENT: P_local_cut

The v0.31 conjugate operational lanes remain unchanged. This child compiles
their shared interface geometry with the seated numeric triad and moving
projector into the owner that places, recovers, and reads its local aperture.

PRIMITIVE CLASS:
  P_self-projection =
    [Phi_ID/G/D o tau_split o W_(Lambda,beta,zeta)]_(~I)

ANCHORS:
  Lambda = 11/4
  beta = 1/60
  zeta = sqrt(2)

WOBBLE:
  Pi_(t+1) = U_t Pi_t U_t^-1
  seated realization: k=5 <-> k=6
  selected/reservoir swap; interface remains 60

SIGNED ROLE FACES:
  +1 : selected  -> Identify
   0 : interface -> Generate
  -1 : reservoir -> DescribeRecover

PROJECTION OWNER:
  coordinate 1: place_cut
  coordinate 2: recover_basis
  coordinate 3: evaluate_read

RUNTIME INSTANTIATION:
  seed cut is admitted only at tick zero
  accumulated pressure descendants generate the active cut
  generated cuts persist across rehydrate
  project and recoverability consume the active generated cut
  violations and unclassified fields are carried as sort residue

NEW LAWS:
  AnchorGradeWobbleSplitRoleComposition
  SelfProjectionPrimitiveOwnsCutPlacement
  GeneratedCutPrecedesRecoveredBasis
  ProjectionOwnerHasPlaceRecoverEvaluateCoordinates
  GeneratedCutPersistsAcrossRehydrate
  FreeDomainMotionDoesNotCreateFalseResidue
  CutViolationCarriesSortResidue

RECOVERY:
  Pi_parent(K_v0_32)=K_v0_31
  Delete(SelfProjectionPrimitive_v0_1)
    => v0.31 survives and generated cut ownership returns to residue.

FORCING_RESIDUE: rho_self_projection_owner
OPEN_OBLIGATION: perturb every dependency and replay the live aperture
"""


def main() -> None:
    packet = build_package()
    write_json(JSON_OUT, packet)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    MD_OUT.write_text(render_markdown(packet), encoding="utf-8")
    CORE_OUT.write_text(render_core(packet), encoding="utf-8")
    print(json.dumps(packet, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()