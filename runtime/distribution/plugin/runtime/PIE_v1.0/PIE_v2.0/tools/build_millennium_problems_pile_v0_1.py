from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]  # PIE_v2.0
PILE_ID = "millennium_problems_v0_1"
PILE_DIR = ROOT / "piles" / PILE_ID

EXECUTION_ORDER = [
    "intake", "admit", "attach", "intersect", "classify_fiber",
    "recover_minimal_basis", "compile", "execute", "bind", "perturb", "carry",
]


def dump(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def write(path: Path, value: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value.rstrip() + "\n", encoding="utf-8")


def resident(rid, label, pressure, relation, scope, independence_family, aptitudo, valentia, obligations, claim_class):
    return {
        "id": rid, "label": label, "pressure": pressure, "relation": relation,
        "scope": scope, "independence_family": independence_family, "source_ids": [],
        "aptitudo": aptitudo, "valentia": valentia, "obligations": obligations,
        "claim_class": claim_class, "admission": "ADMITTED_AS_CONSTRUCTION_PRESSURE",
    }


def constituent(cid, label, reference, source_contribution, pie_inference, user_cross_connection,
                attribution_boundary, maps_to_residents, maps_to_hyperedges, provenance_class):
    return {
        "id": cid, "label": label, "reference": reference,
        "source_contribution": source_contribution, "pie_inference": pie_inference,
        "user_cross_connection": user_cross_connection, "attribution_boundary": attribution_boundary,
        "maps_to_residents": maps_to_residents, "maps_to_hyperedges": maps_to_hyperedges,
        "provenance_class": provenance_class, "intake_status": "RECORDED_NOT_COMPILED_DIRECTLY",
    }


def main() -> int:
    residents = [
        resident("K_riemann", "Riemann Hypothesis",
                 "Every nontrivial zero of zeta(s)=prod_p (1-p^-s)^-1 has Re(s)=1/2; xi(s)=xi(1-s).",
                 "SELF_ADJOINT_L_FUNCTION_ZEROS", "analytic number theory", "L_function_family",
                 ["zeta", "critical_line", "self_adjoint_spectrum"], ["zero_locus", "reflection_axis"],
                 ["hold zeros on Re=1/2", "keep xi involution"], "OPEN"),
        resident("K_p_np", "P vs NP",
                 "Is every problem whose solution is polynomial-time checkable also polynomial-time findable?",
                 "VERIFY_VERSUS_CONSTRUCT", "computational complexity", "decision_search",
                 ["certificate", "search"], ["checkable", "findable"],
                 ["separate verification from construction"], "OPEN"),
        resident("K_yang_mills", "Yang-Mills existence & mass gap",
                 "A quantum Yang-Mills theory on R^4 exists for every compact simple gauge group and has mass gap Delta>0.",
                 "SELF_ADJOINT_HAMILTONIAN_SPECTRAL_GAP", "quantum field theory", "gauge_field",
                 ["Hamiltonian", "spectral_gap", "gauge_group"], ["mass_gap", "vacuum"],
                 ["construct the theory", "prove positive spectral gap"], "OPEN"),
        resident("K_navier_stokes", "Navier-Stokes existence & smoothness",
                 "In 3D do smooth finite-energy solutions of d_t u+(u.grad)u=-grad p+nu lap u, div u=0 exist for all time or blow up?",
                 "NONLINEAR_PARABOLIC_FLOW_REGULARITY", "PDE analysis", "flow_regularity",
                 ["velocity_field", "energy", "singularity"], ["global_solution", "blowup"],
                 ["decide global existence vs finite-time singularity"], "OPEN"),
        resident("K_hodge", "Hodge conjecture",
                 "On a projective complex variety every Hodge (p,p) class is a rational combination of algebraic-cycle classes.",
                 "ANALYTIC_CLASS_REALIZED_BY_ALGEBRAIC_CYCLE", "algebraic geometry", "cycle_cohomology",
                 ["hodge_class", "algebraic_cycle"], ["algebraicity", "cohomology"],
                 ["realize every Hodge class by a cycle"], "OPEN"),
        resident("K_poincare", "Poincare conjecture (solved, Perelman 2003)",
                 "Every simply-connected closed 3-manifold is homeomorphic to S^3; proved by Ricci flow d_t g=-2 Ric.",
                 "GEOMETRIC_FLOW_UNIFORMIZATION", "geometric topology", "flow_regularity",
                 ["3_manifold", "ricci_flow", "surgery"], ["uniformization", "witnessed_closure"],
                 ["retain the solved witness (Ricci flow with surgery)"], "WITNESSED"),
        resident("K_bsd", "Birch & Swinnerton-Dyer",
                 "For E/Q, ord_{s=1} L(E,s) = rank E(Q); leading term encodes Sha, regulator, torsion.",
                 "L_FUNCTION_ORDER_EQUALS_ARITHMETIC_RANK", "arithmetic geometry", "L_function_family",
                 ["elliptic_curve", "L_function", "rank"], ["order_of_vanishing", "rational_points"],
                 ["match analytic order to algebraic rank"], "OPEN"),
        resident("K_claim_scope", "Coordinate separation",
                 "Keep solved vs open, structural vs witnessed, and each domain's readout in separate coordinates.",
                 "TYPED_COORDINATE_SEPARATION", "scope of the pile", "scope_seat",
                 ["solved", "open", "structural", "witnessed"], ["no_collapse"],
                 ["keep the seven in distinct coordinates"], "SCOPE"),
    ]

    hyperedges = [
        {"id": "E_selfadjoint_spectral_gap", "members": ["K_riemann", "K_yang_mills"],
         "relation": "POSITIVITY_OR_GAP_OF_A_SELF_ADJOINT_SPECTRUM",
         "joint_obligations": ["read both as a self-adjoint operator whose spectrum's location/gap is the claim",
                               "RH: real spectrum pins zeros to Re=1/2; YM: positive gap Delta>0"]},
        {"id": "E_L_function_order", "members": ["K_riemann", "K_bsd"],
         "relation": "ZEROS_AND_ORDER_OF_VANISHING_OF_AN_L_FUNCTION",
         "joint_obligations": ["the location/order of L-function zeros carries the arithmetic",
                               "RH: Re=1/2; BSD: ord_{s=1}=rank"]},
        {"id": "E_geometric_parabolic_flow", "members": ["K_poincare", "K_navier_stokes"],
         "relation": "GLOBAL_EXISTENCE_VS_SINGULARITY_OF_A_NONLINEAR_FLOW",
         "joint_obligations": ["both are nonlinear parabolic flows with a regularity/singularity question",
                               "Ricci flow resolved Poincare with surgery; Navier-Stokes is open"]},
        {"id": "E_algebraic_analytic_bridge", "members": ["K_hodge", "K_bsd"],
         "relation": "ALGEBRAIC_OBJECT_REALIZING_ANALYTIC_DATA",
         "joint_obligations": ["bridge algebraic cycles / rational points with analytic-cohomological data",
                               "Hodge: cycle realizes a class; BSD: rank realizes an analytic order"]},
        {"id": "E_verify_vs_construct", "members": ["K_p_np", "K_hodge"],
         "relation": "CHECKABLE_CERTIFICATE_VERSUS_EXHIBITED_CONSTRUCTION",
         "joint_obligations": ["recognizing a solution/class is not the same as constructing it",
                               "P vs NP: verify vs find; Hodge: a class is Hodge vs exhibiting its cycle"]},
        {"id": "E_common_conjugate_generator",
         "members": ["K_riemann", "K_yang_mills", "K_bsd", "K_navier_stokes", "K_poincare", "K_hodge", "K_p_np"],
         "relation": "DO_THE_SEVEN_DESCEND_FROM_ONE_CONJUGATE_GENERATOR",
         "joint_obligations": ["test whether a single self-projection/conjugate generator (self-adjoint positivity + variational flow + order-of-vanishing readout) emits all seven as readouts",
                               "input ablation must preserve only forced relations, not target-fed ones"]},
    ]

    candidate = {
        "id": "C_millennium_common_conjugate_generator",
        "kind": "CONSTRUCTION_SURFACE",
        "primitive_parent": "K_claim_scope",
        "generator_parent": "self_projection_conjugate_generator",
        "surface_boundary": "The seven problems, the solved one, and the shared-generator question are held in separate coordinates. This is a surface to work, not a claim that the seven are the same problem.",
        "required_parts": {
            "dynamics": {
                "conjugate_generator": "a self-adjoint / conjugate structure X = ΠXΠ + I_X + QXQ whose ± positivity and variational flow are the shared machinery",
                "flow": "nonlinear parabolic flow (Ricci / Navier-Stokes) as the time-evolution face",
                "L_readout": "order/location of zeros of an L-function as the arithmetic face",
            },
            "readout_maps": {
                "riemann": "spectrum on Re=1/2",
                "yang_mills": "positive spectral gap Delta>0",
                "bsd": "ord_{s=1} L = rank",
                "navier_stokes": "global smoothness vs blowup",
                "poincare": "Ricci-flow uniformization to S^3 (witnessed)",
                "hodge": "algebraic cycle realizing a Hodge class",
                "p_np": "checkable certificate vs constructible solution",
            },
            "construction_procedure": list(EXECUTION_ORDER),
            "residue": [
                "the common conjugate generator is named, not constructed (open witness).",
                "P vs NP is logical/discrete and does not obviously reduce to a self-adjoint spectrum.",
                "Hodge is algebro-geometric and does not obviously reduce to a flow.",
                "only Poincare has a physical witness (Perelman); the other six stay structurally-seated, realization-open.",
            ],
        },
        "constraint_results": {
            "K_riemann": {"structural_pass": True, "physical_witness": False, "status": "STRUCTURAL_SURVIVOR_OPEN", "residue": ["operator not constructed"]},
            "K_p_np": {"structural_pass": True, "physical_witness": False, "status": "STRUCTURAL_SURVIVOR_OPEN", "residue": ["not obviously spectral"]},
            "K_yang_mills": {"structural_pass": True, "physical_witness": False, "status": "STRUCTURAL_SURVIVOR_OPEN", "residue": ["theory + gap not constructed"]},
            "K_navier_stokes": {"structural_pass": True, "physical_witness": False, "status": "STRUCTURAL_SURVIVOR_OPEN", "residue": ["regularity open"]},
            "K_hodge": {"structural_pass": True, "physical_witness": False, "status": "STRUCTURAL_SURVIVOR_OPEN", "residue": ["cycle not exhibited"]},
            "K_poincare": {"structural_pass": True, "physical_witness": True, "status": "WITNESSED_SOLVED", "residue": []},
            "K_bsd": {"structural_pass": True, "physical_witness": False, "status": "STRUCTURAL_SURVIVOR_OPEN", "residue": ["rank=order unproven"]},
            "K_claim_scope": {"structural_pass": True, "physical_witness": True, "status": "SEATED_AS_SCOPE", "residue": []},
        },
        "component_ablations": [
            {"remove": "E_common_conjugate_generator", "breaks": ["the shared-generator claim"], "preserves": ["all seven as separate problems"], "expected": "SEVEN_REMAIN_INDEPENDENT"},
            {"remove": "K_poincare", "breaks": ["the one witnessed anchor"], "expected": "NO_SOLVED_REFERENCE_LEFT"},
            {"reinterpret": "P vs NP as spectral", "breaks": ["E_verify_vs_construct"], "expected": "REJECT_FORCED_ANALOGY"},
        ],
    }

    constituents = [
        constituent("c_clay_riemann", "Clay: Riemann Hypothesis", "https://www.claymath.org/millennium/riemann-hypothesis/",
                    "Official statement: nontrivial zeros of zeta lie on Re(s)=1/2.",
                    "A self-adjoint / L-function zero-locus pressure.", "Shares the L-function face with BSD.",
                    "Clay states the problem; it does not supply a PIE generator.",
                    ["K_riemann"], ["E_selfadjoint_spectral_gap", "E_L_function_order", "E_common_conjugate_generator"], "EXTERNAL_REFERENCE"),
        constituent("c_clay_p_np", "Clay: P vs NP", "https://www.claymath.org/millennium/p-vs-np/",
                    "Official statement: is checkable-in-P also solvable-in-P.",
                    "A verify-versus-construct pressure.", "Echoes the witness/description split.",
                    "Clay states the problem only.",
                    ["K_p_np"], ["E_verify_vs_construct", "E_common_conjugate_generator"], "EXTERNAL_REFERENCE"),
        constituent("c_clay_yang_mills", "Clay: Yang-Mills & mass gap", "https://www.claymath.org/millennium/yang-mills-the-maths-gap/",
                    "Official statement: existence of QYM on R^4 with a mass gap.",
                    "A self-adjoint Hamiltonian with positive spectral gap.", "Shares the spectral-gap face with RH.",
                    "Clay states the problem only.",
                    ["K_yang_mills"], ["E_selfadjoint_spectral_gap", "E_common_conjugate_generator"], "EXTERNAL_REFERENCE"),
        constituent("c_clay_navier_stokes", "Clay: Navier-Stokes", "https://www.claymath.org/millennium/navier-stokes-equation/",
                    "Official statement: 3D global existence/smoothness vs blowup.",
                    "A nonlinear parabolic flow regularity pressure.", "Shares the flow face with Poincare.",
                    "Clay states the problem only.",
                    ["K_navier_stokes"], ["E_geometric_parabolic_flow", "E_common_conjugate_generator"], "EXTERNAL_REFERENCE"),
        constituent("c_clay_hodge", "Clay: Hodge conjecture", "https://www.claymath.org/millennium/hodge-conjecture/",
                    "Official statement: Hodge classes are algebraic.",
                    "An analytic-class-realized-by-algebraic-cycle pressure.", "Shares the algebraic/analytic bridge with BSD.",
                    "Clay states the problem only.",
                    ["K_hodge"], ["E_algebraic_analytic_bridge", "E_verify_vs_construct", "E_common_conjugate_generator"], "EXTERNAL_REFERENCE"),
        constituent("c_clay_poincare", "Clay: Poincare conjecture (solved)", "https://www.claymath.org/millennium/poincare-conjecture/",
                    "Solved by Perelman via Ricci flow with surgery.",
                    "The one witnessed geometric-flow closure.", "Anchors the flow face as solved.",
                    "Perelman's proof is the witness; the pile only records it.",
                    ["K_poincare"], ["E_geometric_parabolic_flow", "E_common_conjugate_generator"], "EXTERNAL_REFERENCE"),
        constituent("c_clay_bsd", "Clay: Birch & Swinnerton-Dyer", "https://www.claymath.org/millennium/birch-and-swinnerton-dyer-conjecture/",
                    "Official statement: ord_{s=1}L(E,s)=rank E(Q).",
                    "An L-function-order-equals-rank pressure.", "Shares the L-function face with RH and the algebraic bridge with Hodge.",
                    "Clay states the problem only.",
                    ["K_bsd"], ["E_L_function_order", "E_algebraic_analytic_bridge", "E_common_conjugate_generator"], "EXTERNAL_REFERENCE"),
    ]

    # the scope resident is supported by every source (coordinate separation applies across all)
    for _c in constituents:
        _c["maps_to_residents"] = list(_c["maps_to_residents"]) + ["K_claim_scope"]

    spec = {
        "schema": "pie_v2_constraint_pile_spec_v0_1",
        "pile_id": PILE_ID,
        "label": "Millennium Prize Problems Construction Pile",
        "historical_parent_epoch": "cross-epoch (ratio construendi constraint-pile grammar)",
        "historical_parent_work": "seven_clay_millennium_problems_as_one_constraint_pile",
        "parent_sources": ["ratio_construendi_constraint_pile_grammar_v0_1"],
        "imported_descendants": [c["id"] for c in constituents],
        "unknown": "Do the seven Millennium Prize Problems descend from one conjugate (self-projection) generator, and which of them share a witnessed face rather than only a structural one?",
        "candidate_question": "Can a single self-adjoint/positivity + variational-flow + L-function-order generator emit all seven as readouts, and where does that forcing break?",
        "construction_triad": {
            "actor": "the seven problem-pressures meeting on one constraint surface",
            "actionable_surface": "self-adjoint spectra, nonlinear flows, L-function orders, algebraic cycles, and the verify/construct split",
            "action": "intersect the seven, read the shared hyperedges, ablate each attachment, and carry the residue",
        },
        "candidate_contract": {
            "symbol": "G_millennium",
            "required_parts": ["dynamics", "readout_maps", "construction_procedure", "residue"],
            "closure_requires": ["one candidate generator evaluated against every resident",
                                 "input ablation preserving only forced relations",
                                 "explicit residue for problems that do not reduce"],
        },
        "intersection": "K = K_riemann cap K_p_np cap K_yang_mills cap K_navier_stokes cap K_hodge cap K_poincare cap K_bsd cap K_claim_scope",
        "coupled_target": "seven Clay problems seated as one pile whose shared hyperedges expose any common conjugate generator and whose residue exposes what does not reduce",
        "constituents": constituents,
        "residents": residents,
        "hyperedges": hyperedges,
        "execution_order": EXECUTION_ORDER,
        "candidates": [candidate],
        "initial_residue": candidate["required_parts"]["residue"],
        "next_pressure": "work the shared-generator hyperedge: try to construct one generator whose readouts force at least the spectral (RH/YM) and L-order (RH/BSD) faces; carry the rest.",
        "terminal_policy": {
            "current": "MILLENNIUM_PILE_CONSTRUCTED_SHARED_GENERATOR_OPEN",
            "reason": "the pile is the work surface; six problems sit structurally-seated realization-open, one (Poincare) is witnessed",
        },
    }

    ledger = {
        "schema": "pie_v2_constraint_pile_constituent_ledger_v0_1",
        "pile_id": PILE_ID,
        "historical_parent_epoch": spec["historical_parent_epoch"],
        "historical_parent_work": spec["historical_parent_work"],
        "joint_question": spec["unknown"],
        "layer_rule": "constituent != resident != hyperedge != candidate",
        "constituents": constituents,
    }

    # standalone registry so run_constraint_pile_factory_v0_1.py --registry <this> certifies only this pile
    registry = {
        "schema": "pie_v2_constraint_pile_registry_v0_1",
        "piles": [{
            "pile_id": PILE_ID,
            "spec_path": f"piles/{PILE_ID}/PILE_SPEC_v0_1.json",
            "receipt_path": f"piles/{PILE_ID}/FACTORY_RECEIPT_v0_1.json",
            "read_path": f"piles/{PILE_ID}/PILE_READ_v0_1.md",
        }],
    }

    dump(PILE_DIR / "PILE_SPEC_v0_1.json", spec)
    dump(PILE_DIR / "CONSTITUENT_LEDGER_v0_1.json", ledger)
    dump(PILE_DIR / "factory_registry_v0_1.json", registry)
    print(json.dumps({
        "pile_id": PILE_ID,
        "residents": len(residents),
        "hyperedges": len(hyperedges),
        "constituents": len(constituents),
        "registry": str((PILE_DIR / "factory_registry_v0_1.json")),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
