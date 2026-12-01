"""Source intake, existing tool replays, and Ratio Construendi compilation.

No historical main() is called: those entry points overwrite historical runs.
Only their pure packet/Sort_2/Hessian functions are exercised here.
"""
from __future__ import annotations

import importlib.util
import ast
import json
import math
import subprocess
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from collect_atlas_references import digest

HERE = Path(__file__).resolve().parent
V2 = HERE.parents[1]
V1 = V2.parent
REPO = V1.parent
sys.path.insert(0, str(V2 / "Fin"))
from pie_runtime.derivation_atlas import PIEDerivationAtlas


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write(path, value):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


# Each entry binds an existing artifact to a declared question, not an inferred family.
SOURCE_ROWS = [
    ("request", HERE / "USER_PRESSURE_v0_1.md", "history", "User demand and earlier cache/ancestry requirements; not implementation evidence."),
    ("ratio", V2 / "architecture/RATIO_CONSTRUENDI_CONSTRAINT_PILE_GRAMMAR_v0_1.md", "lineage", "Typed pile construction, independence, source/inference separation, and compact-without-erasure."),
    ("gauge", V2 / "architecture/GAUGE_OF_THE_INVARIANT_SEAT_v0_1.md", "comparison", "Three reference charts and recoverable transitions before subtraction."),
    ("zoo_packet", V1 / "EPOCH 5/specialized tools/run_epoch_5_theory_zoo_expansion_v0_1.py", "zoo", "Typed theory packets, eight profile axes, clause-count response heuristic."),
    ("zoo_comparator", V1 / "EPOCH 5/specialized tools/run_epoch_5_theory_zoo_expansion_v0_4.py", "comparison", "Null/readability and same-same comparator packets imported into the zoo."),
    ("zoo_index", V1 / "candidates/theory_import_packets_v0_12/THEORY_IMPORT_PACKET_INDEX_v0_24.json", "zoo", "Versioned theory packet index; exact declared packet paths and import roles."),
    ("zoo_pile", V2 / "piles/epoch_5_theory_zoo_generative_structure_v0_1/PILE_SPEC_v0_1.json", "zoo", "Source constituents normalize to residents and joint obligations, not theory names as operators."),
    ("zoo_ledger", V2 / "piles/epoch_5_theory_zoo_generative_structure_v0_1/CONSTITUENT_LEDGER_v0_1.json", "zoo", "Separates source contribution, PIE inference, and user cross-connection."),
    ("staged_atlas", V1 / "EPOCH 5/specialized tools/run_epoch_5_staged_theory_atlas_v0_1.py", "history", "GR admission then LambdaCDM reduction, supported coordinates and carried guard coordinates."),
    ("staged_receipt", V1 / "runs/epoch_5_staged_theory_atlas_v0_8/EPOCH_5_STAGED_THEORY_ATLAS_v0_8.md", "history", "Records repeated residue as the reason to broaden imports; not new independent physics evidence."),
    ("runtime_atlas", V2 / "Fin/pie_runtime/derivation_atlas.py", "lineage", "Content-addressed sparse incidence coordinates; explicit ancestry; incremental exact-content Sort_2; bounded neighborhoods."),
    ("atlas_cli", V2 / "Fin/tools/run_derivation_atlas_v0_1.py", "lineage", "Executable refresh/status/neighborhood interface."),
    ("sort2", V1 / "tools/provenance/pie_repository_sort_lineage_v0_1/run_pie_repository_sort_v0_2.py", "lineage", "Existing Sort_2 face; current atlas deliberately takes exact classes, not name/version inference."),
    ("sort_exact", V1 / "tools/provenance/pie_repository_sort_lineage_v0_1/run_pie_repository_sort_v0_1.py", "lineage", "Exact SHA classes separate from same-name distinctions and version-name ancestry."),
    ("cache", V2 / "Fin/pie_runtime/lemma_cache.py", "cache", "Signature-to-route certificate; twin hex/decoded bytes; dependency-hash invalidation."),
    ("assistant", V2 / "Fin/pie_runtime/development_assistant.py", "cache", "Actual caller order: route-only bypass; execute-path cache before CPU/warden; route admission before Qwen validation."),
    ("cache_readme", V2 / "Fin/pie_runtime/README.md", "cache", "Explicitly narrow route-lemma claim and proof-body erasure intent."),
    ("cache_tests", V2 / "Fin/tests/test_pie_development_assistant.py", "cache", "Three executed tests: byte recovery, changed-dependency invalidation, question-independent signature."),
    ("cross_tool", V1 / "tools/run_cross_lane_hessian_upgrade_v0_1.py", "hessian", "Matched perturbations over substantive comparator features, normalized vectors and sector-weight quadratic actions."),
    ("cross_comparator", V1 / "runs/cross_lane_comparator_apparatus_v0_1/comparator_apparatus_C_v0_1.json", "comparison", "Common substantive basis, embedding/transport/quotient contract and witnesses."),
    ("cross_receipt", V1 / "runs/cross_lane_hessian_upgrade_v0_1/cross_lane_hessian_upgrade_v0_1.json", "hessian", "Historical computed H_a,H_b,Delta_H with axis labels and source hashes."),
    ("response_tool", V1 / "EPOCH 5/specialized tools/run_epoch_5_lambdacdm_sm_response_hessian_v0_1.py", "hessian", "Different seven-coordinate packet-response Hessian; fixed groups and extracted clause/token weights."),
    ("lane_arity", V1 / "lane_q_observer_recovery_v0_1/HANDOFF_WITHIN_LANE_VS_CROSS_LANE_HESSIAN_v0_1.md", "hessian", "Within-lane variance has arity one; pair collision requires a common observable and matched response."),
    ("rank_atlas", REPO / "How to explore/toy_universe_operator_sandbox_2026_05_19/iterative_r11_engine_emergence_tests_2026_05_20/c11_rank_geometry_atlas_results/C11_RANK_GEOMETRY_ATLAS.md", "history", "Explicit original question: why R5 and what geometries the other ranks have."),
    ("physics_atlas", REPO / "new stuff/physics_R11_atlas_2026_05_24/PHYSICS_R11_ATLAS_MAP.md", "history", "Map current R11 assignments into testable slots and stress witnesses, without closing the physics atlas."),
    ("sector_atlas", REPO / "automated/remake and continue_newer/30_cycle_4/96_agent_integration/sector_specific_q_Q_atlas/sector_specific_q_Q_atlas_agent_integration_v0_2.md", "history", "Seat q_Q effective branch while keeping chooser/projector/averaging policy external."),
    ("field_atlas", REPO / "automated/remake and continue_newer/80_cycle_9/10_generated_dab_atlas/GENERATED_DAB_ATLAS_CONTRACT_PACKET_v0_1.md", "history", "One generated D_ab shared field for projector observables; numeric atlas was still absent in that receipt."),
    ("inventory", HERE / "ATLAS_REFERENCE_MANIFEST_v0_1.json", "history", "All located text hits and atlas-named paths, byte offsets, file hashes, and coverage errors."),
    ("runtime_status", HERE / "evidence/PIE_STATUS_v0_1.json", "cache", "Observed active backend: zero lemma entries; atlas and monitor running. This is one timestamped instance, not all historical caches."),
    ("forcing_request", HERE / "USER_PRESSURE_v0_1.md", "forcing", "User refinement: recover why a known tool/composition is forced here; construction and runtime cache faces remain distinct. Same source as request, not independent evidence."),
    ("forcing_spec", HERE / "FORCING_MAP_SPEC_v0_1.md", "forcing", "PIE inference: typed forcing traces, current applicability, alternative elimination, composition interfaces and coordinate retrieval; specification, not implemented runtime."),
]

PRESSURES = {
    "history": ("ATLAS_DEMAND_RECOVERY", "Recover what each historical atlas was demanded to distinguish, and preserve its contract and ancestry instead of merging by its name.", ["all_located_references_retained", "demand_linked_to_source", "coverage_residue_explicit"]),
    "zoo": ("TYPED_EXTERNAL_REFERENCE_INTAKE", "Recover how theory/source packets enter comparable faces and which observations, rules, and residues actually support them.", ["packet_axes_and_units_explicit", "source_inference_user_connection_separate"]),
    "lineage": ("ANCESTRY_COORDINATE_RECOVERY", "Recover the existing Sort_2 and ancestry pullback that can place artifacts in the active same-same field.", ["coordinate_id_label_and_witness_recoverable", "ancestry_not_filename_guess", "copied_source_not_independent_evidence"]),
    "cache": ("CERTIFIED_REUSE_SCOPE", "Retain the why/conditions/trace behind known methods and compositions; compare that runtime recovery demand with the narrow executable route cache and its certificate scope.", ["intent_implementation_live_state_separate", "route_certification_not_result_certification", "stale_dependencies_invalidate_reuse", "mechanism_contract_and_forcing_trace_retained"]),
    "hessian": ("MATCHED_SECOND_ORDER_COMPARISON", "Recover cross-lane curvature only after common face, transport, quotient and matched perturbations; preserve each actual action and axis basis.", ["arity_one_not_pair_witness", "actual_action_and_basis_named", "perturbation_and_normalization_recoverable"]),
    "comparison": ("COORDINATE_CHART_TRANSPORT", "Give the existing high-dimensional space a recoverable coordinate grid without treating unlike charts as already aligned.", ["chart_and_gauge_declared", "transition_or_noncomparability_retained", "grid_not_already_implemented"]),
    "forcing": ("APPLICABILITY_BY_RECOVERED_NECESSITY", "Recover why an already-known tool or composition follows from the current obligation in the active field; do not replace routine recovery with reinvention.", ["formal_context_and_unencoded_input_partitioned", "current_premises_and_trace_transport_checked", "elimination_scope_and_survivor_resolution_retained", "composition_parts_and_interfaces_witnessed", "plural_survivors_not_arbitrarily_collapsed", "missing_trace_interface_or_realization_located"]),
}


def main():
    sources, constituents = [], []
    edges = [
        ("E_grid", ["history", "zoo", "lineage", "comparison"], "Locate artifacts and reference structures through witnessed ancestry and explicit charts."),
        ("E_curvature", ["zoo", "hessian", "comparison"], "A theory response and a lane action require declared coordinates and lawful transport before curvature comparison."),
        ("E_reuse", ["lineage", "cache", "comparison", "forcing"], "Reuse a known realization only through recovered current conditions/forcing trace, chart transport, dependency validity and retained certificate scope."),
        ("E_pressure", ["history", "cache"], "Original demand, existing implementation and current return must remain distinguishable."),
        ("E_force", ["forcing", "lineage", "cache", "comparison"], "Coordinate lookup and ancestry pullback recover the necessary cached tool/composition from witnessed elimination, not names, proximity or past success."),
        ("E_composition", ["forcing", "lineage", "history"], "Known component operations compose only with a recovered intermediate obligation, invariant-preserving interface and ordered forcing ancestry."),
    ]
    for ident, path, role, contribution in SOURCE_ROWS:
        source_id = "coordinate_grid::" + ident
        sources.append({"source_id": source_id, "absolute_path": str(path), "sha256": digest(path),
                        "associated_epoch": "EPOCH 5 comparison ancestry with earlier and later descendants",
                        "source_class": "USER_REQUEST" if ident in {"request", "forcing_request"} else "LOCAL_ARTIFACT",
                        "interpretation_boundary": contribution, "mutation_policy": "READ_ONLY_PROVENANCE"})
        constituents.append({"id": "C_" + ident, "label": ident, "reference": str(path),
                             "source_ids": [source_id], "source_contribution": contribution,
                             "pie_inference": "Pressure attached to K_" + role + "; no unexecuted candidate certified.",
                             "user_cross_connection": "Same-same coordinates must support recovery of why known operations/compositions are forced, with their ancestry retained.",
                             "attribution_boundary": "Source facts, executed diagnostics, and new construction demand remain separate.",
                             "maps_to_residents": ["K_" + role],
                             "maps_to_hyperedges": [e[0] for e in edges if role in e[1]],
                             "provenance_class": "USER_CONVERSATION" if ident in {"request", "forcing_request"} else ("PIE_SPECIFICATION_INFERENCE" if ident == "forcing_spec" else "EXACT_LOCAL_SOURCE"),
                             "intake_status": "RECORDED_NOT_COMPILED_DIRECTLY"})
    write(HERE / "SOURCE_SNAPSHOT_v0_1.json", {"sources": sources})
    write(HERE / "CONSTITUENT_LEDGER_v0_1.json", {"schema": "pie-source-supported-constituent-ledger-v0.1", "constituents": constituents})
    residents = [{"id": "K_" + role, "label": role, "relation": relation, "pressure": pressure,
                  "scope": "source-derived coordinate-grid pile", "independence_family": "source_family::" + ("history" if role == "forcing" else role),
                  "aptitudo": obligations, "valentia": [e[0] for e in edges if role in e[1]],
                  "obligations": obligations,
                  "source_ids": [s["source_id"] for s, row in zip(sources, SOURCE_ROWS) if row[2] == role]}
                 for role, (relation, pressure, obligations) in PRESSURES.items()]
    factory = load(V2 / "tools/run_constraint_pile_factory_v0_1.py", "coordinate_grid_factory")
    spec = {"schema": "pie_v2_constraint_pile_spec_v0_1", "pile_id": HERE.name,
            "label": "Same-same coordinate grid: zoo, atlas ancestry, forcing-map recovery, cache reuse, cross-lane Hessian",
            "historical_parent_epoch": "EPOCH 5 same-same comparison; historical atlases and Fin runtime descendants",
            "unknown": "How do source-derived coordinates and ancestry recover the conditions/forcing trace that make an already-known tool or composition necessary for a current obligation, without routine reinvention or arbitrary similarity-based selection?",
            "construction_triad": {"actor": "Typed local constituents, cached known methods and the partitioned user demand", "actionable_surface": "Active derivation field and existing charts with exact source/ancestry receipts", "action": "Intake -> Sort_2 and ancestry pullback -> recover comparable contracts/forcing traces -> eliminate alternatives -> recover existing tool/composition or carry a located gap"},
            "constituents": constituents, "residents": residents,
            "hyperedges": [{"id": ident, "members": ["K_" + r for r in roles], "relation": "JOINT_OBLIGATION", "joint_obligations": [obligation], "status": "CONSTRUCTION_PRESSURE_NOT_ALREADY_WITNESSED"} for ident, roles, obligation in edges],
            "intersection": " cap ".join("K_" + role for role in PRESSURES),
            "coupled_target": "A coordinate grid over the existing field supporting a recovered forcing map into known tools/compositions: conditions, derivation trace, lawful transport and scoped reuse; generation only for the located missing construction, not default reinvention.",
            "candidate_contract": {"required_parts": sorted(factory.REQUIRED_CANDIDATE_PARTS),
                                   "dynamics": "Changed artifact -> affected ancestry/interfaces -> existing Sort_2 -> updated coordinates/trace applicability; keep unaffected settled history cached.",
                                   "readout_maps": "Export current obligation, compared contract/trace IDs, transported premises, elimination witnesses, survivor class/OR, realized tool/composition, dependency and certificate scope, and located residue.",
                                   "construction_procedure": "Derive coordinate/transport bindings from retained sources; locate known contracts; recover current forcing traces; compare/eliminate at the declared aperture; reuse a lawful realization or carry its missing trace/interface/realization.",
                                   "residue": "Forcing-map runtime, populated forcing traces, global coordinate basis/metric and chart transports remain unconstructed by this refinement.",
                                   "forcing_map": {
                                       "specification": "FORCING_MAP_SPEC_v0_1.md",
                                       "world_state": "Active derivation field and admitted invariants; not supplied by the query string.",
                                       "input": ["formal demand", "source-linked context cluster", "unencoded residue"],
                                       "cache_entry": ["identity", "realized mechanism/composition", "typed applicability/consequence contract", "forcing derivation trace", "ancestry/receipts", "dependencies", "scoped certificates", "residue"],
                                       "trace_notation": "D_i denotes the user's forcing trace Pi_i, not PIE's projector Pi.",
                                       "survivor_fiber": "K_X = U_X intersect intersection_c Sat(c); U_X coverage and comparison aperture must be declared.",
                                       "necessity": "Nonempty K_X lies in one witnessed equal-force class at the requested resolution; applicable membership alone is not necessity.",
                                       "composition": "Recover ordered parts and intermediate port/obligation/invariant transport; names alone do not compose.",
                                       "cache_hit": "Recover/check current premises, trace transport, dependencies and scope; reuse without redoing discovery or loading the full transcript.",
                                       "cache_miss": "Locate missing trace, interface or realization separately; use existing construction machinery only for the missing object.",
                                       "selection": "Preserve plural survivor classes and minimal bases; no invented ranking/cost or nearest-name closure.",
                                   }},
            "execution_order": factory.REQUIRED_STAGES, "candidates": [],
            "initial_residue": ["Coordinate-grid realization not supplied: this is the requested pile, not a plugin implementation.",
                                "Literal atlas inventory cannot read denied vendor directories or decode archive/PDF interiors.",
                                "The retained status snapshot reports zero cache entries; the inspected ordinary route_task path bypasses it. Broader forcing-trace/composition reuse is not witnessed.",
                                "Packet response weights count textual clauses/tokens; they are not automatically measured physical response.",
                                "Fresh refresh_changed replay sorted four files but recovered no module-import ancestry edges; shared-symbol neighbors are not those missing edges.",
                                "Plugin routing returned ACTUATION_REFUSED/under_specified for the inventory; direct exact tool APIs carried this intake."],
            "xi_t": {"source_snapshot": "SOURCE_SNAPSHOT_v0_1.json", "inventory": "ATLAS_REFERENCE_MANIFEST_v0_1.json",
                     "symbol_witnesses": "SOURCE_SYMBOL_WITNESSES_v0_1.json", "execution": "EXECUTION_CHAIN_v0_1.json",
                     "solver_replay": "SOLVER_REPLAY_v0_1.py", "solver_return": "evidence/refinement_0001/SOLVER_RESULT_v0_1.json",
                     "forcing_specification": "FORCING_MAP_SPEC_v0_1.md",
                     "refinement_parent": "evidence/refinement_0001/PARENT_ARTIFACTS_v0_1.json",
                     "refinement_execution": "evidence/refinement_0001/REFINEMENT_RETURN_v0_1.json"},
            "next_pressure": "Instantiate grid-supported recovery of existing tool/composition necessity from this refined pile; do not rebuild parent mechanisms or execute that implementation child during specification refinement."}
    spec["initial_residue"].append("Known tool basis is an admitted premise, not a newly complete enumeration; forcing traces and their executable checker remain to be recovered/instantiated.")
    write(HERE / "PILE_SPEC_v0_1.json", spec)
    receipt = factory.build_receipt(spec, {"sources": sources})
    write(HERE / "RATIO_CONSTRUENDI_RECEIPT_v0_1.json", receipt)
    (HERE / "PILE_READ_v0_1.md").write_text(factory.render_read(spec, receipt), encoding="utf-8")
    (HERE / "CONSTITUENT_LEDGER_v0_1.md").write_text("# Exact constituent ledger\n\n" + "\n".join(f"- `{c['id']}` -> `{c['maps_to_residents'][0]}`: {c['source_contribution']} ({c['reference']})" for c in constituents) + "\n", encoding="utf-8")
    assert receipt["specification"]["status"] == "VALID" and receipt["source_integrity"]["status"] == "VALID", receipt

    if "--refine-spec" in sys.argv:
        # Reuse retained diagnostic evidence; do not reread the full atlas corpus.
        summary = read(HERE / "BUILD_SUMMARY_v0_1.json")
        summary.update(sources=len(sources), residents=len(residents), hyperedges=len(edges),
                       closure=receipt["closure"], refinement="FORCING_MAP_SPECIFICATION",
                       diagnostic_evidence="RETAINED_NOT_REEXECUTED")
        write(HERE / "BUILD_SUMMARY_v0_1.json", summary)
        register_generation(spec, sources, receipt)
        print(json.dumps(summary, ensure_ascii=False))
        return

    # Exercise existing functions on this bounded evidence, never historical main().
    zoo = load(V1 / "EPOCH 5/specialized tools/run_epoch_5_theory_zoo_expansion_v0_1.py", "grid_zoo")
    index = read(SOURCE_ROWS[5][1])
    packet_path = next(Path(r["packet_path"]) for r in index["packets"] if r["theory_id"] == "P_lambdacdm")
    profile = zoo.build_profile(read(packet_path))
    write(HERE / "evidence/ZOO_PROFILE_REPLAY_v0_1.json", {"packet_path": str(packet_path), "packet_sha256": digest(packet_path), "profile": profile})
    cross = load(V1 / "tools/run_cross_lane_hessian_upgrade_v0_1.py", "grid_cross")
    replay = cross.build_receipt(*(cross.read_json(p) for p in [cross.COMPARE_JSON, cross.COMPARATOR_JSON, cross.DEBT_JSON, cross.USER_SIGMA_JSON, cross.NOUSER_SIGMA_JSON]))
    analytic_error = 0.0
    for vector_key, weight_key, matrix_key in [("vector_a_normalized", "sector_weights_a", "H_a"), ("vector_b_normalized", "sector_weights_b", "H_b")]:
        vector, weights, matrix = replay[vector_key], replay[weight_key], replay[matrix_key]
        for i in range(len(vector)):
            for j in range(len(vector)):
                analytic = (1 + abs(vector[i])) if i == j else 0.0
                analytic += sum(weights[g] for g, ids in replay["sector_indices"].items() if i in ids and j in ids)
                analytic_error = max(analytic_error, abs(matrix[i][j] - analytic))
    historical = read(V1 / "runs/cross_lane_hessian_upgrade_v0_1/cross_lane_hessian_upgrade_v0_1.json")
    replay["diagnostic"] = {"analytic_hessian_max_error": analytic_error, "historical_basis_equal": replay["basis"] == historical["basis"],
                            "historical_delta_max_error": max(abs(a-b) for ra,rb in zip(replay["Delta_H_transported"],historical["Delta_H_transported"]) for a,b in zip(ra,rb))}
    assert analytic_error < 1e-10
    write(HERE / "evidence/CROSS_LANE_HESSIAN_REPLAY_v0_1.json", replay)

    atlas = PIEDerivationAtlas(pie_root=V1, atlas_root=HERE / "evidence/bounded_atlas", sort_receipt=HERE / "NO_HISTORICAL_SORT_RECEIPT.json")
    delta = atlas.refresh_changed([V2 / "Fin/pie_runtime/lemma_cache.py", V2 / "Fin/pie_runtime/development_assistant.py", V2 / "Fin/pie_runtime/derivation_atlas.py", V2 / "Fin/tools/run_derivation_atlas_v0_1.py"])
    neighborhood = atlas.neighborhood([V2 / "Fin/pie_runtime/development_assistant.py"], max_artifacts=6, max_coordinates=40)
    write(HERE / "evidence/BOUNDED_ATLAS_REPLAY_v0_1.json", {"status": atlas.status(), "changed": list(delta.added), "neighborhood": neighborhood})
    sorter = load(V1 / "tools/provenance/pie_repository_sort_lineage_v0_1/run_pie_repository_sort_v0_1.py", "grid_sort")
    manifest = read(HERE / "ATLAS_REFERENCE_MANIFEST_v0_1.json")
    exact, name_distinctions = sorter.content_and_name_classes([dict(r, name=Path(r["path"]).name, placement={"status": "LITERAL_ATLAS_INTAKE"}) for r in manifest["files"]])
    write(HERE / "evidence/ATLAS_EXACT_SORT_2_v0_1.json", {"scope": "literal reference and atlas-named artifacts; not derived semantic equivalence", "same_content_classes": exact, "same_name_distinction_count": len(name_distinctions), "version_name_ancestry_used": False})
    test_names = ["test_hex_dec_lemma_cache_recovers_without_originating_receipt",
                  "test_lemma_cache_invalidates_when_authority_dependency_changes",
                  "test_obstruction_signature_ignores_question_instance"]
    test_command = [sys.executable, "-m", "unittest", *["test_pie_development_assistant.PIEDevelopmentAssistantTests." + n for n in test_names]]
    tests = subprocess.run(test_command, cwd=V2 / "Fin/tests", capture_output=True, text=True)
    write(HERE / "evidence/CACHE_TEST_RETURN_v0_1.json", {"command": test_command, "cwd": str(V2 / "Fin/tests"), "return_code": tests.returncode, "stdout": tests.stdout, "stderr": tests.stderr, "scope": "three existing cache unit tests, using temporary fixtures; not world-certified solved-cell integration"})
    assert tests.returncode == 0
    response = load(V1 / "EPOCH 5/specialized tools/run_epoch_5_lambdacdm_sm_response_hessian_v0_1.py", "grid_response")
    write(HERE / "evidence/EXISTING_COORDINATE_CHARTS_v0_1.json", {
        "zoo": {"axes": zoo.COMPARE_COORDS, "units": "dimensionless structural count-response conventions", "field_paths": zoo.coordinate_paths()},
        "cross_lane": {"axes": replay["basis"], "scales": replay["normalization_scales"], "sector_indices": replay["sector_indices"], "step": replay["step"]},
        "packet_response": {"coordinate_spec_lcdm": response.coordinate_spec("P_lambdacdm"),
                            "coordinate_spec_sm": response.coordinate_spec("P_standard_model"), "groups": response.GROUPS},
        "derivation_incidence": {"coordinate_kinds": sorted(__import__("pie_runtime.derivation_atlas", fromlist=["RELATIONAL_COORDINATE_KINDS"]).RELATIONAL_COORDINATE_KINDS),
                                 "bounded_labels": neighborhood["coordinates"], "basis_policy": "sparse witnessed incidence; no fixed global dimension specified here"},
        "boundary": "These are recovered charts. This intake does not assert an unimplemented transition between them."})
    summary = {"sources": len(sources), "residents": len(residents), "hyperedges": len(edges), "closure": receipt["closure"],
               "atlas_text_files": manifest["matching_text_file_count"], "atlas_occurrences": manifest["occurrence_count"],
               "atlas_named_paths": manifest["atlas_named_path_count"], "exact_duplicate_classes": len(exact),
               "zoo_dimension": len(profile["shared_coordinate_basis"]), "zoo_axes": profile["shared_coordinate_basis"],
               "cross_lane_dimension": len(replay["basis"]), "cross_lane_axes": replay["basis"],
               "hessian_replay": replay["diagnostic"], "bounded_atlas_artifacts": len(neighborhood["artifacts"])}
    write(HERE / "BUILD_SUMMARY_v0_1.json", summary)
    # Recover symbol-to-source locations instead of relying on narrative labels.
    witnesses = []
    for ident, path, role, contribution in SOURCE_ROWS:
        if path.suffix != ".py":
            continue
        source_text = path.read_text(encoding="utf-8-sig")
        for node in ast.walk(ast.parse(source_text)):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                witnesses.append({"source_id": "coordinate_grid::" + ident, "path": str(path),
                                  "sha256": digest(path), "symbol": node.name, "start_line": node.lineno,
                                  "end_line": node.end_lineno})
    write(HERE / "SOURCE_SYMBOL_WITNESSES_v0_1.json", {"scope": "exact syntactic symbol locations; no semantic equivalence inferred", "symbols": witnesses})
    demand_rows = []
    demand_words = ("question", "purpose", "pressure", "required", "needs", "why", "must", "absent", "gate")
    for row in manifest["files"]:
        path = REPO / row["path"]
        if not row["text_occurrences"] or path.suffix.lower() not in {".md", ".txt"}:
            continue
        text_lines = path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
        locations = set()
        for i, line in enumerate(text_lines):
            if "atlas" in line.lower():
                locations.update(range(max(0, i-8), min(len(text_lines), i+9)))
        for i in sorted(locations):
            if any(w in text_lines[i].lower() for w in demand_words):
                demand_rows.append({"path": row["path"], "snapshot_sha256": row["sha256"], "line_number": i+1,
                                    "excerpt": "\n".join(text_lines[max(0,i-1):min(len(text_lines),i+3)])[:1400],
                                    "status": "LEXICAL_DEMAND_CANDIDATE_NOT_CAUSAL_ATTRIBUTION"})
    write(HERE / "ATLAS_DEMAND_CLAUSES_v0_1.json", {"scope": "declaration candidates near literal atlas in readable Markdown/text; no guessed motives or path-based families", "rows": demand_rows})
    write(HERE / "EXECUTION_CHAIN_v0_1.json", {
        "scope": "new pile intake and bounded diagnostics; not core promotion or coordinate-grid realization",
        "route": ["pie_route_task inventory boundary returns recorded", "Serena symbol and source recovery",
                  "rg literal atlas inventory with offsets and hashes", "existing exact-content Sort_2",
                  "source-supported Ratio Construendi resident/hyperedge compilation",
                  "existing zoo build_profile replay", "existing cross-lane build_receipt replay and analytic Hessian check",
                  "existing atlas refresh_changed and native Sort_2 on four files", "three existing cache tests",
                  "domain solver item 50 plus eight boundary checks; replay/returns saved", "return one completed pile action"],
        "readouts": ["BUILD_SUMMARY_v0_1.json", "RATIO_CONSTRUENDI_RECEIPT_v0_1.json", "evidence/SOLVER_RESULT_v0_1.json"],
        "residue": spec["initial_residue"] + ["Fresh incremental atlas replay recovered no module-import ancestry edges."],
    })

    register_generation(spec, sources, receipt)
    print(json.dumps(summary, ensure_ascii=False))


def register_generation(spec, sources, receipt):
    # Register this pile only, preserving every other pile and source entry.
    registry_path = V2 / "piles/registry/constraint_pile_registry_v0_1.json"
    registry = read(registry_path)
    entry = {"pile_id": HERE.name, "historical_parent_epoch": spec["historical_parent_epoch"], "historical_parent_work": "same_same_theory_zoo_atlas_ancestry_and_route_reuse",
             "spec_path": f"piles/{HERE.name}/PILE_SPEC_v0_1.json", "read_path": f"piles/{HERE.name}/PILE_READ_v0_1.md",
             "receipt_path": f"piles/{HERE.name}/RATIO_CONSTRUENDI_RECEIPT_v0_1.json", "status": "ACTIVE_CONSTRUCTION_SURFACE"}
    registry["piles"] = [e for e in registry["piles"] if e["pile_id"] != HERE.name] + [entry]
    write(registry_path, registry)
    shared_path = V2 / "provenance/constraint_pile_source_snapshot_v0_1.json"
    shared = read(shared_path)
    added_ids = {s["source_id"] for s in sources}
    shared["sources"] = [s for s in shared["sources"] if s["source_id"] not in added_ids] + sources
    write(shared_path, shared)
    history = V2 / "runs/constraint_pile_factory_v0_1" / HERE.name
    generation = len(list(history.glob("generation_*.json"))) + 1 if history.exists() else 1
    receipt["generation"] = generation
    receipt["parent_receipt"] = str(history / f"generation_{generation-1:04d}_v0_1.json") if generation > 1 else None
    write(history / f"generation_{generation:04d}_v0_1.json", receipt)
    write(HERE / "RATIO_CONSTRUENDI_RECEIPT_v0_1.json", receipt)


if __name__ == "__main__":
    main()
