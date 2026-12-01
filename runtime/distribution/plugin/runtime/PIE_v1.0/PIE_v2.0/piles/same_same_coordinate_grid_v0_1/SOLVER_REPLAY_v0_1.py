# Append-only domain diagnostic. Does not replace bootstrap or promote core.
# Sources and purpose: SOURCE_SNAPSHOT_v0_1.json and USER_PRESSURE_v0_1.md.
# This checks the translated comparison/reuse/forcing boundaries, not a completed grid.
grid_route_admitted = Bool('coordinate_grid__route_admitted')
grid_result_certified = Bool('coordinate_grid__result_certified')
grid_result_witness = Bool('coordinate_grid__result_witness')
grid_hash_equal = Bool('coordinate_grid__hash_equal')
grid_equal_force = Bool('coordinate_grid__equal_force')
grid_equivalence_witness = Bool('coordinate_grid__equivalence_witness')
grid_common_face = Bool('coordinate_grid__common_face')
grid_transport_witness = Bool('coordinate_grid__transport_witness')
grid_pair_hessian_admitted = Bool('coordinate_grid__pair_hessian_admitted')
grid_within_lane_variance = Bool('coordinate_grid__within_lane_variance')
grid_lineage = Bool('coordinate_grid__lineage')
grid_runtime_participation = Bool('coordinate_grid__runtime_participation')
grid_global_basis_resolved = Bool('coordinate_grid__global_basis_resolved')
grid_global_transition_resolved = Bool('coordinate_grid__global_transition_resolved')
grid_implementation_complete = Bool('coordinate_grid__implementation_complete')

grid_laws = [
    # lemma_cache.route_admission/admit: no world or implementation claim.
    Implies(grid_result_certified, grid_result_witness),
    # Ratio Construendi 7: content identity is not an asserted equal-force class.
    Implies(grid_equal_force, grid_equivalence_witness),
    # P_same_same_comparator / gauge atlas: admission before pair subtraction.
    Implies(grid_pair_hessian_admitted, And(grid_common_face, grid_transport_witness)),
    # Current user pressure: unconnected artifacts do not participate in runtime.
    Implies(grid_runtime_participation, grid_lineage),
    # Pile is a construction pressure; its global coordinate chart is not supplied.
    Implies(grid_implementation_complete, And(grid_global_basis_resolved, grid_global_transition_resolved)),
]

# Leave the choice of global basis/metric free; do not choose it by SAT assignment.
solver.add(*grid_laws)
grid_tests = {}
for grid_test_name, grid_test_constraints, grid_expected in [
    ('route_without_result', [grid_route_admitted, Not(grid_result_certified)], sat),
    ('certification_without_witness', [grid_result_certified, Not(grid_result_witness)], unsat),
    ('same_bytes_without_equal_force', [grid_hash_equal, Not(grid_equal_force)], sat),
    ('variance_without_pair_admission', [grid_within_lane_variance, Not(grid_pair_hessian_admitted)], sat),
    ('hessian_without_transport', [grid_pair_hessian_admitted, Not(grid_transport_witness)], unsat),
    ('runtime_without_lineage', [grid_runtime_participation, Not(grid_lineage)], unsat),
    ('unfinished_grid', [Not(grid_global_basis_resolved), Not(grid_implementation_complete)], sat),
    ('complete_without_basis', [grid_implementation_complete, Not(grid_global_basis_resolved)], unsat),
]:
    grid_local_check = Solver()
    grid_local_check.add(*grid_laws, *grid_test_constraints)
    grid_observed = grid_local_check.check()
    grid_tests[grid_test_name] = {'observed': str(grid_observed), 'expected': str(grid_expected)}
    assert grid_observed == grid_expected, (grid_test_name, grid_observed)

# Refinement: current applicability/necessity is not inferred from cache proximity.
# These predicates are specification obligations, not asserted live witnesses.
force_dependencies_current = Bool('coordinate_grid__force_dependencies_current')
force_trace_discharged = Bool('coordinate_grid__force_trace_discharged')
force_transport_valid = Bool('coordinate_grid__force_transport_valid')
force_reuse_admitted = Bool('coordinate_grid__force_reuse_admitted')
force_necessity_claimed = Bool('coordinate_grid__force_necessity_claimed')
force_nonempty_fiber = Bool('coordinate_grid__force_nonempty_fiber')
force_consistent_premises = Bool('coordinate_grid__force_consistent_premises')
force_coverage_witness = Bool('coordinate_grid__force_coverage_witness')
force_single_witnessed_class = Bool('coordinate_grid__force_single_witnessed_class')
force_name_match = Bool('coordinate_grid__force_name_match')
force_known_realization = Bool('coordinate_grid__force_known_realization')
force_new_primitive_needed = Bool('coordinate_grid__force_new_primitive_needed')
force_composition_admitted = Bool('coordinate_grid__force_composition_admitted')
force_interface_witness = Bool('coordinate_grid__force_interface_witness')
force_laws = [
    Implies(force_reuse_admitted, And(force_dependencies_current,
                                    force_trace_discharged, force_transport_valid,
                                    grid_lineage)),
    Implies(force_necessity_claimed, And(force_nonempty_fiber,
                                       force_consistent_premises,
                                       force_coverage_witness,
                                       force_single_witnessed_class)),
    Implies(force_composition_admitted, force_interface_witness),
]
solver.add(*force_laws)
force_tests = {}
for force_test_name, force_test_constraints, force_expected in [
    ('name_match_not_force', [force_name_match, Not(force_necessity_claimed)], sat),
    ('reuse_without_trace', [force_reuse_admitted, Not(force_trace_discharged)], unsat),
    ('reuse_stale_dependencies', [force_reuse_admitted, Not(force_dependencies_current)], unsat),
    ('reuse_without_transport', [force_reuse_admitted, Not(force_transport_valid)], unsat),
    ('force_empty_fiber', [force_necessity_claimed, Not(force_nonempty_fiber)], unsat),
    ('force_inconsistent_premises', [force_necessity_claimed, Not(force_consistent_premises)], unsat),
    ('force_without_coverage', [force_necessity_claimed, Not(force_coverage_witness)], unsat),
    ('distinct_survivors_not_one_class', [force_necessity_claimed, Not(force_single_witnessed_class)], unsat),
    ('missing_trace_not_new_primitive', [force_known_realization, Not(force_trace_discharged), Not(force_new_primitive_needed)], sat),
    ('composition_without_interface', [force_composition_admitted, Not(force_interface_witness)], unsat),
    ('route_certificate_not_force', [grid_route_admitted, Not(force_necessity_claimed)], sat),
]:
    force_check = Solver()
    force_check.add(*grid_laws, *force_laws, *force_test_constraints)
    force_observed = force_check.check()
    force_tests[force_test_name] = {'observed': str(force_observed), 'expected': str(force_expected)}
    assert force_observed == force_expected, (force_test_name, force_observed)

# A finite declared fiber exercises actual elimination and ablation, not only flags.
# Candidate 1 supplies an arity-one response; candidate 2 supplies an arity-two
# response. Only the arity obligation is modeled, not either physical mechanism.
force_candidate_arity = Int('coordinate_grid__example_candidate_arity')
force_example_basis = Or(force_candidate_arity == 1, force_candidate_arity == 2)
for force_test_name, force_test_constraints, force_expected in [
    ('pair_demand_eliminates_unary', [force_candidate_arity == 2, force_candidate_arity == 1], unsat),
    ('pair_demand_retains_binary', [force_candidate_arity == 2], sat),
    ('ablate_pair_demand_restores_unary', [force_candidate_arity == 1], sat),
]:
    force_check = Solver()
    force_check.add(force_example_basis, *force_test_constraints)
    force_observed = force_check.check()
    force_tests[force_test_name] = {'observed': str(force_observed), 'expected': str(force_expected)}
    assert force_observed == force_expected, (force_test_name, force_observed)

variables.update({
    'coordinate_grid__law_count': IntVal(len(grid_laws)),
    'coordinate_grid__translation_checks': StringVal(str(grid_tests)),
    'coordinate_grid__certificate_scope': StringVal('SOURCE_DERIVED_BOUNDARY_DIAGNOSTIC_NOT_GRID_CERTIFICATION'),
    'coordinate_grid__pile': StringVal('same_same_coordinate_grid_v0_1'),
    'coordinate_grid__forcing_law_count': IntVal(len(force_laws)),
    'coordinate_grid__forcing_translation_checks': StringVal(str(force_tests)),
    'coordinate_grid__check_count': IntVal(len(grid_tests) + len(force_tests)),
    'coordinate_grid__forcing_scope': StringVal('SPECIFICATION_AND_FINITE_ARITY_DIAGNOSTIC_NOT_LIVE_FORCING_MAP'),
})
if solver.check() == sat:
    export_solution(solver=solver, variables=variables)
else:
    export_solution(satisfiable=False, variables=variables)
