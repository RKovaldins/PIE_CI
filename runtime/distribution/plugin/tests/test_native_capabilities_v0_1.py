"""Behavioural tests of native discovery and owned chat transport; no model calls."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

PLUGIN = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('native_capability_test', PLUGIN / 'mcp_proxy/pie_native_capabilities_v0_1.py')
native = importlib.util.module_from_spec(spec)
spec.loader.exec_module(native)


class NativeCapabilitiesTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='PIE native capabilities ')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.plugin, self.state = self.root / 'plugin', self.root / 'owned-state'
        runtime = self.plugin / 'runtime/PIE_v1.0'
        registry = runtime / 'PIE_v2.0/Fin/spec/tool_operations_v0_1.json'
        registry.parent.mkdir(parents=True)
        self.rows = [{'identity': 'tools.example::build', 'kind': 'composition',
                     'intake': {'identity': 'pie.intake.example', 'description': 'Build one example',
                                'fields': {'arguments': {'type': 'object', 'required': ['value']}}},
                     'components': [{'input_port': 'DeclaredArguments', 'output_port': 'ToolReturn'}],
                     'interfaces': []}]
        registry.write_text(json.dumps({'operations': self.rows}), encoding='utf-8')
        (runtime / 'tools').mkdir()
        (runtime / 'tools/TOOL_REGISTRY_v0_13.json').write_text(json.dumps({'families': [{'family': 'example', 'members': ['example.py']}]}))
        self.call = Mock(return_value={'content': [{'type': 'text', 'text': 'actual prepared form'}]})

    def invoke(self, name, args):
        return native.handle(name, args, plugin=self.plugin, state=self.state, call=self.call)

    def bind(self, **kwargs):
        return self.invoke('pie_agent_bind', dict(session_id='ses_existing', owner='orchestrator', role='worker', scope='bounded-source-work', **kwargs))

    def test_registry_exposes_contract_not_execution(self):
        listing = self.invoke('pie_tools', {'action': 'list', 'query': 'example'})
        self.assertEqual(listing['operations'][0]['identity'], self.rows[0]['identity'])
        described = self.invoke('pie_tools', {'action': 'describe', 'identity': self.rows[0]['identity']})
        self.assertEqual(described['operation']['intake']['fields']['arguments']['required'], ['value'])
        self.assertFalse(described['execution_authorized'])
        self.call.assert_not_called()

    def test_prepare_consumes_exact_declared_form(self):
        self.invoke('pie_tools', {'action': 'prepare', 'identity': self.rows[0]['identity'], 'scope': 'one-task'})
        self.call.assert_called_once_with('pie_prepare_request', {'question': self.rows[0]['identity'], 'scope': 'one-task', 'context': {'intake': {'schema_id': 'pie.intake.example'}}})

    def test_unknown_identity_locates_discovery_not_missing_capability(self):
        result = self.invoke('pie_tools', {'action': 'describe', 'identity': 'guessed-name'})
        self.assertEqual(result['required_relation'], 'SELECT_INSTALLED_TOOL_IDENTITY')
        self.assertEqual(result['next_action']['tool'], 'pie_tools')
        self.call.assert_not_called()

    def test_paging_bound_is_enforced(self):
        with self.assertRaises(ValueError):
            self.invoke('pie_tools', {'action': 'list', 'limit': 4096})

    @patch.object(native, 'api')
    def test_binding_names_existing_chat_and_does_not_create_one(self, api):
        api.return_value = {'id': 'ses_existing', 'location': {'directory': str(self.root)}}
        bound = self.bind()
        self.assertEqual(bound['status'], 'EXISTING_CHAT_BOUND')
        self.assertFalse(bound['session_created'])
        api.assert_called_once_with('GET', '/api/session/ses_existing', server=None)
        self.assertEqual(self.bind()['binding_id'], bound['binding_id'])

    @patch.object(native, 'api')
    def test_wrong_returned_session_cannot_be_bound(self, api):
        api.return_value = {'id': 'ses_different'}
        with self.assertRaises(ValueError):
            self.bind()

    @patch.object(native, 'api')
    def test_dispatch_authority_owner_and_idempotent_ack(self, api):
        api.return_value = {'id': 'ses_existing'}
        bound = self.bind()
        request = dict(binding_id=bound['binding_id'], dispatch_id='work_001', owner='orchestrator',
                       message='Retrieve one exact source', write_scope=[], return_root='own-reply', user_authorized=True)
        with self.assertRaises(ValueError):
            self.invoke('pie_agent_dispatch', dict(request, owner='another-agent'))
        with self.assertRaises(ValueError):
            self.invoke('pie_agent_dispatch', dict(request, user_authorized=False))
        api.return_value = {'id': 'msg_ack', 'sessionID': 'ses_existing'}
        record = self.invoke('pie_agent_dispatch', request)
        self.assertEqual(record['state'], 'ACKNOWLEDGED')
        self.assertFalse(record['task_completed'])
        body = api.call_args.args[2]
        self.assertFalse(body['resume'])
        self.assertEqual(body['delivery'], 'queue')
        count = api.call_count
        self.assertEqual(self.invoke('pie_agent_dispatch', request), record)
        self.assertEqual(api.call_count, count)
        with self.assertRaises(ValueError):
            self.invoke('pie_agent_dispatch', dict(request, message='Different task'))

    @patch.object(native, 'api')
    def test_ambiguous_delivery_is_preserved_without_automatic_retry(self, api):
        api.return_value = {'id': 'ses_existing'}
        bound = self.bind()
        api.side_effect = TimeoutError('delivery not known')
        request = dict(binding_id=bound['binding_id'], dispatch_id='work_002', owner='orchestrator',
                       message='Bounded task', write_scope=[], return_root='own-reply', user_authorized=True)
        result = self.invoke('pie_agent_dispatch', request)
        self.assertEqual(result['state'], 'DELIVERY_UNKNOWN_DO_NOT_RETRY')
        count = api.call_count
        self.assertEqual(self.invoke('pie_agent_dispatch', request), result)
        self.assertEqual(api.call_count, count)

    @patch.object(native, 'api')
    def test_wrong_chat_acknowledgment_is_not_accepted_or_resent(self, api):
        api.return_value = {'id': 'ses_existing'}
        bound = self.bind()
        api.return_value = {'id': 'msg_wrong', 'sessionID': 'ses_another'}
        request = dict(binding_id=bound['binding_id'], dispatch_id='work_003', owner='orchestrator',
                       message='Bounded task', write_scope=[], return_root='own-reply', user_authorized=True)
        returned = self.invoke('pie_agent_dispatch', request)
        self.assertEqual(returned['state'], 'DELIVERY_UNKNOWN_DO_NOT_RETRY')
        count = api.call_count
        self.assertEqual(self.invoke('pie_agent_dispatch', request), returned)
        self.assertEqual(api.call_count, count)


if __name__ == '__main__':
    unittest.main()
