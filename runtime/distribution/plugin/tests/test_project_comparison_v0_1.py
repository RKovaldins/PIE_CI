"""Real Z3/Hessian consumers through the native contribution dispatcher.

Synthetic labelled inputs; no model inference or production-domain claim.
"""
import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

PLUGIN = Path(__file__).resolve().parents[1]
V2 = PLUGIN.parents[1]
spec = importlib.util.spec_from_file_location('native_project_comparison_tests', PLUGIN / 'mcp_proxy/pie_project_runtime_v0_1.py')
runtime = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runtime)


class ComparisonTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='PIE comparison receiver with spaces ')
        self.addCleanup(self.tmp.cleanup)
        self.field = Path(self.tmp.name).resolve()
        self.ws = runtime.Workspace(self.field, {'agent_projects': 'inbox/projects'})
        self.pile = self.bind('pile.json', {'pile_id': 'SYNTHETIC',
            'residents': [{'id': 'R', 'aptitudo': {'outputs': ['artifact', 'face']}}],
            'hyperedges': [{'id': 'E', 'members': ['R']}], 'constituents': [],
            'candidate_contract': {'required_parts': ['construction_procedure']}})
        self.plan = self.bind('plan.json', {'label': 'SYNTHETIC_PLAN_NOT_EXECUTION'})
        source = self.bind('source.json', {'label': 'SYNTHETIC_FORMAL_SOURCE_NOT_EMPIRICAL'})
        eq = lambda a, b: {'op': 'eq', 'args': [a, b]}
        self.request = {'variables': {'inputs': 'Int', 'result': 'Int'},
            'scope': 'synthetic', 'gauge': 'toy', 'invariant': 'typed',
            'formal': [{'source': source, 'expression': eq({'var': 'inputs'}, 1)}],
            'goal': {'op': 'gt', 'args': [{'var': 'result'}, 1]}, 'alternative_ids': ['good', 'bad']}
        def candidate(name, value):
            relation = eq({'var': 'result'}, value)
            return {'schema': 'pie-runtime-contract-v0.1', 'identity': name,
                'description': 'SYNTHETIC_DECLARED_CONTRACT_NOT_EXECUTED', 'scope': 'synthetic',
                'gauge': 'toy', 'invariant': 'typed', 'variables': self.request['variables'],
                'parents': [source], 'dependencies': [source], 'precondition': True,
                'transition': relation, 'consequence': relation,
                'trace': {'construction': 'SYNTHETIC_CONSTRUCTOR_TRACE', 'premises': []},
                'mechanism': {'steps': [{'identity': name + '.step', 'implementation': source,
                    'symbol': 'synthetic', 'precondition': True, 'transition': relation, 'consequence': relation}],
                    'interfaces': []}}
        axes = [{'id': name, 'label': name, 'type': 'Real', 'unit': 'toy',
                 'value_convention': 'SYNTHETIC_TEST_COORDINATE'} for name in ['x', 'y']]
        self.chart = {'axes': axes, 'values': [2.0, 4.0], 'gauge': 'toy', 'invariant': 'typed'}
        self.artifact = self.bind('artifact.json', {'candidates': [candidate('good', 2), candidate('bad', 0)],
                                                  'chart': self.chart})
        self.refchart = self.bind('reference.json', {**self.chart, 'values': [1.0, 2.5]})
        self.parameters = self.bind('parameters.json', {'sectors': {'a': ['x'], 'b': ['y']}, 'step': 0.01})
        self.invoke('pie_project_create', {'project_id': 'toy', 'owner': 'owner', 'pile_ref': self.pile,
            'plan_ref': self.plan, 'tasks': [{'id': 'build', 'session': 'ses_toy'}],
            'scaffolding': [{'task_id': 'build', 'part': 'construction_procedure',
                             'interface': 'artifact', 'destination': 'assembled/artifact.json'}]})
        self.invoke('pie_project_claim', {'project_id': 'toy', 'task_id': 'build', 'actor_name': 'worker',
                                          'session_id': 'ses_toy', 'nonce': 'toy'})
        self.record = {'project_id': 'toy', 'task_id': 'build', 'claimant': {'actor_name': 'worker'},
            'pile_ref': self.pile, 'plan_ref': self.plan, 'capability_refs': ['R'], 'constraint_refs': ['E'],
            'built_artifact': {**self.artifact, 'origin': 'PRODUCED'},
            'contributes_to': {'part': 'construction_procedure', 'interface': 'artifact'},
            'destination': 'assembled/artifact.json', 'common_comparison_face': 'face'}
        result = self.invoke('pie_project_contribution', {**self.args(), 'action': 'submit', 'record': self.record})
        self.assertEqual(result['status'], 'VALIDATED_AWAITING_COMPARISON', result)

    def bind(self, name, value):
        path = self.field / name
        path.write_text(json.dumps(value), encoding='utf-8')
        return {'path': name, 'sha256': runtime.file_sha256(path)}

    def invoke(self, name, args):
        return runtime.handle(name, args, workspace=self.ws, runtime_root=V2)

    def args(self):
        return {'project_id': 'toy', 'task_id': 'build', 'actor_name': 'worker',
                'session_id': 'ses_toy', 'contribution_id': 'first'}

    def face(self, kind='forcing_request'):
        base = {'schema': 'pie-project-comparison-face-v0.1', 'type': kind,
            'project_id': 'toy', 'task_id': 'build', 'pile_ref': self.pile, 'plan_ref': self.plan,
            'artifact_ref': self.artifact, 'common_comparison_face': 'face'}
        if kind == 'forcing_request':
            return {**base, 'request': self.request, 'hyperedge_mapping': {'good': ['E'], 'bad': ['E']},
                'candidate_bindings': [{'source': self.artifact, 'pointer': '/candidates/0'},
                                       {'source': self.artifact, 'pointer': '/candidates/1'}]}
        return {**base, 'hyperedge_mapping': {'x': ['E'], 'y': ['E']},
            'chart_pair': {'charts': [{'source': self.artifact, 'pointer': '/chart'}, {'source': self.refchart}],
                           'parameters_source': self.parameters}}

    def compare(self, face=None, **changes):
        binding = self.bind('face.json', self.face() if face is None else face)
        return self.invoke('pie_project_contribution', {**self.args(), 'action': 'compare',
            'comparison_id': 'comparison', 'comparison_source': binding, **changes})

    def test_real_z3_survivor_and_exclusion_are_distinct_incident_readouts(self):
        result = self.compare()
        self.assertEqual(result['status'], 'COMPARED', result)
        self.assertEqual(result['actual']['survivors'], ['good'])
        self.assertEqual(result['actual']['excluded'][0]['identity'], 'bad')
        self.assertEqual([r['relation'] for r in result['hyperedges'][0]['readouts']],
                         ['SURVIVES_DECLARED_DEMAND', 'EXCLUDED'])
        self.assertFalse(result['actual']['execution_certified'])

    def test_real_hessian_retains_cross_axis_delta_and_implementation(self):
        result = self.compare(self.face('chart_pair'))
        self.assertEqual(result['status'], 'COMPARED', result)
        self.assertEqual(result['actual']['verdict'], 'MATCHED_SOURCE_BOUND_HESSIANS')
        self.assertEqual(len(result['actual']['delta_H']), 2)
        self.assertGreater(result['actual']['frobenius_delta'], 0)
        self.assertEqual(result['hyperedges'][0]['readouts'][0]['delta_H_row'], result['actual']['delta_H'][0])
        self.assertTrue(result['actual']['implementation']['sha256'])

    def test_comparison_is_immutable_recoverable_not_placement_or_certification(self):
        first = self.compare()
        self.assertEqual(first['receipt'], self.compare()['receipt'])
        self.assertFalse(first['certification_performed'])
        self.assertFalse((self.field / 'assembled/artifact.json').exists())
        state = self.invoke('pie_project_state', {'project_id': 'toy'})
        self.assertTrue(state['comparisons'][0]['inputs_current'])
        (self.field / 'source.json').write_text('changed')
        state = self.invoke('pie_project_state', {'project_id': 'toy'})
        self.assertFalse(state['comparisons'][0]['inputs_current'])

    def test_missing_face_exposes_form_not_failure_or_guessed_predicates(self):
        result = self.invoke('pie_project_contribution', {**self.args(), 'action': 'compare', 'comparison_id': 'missing'})
        self.assertEqual(result['required_relation'], 'BIND_SOURCE_BOUND_COMPARISON_FACE')
        self.assertIn('chart_pair', result['form']['properties'])

    def test_wrong_claimant_cannot_compare(self):
        self.assertEqual(self.compare(actor_name='intruder')['status'], 'CLAIMANT_MISMATCH')

    def test_stale_nested_source_is_not_compared(self):
        (self.field / 'source.json').write_text('changed')
        self.assertEqual(self.compare()['status'], 'INVALID_COMPARISON_SOURCE')

    def test_wrong_pile_authority_is_not_compared(self):
        face = self.face()
        face['plan_ref'] = self.pile
        result = self.compare(face)
        self.assertEqual(result['status'], 'NEEDS_BINDINGS')
        self.assertIn('COMPARISON_AUTHORITY_MISMATCH', result['diagnosis'])

    def test_undeclared_hyperedge_or_partial_mapping_not_inferred(self):
        face = self.face()
        face['hyperedge_mapping']['bad'] = ['invented']
        self.assertEqual(self.compare(face)['status'], 'NEEDS_BINDINGS')

    def test_unmatched_chart_returns_transport_obligation(self):
        self.refchart = self.bind('reference.json', {**self.chart, 'gauge': 'other'})
        result = self.compare(self.face('chart_pair'))
        self.assertEqual(result['status'], 'NEEDS_BINDINGS')
        self.assertEqual(result['required_relation'], 'MISSING_COMMON_FACE_TRANSPORT')

    def test_changed_face_cannot_overwrite_comparison(self):
        self.compare()
        face = self.face()
        face['request']['goal'] = True
        self.assertEqual(self.compare(face)['status'], 'COMPARISON_DIVERGENT')

    def test_stale_artifact_must_be_resubmitted_not_rehashed(self):
        (self.field / 'artifact.json').write_text('{}')
        self.assertEqual(self.compare()['status'], 'ARTIFACT_STALE')

    def test_inline_chart_adapter_cannot_execute_field_source(self):
        face = self.face('chart_pair')
        face['chart_pair']['charts'][0]['adapter'] = 'epoch5_zoo_profile'
        result = self.compare(face)
        self.assertEqual(result['status'], 'NEEDS_BINDINGS')
        self.assertIn('DERIVE_BOUND_CHART_ADAPTER_OR_TRANSPORT_FIRST', result['diagnosis'])


if __name__ == '__main__':
    unittest.main()
