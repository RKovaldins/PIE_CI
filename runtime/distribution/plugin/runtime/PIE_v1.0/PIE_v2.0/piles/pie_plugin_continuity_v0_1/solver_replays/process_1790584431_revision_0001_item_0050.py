from z3 import String, StringVal
pie_zs_anchor_core = String('pie_zs_anchor_core')
pie_zs_anchor_operators = String('pie_zs_anchor_operators')
pie_zs_anchor_pile = String('pie_zs_anchor_pile')
pie_zs_constraint_identifiers = String('pie_zs_constraint_identifiers')
pie_zs_types = String('pie_zs_types')
pie_zs_transaction_identity = String('pie_zs_transaction_identity')
pie_zs_domain_id = String('pie_zs_domain_id')
pie_zs_model_role = String('pie_zs_model_role')
pie_zs_authority_owner = String('pie_zs_authority_owner')
pie_zs_closure_verdict = String('pie_zs_closure_verdict')
pie_zs_residue_verdict = String('pie_zs_residue_verdict')
pie_zs_witness_class = String('pie_zs_witness_class')
solver.add(pie_zs_anchor_core == StringVal('eda7b62fa597e2bbb9084954f6a2a0408f5547a4dd52f04f0bb4b742154675a3'))
solver.add(pie_zs_anchor_operators == StringVal('c81dad54c532d76a7f6ad8200e1d7c48025fa8b88e68bbc460e9c799dcf704b5'))
solver.add(pie_zs_anchor_pile == StringVal('5b2953681bcc164a3a6e936f66d2ab6df50c610969fdb1b5921a9a376b1aa4b4'))
solver.add(pie_zs_constraint_identifiers == StringVal('["operator_refinement","CoreMechanismPullUp::dispatch_request"]'))
solver.add(pie_zs_types == StringVal('{"command":"Cmd_A_to_B","comparison_interface":"chi_d","result":"Result_B_to_A"}'))
solver.add(pie_zs_transaction_identity == StringVal('"pie-tx::9aa20491a8804df5425ec56a"'))
solver.add(pie_zs_domain_id == StringVal('"plugin_development"'))
solver.add(pie_zs_model_role == StringVal('"ZS_DOMAIN_RESEARCH"'))
solver.add(pie_zs_authority_owner == StringVal('"PIEsolver.BRAIN"'))
solver.add(pie_zs_closure_verdict == StringVal('"OPEN"'))
solver.add(pie_zs_residue_verdict == StringVal('"CARRIED"'))
solver.add(pie_zs_witness_class == StringVal('"plugin_development"'))
export_solution(solver=solver, variables={
    'anchor_core': pie_zs_anchor_core,
    'anchor_operators': pie_zs_anchor_operators,
    'anchor_pile': pie_zs_anchor_pile,
    'coord_constraint_identifiers': pie_zs_constraint_identifiers,
    'coord_types': pie_zs_types,
    'coord_transaction_identity': pie_zs_transaction_identity,
    'coord_domain_id': pie_zs_domain_id,
    'coord_model_role': pie_zs_model_role,
    'coord_authority_owner': pie_zs_authority_owner,
    'coord_closure_verdict': pie_zs_closure_verdict,
    'coord_residue_verdict': pie_zs_residue_verdict,
    'coord_witness_class': pie_zs_witness_class,
})
