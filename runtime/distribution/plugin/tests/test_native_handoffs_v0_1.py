"""Native model-visible contracts and transition reports, without model calls."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

PLUGIN = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('native_handoff_proxy', PLUGIN / 'mcp_proxy/pie_mcp_proxy_v0_1.py')
proxy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(proxy)


class NativeHandoffTests(unittest.TestCase):
    def test_authored_draft_points_to_its_actual_return_for_native_materialization(self):
        witness = {'path': 'actual-native-return.json', 'sha256': 'a' * 64}
        draft = {'port': 'AssistedPlanDraft', 'plan_drafted': True, 'packet': {'large': 'x' * 20000}}
        response = proxy._project_cell('owned-authoring', {'actual_consequence': {
            'passed': True, 'execution_witness': witness, 'actual_results': [{'port': 'PlanningInputs'}, draft]}})
        action = response['next_action']
        self.assertEqual(action['arguments']['question'], 'SavePlan')
        source = action['arguments']['context']['intake']['values']['draft_source']
        self.assertEqual(source, dict(witness, pointer='/actual_results/1'))
        self.assertNotIn('output', action['arguments']['context']['intake']['values'])
        self.assertEqual(response['routed_action']['actual_consequence']['output']['status'],
                         'SOURCE_BOUND_OUTPUT_EXCEEDS_INLINE_APERTURE')

    def test_installed_registry_discovery_does_not_depend_on_backend_readiness(self):
        with tempfile.TemporaryDirectory() as raw:
            plugin = Path(raw)
            runtime = plugin / 'runtime/PIE_v1.0'
            registry = runtime / 'PIE_v2.0/Fin/spec/tool_operations_v0_1.json'
            registry.parent.mkdir(parents=True)
            registry.write_text(json.dumps({'operations': []}), encoding='utf-8')
            (runtime / 'tools').mkdir()
            (runtime / 'tools/TOOL_REGISTRY_v0_13.json').write_text(json.dumps({'families': []}), encoding='utf-8')
            with patch.object(proxy, '_plugin_root', return_value=plugin), \
                    patch.object(proxy, '_backend_roots', side_effect=AssertionError('No backend needed')):
                response = proxy._call_tool('pie_tools', {'action': 'list'})
            self.assertFalse(response.get('isError'))
            self.assertEqual(json.loads(response['content'][0]['text'])['installed_operations'], 0)

    def test_native_tool_manifest_contains_actual_agent_and_registry_tools(self):
        tools = {item['name']: item for item in proxy.TOOLS}
        self.assertTrue({'pie_tools', 'pie_agent_bind', 'pie_agent_dispatch', 'pie_agent_status'} <= tools.keys())
        self.assertIn('session_id', tools['pie_agent_bind']['inputSchema']['required'])
        self.assertIn('user_authorized', tools['pie_agent_dispatch']['inputSchema']['required'])

    def test_located_intake_returns_actual_form_and_relation_without_execution(self):
        intake = {'status': 'NEEDS_BINDINGS', 'schema_id': 'pie.intake.fixture',
                  'required_relation': 'BIND_FIXTURE_SOURCE',
                  'form': {'required': ['source'], 'fields': {'source': {'type': 'object'}}}}
        next_action = {'tool': 'pie_prepare_request', 'arguments': {'question': 'Fixture'}}
        receipt = {'intake': intake, 'next_action': next_action}
        with patch.object(proxy, '_http', return_value=receipt) as backend:
            response = proxy._call_tool('pie_prepare_request', {'question': 'Fixture', 'scope': 'one-fixture'})
        value = json.loads(response['content'][0]['text'])
        diagnosis = value['construction_elaboration']
        self.assertEqual(diagnosis['diagnosis'], 'BIND_FIXTURE_SOURCE')
        self.assertEqual(diagnosis['target'], 'pie.intake.fixture')
        self.assertEqual(diagnosis['input_contract'], intake['form']['fields'])
        self.assertEqual(diagnosis['next_action'], next_action)
        self.assertFalse(backend.call_args.args[2]['execute_tools'])

    def test_reopen_reports_the_actual_target_and_boundary_relation(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            cell = 'pie-cell::fixture'
            record = {'outcome': 'REOPEN_CURRENT', 'files_outside_boundary': ['outside.py'],
                      'consequence': {'passed': True}}
            path = root / 'returns' / 'pie-cell__fixture.json'
            path.parent.mkdir()
            path.write_text(json.dumps(record), encoding='utf-8')
            with patch.object(proxy, '_http', return_value={'outcome': 'REOPEN_CURRENT'}), \
                    patch.object(proxy, '_backend_roots', return_value=(root, root, root)):
                response = proxy._call_tool('pie_return_result', {'active_cell_identity': cell,
                    'files_changed': [], 'result': {'passed': True}, 'unexpected_residue': []})
            self.assertEqual(response['content'][0]['text'], 'REOPEN_CURRENT')
            transition = response['structuredContent']['state_transition']
            self.assertEqual(transition['target'], cell)
            self.assertEqual(transition['reason_status'], 'LOCATED')
            self.assertEqual(transition['reasons'][0]['relation'], 'BIND_EFFECTS_TO_AUTHORIZED_BOUNDARY')
            self.assertFalse(transition['automatic_retry_authorized'])

    def test_missing_reopen_reason_is_not_invented(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            with patch.object(proxy, '_http', return_value={'outcome': 'REOPEN_CURRENT'}), \
                    patch.object(proxy, '_backend_roots', return_value=(root, root, root)):
                response = proxy._call_tool('pie_return_result', {'active_cell_identity': 'unlocated',
                    'files_changed': [], 'result': {'passed': True}, 'unexpected_residue': []})
            transition = response['structuredContent']['state_transition']
            self.assertEqual(transition['reason_status'], 'UNLOCATED_REOPEN_REASON')
            self.assertEqual(transition['reasons'], [])
            self.assertFalse(transition['automatic_retry_authorized'])


if __name__ == '__main__':
    unittest.main()
