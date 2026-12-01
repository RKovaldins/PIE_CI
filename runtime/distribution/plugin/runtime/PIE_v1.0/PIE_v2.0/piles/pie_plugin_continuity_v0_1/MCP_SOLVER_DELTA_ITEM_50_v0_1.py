# pyright: reportUndefinedVariable=false

"""Exact first-order MCP-Solver delta used by this pile.

This is a replay artifact, not a standalone program and not a second-order
plugin implementation.  It expects the bootstrap model's ``solver``, Z3
constructors, ``variables``, and ``export_solution`` to already exist.
"""

pie_continuity_seat_counts = {
    "K_core": 24,
    "O_operators": 15,
    "T_tools": 146,
    "A_orchestration": 49,
    "B_brain": 29,
    "Xi_lineage_storage": 10,
}
pie_continuity_seats = {
    name: Bool("pie_continuity_" + name + "_present")
    for name in pie_continuity_seat_counts
}
for seat in pie_continuity_seats.values():
    solver.add(seat)

pie_edge_core_operator = Bool("pie_edge_core_operator")
pie_edge_operator_tool = Bool("pie_edge_operator_tool")
pie_edge_tool_orchestration = Bool("pie_edge_tool_orchestration")
pie_edge_storage_orchestration = Bool("pie_edge_storage_orchestration")
pie_edge_orchestration_brain = Bool("pie_edge_orchestration_brain")
pie_edge_all_lineage = Bool("pie_edge_all_lineage")
pie_edge_typed_transport = Bool("pie_edge_typed_transport")
pie_storage_backed_continuity_required = Bool(
    "pie_storage_backed_continuity_required")

solver.add(pie_edge_core_operator == And(
    pie_continuity_seats["K_core"], pie_continuity_seats["O_operators"]))
solver.add(pie_edge_operator_tool == And(
    pie_continuity_seats["O_operators"], pie_continuity_seats["T_tools"]))
solver.add(pie_edge_tool_orchestration == And(
    pie_continuity_seats["T_tools"], pie_continuity_seats["A_orchestration"]))
solver.add(pie_storage_backed_continuity_required)
solver.add(pie_edge_storage_orchestration == And(
    pie_continuity_seats["A_orchestration"],
    pie_continuity_seats["Xi_lineage_storage"],
    pie_storage_backed_continuity_required,
))
solver.add(pie_edge_orchestration_brain == And(
    pie_continuity_seats["A_orchestration"], pie_continuity_seats["B_brain"]))
solver.add(pie_edge_all_lineage == And(
    *list(pie_continuity_seats.values()),
    pie_edge_storage_orchestration,
))

# The first-order specification fixes lifecycle order without claiming that
# the runtime currently implements it.
pie_begin_xi_order = Int("pie_begin_xi_order")
pie_dispatch_a_order = Int("pie_dispatch_a_order")
pie_world_return_order = Int("pie_world_return_order")
pie_commit_xi_order = Int("pie_commit_xi_order")
solver.add(pie_begin_xi_order == 0)
solver.add(pie_dispatch_a_order == 1)
solver.add(pie_world_return_order == 2)
solver.add(pie_commit_xi_order == 3)
pie_write_ahead_lifecycle_specified = Bool(
    "pie_write_ahead_lifecycle_specified")
solver.add(pie_write_ahead_lifecycle_specified == And(
    pie_begin_xi_order < pie_dispatch_a_order,
    pie_dispatch_a_order < pie_world_return_order,
    pie_world_return_order < pie_commit_xi_order,
))

pie_begin_xi_recorded = Bool("pie_begin_xi_recorded")
pie_dispatch_a_recorded = Bool("pie_dispatch_a_recorded")
pie_world_return_recorded = Bool("pie_world_return_recorded")
pie_commit_xi_recorded = Bool("pie_commit_xi_recorded")
pie_parent_recoverable = Bool("pie_parent_recoverable")
pie_successor_recoverable = Bool("pie_successor_recoverable")
pie_recoverable_process_lifecycle_implemented = Bool(
    "pie_recoverable_process_lifecycle_implemented")
solver.add(Not(pie_begin_xi_recorded))
solver.add(Not(pie_dispatch_a_recorded))
solver.add(Not(pie_world_return_recorded))
solver.add(Not(pie_commit_xi_recorded))
solver.add(Not(pie_parent_recoverable))
solver.add(Not(pie_successor_recoverable))
solver.add(pie_recoverable_process_lifecycle_implemented == And(
    pie_edge_storage_orchestration,
    pie_write_ahead_lifecycle_specified,
    pie_begin_xi_recorded,
    pie_dispatch_a_recorded,
    pie_world_return_recorded,
    pie_commit_xi_recorded,
    pie_parent_recoverable,
    pie_successor_recoverable,
))

pie_manual_serena_to_solver = Bool("pie_manual_serena_to_solver")
pie_manual_solver_to_host = Bool("pie_manual_solver_to_host")
solver.add(pie_manual_serena_to_solver)
solver.add(pie_manual_solver_to_host)
solver.add(pie_edge_typed_transport == And(
    Not(pie_manual_serena_to_solver),
    Not(pie_manual_solver_to_host),
))

pie_bridge_required = Bool("pie_bridge_required")
solver.add(pie_bridge_required == Not(pie_edge_typed_transport))

# BRAIN contains the prison array but is not reducible to it.  The two Z3
# projections must be independently compiled from the same current authority.
pie_brain_components = {
    "Q_prison_array": Bool("pie_brain_Q_prison_array_present"),
    "W_deterministic_warden": Bool("pie_brain_W_deterministic_warden_present"),
    "Z_plugin_projection": Bool("pie_brain_Z_plugin_projection_specified"),
    "Z_solver_projection": Bool("pie_brain_Z_solver_projection_present"),
    "S_code_serena": Bool("pie_brain_S_code_serena_present"),
    "S_language_serena": Bool("pie_brain_S_language_serena_specified"),
    "mu_lineage_interface": Bool("pie_brain_mu_lineage_interface_specified"),
}
for component in pie_brain_components.values():
    solver.add(component)
pie_brain_specification_complete = Bool("pie_brain_specification_complete")
solver.add(pie_brain_specification_complete == And(
    *list(pie_brain_components.values())))

pie_live_solver_mutation_required = Bool("pie_live_solver_mutation_required")
pie_live_solver_candidate_active = Bool("pie_live_solver_candidate_active")
pie_plugin_z3_projection_implemented = Bool(
    "pie_plugin_z3_projection_implemented")
pie_solver_rebased_to_current_core_operators = Bool(
    "pie_solver_rebased_to_current_core_operators")
pie_current_core_anchor_bound = Bool("pie_current_core_anchor_bound")
pie_current_operator_anchor_bound = Bool("pie_current_operator_anchor_bound")
pie_finished_pile_anchor_bound = Bool("pie_finished_pile_anchor_bound")
pie_dual_z3_sync_required = Bool("pie_dual_z3_sync_required")
pie_dual_z3_sync_verified = Bool("pie_dual_z3_sync_verified")
pie_brain_model_gate = Bool("pie_brain_model_gate")
pie_orchestration_update_specified = Bool(
    "pie_orchestration_update_specified")
pie_orchestration_brain_interface_typed = Bool(
    "pie_orchestration_brain_interface_typed")
pie_orchestration_solver_update_certified = Bool(
    "pie_orchestration_solver_update_certified")

solver.add(pie_live_solver_mutation_required)
# Loading this item into the live solver is the working candidate mutation.
solver.add(pie_live_solver_candidate_active)
solver.add(Not(pie_plugin_z3_projection_implemented))
solver.add(Not(pie_solver_rebased_to_current_core_operators))
solver.add(Not(pie_current_core_anchor_bound))
solver.add(Not(pie_current_operator_anchor_bound))
solver.add(Not(pie_finished_pile_anchor_bound))
solver.add(pie_dual_z3_sync_required)
solver.add(pie_dual_z3_sync_verified == And(
    pie_plugin_z3_projection_implemented,
    pie_solver_rebased_to_current_core_operators,
    pie_current_core_anchor_bound,
    pie_current_operator_anchor_bound,
    pie_finished_pile_anchor_bound,
))
solver.add(pie_brain_model_gate == And(
    pie_dual_z3_sync_required,
    pie_dual_z3_sync_verified,
))
solver.add(pie_orchestration_update_specified)
solver.add(pie_orchestration_brain_interface_typed)

# Ingested Serena-LANGUAGE source and conjugate specification pattern.
pie_serena_nl_source_pile_admitted = Bool(
    "pie_serena_nl_source_pile_admitted")
pie_language_number_invariant_exact = Bool(
    "pie_language_number_invariant_exact")
pie_language_hessian_toy_passed = Bool("pie_language_hessian_toy_passed")
pie_language_distinct_residue_observed = Bool(
    "pie_language_distinct_residue_observed")
pie_language_general_document_invariant_forced = Bool(
    "pie_language_general_document_invariant_forced")
pie_language_arbitrary_exterior_selected = Bool(
    "pie_language_arbitrary_exterior_selected")
pie_conjugacy_pattern_specified = Bool("pie_conjugacy_pattern_specified")
pie_conjugacy_involutive = Bool("pie_conjugacy_involutive")
pie_conjugacy_whole_conserved = Bool("pie_conjugacy_whole_conserved")
pie_conjugacy_diagonal_blocks_swap = Bool(
    "pie_conjugacy_diagonal_blocks_swap")
pie_conjugacy_interface_fixed = Bool("pie_conjugacy_interface_fixed")
pie_conjugacy_targeted_by_invariant = Bool(
    "pie_conjugacy_targeted_by_invariant")
pie_conjugacy_core_contract_defined = Bool(
    "pie_conjugacy_core_contract_defined")
pie_conjugacy_operator_contract_defined = Bool(
    "pie_conjugacy_operator_contract_defined")
pie_conjugacy_tool_contract_defined = Bool(
    "pie_conjugacy_tool_contract_defined")
pie_conjugacy_typed_roles_distinct = Bool(
    "pie_conjugacy_typed_roles_distinct")
pie_conjugacy_brain_consumer_only = Bool(
    "pie_conjugacy_brain_consumer_only")
pie_conjugacy_orchestration_scheduler_only = Bool(
    "pie_conjugacy_orchestration_scheduler_only")
pie_conjugacy_tool_registered = Bool("pie_conjugacy_tool_registered")
pie_conjugacy_tool_callable = Bool("pie_conjugacy_tool_callable")
pie_conjugacy_binding_specification_seated = Bool(
    "pie_conjugacy_binding_specification_seated")
pie_conjugacy_core_operator_tool_bound = Bool(
    "pie_conjugacy_core_operator_tool_bound")
pie_brain_conjugate_model_pair_implemented = Bool(
    "pie_brain_conjugate_model_pair_implemented")
pie_orchestration_targeted_mutation_implemented = Bool(
    "pie_orchestration_targeted_mutation_implemented")
pie_language_translation_implementation_gate = Bool(
    "pie_language_translation_implementation_gate")

solver.add(pie_serena_nl_source_pile_admitted)
solver.add(pie_language_number_invariant_exact)
solver.add(pie_language_hessian_toy_passed)
solver.add(pie_language_distinct_residue_observed)
solver.add(Not(pie_language_general_document_invariant_forced))
solver.add(Not(pie_language_arbitrary_exterior_selected))
solver.add(pie_conjugacy_pattern_specified)
solver.add(pie_conjugacy_involutive)
solver.add(pie_conjugacy_whole_conserved)
solver.add(pie_conjugacy_diagonal_blocks_swap)
solver.add(pie_conjugacy_interface_fixed)
solver.add(pie_conjugacy_targeted_by_invariant)
solver.add(pie_conjugacy_core_contract_defined)
solver.add(pie_conjugacy_operator_contract_defined)
solver.add(pie_conjugacy_tool_contract_defined)
solver.add(pie_conjugacy_typed_roles_distinct)
solver.add(pie_conjugacy_brain_consumer_only)
solver.add(pie_conjugacy_orchestration_scheduler_only)
solver.add(Not(pie_conjugacy_tool_registered))
solver.add(Not(pie_conjugacy_tool_callable))
solver.add(pie_conjugacy_binding_specification_seated == And(
    pie_conjugacy_core_contract_defined,
    pie_conjugacy_operator_contract_defined,
    pie_conjugacy_tool_contract_defined,
    pie_conjugacy_typed_roles_distinct,
    pie_conjugacy_brain_consumer_only,
    pie_conjugacy_orchestration_scheduler_only,
))
solver.add(pie_conjugacy_core_operator_tool_bound == And(
    pie_conjugacy_binding_specification_seated,
    pie_conjugacy_tool_registered,
    pie_conjugacy_tool_callable,
))
solver.add(Not(pie_brain_conjugate_model_pair_implemented))
solver.add(Not(pie_orchestration_targeted_mutation_implemented))
solver.add(pie_language_translation_implementation_gate == And(
    pie_language_general_document_invariant_forced,
    pie_language_arbitrary_exterior_selected,
    pie_brain_conjugate_model_pair_implemented,
    pie_orchestration_targeted_mutation_implemented,
))

# A restored parent is an observed state, not proof that the update was lawful.
pie_data_returned_as_pressure = Bool("pie_data_returned_as_pressure")
pie_data_provenance_bound = Bool("pie_data_provenance_bound")
pie_survivor_fiber_changed = Bool("pie_survivor_fiber_changed")
pie_minimal_basis_changed = Bool("pie_minimal_basis_changed")
pie_bound_witness_changed = Bool("pie_bound_witness_changed")
pie_carried_residue_changed = Bool("pie_carried_residue_changed")
pie_construction_face_changed = Bool("pie_construction_face_changed")
pie_useful_data_found = Bool("pie_useful_data_found")
pie_core_update_need = Bool("pie_core_update_need")
pie_candidate_entered_update = Bool("pie_candidate_entered_update")
pie_update_survival_decided = Bool("pie_update_survival_decided")
pie_candidate_promoted = Bool("pie_candidate_promoted")
pie_typed_residue_emitted = Bool("pie_typed_residue_emitted")
pie_protected_bootstrap_restored = Bool("pie_protected_bootstrap_restored")
pie_update_route_bypassed = Bool("pie_update_route_bypassed")
pie_update_decision_valid = Bool("pie_update_decision_valid")
solver.add(pie_data_returned_as_pressure)
solver.add(pie_data_provenance_bound)
solver.add(Not(pie_survivor_fiber_changed))
solver.add(Not(pie_minimal_basis_changed))
solver.add(Not(pie_bound_witness_changed))
solver.add(pie_carried_residue_changed)
solver.add(pie_construction_face_changed == Or(
    pie_survivor_fiber_changed,
    pie_minimal_basis_changed,
    pie_bound_witness_changed,
    pie_carried_residue_changed,
))
solver.add(pie_useful_data_found == And(
    pie_data_returned_as_pressure,
    pie_data_provenance_bound,
    pie_construction_face_changed,
))
solver.add(pie_core_update_need == pie_useful_data_found)
solver.add(pie_candidate_entered_update)
solver.add(Not(pie_update_survival_decided))
solver.add(Not(pie_candidate_promoted))
solver.add(Not(pie_typed_residue_emitted))
solver.add(pie_protected_bootstrap_restored)
solver.add(pie_update_route_bypassed == And(
    pie_useful_data_found,
    Not(pie_candidate_entered_update),
))
solver.add(pie_update_decision_valid == And(
    pie_candidate_entered_update,
    pie_update_survival_decided,
    Not(pie_candidate_promoted == pie_typed_residue_emitted),
))

# Every seat participates in one recoverable commit.  An unchanged seat uses
# an identity/recovery projection.  This is transactional coherence, not clock
# or lockstep synchronization; the old sync names remain compatibility aliases.
pie_update_transaction_opened = Bool("pie_update_transaction_opened")
pie_coherent_seats = {
    name: Bool("pie_coherent_" + name)
    for name in pie_continuity_seat_counts
}
pie_sync_seats = pie_coherent_seats
pie_all_seats_transactionally_coherent = Bool(
    "pie_all_seats_transactionally_coherent")
pie_all_seats_synchronized = pie_all_seats_transactionally_coherent
solver.add(pie_update_transaction_opened)
for coherent in pie_coherent_seats.values():
    solver.add(Not(coherent))
solver.add(pie_all_seats_transactionally_coherent == And(
    pie_recoverable_process_lifecycle_implemented,
    *list(pie_coherent_seats.values()),
))

pie_update_need_resolved = Bool("pie_update_need_resolved")
solver.add(pie_update_need_resolved == And(
    pie_update_decision_valid,
    pie_all_seats_transactionally_coherent,
))
solver.add(pie_orchestration_solver_update_certified == And(
    pie_live_solver_candidate_active,
    pie_brain_model_gate,
    pie_orchestration_update_specified,
    pie_orchestration_brain_interface_typed,
    pie_parent_recoverable,
    pie_update_need_resolved,
))

pie_first_order_dry_run = Bool("pie_first_order_dry_run")
pie_specification_frozen = Bool("pie_specification_frozen")
pie_second_order_started = Bool("pie_second_order_started")
pie_simulation_claimed_as_execution = Bool("pie_simulation_claimed_as_execution")
solver.add(pie_first_order_dry_run)
solver.add(pie_specification_frozen)
solver.add(Not(pie_second_order_started))
solver.add(Not(pie_simulation_claimed_as_execution))
solver.add(Implies(pie_second_order_started, pie_specification_frozen))

pie_first_order_specification_seated = Bool("pie_first_order_specification_seated")
solver.add(pie_first_order_specification_seated == And(
    *list(pie_continuity_seats.values()),
    pie_edge_core_operator,
    pie_edge_operator_tool,
    pie_edge_tool_orchestration,
    pie_edge_storage_orchestration,
    pie_edge_orchestration_brain,
    pie_edge_all_lineage,
    pie_brain_specification_complete,
    pie_live_solver_mutation_required,
    pie_dual_z3_sync_required,
    pie_orchestration_update_specified,
    pie_orchestration_brain_interface_typed,
    pie_serena_nl_source_pile_admitted,
    pie_language_number_invariant_exact,
    pie_language_hessian_toy_passed,
    pie_language_distinct_residue_observed,
    pie_conjugacy_pattern_specified,
    pie_conjugacy_involutive,
    pie_conjugacy_whole_conserved,
    pie_conjugacy_diagonal_blocks_swap,
    pie_conjugacy_interface_fixed,
    pie_conjugacy_targeted_by_invariant,
    pie_conjugacy_binding_specification_seated,
    pie_storage_backed_continuity_required,
    pie_write_ahead_lifecycle_specified,
    pie_first_order_dry_run,
    pie_specification_frozen,
    Not(pie_second_order_started),
    Not(pie_simulation_claimed_as_execution),
))

pie_terminal_close = Bool("pie_terminal_close")
solver.add(pie_terminal_close == And(
    pie_first_order_specification_seated,
    pie_recoverable_process_lifecycle_implemented,
    pie_brain_model_gate,
    pie_orchestration_solver_update_certified,
    pie_conjugacy_core_operator_tool_bound,
    pie_language_translation_implementation_gate,
    Or(Not(pie_core_update_need), pie_update_need_resolved),
))

variables["PIE_continuity_first_order_specification_seated"] = pie_first_order_specification_seated
variables["PIE_continuity_terminal_close"] = pie_terminal_close
variables["PIE_continuity_bridge_required"] = pie_bridge_required
variables["PIE_continuity_typed_transport_present"] = pie_edge_typed_transport
variables["PIE_brain_specification_complete"] = pie_brain_specification_complete
variables["PIE_brain_live_solver_mutation_required"] = pie_live_solver_mutation_required
variables["PIE_brain_live_solver_candidate_active"] = pie_live_solver_candidate_active
variables["PIE_brain_plugin_z3_projection_implemented"] = pie_plugin_z3_projection_implemented
variables["PIE_brain_solver_rebased_to_current_core_operators"] = pie_solver_rebased_to_current_core_operators
variables["PIE_brain_current_core_anchor_bound"] = pie_current_core_anchor_bound
variables["PIE_brain_current_operator_anchor_bound"] = pie_current_operator_anchor_bound
variables["PIE_brain_finished_pile_anchor_bound"] = pie_finished_pile_anchor_bound
variables["PIE_brain_dual_z3_sync_required"] = pie_dual_z3_sync_required
variables["PIE_brain_dual_z3_sync_verified"] = pie_dual_z3_sync_verified
variables["PIE_brain_model_gate"] = pie_brain_model_gate
variables["PIE_orchestration_update_specified"] = pie_orchestration_update_specified
variables["PIE_orchestration_brain_interface_typed"] = pie_orchestration_brain_interface_typed
variables["PIE_orchestration_solver_update_certified"] = pie_orchestration_solver_update_certified
variables["PIE_language_serena_nl_source_pile_admitted"] = pie_serena_nl_source_pile_admitted
variables["PIE_language_number_invariant_exact"] = pie_language_number_invariant_exact
variables["PIE_language_hessian_toy_passed"] = pie_language_hessian_toy_passed
variables["PIE_language_distinct_residue_observed"] = pie_language_distinct_residue_observed
variables["PIE_language_general_document_invariant_forced"] = pie_language_general_document_invariant_forced
variables["PIE_language_arbitrary_exterior_selected"] = pie_language_arbitrary_exterior_selected
variables["PIE_conjugacy_pattern_specified"] = pie_conjugacy_pattern_specified
variables["PIE_conjugacy_involutive"] = pie_conjugacy_involutive
variables["PIE_conjugacy_whole_conserved"] = pie_conjugacy_whole_conserved
variables["PIE_conjugacy_diagonal_blocks_swap"] = pie_conjugacy_diagonal_blocks_swap
variables["PIE_conjugacy_interface_fixed"] = pie_conjugacy_interface_fixed
variables["PIE_conjugacy_targeted_by_invariant"] = pie_conjugacy_targeted_by_invariant
variables["PIE_conjugacy_core_contract_defined"] = pie_conjugacy_core_contract_defined
variables["PIE_conjugacy_operator_contract_defined"] = pie_conjugacy_operator_contract_defined
variables["PIE_conjugacy_tool_contract_defined"] = pie_conjugacy_tool_contract_defined
variables["PIE_conjugacy_typed_roles_distinct"] = pie_conjugacy_typed_roles_distinct
variables["PIE_conjugacy_brain_consumer_only"] = pie_conjugacy_brain_consumer_only
variables["PIE_conjugacy_orchestration_scheduler_only"] = pie_conjugacy_orchestration_scheduler_only
variables["PIE_conjugacy_tool_registered"] = pie_conjugacy_tool_registered
variables["PIE_conjugacy_tool_callable"] = pie_conjugacy_tool_callable
variables["PIE_conjugacy_binding_specification_seated"] = pie_conjugacy_binding_specification_seated
variables["PIE_conjugacy_core_operator_tool_bound"] = pie_conjugacy_core_operator_tool_bound
variables["PIE_brain_conjugate_model_pair_implemented"] = pie_brain_conjugate_model_pair_implemented
variables["PIE_orchestration_targeted_mutation_implemented"] = pie_orchestration_targeted_mutation_implemented
variables["PIE_language_translation_implementation_gate"] = pie_language_translation_implementation_gate
variables["PIE_continuity_storage_backed_continuity_required"] = pie_storage_backed_continuity_required
variables["PIE_continuity_write_ahead_lifecycle_specified"] = pie_write_ahead_lifecycle_specified
variables["PIE_continuity_recoverable_process_lifecycle_implemented"] = pie_recoverable_process_lifecycle_implemented
variables["PIE_continuity_data_returned_as_pressure"] = pie_data_returned_as_pressure
variables["PIE_continuity_data_provenance_bound"] = pie_data_provenance_bound
variables["PIE_continuity_survivor_fiber_changed"] = pie_survivor_fiber_changed
variables["PIE_continuity_minimal_basis_changed"] = pie_minimal_basis_changed
variables["PIE_continuity_bound_witness_changed"] = pie_bound_witness_changed
variables["PIE_continuity_carried_residue_changed"] = pie_carried_residue_changed
variables["PIE_continuity_construction_face_changed"] = pie_construction_face_changed
variables["PIE_continuity_useful_data_found"] = pie_useful_data_found
variables["PIE_continuity_core_update_need"] = pie_core_update_need
variables["PIE_continuity_candidate_entered_update"] = pie_candidate_entered_update
variables["PIE_continuity_update_survival_decided"] = pie_update_survival_decided
variables["PIE_continuity_candidate_promoted"] = pie_candidate_promoted
variables["PIE_continuity_typed_residue_emitted"] = pie_typed_residue_emitted
variables["PIE_continuity_protected_bootstrap_restored"] = pie_protected_bootstrap_restored
variables["PIE_continuity_update_route_bypassed"] = pie_update_route_bypassed
variables["PIE_continuity_update_decision_valid"] = pie_update_decision_valid
variables["PIE_continuity_update_transaction_opened"] = pie_update_transaction_opened
variables["PIE_continuity_all_seats_transactionally_coherent"] = pie_all_seats_transactionally_coherent
variables["PIE_continuity_all_seats_synchronized"] = pie_all_seats_synchronized
variables["PIE_continuity_update_need_resolved"] = pie_update_need_resolved
variables["PIE_continuity_second_order_started"] = pie_second_order_started
variables["PIE_continuity_simulation_claimed_as_execution"] = pie_simulation_claimed_as_execution

if solver.check() == sat:
    export_solution(solver=solver, variables=variables)
else:
    export_solution(satisfiable=False, variables=variables)
