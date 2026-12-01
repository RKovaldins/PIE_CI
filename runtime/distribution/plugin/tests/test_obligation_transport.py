import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
SOURCE=Path(__file__).resolve().parents[1]/'mcp_proxy/pie_mcp_proxy_v0_1.py'
spec=importlib.util.spec_from_file_location('intake_proxy',SOURCE); proxy=importlib.util.module_from_spec(spec); spec.loader.exec_module(proxy)
class TransportTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        proxy._XI_ROOT_CACHE=Path(self.tmp.name); proxy.HOOK_THREADS.clear()
    def test_catalog_has_compiler_and_derivation_arguments(self):
        tools={t['name']:t for t in proxy.TOOLS}; self.assertIn('pie_prepare_request',tools); self.assertIn('pie_derive_gap',tools)
        fields=tools['pie_prepare_request']['inputSchema']['properties']['context']['properties']['intake']['properties']
        self.assertIn('schema_ref',fields); self.assertIn('values',fields)
    def test_route_and_prepare_send_compiler_entry(self):
        requests=[]
        def http(method,path,payload,timeout):
            requests.append(payload); return {'intake':{'status':'NEEDS_BINDINGS','form':{'required':['domain schema']}},'next_action':{'tool':'pie_prepare_request'}}
        with patch.object(proxy,'_http',side_effect=http):
            for name in ('pie_prepare_request','pie_route_task'): self.assertFalse(proxy._call_tool(name,{'question':'actual demand'})['isError'])
        self.assertTrue(all(row['context']['compile_intake'] for row in requests)); self.assertTrue(requests[0]['context']['prepare_only']); self.assertNotIn('obligation',requests[1]['context'])
    def test_hook_prepares_and_delivers_bare_json_form_without_stop_loop(self):
        calls=[]
        def http(method,path,payload,timeout):
            calls.append(payload); return {'intake':{'status':'NEEDS_BINDINGS','form':{'required':['context.intake.values.bound_file']}},'next_action':{'tool':'pie_prepare_request'}}
        with patch.object(proxy,'_http',side_effect=http): result=proxy._dispatch_hook_event({'event':'UserPromptSubmit','session_id':'fresh','prompt':'build this'})
        self.assertEqual(len(calls),1); payload=json.loads(result['content'][0]['text'])
        self.assertEqual(payload['hookSpecificOutput']['hookEventName'],'UserPromptSubmit'); self.assertIn('bound_file',payload['hookSpecificOutput']['additionalContext']); self.assertNotIn('pie_thread',payload)
        self.assertEqual(proxy.HOOK_THREADS['fresh']['state'],'WAITING_USER')
        self.assertNotIn('decision',json.loads(proxy._dispatch_hook_event({'event':'Stop','session_id':'fresh'})['content'][0]['text']))
    def test_post_route_transports_exact_next_action(self):
        thread=proxy._new_hook_thread({'session_id':'ready','prompt':'bound task'})
        action={'tool':'pie_execute_contract','arguments':{'question':'bound task','scope':'fixture','context':{'intake':{'schema_id':'declared'},'execution_authorized':True}}}
        result={'intake':{'status':'COMPILED'},'next_action':action,'routed_action':{'verdict':'FORCED_WITHIN_DECLARED_FIBER'}}
        proxy._hook_apply_tool_result(thread,{'tool_name':'pie_route_task','tool_response':proxy._text_result(result)})
        self.assertEqual(json.loads(thread['next_operation']),action); self.assertNotIn('recover_exact_inventory',thread['enabled_edges'])
if __name__=='__main__': unittest.main()
