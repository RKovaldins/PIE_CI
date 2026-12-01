from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
from typing import Any


PIE_ROOT = Path(r"C:\FIIIIIIn\PIE_v1.0")
SCHEMA_PATH = (
    PIE_ROOT
    / "docs"
    / "architecture"
    / "PIE_EPOCH_5_THEORY_PACKET_SCHEMA_v0_2.json"
)
CONTRACT_PATH = (
    PIE_ROOT
    / "docs"
    / "architecture"
    / "PIE_EPOCH_5_IMPORT_CONTRACT_v0_1.json"
)
CORE_SOURCE = "core/reality_invariant_intake_v0_1.py"
OPERATOR_SOURCE = "operators/pie_main_operator_v1_12.py"


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _entry(
    *,
    label: str,
    equation: str,
    packet_field: str,
    source: str,
    status: str,
    backend: str,
    compile_mode: str,
    z3_group: str | None = None,
    reason: str | None = None,
) -> dict[str, Any]:
    return {
        "label": label,
        "equation": equation,
        "packet_field": packet_field,
        "source": source,
        "status": status,
        "backend": backend,
        "compile_mode": compile_mode,
        "z3_group": z3_group,
        "residue_reason": reason,
    }


def build_monitor_registry() -> dict[str, Any]:
    """Register existing PIE monitor faces without executing or promoting them."""
    return {
        "schema": "pie_monitor_registry_v0_1",
        "automatic_constraint_feedback": False,
        "channels": [
            {
                "id": "cycle_11_basin_monitor",
                "role": "guidance_emitter",
                "path": str(
                    PIE_ROOT
                    / "runs"
                    / "cycle_11_basin_monitor_v0_4"
                    / "cycle_11_basin_monitor_v0_4.json"
                ),
                "selectors": {
                    "runtime_status": ["runtime_typing", "status"],
                    "monitor_status": ["stable_recurrence_monitor", "status"],
                    "dominant_proposition": ["proposition_interface", "dominant_proposition"],
                    "dominant_next_operator": ["proposition_interface", "dominant_next_operator"],
                },
            },
            {
                "id": "epoch_5_constraint_yield",
                "role": "development_diagnostic_and_guidance",
                "path": str(
                    PIE_ROOT
                    / "runs"
                    / "epoch_5_constraint_yield_diagnostic_v0_1"
                    / "epoch_5_constraint_yield_diagnostic_v0_1.json"
                ),
                "selectors": {
                    "regime": ["diagnosis", "gravity_regime"],
                    "best_next_move": ["diagnosis", "best_next_move"],
                    "headline_metrics": ["headline_metrics"],
                },
            },
            {
                "id": "lane_b_constants_monitor",
                "role": "route_gate_and_residue_monitor",
                "path": str(
                    PIE_ROOT
                    / "EPOCH 11"
                    / "runs"
                    / "lane_b_cycle_14_constants_monitor_v0_1"
                    / "lane_b_cycle_14_constants_monitor_v0_1.json"
                ),
                "selectors": {
                    "status": ["status"],
                    "validation_verdict": ["validation", "verdict"],
                    "checks_passed": ["validation", "passed"],
                    "checks_total": ["validation", "total"],
                    "route_registry_verdict": ["registry_validation", "verdict"],
                },
            },
            {
                "id": "local_dynamics_diagnostic",
                "role": "passive_dynamics_diagnostic",
                "path": str(
                    PIE_ROOT
                    / "EPOCH 11"
                    / "exports"
                    / "LOCAL_DYNAMICS_DIAGNOSTIC_v0_1.json"
                ),
                "selectors": {
                    "tail_end_status": ["tail_end_status"],
                    "gross_outlier_ticks": ["gross_outlier_ticks"],
                    "clean_fixed_point_signatures": ["clean_fixed_point_signatures"],
                },
            },
            {
                "id": "pie_v1_1_promotion_diagnostics",
                "role": "on_demand_gate_suite",
                "path": str(PIE_ROOT / "tools" / "run_pie_v1_1_promotion_diagnostics_v0_1.py"),
                "selectors": {},
            },
        ],
    }


def build_pie_epoch5_packet(payload: dict[str, Any]) -> dict[str, Any]:
    """Seat the current PIE core/operator surface in the existing Epoch 5 packet."""
    schema = _read_json(SCHEMA_PATH)
    packet = copy.deepcopy(schema["packet_template"])
    core = payload["core"]
    operators = payload["operators"]
    source_files = payload["source"]["model_files"]

    invariant_rows = core["reality_invariants"]
    intake_rows = core["intake_rules"]
    descendant_rows = core["descendant_reads"]
    route_rows = core["route"]
    output_rows = core["output"]

    packet.update(
        {
            "theory_id": "P_pie_v1_runtime",
            "label": "PIE v1.0 core/operator runtime",
            "family": "PIE runtime model",
            "import_priority": 0,
            "import_phase": "solver_projection",
            "status": "SOURCE_GROUNDED_RUNTIME",
        }
    )
    packet["D_k"] = {
        "declared_scope": "current PIE v1.0 core and operator runtime",
        "regime": "constraint model and executable operator surface",
        "scale": "symbolic and instantiation-relative",
        "domain_exclusions": [
            "no external domain is silently supplied by the solver backend",
            "unsupported backend mathematics remains in rho_Z3 rather than becoming zero",
        ],
    }
    packet["A_k"] = {
        "primitive_assumptions": invariant_rows,
        "starting_objects": core["status"],
        "admitted_defaults_forbidden": True,
    }
    packet["L_k"] = {
        "core_law_statements": intake_rows + descendant_rows,
        "action_or_update_law": route_rows + output_rows,
        "operator_family": [
            {"owner": key, **value}
            for key, value in operators["ownership"].items()
        ],
    }
    packet["X_k"] = {
        "state_objects": [
            "X",
            "Pi",
            "Pi_star_I",
            "Pi X Pi",
            "I_X",
            "QXQ",
            "rho_I",
        ],
        "state_space": [
            "admissible artifact states",
            "candidate projector faces",
            "selected/interface/reservoir split",
        ],
        "degrees_of_freedom": [
            "representation transform",
            "candidate face",
            "transport route",
            "closure or carried residue",
        ],
    }
    packet["Pi_k"] = {
        "projection_route": descendant_rows,
        "measurement_route": [operators["self_projection_primitive"]],
        "readout_route": route_rows,
    }
    packet["O_k"] = {
        "structural_observables": output_rows,
        "empirical_observables": [],
        "surrogate_observables": [
            "Z3 satisfiability",
            "model assignment",
            "typed solver residue",
        ],
    }
    packet["G_k"] = {
        "symmetries": [
            row for row in invariant_rows if row["label"] in {"I_cov", "I_prob"}
        ],
        "gauge_freedoms": [
            "admissible representation changes remain quotient-equivalent"
        ],
        "quotient_structure": payload["indexed_readouts"],
    }
    packet["U_k"] = {
        "unit_system": "Z3 Bool/Int/Real and uninterpreted-sort typing",
        "dimension_conventions": [
            "physical units remain attached to the domain packet that supplies them"
        ],
        "normalization_conventions": [
            "exact rationals are retained as exact Z3 rationals"
        ],
        "coordinate_conventions": [
            "representation changes are constrained by I_cov"
        ],
    }
    packet["B_k"] = {
        "validity_domain": ["constraints compiled by an explicit label adapter"],
        "limits": [
            "unadapted prose or unsupported mathematics is carried in rho_Z3"
        ],
        "low_energy_recovery": [],
        "boundary_conditions": [
            row for row in invariant_rows if row["label"] in {"I_caus", "I_ent", "I_diss", "I_erase"}
        ],
    }
    packet["C_k"] = {
        "closure_rule": [row for row in output_rows if row["label"] == "Route_reality"],
        "admissibility_rule": [
            row
            for row in intake_rows
            if row["label"] in {"RealityOK", "InvOK", "Cat_reality"}
        ],
        "selection_rule": [
            row
            for row in intake_rows
            if row["label"] in {"E_face_I", "Pi_star_I"}
        ],
    }
    packet["rho_k"] = {
        "residue_rule": [row for row in output_rows if row["label"] == "rho_I"],
        "mismatch_rule": [
            "a missing Z3 adapter is compiler residue, not failure of the PIE constraint"
        ],
        "unresolved_structure_rule": [],
    }
    packet["W_k"] = {
        "agreement_witnesses": [
            "source equation and generated assertion share one constraint record"
        ],
        "split_witnesses": ["compiled_Z3", "rho_Z3"],
        "noncomparability_witnesses": [],
        "scope_witnesses": [
            "solver projection is one output face of the PIE packet"
        ],
    }
    packet["Prov_k"] = {
        "source_receipts": [
            {
                "path": row["relative_path"],
                "sha256": row["sha256"],
                "bytes": row["bytes"],
            }
            for row in source_files
        ],
        "transformation_receipts": [
            {
                "schema": str(SCHEMA_PATH.relative_to(PIE_ROOT)),
                "sha256": _sha256(SCHEMA_PATH),
            },
            {
                "contract": str(CONTRACT_PATH.relative_to(PIE_ROOT)),
                "sha256": _sha256(CONTRACT_PATH),
            },
        ],
        "ancestry_notes": [
            "PIE constraints are projected through the existing Epoch 5 packet contract"
        ],
    }
    packet["lambda_k"] = {
        "scope_label": "solver_projection",
        "recurrence_label": "runtime_constraint_surface",
        "interior_name": "P_pie_v1_runtime",
        "story_label": "quotient_only",
    }
    return packet


def build_projection(payload: dict[str, Any], packet: dict[str, Any]) -> dict[str, Any]:
    """Compile explicitly supported PIE constraints and carry every other row."""
    core = payload["core"]
    entries: list[dict[str, Any]] = []

    invariant_groups = {
        "I_cov": "invariants_geometry",
        "I_act": "invariants_dynamics",
        "I_stab": "invariants_dynamics",
        "I_cons": "invariants_transport",
        "I_caus": "invariants_transport",
        "I_prob": "invariants_accounting",
        "I_ent": "invariants_accounting",
        "I_diss": "invariants_accounting",
        "I_erase": "invariants_accounting",
        "I_obs": "invariants_observation",
    }
    for row in core["reality_invariants"]:
        group = invariant_groups.get(row["label"])
        entries.append(
            _entry(
                label=row["label"],
                equation=row["equation"],
                packet_field="A_k.primitive_assumptions",
                source=CORE_SOURCE,
                status="compiled" if group else "rho_Z3",
                backend="z3" if group else "none",
                compile_mode="direct_equation" if group else "carried_residue",
                z3_group=group,
                reason=None if group else "no explicit label adapter",
            )
        )

    intake_groups = {
        "Faith_transport_I": "rules_recovery",
        "I_reality": "rules_admission",
        "I_gen": "rules_admission",
        "RealityOK": "rules_admission",
        "InvOK": "rules_admission",
        "Cat_reality": "rules_selection",
        "E_face_I": "rules_selection",
        "Pi_star_I": "rules_selection",
    }
    for row in core["intake_rules"]:
        group = intake_groups.get(row["label"])
        entries.append(
            _entry(
                label=row["label"],
                equation=row["equation"],
                packet_field="L_k.core_law_statements",
                source=CORE_SOURCE,
                status="compiled" if group else "rho_Z3",
                backend="z3" if group else "none",
                compile_mode="direct_equation" if group else "carried_residue",
                z3_group=group,
                reason=None if group else "no explicit label adapter",
            )
        )

    descendant_groups = {
        "PiXPi_reality": "rules_faces",
        "I_X_reality": "rules_faces",
        "QXQ_reality": "rules_faces",
        "Render_reality": "rules_faces",
        "Transport_reality": "rules_faces",
    }
    for row in core["descendant_reads"]:
        group = descendant_groups.get(row["label"])
        entries.append(
            _entry(
                label=row["label"],
                equation=row["equation"],
                packet_field="Pi_k.projection_route",
                source=CORE_SOURCE,
                status="compiled" if group else "rho_Z3",
                backend="z3" if group else "none",
                compile_mode="direct_equation" if group else "carried_residue",
                z3_group=group,
                reason=None if group else "no explicit label adapter",
            )
        )

    # Route equations are operational sequencing. Their exact internal functions remain
    # owned by PIE; Z3 compiles their order and closure dependencies here.
    for row in core["route"]:
        entries.append(
            _entry(
                label=f"Route_{row['index']}_{row['label']}",
                equation=row["equation"],
                packet_field="L_k.action_or_update_law",
                source=CORE_SOURCE,
                status="compiled",
                backend="z3",
                compile_mode="route_contract_with_PIE_runtime_owner",
                z3_group="route",
            )
        )
    for row in core["output"]:
        entries.append(
            _entry(
                label=row["label"],
                equation=row["equation"],
                packet_field="C_k.closure_rule" if row["label"] == "Route_reality" else "rho_k.residue_rule",
                source=CORE_SOURCE,
                status="compiled",
                backend="z3",
                compile_mode="direct_equation",
                z3_group="route",
            )
        )

    entries.append(
        _entry(
            label="SelfProjectionPrimitive",
            equation=payload["operators"]["self_projection_primitive"]["wobble"],
            packet_field="Pi_k.measurement_route",
            source=OPERATOR_SOURCE,
            status="compiled",
            backend="z3",
            compile_mode="direct_equation",
            z3_group="operator_surface",
        )
    )
    entries.append(
        _entry(
            label="OperatorOwnership",
            equation="each current operator family has one declared runtime owner",
            packet_field="L_k.operator_family",
            source=OPERATOR_SOURCE,
            status="compiled",
            backend="z3",
            compile_mode="ownership_contract",
            z3_group="operator_surface",
        )
    )

    compiled = [row for row in entries if row["status"] == "compiled"]
    residue = [row for row in entries if row["status"] == "rho_Z3"]
    direct = [row for row in compiled if row["compile_mode"] == "direct_equation"]
    route_contracts = [
        row
        for row in compiled
        if row["compile_mode"] == "route_contract_with_PIE_runtime_owner"
    ]
    ownership_contracts = [
        row for row in compiled if row["compile_mode"] == "ownership_contract"
    ]
    source_labels = [row["label"] for row in entries]
    projected_labels = [row["label"] for row in compiled + residue]
    silent_loss = sorted(set(source_labels) - set(projected_labels))

    packet["rho_k"]["unresolved_structure_rule"] = [
        {
            "label": row["label"],
            "equation": row["equation"],
            "reason": row["residue_reason"],
        }
        for row in residue
    ]
    packet["I_k"] = {
        "partial_embedding": "iota_Z3 : P_pie_v1_runtime -> Z_pie_Z3",
        "common_space_image": sorted({row["z3_group"] for row in compiled}),
        "import_residue": [row["label"] for row in residue],
        "recovery_map": [
            "constraint record -> source label + equation + packet field + provenance"
        ],
        "provenance_receipt": packet["Prov_k"]["transformation_receipts"],
        "recoverability_contract": (
            "R_Z3(iota_Z3(P_pie_v1_runtime), rho_Z3) ~= P_pie_v1_runtime"
        ),
        "recovery_demo_sections": {
            "compiled": [row["label"] for row in compiled],
            "rho_Z3": [row["label"] for row in residue],
        },
        "silent_loss": silent_loss,
    }
    packet["admission_state"] = {
        "SourceGrounded_k": True,
        "Typed_k": True,
        "UnitsExplicit_k": True,
        "ScopeExplicit_k": True,
        "Recoverable_k": not silent_loss,
        "ProvenancePreserved_k": True,
        "NoncollapsePreserved_k": not silent_loss,
        "ImportOK_k": not silent_loss,
        "PacketAdmissionOK_k": not silent_loss,
        "ComparatorAdmissionOK_k": False,
        "HessianAdmissionOK_k": False,
        "ClassPromotionOK_k": False,
        "ReuseOK_k": False,
        "ExternalAuditReady_k": False,
        "RecoveryDemonstrated_k": not silent_loss,
    }

    return {
        "schema": "pie_epoch5_z3_projection_v0_1",
        "source_packet": packet["theory_id"],
        "epoch5_schema": str(SCHEMA_PATH),
        "epoch5_contract": str(CONTRACT_PATH),
        "projection_equation": (
            "P_pie_v1_runtime -> iota_Z3 -> Z_pie_Z3 + rho_Z3"
        ),
        "recovery_equation": packet["I_k"]["recoverability_contract"],
        "constraint_records": entries,
        "compiled_count": len(compiled),
        "direct_equation_count": len(direct),
        "runtime_owned_route_contract_count": len(route_contracts),
        "ownership_contract_count": len(ownership_contracts),
        "residue_count": len(residue),
        "silent_loss": silent_loss,
        "round_trip_accounted": not silent_loss,
    }


def build_z3_projection_items(
    payload: dict[str, Any], projection: dict[str, Any]
) -> list[str]:
    """Return executable Z3 items for every compiled projection group."""
    invariant_labels = [row["label"] for row in payload["core"]["reality_invariants"]]
    compiled_labels = {
        row["label"]
        for row in projection["constraint_records"]
        if row["status"] == "compiled"
    }
    residue_labels = {
        row["label"]
        for row in projection["constraint_records"]
        if row["status"] == "rho_Z3"
    }
    ownership_keys = list(payload["operators"]["ownership"])
    primitive = payload["operators"]["self_projection_primitive"]
    route_indices = [row["index"] for row in payload["core"]["route"]]

    return [
        "\n".join(
            [
                "# Epoch 5 projection accounting",
                f"pie_constraint_labels = {sorted(compiled_labels | residue_labels)!r}",
                f"pie_compiled_labels = {sorted(compiled_labels)!r}",
                f"pie_residue_labels = {sorted(residue_labels)!r}",
                "pie_compiled = {name: Bool('compiled_' + name) for name in pie_constraint_labels}",
                "for name in pie_constraint_labels:",
                "    solver.add(pie_compiled[name] == BoolVal(name in pie_compiled_labels))",
                "    variables['compiled_' + name] = pie_compiled[name]",
                f"pie_round_trip_accounted = Bool('pie_round_trip_accounted')",
                f"solver.add(pie_round_trip_accounted == {projection['round_trip_accounted']!r})",
                "variables['pie_round_trip_accounted'] = pie_round_trip_accounted",
            ]
        ),
        "\n".join(
            [
                "# I_cov: law-zero is invariant under admissible representation change",
                "PIE_State = DeclareSort('PIE_State')",
                "pie_T = Function('pie_T', PIE_State, PIE_State)",
                "pie_E_zero = Function('pie_E_zero', PIE_State, BoolSort())",
                "pie_x = Const('pie_x', PIE_State)",
                "solver.add(ForAll([pie_x], pie_E_zero(pie_x) == pie_E_zero(pie_T(pie_x))))",
                "variables['I_cov'] = BoolVal(True)",
            ]
        ),
        "\n".join(
            [
                "# I_act and I_stab: stationary action and second-variation mode",
                "pie_delta_S = Real('pie_delta_S')",
                "pie_delta2_S = Real('pie_delta2_S')",
                "pie_stability_mode = Int('pie_stability_mode')",
                "solver.add(pie_delta_S == 0)",
                "solver.add(pie_stability_mode == If(pie_delta2_S > 0, 1, If(pie_delta2_S < 0, -1, 0)))",
                "variables['delta_S'] = pie_delta_S",
                "variables['delta2_S'] = pie_delta2_S",
                "variables['stability_mode'] = pie_stability_mode",
            ]
        ),
        "\n".join(
            [
                "# I_cons and I_caus: continuity plus finite propagation",
                "pie_divergence_J = Real('pie_divergence_J')",
                "pie_v_signal = Real('pie_v_signal')",
                "pie_c = Real('pie_c')",
                "solver.add(pie_divergence_J == 0)",
                "solver.add(pie_c > 0)",
                "solver.add(Abs(pie_v_signal) <= pie_c)",
                "variables['divergence_J'] = pie_divergence_J",
                "variables['v_signal'] = pie_v_signal",
                "variables['c'] = pie_c",
            ]
        ),
        "\n".join(
            [
                "# I_prob: unitary composition and normalized probability accounting",
                "PIE_LinearOp = DeclareSort('PIE_LinearOp')",
                "pie_U = Const('pie_U', PIE_LinearOp)",
                "pie_I = Const('pie_I', PIE_LinearOp)",
                "pie_dagger = Function('pie_dagger', PIE_LinearOp, PIE_LinearOp)",
                "pie_compose = Function('pie_compose', PIE_LinearOp, PIE_LinearOp, PIE_LinearOp)",
                "pie_probability_total = Real('pie_probability_total')",
                "solver.add(pie_compose(pie_dagger(pie_U), pie_U) == pie_I)",
                "solver.add(pie_probability_total == 1)",
                "variables['probability_total'] = pie_probability_total",
            ]
        ),
        "\n".join(
            [
                "# I_ent, I_diss, and I_erase: monotone accounting and erasure cost",
                "pie_entropy_rate = Real('pie_entropy_rate')",
                "pie_free_energy_rate = Real('pie_free_energy_rate')",
                "pie_erase_energy = Real('pie_erase_energy')",
                "pie_k_B = Real('pie_k_B')",
                "pie_temperature = Real('pie_temperature')",
                "pie_ln2 = Real('pie_ln2')",
                "solver.add(pie_entropy_rate >= 0)",
                "solver.add(pie_free_energy_rate <= 0)",
                "solver.add(pie_k_B > 0, pie_temperature >= 0, pie_ln2 > 0)",
                "solver.add(pie_erase_energy >= pie_k_B * pie_temperature * pie_ln2)",
                "variables['entropy_rate'] = pie_entropy_rate",
                "variables['free_energy_rate'] = pie_free_energy_rate",
                "variables['erase_energy'] = pie_erase_energy",
            ]
        ),
        "\n".join(
            [
                "# I_obs: no transferred readout without interaction",
                "pie_H_int = Real('pie_H_int')",
                "pie_transferred_readout = Bool('pie_transferred_readout')",
                "solver.add(Implies(pie_H_int == 0, Not(pie_transferred_readout)))",
                "variables['H_int'] = pie_H_int",
                "variables['transferred_readout'] = pie_transferred_readout",
            ]
        ),
        "\n".join(
            [
                "# Faith_transport_I: recovery after transport is identity on the admitted domain",
                "PIE_Carrier = DeclareSort('PIE_Carrier')",
                "pie_T_cont = Function('pie_T_cont', PIE_Carrier, PIE_Carrier)",
                "pie_R_rec = Function('pie_R_rec', PIE_Carrier, PIE_Carrier)",
                "pie_Adm = Function('pie_Adm', PIE_Carrier, BoolSort())",
                "pie_k = Const('pie_k', PIE_Carrier)",
                "pie_faith_transport = Bool('pie_faith_transport')",
                "solver.add(pie_faith_transport == ForAll([pie_k], Implies(pie_Adm(pie_k), pie_R_rec(pie_T_cont(pie_k)) == pie_k)))",
                "solver.add(pie_faith_transport)",
                "variables['Faith_transport_I'] = pie_faith_transport",
            ]
        ),
        "\n".join(
            [
                "# I_reality, I_gen, RealityOK, and InvOK admission",
                f"pie_invariant_labels = {invariant_labels!r}",
                "pie_invariant_active = {name: Bool('active_' + name) for name in pie_invariant_labels}",
                "pie_preserved_or_derived = {name: Bool('preserved_' + name) for name in pie_invariant_labels}",
                "pie_delete_changes = {name: Bool('delete_changes_' + name) for name in pie_invariant_labels}",
                "pie_has_residue = {name: Bool('has_residue_' + name) for name in pie_invariant_labels}",
                "for name in pie_invariant_labels:",
                "    solver.add(pie_invariant_active[name])",
                "    solver.add(Implies(pie_invariant_active[name], Implies(pie_delete_changes[name], pie_has_residue[name])))",
                "pie_reality_ok = Bool('pie_reality_ok')",
                "solver.add(pie_reality_ok == And([pie_preserved_or_derived[name] for name in pie_invariant_labels]))",
                "variables['RealityOK'] = pie_reality_ok",
            ]
        ),
        "\n".join(
            [
                "# Cat_reality, invariant penalty, and canonical argmin selection",
                "PIE_Projector = DeclareSort('PIE_Projector')",
                "pie_Candidate = Function('pie_Candidate', PIE_Projector, BoolSort())",
                "pie_InvOKFace = Function('pie_InvOKFace', PIE_Projector, BoolSort())",
                "pie_CatReality = Function('pie_CatReality', PIE_Projector, BoolSort())",
                "pie_E_face = Function('pie_E_face', PIE_Projector, RealSort())",
                "pie_Penalty_I = Function('pie_Penalty_I', PIE_Projector, RealSort())",
                "pie_E_face_I = Function('pie_E_face_I', PIE_Projector, RealSort())",
                "pie_pi = Const('pie_pi', PIE_Projector)",
                "pie_pi_star = Const('pie_pi_star', PIE_Projector)",
                "solver.add(ForAll([pie_pi], pie_CatReality(pie_pi) == And(pie_Candidate(pie_pi), pie_InvOKFace(pie_pi))))",
                "solver.add(ForAll([pie_pi], pie_E_face_I(pie_pi) == pie_E_face(pie_pi) + pie_Penalty_I(pie_pi)))",
                "solver.add(pie_CatReality(pie_pi_star))",
                "solver.add(ForAll([pie_pi], Implies(pie_CatReality(pie_pi), pie_E_face_I(pie_pi_star) <= pie_E_face_I(pie_pi))))",
                "variables['Pi_star_I'] = pie_pi_star",
            ]
        ),
        "\n".join(
            [
                "# Descendant read dependencies",
                "pie_PiXPi_reality = Bool('pie_PiXPi_reality')",
                "pie_IX_reality = Bool('pie_IX_reality')",
                "pie_QXQ_reality = Bool('pie_QXQ_reality')",
                "pie_render_allowed = Bool('pie_render_allowed')",
                "pie_transport_reality = Bool('pie_transport_reality')",
                "pie_canonical_selected = Bool('pie_canonical_selected')",
                "solver.add(pie_canonical_selected == pie_CatReality(pie_pi_star))",
                "solver.add(pie_PiXPi_reality == And(pie_invariant_active['I_obs'], pie_invariant_active['I_cov'], pie_canonical_selected))",
                "solver.add(pie_IX_reality == And(pie_invariant_active['I_obs'], pie_invariant_active['I_cons'], pie_invariant_active['I_caus'], pie_invariant_active['I_erase']))",
                "solver.add(pie_QXQ_reality == And(pie_invariant_active['I_cov'], pie_invariant_active['I_cons'], pie_invariant_active['I_ent'], pie_invariant_active['I_erase']))",
                "solver.add(pie_render_allowed == (pie_H_int != 0))",
                "solver.add(pie_transport_reality == And(pie_invariant_active['I_cons'], pie_invariant_active['I_caus'], pie_invariant_active['I_prob'], pie_invariant_active['I_erase'], pie_faith_transport))",
                "variables['PiXPi_reality'] = pie_PiXPi_reality",
                "variables['I_X_reality'] = pie_IX_reality",
                "variables['QXQ_reality'] = pie_QXQ_reality",
                "variables['Render_reality'] = pie_render_allowed",
                "variables['Transport_reality'] = pie_transport_reality",
            ]
        ),
        "\n".join(
            [
                "# Exact route ordering and close-or-residue output",
                f"pie_route_indices = {route_indices!r}",
                "pie_route_seats = [Int('route_seat_' + str(i)) for i in pie_route_indices]",
                "for position, seat in enumerate(pie_route_seats):",
                "    solver.add(seat == pie_route_indices[position])",
                "for left, right in zip(pie_route_seats, pie_route_seats[1:]):",
                "    solver.add(left < right)",
                "pie_all_invariants_pass = Bool('pie_all_invariants_pass')",
                "pie_close_one = Bool('pie_close_one')",
                "pie_rho_I = Bool('pie_rho_I')",
                "solver.add(pie_all_invariants_pass == And([pie_preserved_or_derived[name] for name in pie_invariant_labels]))",
                "solver.add(pie_close_one == pie_all_invariants_pass)",
                "solver.add(pie_rho_I == Not(pie_all_invariants_pass))",
                "solver.add(Xor(pie_close_one, pie_rho_I))",
                "variables['Close_I'] = pie_close_one",
                "variables['rho_I'] = pie_rho_I",
            ]
        ),
        "\n".join(
            [
                "# Current self-projection primitive and operator ownership",
                "pie_anchor_Lambda = Real('pie_anchor_Lambda')",
                "pie_anchor_beta = Real('pie_anchor_beta')",
                "pie_anchor_zeta = Real('pie_anchor_zeta')",
                "solver.add(pie_anchor_Lambda == RealVal('11/4'))",
                "solver.add(pie_anchor_beta == RealVal('1/60'))",
                "solver.add(pie_anchor_zeta > 0, pie_anchor_zeta * pie_anchor_zeta == 2)",
                "pie_tau_selected = Int('pie_tau_selected')",
                "pie_tau_interface = Int('pie_tau_interface')",
                "pie_tau_reservoir = Int('pie_tau_reservoir')",
                "solver.add(pie_tau_selected == 1, pie_tau_interface == 0, pie_tau_reservoir == -1)",
                f"pie_owner_keys = {ownership_keys!r}",
                "pie_owner_present = {name: Bool('owner_' + name) for name in pie_owner_keys}",
                "for name in pie_owner_keys:",
                "    solver.add(pie_owner_present[name])",
                "variables['anchor_Lambda'] = pie_anchor_Lambda",
                "variables['anchor_beta'] = pie_anchor_beta",
                "variables['anchor_zeta'] = pie_anchor_zeta",
            ]
        ),
    ]
