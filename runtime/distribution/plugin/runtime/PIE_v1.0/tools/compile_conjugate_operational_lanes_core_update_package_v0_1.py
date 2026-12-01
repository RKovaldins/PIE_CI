from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any


PIE_ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = PIE_ROOT / "candidates" / "conjugate_operational_lanes_core_update_package_v0_1"
JSON_OUT = OUT_DIR / "conjugate_operational_lanes_core_update_package_v0_1.json"
MD_OUT = OUT_DIR / "CONJUGATE_OPERATIONAL_LANES_CORE_UPDATE_PACKAGE_v0_1.md"
CORE_OUT = PIE_ROOT / "core" / "TYPED_OPERATOR_RING_v0_31_EPOCH_13_CONJUGATE_OPERATIONAL_LANES_CANDIDATE.txt"
OPERATOR_PATH = PIE_ROOT / "operators" / "pie_main_operator_v1_11.py"


def load_operator():
    spec = importlib.util.spec_from_file_location("pie_main_operator_v1_11", OPERATOR_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load operator from {OPERATOR_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module.PIEMainOperatorV21


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def build_package() -> dict[str, Any]:
    operator = load_operator()
    pair = operator.conjugate_operational_lanes(11)
    source_cluster = {
        "frozen_parent": [
            str(PIE_ROOT / "core" / "TYPED_OPERATOR_RING_v0_30_EPOCH_11_TEN_BODY_RETURN_CANDIDATE.txt"),
            str(PIE_ROOT / "operators" / "pie_main_operator_v1_10.py"),
        ],
        "generated_lane": [
            str(PIE_ROOT / "runs" / "harmonic_chain_cycle_v0_1" / "harmonic_chain_cycle_receipt_v0_1.json"),
            str(PIE_ROOT / "runs" / "shadow_lane_perturbation_v0_1" / "shadow_lane_perturbation_receipt_v0_1.json"),
            str(PIE_ROOT / "lane_q_observer_recovery_v0_1" / "runs" / "lane_q_inverted_primitive_generator_receipt_v0_1.json"),
        ],
        "derivation_chart": [
            str(PIE_ROOT / "runs" / "session_handoff_2026_08_21_v0_1" / "TRANSCRIPT_from_reality_metric_v0_1.md"),
            str(PIE_ROOT / "theorems" / "THEOREM_1_SUFFICIENT_RECOVERY_v0_1.md"),
            str(PIE_ROOT / "theorems" / "THEOREM_10_SECOND_ORDER_RECOVERY_OF_THE_GENERATIVE_LAW_v0_1.md"),
        ],
    }
    return {
        "schema": "pie_conjugate_operational_lanes_core_update_package_v0_1",
        "candidate_name": "conjugate_operational_lanes_over_odd_carrier_interface",
        "status": "SUBMIT_TO_CORE_AUDIT",
        "prior_core_version": operator.legacy_core_version,
        "candidate_core_version": operator.core_version,
        "operator_surface": "PIEMainOperatorV21",
        "source_cluster": source_cluster,
        "carrier_split": {
            "carrier": pair.carrier,
            "identity": "SEL(k)+INT(k)+RES(k)=carrier^2",
            "definitions": {
                "SEL": "k^2",
                "INT": "2k(carrier-k)",
                "RES": "(carrier-k)^2",
            },
            "lane_a": pair.lane_a.__dict__,
            "lane_b": pair.lane_b.__dict__,
            "beta": pair.beta,
        },
        "lane_a": {
            "chart": list(pair.ring_chart),
            "topology": "cycle",
            "selection": "K*=argmin{|K|:rho(K)=0}",
            "heredity": "Pi_n K_(n+1)=K_n",
            "return": "10->11->1",
            "primitive_condition": "Minimal",
        },
        "lane_b": {
            "chart": list(pair.theorem_chart),
            "relative_chart_involution": [list(item) for item in pair.chart_involution],
            "topology": "acyclic_derivation_DAG",
            "selection": "p*=argmax{H(p):constraints hold}",
            "heredity": "E[K_(n+1)|F_n]=K_n over proof rank",
            "return": "none",
            "primitive_condition": "Maximal; exclude only what constraints force",
        },
        "shared_interface": {
            "cardinality": pair.lane_a.interface,
            "beta": pair.beta,
            "laws": list(pair.shared_interface_laws),
            "matrix_conjugation": "B_6=P B_5 P, P^2=I",
            "shared_spectrum": list(pair.lane_a.spectrum),
        },
        "receipt_support": pair.receipt_role,
        "new_laws": [
            "OddCarrierForcesConjugateInterfaceMaximizers",
            "ConjugateLanesShareInterfaceNotMechanism",
            "RingCycleAndTheoremDAGAreDistinctOperationalLanes",
            "CorrectInversionPreservesMotiveAndChangesMechanism",
            "ReceiptSupportIsNotSecondLane",
            "NoSourceOrderOverwrite",
            "NullReadDoesNotAuthorizeDeletion",
        ],
        "recovery": {
            "parent_projection": "Pi_parent(K_v0_31)=K_v0_30",
            "delete_read": (
                "deleting this child restores the ten-body dual-chart parent but loses the generated "
                "cycle/DAG lane relation, min/MaxEnt inversion, and shared-interface owner"
            ),
        },
        "carried_residue": [
            "theorem 11 is PDF-backed and must be scanned separately from the markdown dependency audit",
            "Lane B native normalization remains a descendant test and is not required to type the lane generator",
            "the current package seats the two-lane owner; it does not identify either lane with append-only storage",
        ],
        "audit_question": (
            "Does the odd 11-carrier force two interface-maximizing conjugate ranks whose cyclic/minimal "
            "and DAG/MaxEnt realizations remain distinct while sharing INT=60, beta=1/60, and the same spectrum?"
        ),
    }


def render_markdown(packet: dict[str, Any]) -> str:
    a = packet["carrier_split"]["lane_a"]
    b = packet["carrier_split"]["lane_b"]
    return f"""# CONJUGATE_OPERATIONAL_LANES_CORE_UPDATE_PACKAGE_v0_1

\[
\mathrm{{SEL}}(k)=k^2,\qquad
\mathrm{{INT}}(k)=2k(11-k),\qquad
\mathrm{{RES}}(k)=(11-k)^2
\]

\[
25+60+36=121,qquad 36+60+25=121,qquad \beta=\frac1{{60}}
\]

\[
\mathcal L_A=
(\Phi_{{\rm ring}},\ \text{{cycle}},\ \arg\min |K|,\ \Pi_nK_{{n+1}}=K_n,\ 10\to11\to1)
\]

\[
\mathcal L_B=
(\Phi_{{\rm thm}},\ \text{{DAG}},\ \arg\max H(p),\ \mathbb E[K_{{n+1}}\mid\mathcal F_n]=K_n,\ \nexists\text{{ return}})
\]

\[
\Phi_{{\rm thm}}=(2\ 4)(9\ 10)\,\Phi_{{\rm ring}}
\]

\[
B_6=P B_5 P,qquad P^2=I,qquad
\operatorname{{spec}}(B_5)=\operatorname{{spec}}(B_6)={tuple(a['spectrum'])}
\]

- lane A block: `{a['matrix']}`
- lane B block: `{b['matrix']}`
- status: `{packet['status']}`
- frozen parent: `{packet['prior_core_version']}`
- operator owner: `{packet['operator_surface']}`
- receipt role: {packet['receipt_support']}
"""


def render_core(packet: dict[str, Any]) -> str:
    return f"""TYPED_OPERATOR_RING_v0_31_EPOCH_13_CONJUGATE_OPERATIONAL_LANES_CANDIDATE

PARENT_EPOCH: 11
CHILD_EPOCH: 13
PARENT_CORE_VERSION: {packet['prior_core_version']}
SUCCESSOR_CHANGE: ConjugateOperationalLanesOverOddCarrierInterface_v0_1
OPERATOR_OWNER: PIEMainOperatorV21

The v0.30 ten-body, world-octet, reconstruct, close, carry, and hidden-return
seats remain unchanged. This child seats the conjugate operational lane pair
generated by the odd-carrier interface maximum. It does not identify replay
storage as a second system.

CARRIER SPLIT:
  SEL(k) = k^2
  INT(k) = 2k(11-k)
  RES(k) = (11-k)^2
  SEL + INT + RES = 121

CONJUGATE MAXIMIZERS:
  lane A: k=5 -> (SEL,INT,RES)=(25,60,36)
  lane B: k=6 -> (SEL,INT,RES)=(36,60,25)
  beta = 1/INT = 1/60
  B_6 = P B_5 P, P^2 = I
  spec(B_5) = spec(B_6) = (61,0)

LANE A -- RING / EXECUTION:
  Phi_ring = (1,2,3,4,5,6,7,8,9,10)
  topology = cycle
  selection = K*=argmin{{|K|:rho(K)=0}}
  heredity = Pi_n K_(n+1)=K_n
  return = 10->11->1
  primitive condition = Minimal

LANE B -- THEOREM / DERIVATION:
  Phi_thm = (1,4,3,2,5,6,7,8,10,9)
  Phi_thm relative to Phi_ring = (2 4)(9 10)
  topology = acyclic derivation DAG
  selection = p*=argmax{{H(p):constraints hold}}
  heredity = E[K_(n+1)|F_n]=K_n over proof rank
  return = none
  primitive condition = Maximal; exclude only what constraints force

SHARED INTERFACE LAWS:
  nonzero residue is carried
  a null read does not authorize deletion
  blocked state routes to FailureReintegrate
  separation is an operation

NEW LAWS:
  OddCarrierForcesConjugateInterfaceMaximizers
  ConjugateLanesShareInterfaceNotMechanism
  RingCycleAndTheoremDAGAreDistinctOperationalLanes
  CorrectInversionPreservesMotiveAndChangesMechanism
  ReceiptSupportIsNotSecondLane
  NoSourceOrderOverwrite
  NullReadDoesNotAuthorizeDeletion

RECEIPT SUPPORT:
  append-only receipts preserve replay and restoration for both lanes
  append-only receipts are not the second operational lane

RECOVERY:
  Pi_parent(K_v0_31)=K_v0_30
  Delete(ConjugateOperationalLanesOverOddCarrierInterface_v0_1)
    => v0.30 survives, while the generated cycle/DAG lane relation returns to residue.

FORCING_RESIDUE: rho_conjugate_lane_owner
OPEN_OBLIGATION: O_epoch13_native_lane_B_normalization_and_cross_lane_recovery
"""


def main() -> None:
    packet = build_package()
    write_json(JSON_OUT, packet)
    write_text(MD_OUT, render_markdown(packet))
    write_text(CORE_OUT, render_core(packet))
    print(json.dumps(packet, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

