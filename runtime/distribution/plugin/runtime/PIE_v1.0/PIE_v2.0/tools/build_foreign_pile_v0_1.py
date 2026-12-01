from __future__ import annotations

"""Foreign-domain convergence pile (falsification set): five deliberately
unrelated domains assembled into ONE constraint pile and certified by
run_constraint_pile_factory_v0_1.py. Built by the ratio-construendi grammar:
constituents (from the scaffold-built packets) -> residents -> hyperedges ->
candidate -> execution order -> carried residue. Laterals are honest
candidate groupings, flagged for the blinded audit to confirm or kill."""

import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]  # PIE_v2.0
PILE_ID = "foreign_convergence_v0_1"
PILE_DIR = ROOT / "piles" / PILE_ID
PKT = ROOT.parent / "candidates" / "theory_import_packets_foreign_v0_1"

EXECUTION_ORDER = [
    "intake", "admit", "attach", "intersect", "classify_fiber",
    "recover_minimal_basis", "compile", "execute", "bind", "perturb", "carry",
]


def dump(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def resident(rid, label, pressure, relation, scope, fam, aptitudo, valentia, obligations, claim_class):
    return {
        "id": rid, "label": label, "pressure": pressure, "relation": relation,
        "scope": scope, "independence_family": fam, "source_ids": [],
        "aptitudo": aptitudo, "valentia": valentia, "obligations": obligations,
        "claim_class": claim_class, "admission": "ADMITTED_AS_CONSTRUCTION_PRESSURE",
    }


def constituent(cid, label, reference, contrib, infer, cross, boundary, residents, edges, pclass):
    return {
        "id": cid, "label": label, "reference": reference,
        "source_contribution": contrib, "pie_inference": infer,
        "user_cross_connection": cross, "attribution_boundary": boundary,
        "maps_to_residents": residents, "maps_to_hyperedges": edges,
        "provenance_class": pclass, "intake_status": "RECORDED_NOT_COMPILED_DIRECTLY",
    }


def main() -> int:
    residents = [
        resident("K_movies", "Movie Making",
                 "Hold narrative film production: story + capital + labor -> an audience-affecting time-based artifact.",
                 "NARRATIVE_PRODUCTION_PIPELINE", "media_production", "media",
                 ["story_structure", "production_pipeline", "audience_attention"],
                 ["engagement_curve", "roi"], ["carry story -> artifact -> audience"], "EXTERNAL_DOMAIN"),
        resident("K_music", "Music Theory",
                 "Hold the organization of pitch, harmony, and rhythm over time.",
                 "HARMONIC_TEMPORAL_ORGANIZATION", "aesthetic", "structural_aesthetic",
                 ["harmonic_ratio", "temperament", "voice_leading"],
                 ["consonance", "tonal_center"], ["organize pitch and time"], "EXTERNAL_DOMAIN"),
        resident("K_marketing", "Marketing Theory",
                 "Hold how offerings reach, persuade, and retain audiences in a market.",
                 "DIFFUSION_ADOPTION_DYNAMICS", "social_economic", "social_economic",
                 ["marketing_mix_4p", "segmentation_targeting_positioning", "bass_diffusion"],
                 ["adoption_curve", "clv"], ["reach -> persuade -> retain"], "EXTERNAL_DOMAIN"),
        resident("K_ideal_gas", "Ideal Gas Law",
                 "Hold equilibrium thermodynamics of a dilute non-interacting gas.",
                 "KINETIC_EQUATION_OF_STATE", "thermodynamics", "physics",
                 ["kinetic_theory", "equation_of_state_PV_nRT", "equipartition"],
                 ["pressure", "volume", "temperature"], ["state equation holds at equilibrium"], "EXTERNAL_DOMAIN"),
        resident("K_factorio", "Factorio",
                 "Hold an automated resource->intermediate->product factory under throughput and power constraints.",
                 "MATERIAL_FLOW_THROUGHPUT", "production_logistics", "logistics",
                 ["flow_conservation", "bottleneck_throughput", "tech_tree"],
                 ["items_per_second", "power_balance"], ["conserve flow; respect bottleneck"], "EXTERNAL_DOMAIN"),
        resident("K_claim_scope", "Coordinate separation",
                 "Keep the five domains in separate coordinates; do not let the common-generator question collapse them.",
                 "TYPED_COORDINATE_SEPARATION", "scope", "scope_seat",
                 ["domain_classes", "candidate_vs_witnessed"], ["no_collapse"],
                 ["keep domains distinct"], "SCOPE_SEAT"),
    ]

    hyperedges = [
        {"id": "E_audience_adoption", "members": ["K_movies", "K_marketing"],
         "relation": "ADOPTION_OR_ATTENTION_OVER_A_POPULATION",
         "joint_obligations": [
             "both carry adoption/attention dynamics over a population (engagement curve / Bass-type diffusion)",
             "CANDIDATE lateral, hand-grouped from honest domain reading; confirm or kill via the blinded ancestral identifiability audit"]},
        {"id": "E_flow_conservation", "members": ["K_ideal_gas", "K_factorio"],
         "relation": "CONSERVED_FLOW_UNDER_RATE_LIMIT",
         "joint_obligations": [
             "both carry a conserved flow with rate limits (kinetic flux under equipartition / material throughput under bottleneck)",
             "CANDIDATE lateral; confirm or kill via the blinded audit"]},
        {"id": "E_temporal_structure", "members": ["K_movies", "K_music"],
         "relation": "STRUCTURE_UNFOLDING_OVER_A_TIME_AXIS",
         "joint_obligations": [
             "both organize structure over a time axis (story arc over runtime / meter and phrase over time)",
             "CANDIDATE lateral; confirm or kill via the blinded audit"]},
        {"id": "E_common_generator",
         "members": ["K_movies", "K_music", "K_marketing", "K_ideal_gas", "K_factorio"],
         "relation": "DO_THE_FIVE_DESCEND_FROM_ONE_GENERATOR",
         "joint_obligations": [
             "test whether a single self-projection/conjugate generator emits all five as readouts",
             "input ablation must preserve only forced relations, not target-fed groupings"]},
    ]

    candidate = {
        "id": "C_foreign_common_generator",
        "kind": "CONSTRUCTION_SURFACE",
        "primitive_parent": "K_claim_scope",
        "generator_parent": "self_projection_conjugate_generator",
        "surface_boundary": "Five deliberately unrelated domains held in separate coordinates. The laterals are honest candidate groupings I hand-placed; they are NOT asserted as forced. The blinded ancestral identifiability audit is the judge of which survive.",
        "required_parts": {
            "dynamics": {
                "hypothesis": "one conjugate generator (self-adjoint/positivity + flow + order readout) might emit all five",
                "status": "UNINSTANTIATED - no operator constructed",
            },
            "readout_maps": {
                "movies": "engagement/ROI over runtime",
                "music": "consonance / tonal center",
                "marketing": "adoption curve N(t), CLV",
                "ideal_gas": "PV = nRT state surface",
                "factorio": "throughput items/sec under bottleneck",
            },
            "construction_procedure": list(EXECUTION_ORDER),
            "residue": [
                "the common generator is named, not constructed.",
                "all three pairwise laterals are hand-grouped and therefore suspect until the blinded audit strips the labels.",
                "no domain here carries a physical witness; convergence is unproven either way.",
            ],
        },
        "constraint_results": {
            "K_movies": {"structural_pass": True, "physical_witness": False, "status": "FOREIGN_OPEN", "residue": ["lateral hand-grouped"]},
            "K_music": {"structural_pass": True, "physical_witness": False, "status": "FOREIGN_OPEN", "residue": ["lateral hand-grouped"]},
            "K_marketing": {"structural_pass": True, "physical_witness": False, "status": "FOREIGN_OPEN", "residue": ["lateral hand-grouped"]},
            "K_ideal_gas": {"structural_pass": True, "physical_witness": False, "status": "FOREIGN_OPEN", "residue": ["lateral hand-grouped"]},
            "K_factorio": {"structural_pass": True, "physical_witness": False, "status": "FOREIGN_OPEN", "residue": ["lateral hand-grouped"]},
            "K_claim_scope": {"structural_pass": True, "physical_witness": True, "status": "SEATED_AS_SCOPE", "residue": []},
        },
        "component_ablations": [
            {"remove": "E_common_generator", "breaks": ["the shared-generator claim"], "preserves": ["five independent domains"], "expected": "FIVE_REMAIN_FOREIGN"},
            {"remove": "E_audience_adoption", "breaks": ["movies<->marketing lateral"], "expected": "TEST_IF_LOAD_BEARING"},
            {"remove": "E_flow_conservation", "breaks": ["gas<->factorio lateral"], "expected": "TEST_IF_LOAD_BEARING"},
            {"remove": "E_temporal_structure", "breaks": ["movies<->music lateral"], "expected": "TEST_IF_LOAD_BEARING"},
        ],
    }

    constituents = [
        constituent("c_movies", "Movie-making packet", str((PKT / "P_movie_making_v0_1.json").resolve()),
                    "Scaffold-built theory-import packet for narrative film production.",
                    "A media-production pressure with audience-attention dynamics.",
                    "Grouped with marketing (adoption) and music (temporal structure) as candidate laterals.",
                    "The packet is scaffold-built from a compact domain spec; the laterals are my grouping, not the packet's claim.",
                    ["K_movies"], ["E_audience_adoption", "E_temporal_structure", "E_common_generator"], "SCAFFOLD_BUILT_PACKET"),
        constituent("c_music", "Music-theory packet", str((PKT / "P_music_theory_v0_1.json").resolve()),
                    "Scaffold-built packet for pitch/harmony/rhythm over time.",
                    "A harmonic/temporal-organization pressure.",
                    "Grouped with movies (temporal structure) as a candidate lateral.",
                    "Packet scaffold-built; lateral is my grouping.",
                    ["K_music"], ["E_temporal_structure", "E_common_generator"], "SCAFFOLD_BUILT_PACKET"),
        constituent("c_marketing", "Marketing packet", str((PKT / "P_marketing_theory_v0_1.json").resolve()),
                    "Scaffold-built packet with 4P/STP and Bass diffusion.",
                    "A diffusion/adoption pressure.",
                    "Grouped with movies (adoption) as a candidate lateral.",
                    "Packet scaffold-built; lateral is my grouping.",
                    ["K_marketing"], ["E_audience_adoption", "E_common_generator"], "SCAFFOLD_BUILT_PACKET"),
        constituent("c_ideal_gas", "Ideal-gas packet", str((PKT / "P_ideal_gas_v0_1.json").resolve()),
                    "Scaffold-built packet with kinetic theory and PV=nRT.",
                    "A conserved-flow / equation-of-state pressure.",
                    "Grouped with factorio (conserved flow) as a candidate lateral.",
                    "Packet scaffold-built; lateral is my grouping.",
                    ["K_ideal_gas"], ["E_flow_conservation", "E_common_generator"], "SCAFFOLD_BUILT_PACKET"),
        constituent("c_factorio", "Factorio packet", str((PKT / "P_factorio_v0_1.json").resolve()),
                    "Scaffold-built packet with material-flow conservation and bottleneck throughput.",
                    "A conserved-flow / throughput pressure.",
                    "Grouped with ideal gas (conserved flow) as a candidate lateral.",
                    "Packet scaffold-built; lateral is my grouping.",
                    ["K_factorio"], ["E_flow_conservation", "E_common_generator"], "SCAFFOLD_BUILT_PACKET"),
    ]
    # scope resident is supported by every constituent (coordinate separation spans all)
    for c in constituents:
        c["maps_to_residents"] = list(c["maps_to_residents"]) + ["K_claim_scope"]

    spec = {
        "schema": "pie_v2_constraint_pile_spec_v0_1",
        "pile_id": PILE_ID,
        "label": "Foreign-Domain Convergence Pile (falsification set)",
        "historical_parent_epoch": "cross-epoch (ratio construendi constraint-pile grammar)",
        "historical_parent_work": "foreign_pile_falsification_test_movies_music_marketing_gas_factorio",
        "parent_sources": ["ratio_construendi_constraint_pile_grammar_v0_1"],
        "imported_descendants": [c["id"] for c in constituents],
        "unknown": "Do five deliberately unrelated domains (movies, music, marketing, ideal gas, Factorio) share forced lateral structure (real convergence) or stay foreign once hand-grouped laterals are ablated and label-stripped (method artifact)?",
        "candidate_question": "Under ablation, do any of the three candidate pairwise laterals stay load-bearing, or does only the trivial common-generator root survive?",
        "construction_triad": {
            "actor": "five foreign domain-pressures meeting on one constraint surface",
            "actionable_surface": "adoption dynamics, conserved flows, temporal structure, and the hand-grouped candidate laterals",
            "action": "intersect the five, ablate each hand-grouped lateral, and carry what does not survive as residue",
        },
        "candidate_contract": {
            "symbol": "G_foreign",
            "required_parts": ["dynamics", "readout_maps", "construction_procedure", "residue"],
            "closure_requires": ["candidate evaluated against every resident",
                                 "input ablation preserving only forced relations",
                                 "explicit residue for hand-grouped laterals"],
        },
        "intersection": "K = K_movies cap K_music cap K_marketing cap K_ideal_gas cap K_factorio cap K_claim_scope",
        "coupled_target": "five foreign domains seated as one pile whose valere/ablation exposes whether any lateral is forced or only hand-grouped",
        "constituents": constituents,
        "residents": residents,
        "hyperedges": hyperedges,
        "execution_order": EXECUTION_ORDER,
        "candidates": [candidate],
        "initial_residue": candidate["required_parts"]["residue"],
        "next_pressure": "run the blinded ancestral identifiability audit on this pile: strip the labels and see whether any pairwise lateral is recoverable from structure alone. Surviving = real; dissolving = my method.",
        "terminal_policy": {
            "current": "FOREIGN_PILE_CONSTRUCTED_LATERALS_HAND_GROUPED_AUDIT_PENDING",
            "reason": "the pile is the surface; the valere/ablation and a blinded audit decide convergence, not my groupings",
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
        "registry": str(PILE_DIR / "factory_registry_v0_1.json"),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
