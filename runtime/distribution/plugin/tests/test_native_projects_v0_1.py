"""Receiver-schema and native-seam tests for the T07-derived project runtime."""
import importlib.util
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

PLUGIN = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('native_project_test_proxy', PLUGIN / 'mcp_proxy/pie_mcp_proxy_v0_1.py')
proxy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(proxy)


class NativeProjectTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='PIE receiver with spaces ')
        self.addCleanup(self.temp.cleanup)
        self.field = Path(self.temp.name).resolve()
        manifest = {'roots': {'field': '.', 'inbox': 'PIE_v2.0/coordination/inbox',
                             'projects': 'PIE_v2.0/projects'},
                    'roles': {'codex_orchestrators': 1, 'opencode_workers': 3}}
        (self.field / 'WORKSPACE.json').write_text(json.dumps(manifest), encoding='utf-8')

    def invoke(self, name, arguments):
        with patch.object(proxy, '_backend_roots', return_value=(self.field / 'state', self.field / 'PIE_v2.0', self.field)):
            result = proxy._call_tool(name, arguments)
        self.assertFalse(result.get('isError'), result)
        return json.loads(result['content'][0]['text'])

    def create(self):
        return self.invoke('pie_project_create', {'project_id': 'example', 'owner': 'codex-owner',
                                                 'tasks': [{'id': 'build'}]})

    def test_standard_receiver_manifest_places_projects_inside_inbox(self):
        result = self.create()
        expected = self.field / 'PIE_v2.0/coordination/inbox/projects/example'
        self.assertEqual(Path(result['project_root']), expected)
        self.assertTrue((expected / 'PROJECT.json').is_file())
        self.assertEqual(result['claims'], 'PIE_v2.0/coordination/inbox/projects/example/claims')
        self.assertFalse((self.field / 'PIE_v2.0/projects/example').exists())

    def test_project_scaffold_rebind_is_idempotent_not_an_overwrite(self):
        self.create()
        self.assertEqual(self.create()['status'], 'PROJECT_EXISTS_IDENTICAL')
        state = self.invoke('pie_project_state', {'project_id': 'example'})
        self.assertEqual(state['project_id'], 'example')

    def test_duplicate_claim_does_not_give_another_actor_claimant_authority(self):
        self.create()
        first = {'project_id': 'example', 'task_id': 'build', 'actor_name': 'first',
                 'session_id': 'ses_first', 'nonce': 'first'}
        self.assertEqual(self.invoke('pie_project_claim', first)['status'], 'CLAIM_CREATED')
        returned = self.invoke('pie_project_claim', dict(first, actor_name='second', session_id='ses_second'))
        self.assertEqual(returned['status'], 'CLAIM_TAKEN')
        self.assertFalse(returned['may_sign_as_claimant'])
        self.assertEqual(returned['observed_owner'], 'first')

    def test_native_tools_use_real_input_schema_not_unrecognized_schema_label(self):
        project_tools = [item for item in proxy.TOOLS if item['name'].startswith('pie_project_')]
        self.assertEqual({item['name'] for item in project_tools}, {
            'pie_project_create', 'pie_project_state', 'pie_project_claim',
            'pie_project_products', 'pie_project_contribution'})
        for item in project_tools:
            self.assertIn('inputSchema', item)
            self.assertNotIn('schema', item)
            self.assertNotIn('workspace', item['inputSchema']['properties'])

    def test_task_bound_to_one_chat_cannot_be_claimed_by_another(self):
        self.invoke('pie_project_create', {'project_id': 'assigned', 'owner': 'codex-owner',
            'tasks': [{'id': 'build', 'session': 'ses_assigned'}]})
        result = self.invoke('pie_project_claim', {'project_id': 'assigned', 'task_id': 'build',
            'actor_name': 'worker', 'session_id': 'ses_another', 'nonce': 'wrong-chat'})
        self.assertEqual(result['status'], 'TASK_SESSION_MISMATCH')

    def test_inbox_escape_is_refused_before_creating_project(self):
        (self.field / 'WORKSPACE.json').write_text(json.dumps({'roots': {'field': '.', 'inbox': '../outside'}}))
        returned = self.invoke('pie_project_create', {'project_id': 'escape', 'owner': 'codex-owner'})
        self.assertEqual(returned['status'], 'REFUSED_ESCAPE')

    def test_external_workspace_manifest_cannot_replace_bound_field(self):
        with patch.object(proxy, '_backend_roots', return_value=(self.field / 'state', self.field / 'PIE_v2.0', self.field)):
            returned = proxy._call_tool('pie_project_create', {'project_id': 'escape', 'owner': 'codex-owner',
                                                              'workspace_file': str(self.field.parent / 'foreign.json')})
        self.assertTrue(returned['isError'])

    def test_administrative_records_do_not_become_claimed_tasks(self):
        result = self.create()
        self.invoke('pie_project_claim', {'project_id': 'example', 'task_id': 'build',
            'actor_name': 'worker', 'session_id': 'ses_one', 'nonce': 'first'})
        root = Path(result['project_root'])
        (root / 'claims/build.released.json').write_text(json.dumps({
            'schema': 'pie-claim-release-v0.1', 'task_id': 'build', 'state': 'RELEASED'}))
        # A second file cannot override the canonical exclusive task claim.
        (root / 'claims/foreign.json').write_text(json.dumps({
            'schema': 'peer-claim', 'task_id': 'build', 'actor_name': 'intruder'}))
        state = self.invoke('pie_project_state', {'project_id': 'example'})
        self.assertEqual(state['claimed'], ['build'])
        self.assertEqual(state['tasks'][0]['claim']['owner'], 'worker')
        self.assertEqual(len(state['administrative_records']), 2)


class ContributionNativeTests(NativeProjectTests):
    """Synthetic domain; real native gateway, validator, immutable file returns."""

    def setUp(self):
        super().setUp()
        def bind(name, value):
            path = self.field / name
            path.write_text(json.dumps(value), encoding='utf-8')
            return {'path': name, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
        self.pile = bind('pile.json', {'pile_id': 'synthetic',
            'residents': [{'id': 'R_build', 'aptitudo': {'outputs': ['checked_artifact', 'comparison_face']}}],
            'hyperedges': [{'id': 'E_build'}], 'constituents': [],
            'candidate_contract': {'required_parts': ['construction_procedure']}})
        self.plan = bind('plan.json', {'label': 'SYNTHETIC_PLAN_NOT_EXECUTION'})
        artifact = bind('product.json', {'label': 'SYNTHETIC_PRODUCT'})
        self.result = self.invoke('pie_project_create', {'project_id': 'contributions', 'owner': 'codex-owner',
            'tasks': [{'id': 'build', 'session': 'ses_worker', 'capability_refs': ['R_build'],
                       'constraint_refs': ['E_build'], 'toy_tests': ['toy_1']}, {'id': 'other'}],
            'pile_ref': self.pile, 'plan_ref': self.plan,
            'scaffolding': [{'task_id': 'build', 'part': 'construction_procedure',
                             'interface': 'checked_artifact', 'destination': 'assembled/product.json'}]})
        self.invoke('pie_project_claim', {'project_id': 'contributions', 'task_id': 'build',
            'actor_name': 'worker', 'session_id': 'ses_worker', 'nonce': 'first'})
        self.record = {'schema': 'pie-contribution-binding-v0.1',
            'project_id': 'contributions', 'task_id': 'build', 'claimant': {'actor_name': 'worker'},
            'pile_ref': self.pile, 'plan_ref': self.plan,
            'capability_refs': ['R_build'], 'constraint_refs': ['E_build'], 'toy_test_id': 'toy_1',
            'built_artifact': {**artifact, 'origin': 'PRODUCED'},
            'contributes_to': {'part': 'construction_procedure', 'interface': 'checked_artifact'},
            'common_comparison_face': 'comparison_face', 'destination': 'assembled/product.json'}

    def contribute(self, action='validate', **changes):
        return self.invoke('pie_project_contribution', {
            'action': action, 'project_id': 'contributions', 'task_id': 'build',
            'actor_name': 'worker', 'session_id': 'ses_worker', 'record': self.record,
            'contribution_id': 'first', **changes})

    def test_complete_form_is_native_and_describable(self):
        with patch.object(proxy, '_backend_roots', side_effect=AssertionError('Discovery must not need a backend')):
            returned = proxy._call_tool('pie_project_contribution', {'action': 'describe'})
        self.assertFalse(returned.get('isError'), returned)
        result = json.loads(returned['content'][0]['text'])
        self.assertIn('contributes_to', result['record_contract']['properties'])
        self.assertFalse(result['performs_comparison'])

    def test_validate_uses_actual_receiver_roots(self):
        result = self.contribute()
        self.assertEqual(result['status'], 'CONTRIBUTION_VALID')
        self.assertFalse(result['performs_placement'])
        self.assertFalse((Path(self.result['project_root']) / 'contributions/first.json').exists())

    def test_submit_is_persistent_idempotent_and_not_placement(self):
        first = self.contribute('submit')
        second = self.contribute('submit')
        self.assertEqual(first['status'], 'VALIDATED_AWAITING_COMPARISON')
        self.assertEqual(first['receipt'], second['receipt'])
        self.assertFalse((self.field / 'assembled/product.json').exists())
        self.assertFalse(first['certification_performed'])
        state = self.invoke('pie_project_state', {'project_id': 'contributions'})
        self.assertEqual([r['id'] for r in state['contributions']], ['first'])

    def test_same_identity_cannot_replace_prior_consequence(self):
        self.contribute('submit')
        self.record['research_finding'] = {'attribution': 'synthetic-worker', 'statement': 'different return'}
        self.assertEqual(self.contribute('submit')['status'], 'CONTRIBUTION_DIVERGENT')

    def test_claimant_is_exact_task_not_last_claim_in_folder(self):
        self.invoke('pie_project_claim', {'project_id': 'contributions', 'task_id': 'other',
            'actor_name': 'other_worker', 'session_id': 'ses_other', 'nonce': 'second'})
        self.assertEqual(self.contribute()['status'], 'CONTRIBUTION_VALID')
        self.assertEqual(self.contribute(actor_name='other_worker')['status'], 'CLAIMANT_MISMATCH')

    def test_exact_chat_and_project_parent_are_required(self):
        self.assertEqual(self.contribute(session_id='ses_wrong')['status'], 'TASK_SESSION_MISMATCH')
        wrong = copy.deepcopy(self.record)
        wrong['plan_ref']['sha256'] = '0' * 64
        self.assertEqual(self.contribute(record=wrong)['status'], 'PROJECT_PARENT_MISMATCH')

    def test_stale_pile_and_artifact_are_not_submitted(self):
        (self.field / 'product.json').write_text('changed')
        self.assertEqual(self.contribute('submit')['status'], 'ARTIFACT_STALE')
        (self.field / 'pile.json').write_text('changed')
        self.assertEqual(self.contribute('submit')['status'], 'STALE_PILE_PARENT')

    def test_destination_must_match_seated_scaffolding(self):
        self.record['destination'] = 'elsewhere/product.json'
        self.assertEqual(self.contribute()['status'], 'UNSEATED_CONTRIBUTION')

    def test_missing_face_remains_constructive_obligation(self):
        self.record.pop('common_comparison_face')
        self.assertEqual(self.contribute()['status'], 'MISSING_COMPARISON_FACE')

    def test_certification_label_cannot_be_submitted_as_placement(self):
        self.record['placement'] = 'CERTIFICATION'
        self.assertEqual(self.contribute()['status'], 'MISLABELED_PLACEMENT')

    def test_unknown_toy_test_is_not_admitted(self):
        self.record['toy_test_id'] = 'invented'
        self.assertEqual(self.contribute()['status'], 'UNKNOWN_TOY_TEST')

    def test_missing_native_fields_return_form_diagnosis(self):
        result = self.invoke('pie_project_contribution', {'action': 'submit'})
        self.assertEqual(result['status'], 'MISSING_FIELD')


if __name__ == '__main__':
    unittest.main()
