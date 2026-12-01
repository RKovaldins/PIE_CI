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
    "Q_prison_array": 29,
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
pie_edge_orchestration_qwen = Bool("pie_edge_orchestration_qwen")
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
solver.add(pie_edge_orchestration_qwen == And(
    pie_continuity_seats["A_orchestration"], pie_continuity_seats["Q_prison_array"]))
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
solver.add(Not(pie_candidate_entered_update))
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
solver.add(Not(pie_update_transaction_opened))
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
    pie_edge_orchestration_qwen,
    pie_edge_all_lineage,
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
    Or(Not(pie_core_update_need), pie_update_need_resolved),
))

variables["PIE_continuity_first_order_specification_seated"] = pie_first_order_specification_seated
variables["PIE_continuity_terminal_close"] = pie_terminal_close
variables["PIE_continuity_bridge_required"] = pie_bridge_required
variables["PIE_continuity_typed_transport_present"] = pie_edge_typed_transport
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

