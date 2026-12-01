"""Existing-executor source handoffs: actual returns, authority and narrow dispatch."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

PLUGIN=Path(__file__).resolve().parents[1]


class SourceGatewayExecution(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='PIE gateway receipt ')
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        spec=importlib.util.spec_from_file_location('source_gateway_proxy', PLUGIN/'mcp_proxy/pie_mcp_proxy_v0_1.py')
        self.proxy=importlib.util.module_from_spec(spec); spec.loader.exec_module(self.proxy)
        self.native=SimpleNamespace(TOOLS=self.proxy._native_capability_api().TOOLS,
            handle=Mock(return_value={'status':'SOURCE_VIEW_BOUND','source_identity':'a'*64,
                                     'source_retrieval':{'status':'CONE_BOUND','cone_identity':'b'*64}}))
        self.target='pie_source_ingest'
        self.values={'url':'https://example.org/repo.git','kind':'git','paths':['module.py']}
        self.authorization=True
        self.ready=True
        self.roots=Mock(return_value=(self.root/'state',self.root/'field/PIE_v2.0',self.root/'field'))

    def receipt(self):
        action={'tool':self.target,'arguments':copy.deepcopy(self.values),
                'authority':'NATIVE_GATEWAY_AUTHORITY_UNCHANGED'}
        return {'intake':{'status':'NATIVE_ACTION_READY' if self.ready else 'NEEDS_BINDINGS',
                'schema_id':'pie.intake.gateway.'+self.target,'next_action':action},'next_action':action}

    def call(self, tool='pie_execute_contract', receipt=None):
        with patch.object(self.proxy,'_http',return_value=receipt or self.receipt()), \
             patch.object(self.proxy,'_native_capability_api',return_value=self.native), \
             patch.object(self.proxy,'_backend_roots',self.roots), \
             patch.object(self.proxy,'_plugin_root',return_value=PLUGIN):
            result=self.proxy._call_tool(tool,{'question':self.target,'scope':'fixture',
                'context':{'execution_authorized':self.authorization,'intake':{
                    'schema_id':'pie.intake.gateway.'+self.target,'values':self.values}}})
        text='\n'.join(c['text'] for c in result['content'] if c['type']=='text')
        try: output=json.loads(text)
        except ValueError: output=text
        return result,output

    def test_authorized_ingest_returns_capture_and_hash_bound_actual_receipt(self):
        result,output=self.call()
        self.assertFalse(result.get('isError'))
        self.assertEqual(output['intake']['status'],'NATIVE_ACTION_EXECUTED')
        self.assertEqual(output['native_execution']['result']['source_identity'],'a'*64)
        self.assertEqual(output['source_retrieval']['cone_identity'],'b'*64)
        self.native.handle.assert_called_once()
        self.roots.assert_called_once_with(timeout=15.0)
        self.assertEqual(self.native.handle.call_args.args[1]['_bound_field'],str(self.root/'field'))
        witness=output['native_execution']['execution_witness']
        data=Path(witness['path']).read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(),witness['sha256'])
        self.assertEqual(json.loads(data)['actual_results'][0],output['native_execution']['result'])
        self.assertTrue(output['routed_action']['actual_consequence']['passed'])

    def test_all_source_operations_use_the_existing_gateway_handler(self):
        for target,status in [('pie_source_inventory','SOURCE_INVENTORY'),
                              ('pie_source_select','SOURCE_VIEW_BOUND'),('pie_source_query','SCOPED_SERENA_RETURN')]:
            self.target=target; self.native.handle.reset_mock()
            self.native.handle.return_value={'status':status}
            result,output=self.call()
            self.assertFalse(result.get('isError'))
            self.assertEqual(output['native_execution']['tool'],target)
            self.native.handle.assert_called_once()

    def test_prepare_and_route_keep_a_callable_handoff_without_executing(self):
        for tool in ('pie_prepare_request','pie_route_task'):
            _,output=self.call(tool)
            self.assertEqual(output['intake']['status'],'NATIVE_ACTION_READY')
            self.assertEqual(output['next_action']['tool'],'pie_execute_contract')
            self.assertEqual(output['next_action']['arguments']['context']['intake']['values'],self.values)
            self.assertNotIn('native_execution',output)
        self.native.handle.assert_not_called()

    def test_authority_is_explicit_true_not_a_truthy_value(self):
        for value in (False,None,1,'true'):
            self.authorization=value
            result,output=self.call()
            self.assertTrue(result.get('isError'))
            self.assertIn('execution_authorized=true',output)
        self.native.handle.assert_not_called()

    def test_lifecycle_gateways_do_not_gain_automatic_execution(self):
        self.target='pie_hook_dispatch'
        _,output=self.call()
        self.assertEqual(output['intake']['status'],'NATIVE_ACTION_READY')
        self.assertEqual(output['next_action']['tool'],'pie_hook_dispatch')
        self.assertNotIn('native_execution',output)
        self.native.handle.assert_not_called()

    def test_incomplete_or_inconsistent_handoff_does_not_execute(self):
        for mutation in ('schema','action'):
            receipt=self.receipt()
            if mutation=='schema': receipt['intake']['schema_id']='other'
            else: receipt['next_action']={'tool':'pie_hook_dispatch','arguments':{}}
            result,_=self.call(receipt=receipt)
            self.assertTrue(result.get('isError'))
        self.ready=False
        _,output=self.call()
        self.assertEqual(output['intake']['status'],'NEEDS_BINDINGS')
        self.native.handle.assert_not_called()

    def test_failed_native_return_is_preserved_without_claiming_success(self):
        self.native.handle.return_value={'content':[{'type':'text','text':'source unavailable'}],'isError':True}
        result,output=self.call()
        self.assertTrue(result.get('isError'))
        self.assertEqual(output['native_execution']['status'],'RETURN_OPEN')
        witness=output['native_execution']['execution_witness']
        saved=json.loads(Path(witness['path']).read_bytes())
        self.assertFalse(saved['passed'])
        self.assertEqual(saved['mcp_return']['content'][0]['text'],'source unavailable')


if __name__=='__main__': unittest.main()
