"""Real bundled backend + fresh MCP processes; no caller-written obligation."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import shutil
import subprocess
import sys
import tempfile
import unittest

PLUGIN = Path(os.environ.get('PIE_TEST_PLUGIN_ROOT') or Path(__file__).resolve().parents[1]).resolve()


def ref(path):
    return {'path':str(path.resolve()),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}


def op(name,*args): return {'op':name,'args':list(args)}
def var(name): return {'var':name}


class PaperSkillExposureTests(unittest.TestCase):
    def _fixture(self, directory):
        plugin = Path(directory) / 'plugin'
        shutil.copytree(PLUGIN / 'mcp_proxy', plugin / 'mcp_proxy', ignore=shutil.ignore_patterns('__pycache__'))
        path = plugin / 'mcp_proxy/pie_mcp_proxy_v0_1.py'
        spec = importlib.util.spec_from_file_location('paper_skill_proxy_test', path)
        self.proxy = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.proxy)
        guide = plugin / 'skills/pie-paper/SKILL.md'
        guide.parent.mkdir(parents=True)
        shutil.copy2(PLUGIN / 'skills/pie-paper/SKILL.md', guide)
        runtime = plugin / 'runtime/PIE_v1.0'
        registry = runtime / 'PIE_v2.0/Fin/spec/tool_operations_v0_1.json'
        registry.parent.mkdir(parents=True)
        rows = [{'identity': identity, 'intake': {'identity': 'pie.intake.' + identity.lower(),
            'description': identity, 'fields': {}}, 'components': []}
            for identity in ['ManuscriptExamples', 'PrepareManuscript', 'CompileManuscript']]
        rows.insert(0, {'identity': 'UnrelatedPaper', 'intake': {'identity': 'pie.intake.unrelated',
            'description': 'Other paper utility', 'fields': {}}, 'components': []})
        registry.write_text(json.dumps({'operations': rows}), encoding='utf-8')
        families = runtime / 'tools/TOOL_REGISTRY_v0_13.json'
        families.parent.mkdir(parents=True)
        families.write_text('{"families":[]}', encoding='utf-8')
        return plugin, guide

    def _call(self, plugin, name, arguments):
        from unittest.mock import patch
        with patch.dict(os.environ, {'PLUGIN_ROOT': str(plugin)}), \
                patch.object(self.proxy, '_backend_roots', side_effect=AssertionError('backend accessed')), \
                patch.object(self.proxy, '_http', side_effect=AssertionError('HTTP accessed')):
            response = self.proxy._call_tool(name, arguments)
        self.assertFalse(response.get('isError'), response)
        return json.loads(response['content'][0]['text'])

    def test_paper_entry_returns_actual_guide_and_forms_without_backend(self):
        with tempfile.TemporaryDirectory() as temporary:
            plugin, guide = self._fixture(temporary)
            result = self._call(plugin, 'pie_paper', {})
            self.assertEqual(result['skill'], 'pie-paper')
            self.assertEqual(result['instructions'].encode('utf-8'), guide.read_bytes())
            self.assertEqual(result['source']['sha256'], hashlib.sha256(guide.read_bytes()).hexdigest())
            self.assertEqual(result['workflow'], ['ManuscriptExamples', 'PrepareManuscript', 'CompileManuscript'])
            self.assertEqual([row['identity'] for row in result['operations']], result['workflow'])
            self.assertFalse(result['execution_authorized'])
            self.assertEqual(result['next_action']['arguments']['context']['intake']['values'], {})
            tool = next(tool for tool in self.proxy.TOOLS if tool['name'] == 'pie_paper')
            self.assertTrue(tool['annotations']['readOnlyHint'])
            status = self.proxy._project_status({})
            self.assertIn('pie-paper', status['workflow_entry_skills'])

    def test_paper_aliases_are_listed_described_and_prepared(self):
        with tempfile.TemporaryDirectory() as temporary:
            plugin, guide = self._fixture(temporary)
            for alias in ['pie-paper', 'pie_paper', 'paper', 'manuscript']:
                with self.subTest(alias=alias):
                    listed = self._call(plugin, 'pie_tools', {'action': 'list', 'query': alias, 'limit': 6})
                    self.assertGreaterEqual(listed['matching'], 3)
                    self.assertEqual([row['identity'] for row in listed['operations'][:3]],
                        ['ManuscriptExamples', 'PrepareManuscript', 'CompileManuscript'])
                    self.assertIn('pie-paper', listed['skills'])
                    self.assertEqual(listed['matched_skills'][0]['identity'], 'pie-paper')
                    for action in ['describe', 'prepare']:
                        result = self._call(plugin, 'pie_tools', {'action': action, 'identity': alias})
                        self.assertEqual(result['instructions'], guide.read_bytes().decode('utf-8'))
            normal = self._call(plugin, 'pie_tools', {'action': 'describe', 'identity': 'CompileManuscript'})
            self.assertEqual(normal['status'], 'DECLARED_TOOL_CONTRACT')

    def test_missing_paper_guide_is_reported_without_fabricated_instructions(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as temporary:
            plugin, guide = self._fixture(temporary)
            guide.unlink()
            with patch.dict(os.environ, {'PLUGIN_ROOT': str(plugin)}):
                response = self.proxy._call_tool('pie_paper', {})
            self.assertTrue(response['isError'])

    def test_fresh_mcp_client_discovers_and_reads_paper_skill(self):
        with tempfile.TemporaryDirectory() as temporary:
            plugin, guide = self._fixture(temporary)
            messages = [
                {'jsonrpc': '2.0', 'id': 1, 'method': 'initialize', 'params': {'protocolVersion': '2025-06-18'}},
                {'jsonrpc': '2.0', 'method': 'notifications/initialized'},
                {'jsonrpc': '2.0', 'id': 2, 'method': 'tools/list'},
                {'jsonrpc': '2.0', 'id': 3, 'method': 'tools/call', 'params': {'name': 'pie_paper', 'arguments': {}}},
                {'jsonrpc': '2.0', 'id': 4, 'method': 'tools/call', 'params': {'name': 'pie_tools', 'arguments': {'action': 'describe', 'identity': 'pie-paper'}}},
            ]
            run = subprocess.run([sys.executable, str(plugin / 'mcp_proxy/pie_mcp_proxy_v0_1.py')],
                input='\n'.join(map(json.dumps, messages)) + '\n', capture_output=True, encoding='utf-8', timeout=30,
                env={**os.environ, 'PLUGIN_ROOT': str(plugin), 'PLUGIN_DATA': str(Path(temporary) / 'client'),
                     'PIE_ASSISTANT_PORT': '1', 'PYTHONUTF8': '1'})
            self.assertEqual(run.returncode, 0, run.stderr)
            replies = {row['id']: row for row in map(json.loads, run.stdout.splitlines()) if 'id' in row}
            self.assertIn('pie_paper', replies[1]['result']['instructions'])
            self.assertIn('pie_paper', [tool['name'] for tool in replies[2]['result']['tools']])
            for identity in [3, 4]:
                result = replies[identity]['result']
                self.assertFalse(result.get('isError'), result)
                self.assertEqual(json.loads(result['content'][0]['text'])['instructions'], guide.read_bytes().decode('utf-8'))


class ModularColdTests(unittest.TestCase):
    @unittest.skipUnless(os.environ.get('PIE_TEST_COLD_BACKEND')=='1','explicit process pilot')
    def test_fresh_client_cold_execution_warm_restart_and_invalidation(self):
        with tempfile.TemporaryDirectory(prefix='PIE modular foreign client ',ignore_cleanup_errors=True) as raw:
            work=Path(raw)
            with socket.socket() as listener:
                listener.bind(('127.0.0.1',0)); port=listener.getsockname()[1]
            env={**os.environ,'PLUGIN_ROOT':str(PLUGIN),'PLUGIN_DATA':str(work/'client-data'),
                'PIE_ASSISTANT_PORT':str(port),'PYTHONUTF8':'1','PIE_BUNDLE_DIGEST':'modular-process-pilot'}
            env.pop('PIE_REPOSITORY_ROOT',None)
            launcher=PLUGIN/'runtime/PIE_v1.0/PIE_v2.0/Fin/tools/run_pie_development_assistant_v0_1.py'
            common=['--host','127.0.0.1','--port',str(port),'--run-root',str(work/'client-data/backend')]
            def service(action):
                state_path=work/'client-data/backend/service-state.json'
                stopped_pid=json.loads(state_path.read_text(encoding='utf-8')).get('pid') if action=='stop' and state_path.is_file() else None
                run=subprocess.run([sys.executable,str(launcher),action,*common,'--wait-seconds','180' if action=='start' else '30'],
                    cwd=work,env=env,capture_output=True,encoding='utf-8',timeout=190 if action=='start' else 40)
                diagnostics=''
                if run.returncode:
                    for name in ('service-state.json','service.stderr.log','service.stdout.log'):
                        path=work/'client-data/backend'/name
                        if path.is_file(): diagnostics+='\n'+name+'\n'+path.read_text(encoding='utf-8')[-3000:]
                self.assertEqual(run.returncode,0,run.stderr+run.stdout+diagnostics)
                if action=='stop' and stopped_pid and os.name=='nt':
                    # STOPPED state can precede Python releasing its log handles.
                    import ctypes
                    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
                    kernel.OpenProcess.restype=ctypes.c_void_p
                    kernel.WaitForSingleObject.argtypes=[ctypes.c_void_p,ctypes.c_ulong]
                    kernel.CloseHandle.argtypes=[ctypes.c_void_p]
                    handle=kernel.OpenProcess(0x00100000,False,int(stopped_pid))
                    if handle:
                        try: self.assertEqual(kernel.WaitForSingleObject(handle,30000),0,'isolated backend did not exit')
                        finally: kernel.CloseHandle(handle)
            def call(name,args):
                messages=[{'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2025-06-18','capabilities':{},'clientInfo':{'name':'foreign-client','version':'1'}}},
                    {'jsonrpc':'2.0','method':'notifications/initialized'},
                    {'jsonrpc':'2.0','id':2,'method':'tools/call','params':{'name':name,'arguments':args}}]
                run=subprocess.run([sys.executable,str(PLUGIN/'mcp_proxy/pie_mcp_proxy_v0_1.py')],
                    input='\n'.join(map(json.dumps,messages))+'\n',cwd=work,env=env,capture_output=True,encoding='utf-8',timeout=60)
                self.assertEqual(run.returncode,0,run.stderr)
                replies={r['id']:r for r in map(json.loads,run.stdout.splitlines()) if 'id' in r}
                result=replies[2]['result']; self.assertFalse(result.get('isError'),result)
                text=result['content'][0]['text']
                try: return json.loads(text)
                except ValueError: return text
            def write(name,data):
                path=work/name; path.write_text(json.dumps(data),encoding='utf-8'); return path
            parent=write('parent.json',{'measured_count':3})
            variables={'n':'Int','kept':'Bool'}
            goal=op('eq',var('kept'),True)
            owner=write('owner.json',{'schema':'pie-runtime-contract-v0.1','identity':'owner::count','scope':'count',
                'gauge':'count','invariant':'retained count','variables':variables,'description':'retained count owner',
                'parents':[ref(parent)],'dependencies':[ref(parent)],'precondition':op('ge',var('n'),1),
                'transition':goal,'consequence':goal,'trace':{'construction':['measured count -> retained owner'],'premises':[]},
                'mechanism':{'steps':[{'identity':'count','implementation':ref(parent),'symbol':'count','input_port':'Count','output_port':'Count',
                    'precondition':op('ge',var('n'),1),'transition':goal,'consequence':goal}],'interfaces':[]},'residue':[]})
            history=write('history.json',{'schema':'pie-abstraction-history-v0.1','targets':{'count':{'scope':'count','gauge':'count',
                'invariant':'retained count','variables':variables,'formal':[{'expression':op('eq',var('n'),3),'source':ref(parent)}],
                'goal':goal,'coverage':{'complete':True,'boundary':'this recorded count owner only','source':ref(parent)}}},
                'descendants':[{'identity':'observed count','targets':['count'],'contract_source':ref(owner)}]})
            arguments={'question':'Use the abstraction tool','scope':'foreign-client',
                'context':{'intake':{'values':{'history_source':ref(history),'target':'count'}}}}
            proof={'schema':'pie-modular-process-pilot-v0.1','plugin_root':str(PLUGIN),'checks':{},
                'client':'fresh MCP process for every call; unrelated cwd; isolated data; no caller obligation or composition',
                'boundary':'finite source-encoded abstraction witness; not arbitrary natural-language entailment'}
            try:
                service('start')
                # The foreign client receives these forms without reading the
                # sender's repository or supplying a manual obligation.
                for demand,schema in (('start ENGINE','pie.intake.gateway.pie_engine_start'),
                                      ('update path','pie.intake.gateway.pie_plan_update'),
                                      ('pile building','pie.intake.construct_pile'),
                                      ('Sort_2','pie.intake.surface.Sort_2')):
                    exposed=call('pie_prepare_request',{'question':demand,'scope':'foreign-client'})
                    self.assertEqual(exposed['intake']['schema_id'],schema,exposed)
                    self.assertEqual(exposed['intake']['status'],'NEEDS_BINDINGS',exposed)
                proof['checks']['all_tool_pile_engine_update_forms']=True
                unknown=call('pie_prepare_request',{'question':'Close_one','scope':'foreign-client'})
                self.assertEqual(unknown['intake']['status'],'CAPABILITY_GAP',unknown)
                proof['checks']['unimplemented_surface_is_located_not_fabricated']=True
                method={'question':'operator::branch_signature','scope':'foreign-client',
                    'context':{'intake':{'values':{'arguments':{'hessian_eigenvalues':[2,-1,0]}}},'execution_authorized':True}}
                invoked=call('pie_execute_contract',method)
                observed=invoked['routed_action']['actual_consequence']
                self.assertTrue(observed['passed'],observed)
                self.assertEqual(observed['output']['output'],[1,1,1])
                self.assertEqual(observed['output']['certificate_scope'],'SOURCE_BOUND_INVOCATION_NOT_DOMAIN_GOAL')
                call('pie_return_result',{'active_cell_identity':invoked['current_scope']['active_cell_identity'],
                    'files_changed':[],'result':observed,'unexpected_residue':[]})
                proof['checks']['declared_operator_actual_return']=True
                proof['operator_actual_return']=observed
                resident=lambda identity:{'id':identity,'relation':'count','scope':'fixture','independence_family':identity,
                    'aptitudo':['source'],'valentia':['count'],'obligations':['retain_count'],'source_ids':['source']}
                pile={'pile_id':'foreign-count-pile','unknown':'retained count','historical_parent_epoch':'existing factory grammar',
                    'construction_triad':{'actor':'source','actionable_surface':'field','action':'intersection'},
                    'residents':[resident('K_one'),resident('K_two')],
                    'hyperedges':[{'id':'E_joint','members':['K_one','K_two'],'joint_obligations':['retain_count']}],
                    'constituents':[{'id':'C_source','label':'count fixture','reference':str(parent),'source_contribution':'recorded count',
                        'pie_inference':[],'user_cross_connection':[],'attribution_boundary':'fixture source only',
                        'maps_to_residents':['K_one','K_two'],'maps_to_hyperedges':['E_joint'],'provenance_class':'TEST_SOURCE',
                        'intake_status':'RECORDED_NOT_COMPILED_DIRECTLY'}]}
                formed=call('pie_execute_contract',{'question':'pile building','scope':'foreign-client',
                    'context':{'execution_authorized':True,'intake':{'values':{'specification':pile,'sources':[dict(ref(parent),source_id='source')]}}}})
                pile_return=formed['routed_action']['actual_consequence']
                self.assertTrue(pile_return['passed'],pile_return)
                self.assertEqual(pile_return['output']['pile']['pile_id'],'foreign-count-pile')
                self.assertEqual(pile_return['output']['factory_receipt']['closure'],'CONSTRAINT_PILE_COMPILED_CANDIDATE_FIBER_OPEN')
                call('pie_return_result',{'active_cell_identity':formed['current_scope']['active_cell_identity'],
                    'files_changed':[],'result':pile_return,'unexpected_residue':[]})
                proof['checks']['pile_factory_actual_return']=True
                proof['pile_actual_return']=pile_return
                colosseum_form=call('pie_prepare_request',{'question':'ColosseumTrial','scope':'foreign-client'})
                self.assertEqual(colosseum_form['intake']['schema_id'],'pie.intake.colosseum_trial',colosseum_form)
                self.assertEqual(colosseum_form['intake']['status'],'COMPILED',colosseum_form)
                natural_form=call('pie_prepare_request',{
                    'question':'Certify the installed plugin by comparing it with the authoritative specification.',
                    'scope':'foreign-client'})
                self.assertEqual(natural_form['intake']['schema_id'],'pie.intake.colosseum_trial',natural_form)
                self.assertEqual(natural_form['intake']['status'],'COMPILED',natural_form)
                recovery=natural_form['intake']['operation_recovery']
                self.assertEqual([row['identity'] for row in recovery['candidates']],['ColosseumTrial'],natural_form)
                reference_form=call('pie_prepare_request',{
                    'question':'Write a handoff describing the completed ColosseumTrial. Do not rerun it.',
                    'scope':'foreign-client'})
                reference_recovery=reference_form['intake']['form']['operation_recovery']
                self.assertEqual(reference_recovery['candidates'],[],reference_form)
                self.assertTrue(any(row['identity']=='ColosseumTrial' and row['role']=='REFERENCE_NOT_EXECUTION'
                                    for row in reference_recovery['referents']),reference_form)
                self.assertEqual(reference_form['intake']['operational_role'],'construction_obligation')
                self.assertEqual(reference_form['intake']['required_relation'],'BIND_DECLARED_INTAKE_SCHEMA')
                proof['checks']['reference_is_not_execution']=True
                proof['checks']['needs_bindings_is_typed_construction']=True
                proof['checks']['fresh_compound_demand_recovers_colosseum']=True
                proof['checks']['fresh_colosseum_self_snapshot_compiles_without_caller_packet']=True
                pile_source=write('colosseum-pile.json',pile)
                authority={'specification':pile,'specification_sources':[dict(ref(pile_source),source_id='pile-source')],
                    'theory_zoo_bindings':[{'source_face':'count','target_resident':'K_one'},
                                            {'source_face':'count','target_resident':'K_two'}],
                    'executable_laws':[
                        {'id':'L_one','resident_id':'K_one','pointer':'/exact_state/K_one/claims/0/data',
                         'operator':'eq','expected':3,'obligation':'retain_count'},
                        {'id':'L_two','resident_id':'K_two','pointer':'/exact_state/K_two/claims/0/data',
                         'operator':'eq','expected':3,'obligation':'retain_count'}]}
                contestant={'identity':'PIEPlugin.fixture','source_bindings':[dict(ref(parent),source_id='contestant-source')],
                    'translation':{'mode':'operation','query':'Sort_2'},
                    'faces':[{'id':'count-face','source_id':'contestant-source','source_face':'count',
                              'statement':'fixture exposes the retained count','data_pointer':'/measured_count'}]}
                tried=call('pie_execute_contract',{'question':'ColosseumTrial','scope':'foreign-client',
                    'context':{'execution_authorized':True,'intake':{'values':{'authority':authority,'contestant':contestant}}}})
                trial_return=tried['routed_action']['actual_consequence']
                self.assertTrue(trial_return['passed'],trial_return)
                self.assertEqual(trial_return['executed_step_count'],3)
                trial=trial_return['output']
                self.assertEqual(trial['ordered_stages'],['Separation','Normalization','Exact-state construction','Law trial','Recoverability exit'])
                self.assertIn(trial['recoverability']['verdict'],{'RECOVERABLE_EXACT','RECOVERABLE_NARROW_EQUIVALENCE'})
                self.assertEqual(set(trial['survivor_registry']),{'K_one','K_two'})
                self.assertEqual(trial['quarantine'],[])
                self.assertEqual(trial['unresolved_debts'],[])
                self.assertEqual(trial['certificate_scope'],'STRUCTURAL_PRECOMMISSIONING_NOT_WORLD_VALIDATION')
                call('pie_return_result',{'active_cell_identity':tried['current_scope']['active_cell_identity'],
                    'files_changed':[],'result':trial_return,'unexpected_residue':[]})
                proof['checks']['colosseum_two_step_actual_return']=True
                proof['colosseum_actual_return']=trial_return
                form=call('pie_prepare_request',{'question':'Use the abstraction tool','scope':'foreign-client'})
                self.assertEqual(form['intake']['schema_id'],'pie.intake.abstract_y')
                self.assertEqual(form['intake']['status'],'NEEDS_BINDINGS'); proof['checks']['own_targeted_form']=True
                cold=call('pie_route_task',arguments)
                steps=cold['routed_action']['composition']['steps']
                self.assertEqual([s['symbol'] for s in steps],['export_descendants','sort_descendants','recover_owner'])
                self.assertEqual(cold['routed_action']['lemma_cache']['verdict'],'FORCING_CACHE_COLD')
                execute=dict(arguments,context=dict(arguments['context'],execution_authorized=True))
                result=call('pie_execute_contract',execute)
                actual=result['routed_action']['actual_consequence']; self.assertTrue(actual['passed'],actual)
                self.assertEqual(actual['executed_step_count'],3)
                self.assertEqual(actual['output']['owners'][0]['identity'],'owner::count')
                verdict=call('pie_return_result',{'active_cell_identity':result['current_scope']['active_cell_identity'],
                    'files_changed':[],'result':actual,'unexpected_residue':[]})
                self.assertIn('CLOSE_CURRENT',str(verdict)); proof['checks']['cold_three_step_execution_and_return']=True
                proof['execution_witness']=actual['execution_witness']
                proof['actual_return']=actual
                proof['witness_record']=json.loads(Path(actual['execution_witness']['path']).read_text(encoding='utf-8'))
                proof['fixture_disposition']='isolated fixture storage is removed after testing; observed witness is retained here'
                for name in ('warm_reuse','restart_recovery'):
                    if name=='restart_recovery': service('stop'); service('start')
                    warm=call('pie_route_task',arguments)
                    self.assertEqual(warm['routed_action']['lemma_cache']['verdict'],'FORCING_CACHE_HIT',warm)
                    self.assertFalse(warm['routed_action']['lemma_cache']['qwen_faces_generated'])
                    proof['checks'][name]=True
                owner.write_text('{}',encoding='utf-8')
                changed=call('pie_route_task',arguments)
                self.assertEqual(changed['intake']['status'],'NEEDS_BINDINGS')
                self.assertIn('stale',changed['intake']['form']['error']); proof['checks']['changed_dependency_rejected']=True
                print(json.dumps({key:proof[key] for key in ('schema','plugin_root','checks','client','boundary')}),flush=True)
                report=os.environ.get('PIE_MODULAR_PROOF_PATH')
                if report: Path(report).write_text(json.dumps(proof,indent=2)+'\n',encoding='utf-8')
            finally:
                service('stop')


if __name__=='__main__': unittest.main()
