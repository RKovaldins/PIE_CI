import copy
import importlib.util
import json
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pie_runtime.development_assistant import PIEDevelopmentAssistant, PIEV1QuestionRouter
from pie_runtime.lemma_cache import HexDecLemmaCache
from pie_runtime.modular_operations import recover_operation, execute_step, bind_generated_proposals
from pie_runtime.obligation_intake import compile_intake, source, op, var
from pie_runtime.runtime_contracts import CONTRACT_SCHEMA, contract_residue, runtime_contract_packets

ROOT = Path(__file__).resolve().parents[3]


class ModularTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=ROOT/'PIE_v2.0/runs'); self.addCleanup(self.tmp.cleanup)
        self.work = Path(self.tmp.name)
        parent = self.write('parent.json', {'measured': 3})
        variables = {'n': 'Int', 'kept': 'Bool'}
        owner = {'schema': CONTRACT_SCHEMA, 'identity': 'owner::retained_count', 'scope': 'count',
            'gauge': 'count', 'invariant': 'retained count', 'variables': variables,
            'description': 'retained count owner', 'parents': [source(parent)], 'dependencies': [source(parent)],
            'precondition': op('ge', var('n'), 1), 'transition': op('eq', var('kept'), True),
            'consequence': op('eq', var('kept'), True), 'trace': {'construction': ['measured parent -> count owner'], 'premises': []},
            'mechanism': {'steps': [{'identity': 'count', 'implementation': source(parent), 'symbol': 'count',
                'precondition': op('ge', var('n'), 1), 'transition': op('eq', var('kept'), True),
                'consequence': op('eq', var('kept'), True), 'input_port': 'Count', 'output_port': 'Count'}], 'interfaces': []}, 'residue': []}
        owner_path = self.write('owner.json', owner)
        request = {'scope': 'count', 'gauge': 'count', 'invariant': 'retained count', 'variables': variables,
            'formal': [{'expression': op('eq', var('n'), 3), 'source': source(parent)}],
            'goal': op('eq', var('kept'), True), 'coverage': {'complete': True, 'boundary': 'this recorded owner', 'source': source(parent)}}
        self.history = self.write('history.json', {'schema': 'pie-abstraction-history-v0.1',
            'targets': {'count': request}, 'descendants': [{'identity': 'count observation', 'targets': ['count'], 'contract_source': source(owner_path)}]})
        self.values = {'history_source': source(self.history), 'target': 'count'}
        self.context = {'compile_intake': True, 'intake': {'values': self.values}}

    def write(self, name, value):
        path = self.work / name
        path.write_text(json.dumps(value), encoding='utf-8')
        return path

    def assistant(self, cache=None):
        a = object.__new__(PIEDevelopmentAssistant)
        a.run_root = self.work / 'backend'; a.run_root.mkdir(exist_ok=True)
        a.lemma_cache = cache or HexDecLemmaCache(self.work / 'cache')
        a.router = PIEV1QuestionRouter()
        a.cpu = SimpleNamespace(run=Mock(side_effect=AssertionError('warm/source-bound recovery must bypass Qwen')))
        a.derivation_atlas = SimpleNamespace(_lock=threading.RLock(), _manifest_records={},
            contract_candidates=Mock(return_value={'packets': [], 'neighborhood': {'seed_paths': [], 'artifacts': []}}))
        return a

    def query(self, a, **kwargs):
        return a.query('Use the abstraction tool', context=kwargs.pop('context', self.context), scope=kwargs.pop('scope', 'fresh'), **kwargs)

    def test_explicit_operation_recovers_its_own_complete_form(self):
        face, compiled = compile_intake('Use the abstraction tool', {}, 'fresh', root=ROOT, storage=self.work/'inputs')
        self.assertIsNone(compiled)
        self.assertEqual(face['schema_id'], 'pie.intake.abstract_y')
        self.assertEqual(face['form']['required'], ['context.intake.values.history_source', 'context.intake.values.target'])
        self.assertIn('source_schema', face['form']['fields']['history_source'])

    def test_no_caller_obligation_or_ordered_parts(self):
        self.assertNotIn('obligation', self.context); self.assertNotIn('construction', self.context)
        face, c = compile_intake('Use Abstract_Y', self.context, 'fresh', root=ROOT, storage=self.work/'inputs')
        self.assertEqual(face['status'], 'COMPILED', face)
        self.assertEqual([p['mechanism']['steps'][0]['symbol'] for p in runtime_contract_packets(c,root=ROOT)], ['export_descendants', 'sort_descendants', 'recover_owner'])
        self.assertEqual(len(c['construction']['interfaces']), 2)
        self.assertTrue(all(not contract_residue(p, ROOT) for p in runtime_contract_packets(c,root=ROOT)))

    def test_cold_execute_return_warm_and_restart(self):
        a = self.assistant()
        cold = self.query(a, execute_tools=False)
        self.assertEqual(len(cold['forcing_recovery']['survivors']), 1, cold)
        context = dict(self.context, execution_authorized=True)
        result = self.query(a, context=context, execute_tools=True)
        observed = result['actual_consequence']
        self.assertTrue(observed['passed'], result)
        self.assertEqual(observed['executed_step_count'], 3)
        self.assertEqual(observed['actual_results'][-1]['owners'][0]['identity'], 'owner::retained_count')
        self.assertEqual(a.return_result(active_cell_identity=result['cell_id'], files_changed=[], consequence=observed), 'CLOSE_CURRENT')
        b = self.assistant(HexDecLemmaCache(self.work/'cache'))
        warm = self.query(b, execute_tools=False)
        self.assertEqual(warm['lemma_cache']['verdict'], 'FORCING_CACHE_HIT', warm)
        self.assertTrue(warm['construction_check']['constructor_skipped'])
        b.cpu.run.assert_not_called(); b.derivation_atlas.contract_candidates.assert_called()

    def test_host_scope_transport_is_explicit_and_preserves_values(self):
        a = self.assistant()
        first = self.query(a, context=dict(self.context, execution_authorized=True), scope='first', execute_tools=True)
        self.assertTrue(first['actual_consequence']['passed'], first)
        a.return_result(active_cell_identity=first['cell_id'], files_changed=[], consequence=first['actual_consequence'])
        second = self.query(a, scope='different_chat_scope', execute_tools=False)
        self.assertEqual(second['lemma_cache']['verdict'], 'FORCING_CACHE_HIT', second)
        active = json.loads((a.run_root/'active-cell.json').read_text())
        self.assertEqual(active['pending_contract']['trace']['scope_transport']['from'], 'first')

    def test_changed_descendant_invalidates_previous_composition(self):
        a = self.assistant()
        result = self.query(a, context=dict(self.context, execution_authorized=True), execute_tools=True)
        a.return_result(active_cell_identity=result['cell_id'], files_changed=[], consequence=result['actual_consequence'])
        (self.work/'owner.json').write_text('{}')
        warm = self.query(a, execute_tools=False)
        self.assertEqual(warm['intake']['status'], 'NEEDS_BINDINGS')
        self.assertIn('stale', warm['intake']['form']['error'])

    def test_missing_glue_is_not_executed(self):
        _, c = compile_intake('Use Abstract_Y', self.context, 'fresh', root=ROOT, storage=self.work/'inputs')
        c['construction']['interfaces'] = []
        a = self.assistant()
        result = self.query(a, context=dict(c, derive_on_miss=False), execute_tools=False)
        self.assertEqual(result['forcing_recovery']['survivors'], [])

    def test_changed_implementation_invalidates_capability(self):
        _, c = compile_intake('Use Abstract_Y', self.context, 'fresh', root=ROOT, storage=self.work/'inputs')
        step = copy.deepcopy(runtime_contract_packets(c,root=ROOT)[0]['mechanism']['steps'][0]); step['symbol'] = 'recover_owner'
        with self.assertRaisesRegex(ValueError, 'differs'):
            execute_step(step, self.values, root=ROOT)

    def test_altered_predicate_cannot_impersonate_declared_capability(self):
        _, c = compile_intake('Use Abstract_Y', self.context, 'fresh', root=ROOT, storage=self.work/'inputs')
        step = copy.deepcopy(runtime_contract_packets(c,root=ROOT)[0]['mechanism']['steps'][0]); step['transition'] = True
        with self.assertRaisesRegex(ValueError, 'differs'):
            execute_step(step, self.values, root=ROOT)

    def test_generated_source_proposal_reaches_checked_construction(self):
        _, c = compile_intake('Use Abstract_Y', self.context, 'fresh', root=ROOT, storage=self.work/'inputs')
        part_sources = [source(self.write('part'+str(i)+'.json', p)) for i,p in enumerate(runtime_contract_packets(c,root=ROOT))]
        proposal = self.write('proposal.json', {'schema':'pie-construction-proposal-v0.1',
            'part_sources':part_sources, 'construction':c['construction']})
        faces = [{'proposal':{'construction_source':source(proposal)}}]
        bindings, residue = bind_generated_proposals(faces, root=ROOT)
        self.assertEqual(residue,[]); self.assertEqual(len(bindings),1)
        a=self.assistant()
        with patch.object(a,'_derive_located_gap',return_value={'construction_bindings':bindings}) as derive:
            result=self.query(a,context=dict(c,runtime_contracts=[],construction=None,derive_on_miss=True),execute_tools=False)
            derive.assert_called_once()
        self.assertEqual(len(result['forcing_recovery']['survivors']),1,result)

    def test_generated_label_without_source_remains_advisory(self):
        bindings,residue=bind_generated_proposals([{'proposal':{'tool':'Abstract_Y'}}],root=ROOT)
        self.assertEqual(bindings,[])

    def test_unencoded_question_does_not_become_an_answer(self):
        face, c = compile_intake('What does thinking cost?', {}, 'fresh', root=ROOT, storage=self.work/'inputs')
        self.assertIsNone(c); self.assertFalse(face['form']['operation_recovery']['candidates'])

    def test_different_source_declared_composition_uses_same_dispatcher(self):
        # A second domain has different symbols, ports, values and equations.
        # Neither intake nor execution contains a branch for its name.
        module = self.work/'arithmetic.py'
        module.write_text('def seed(p, *, root, runtime_python=None):\n return {"port":"Number", "value":p["number"]}\n'
            'def twice(p, *, root, runtime_python=None):\n return {"port":"Doubled", "value":2*p["value"]}\n')
        registry = json.loads((ROOT/'PIE_v2.0/Fin/spec/runtime_operations_v0_1.json').read_text())
        row = copy.deepcopy(registry['operations'][0]); row.update(identity='DoubleNumber', aliases=['double number'], ancestry=[])
        schema = row['intake']; schema.update(identity='test.intake.double', domain='integer_packet', gauge='integer', invariant='twice input',
            fields={'number':{'type':'integer'}}, variables={'n':'Int', 'seeded':'Bool', 'result':'Int'},
            formal=[op('eq',var('n'),{'field':'number'})], goal=op('eq',var('result'),op('mul',var('n'),2)))
        row['components'] = [dict(identity='Seed', description='integer seed', implementation=str(module), symbol='seed', input_port='FilledNumber', output_port='Number',
            precondition=op('ge',var('n'),1), transition=op('eq',var('seeded'),True), consequence=op('eq',var('seeded'),True)),
            dict(identity='Twice', description='double a witnessed integer', implementation=str(module), symbol='twice', input_port='Number', output_port='Doubled',
            precondition=op('eq',var('seeded'),True), transition=schema['goal'], consequence=schema['goal'])]
        row['interfaces']=[{'output_port':'Number','input_port':'Number','relation':True,'runtime_binding':{'target':'input','pointer':''}}]
        row['readout']={'result':{'pointer':'/actual_results/1/value'}}
        path = self.write('arithmetic_registry.json', {'operations':[row]})
        context={'compile_intake':True,'operation_sources':[source(path)],'intake':{'values':{'number':3}},'execution_authorized':True}
        a = self.assistant()
        # The fixture's executable belongs to its explicitly declared field root.
        result=a.query('double number',context=context,scope='arithmetic',execute_tools=True)
        self.assertTrue(result['actual_consequence']['passed'],result)
        self.assertEqual(result['actual_consequence']['actual_results'][-1]['value'],6)

    def test_atlas_contract_location_reaches_forcing_recovery(self):
        a=self.assistant()
        a.derivation_atlas.contract_candidates.return_value={'packets':[], 'neighborhood':{'seed_paths':['tools/contract.json'],'artifacts':[]}}
        result=self.query(a,execute_tools=False)
        a.derivation_atlas.contract_candidates.assert_called_once()
        self.assertEqual(result['derivation_atlas']['seed_paths'],['tools/contract.json'])


class ReceiverInvocationTests(unittest.TestCase):
    def test_native_author_plan_compiles_and_executes_both_components(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'PIE_v2.0/runs') as raw:
            work = Path(raw)
            pile = work/'pile.json'
            pile.write_text(json.dumps({'residents':[{'id':'R_inputs','obligations':['Retain inputs']},
                {'id':'R_review','obligations':['Keep review separate from execution']}],
                'hyperedges':[{'id':'E_inputs','members':['R_inputs','R_review'],
                               'joint_obligations':['A draft is not execution']}]}))
            from pie_runtime.runtime_contracts import file_digest
            from pie_runtime.forcing_map import construct_composition
            values = {'pile_source':{'path':pile.relative_to(ROOT).as_posix(),'sha256':file_digest(pile)},
                'operation_ids':['ConstructPile','RecoverWorkflowLineage'],
                'title':'Native receiver plan', 'intent':'Plan only',
                'summary':'A source-derived plan draft, not an executed build',
                'user_inputs':[{'id':'U_inputs','text':'Retain my constraints'}]}
            face, compiled = compile_intake('AuthorPlan', {'intake':{
                'schema_id':'pie.intake.assisted_plan','values':values}},
                'native_receiver',root=ROOT,storage=work/'intake')
            self.assertEqual(face['status'],'COMPILED',face)
            edge = compiled['construction']['interfaces'][0]
            self.assertIn('relation',edge)
            self.assertNotIn('compatibility',edge)
            packet, checked = construct_composition(compiled['obligation'],compiled['construction'],
                runtime_contract_packets(compiled,root=ROOT),root=ROOT,runtime_python=Path(sys.executable))
            self.assertIsNotNone(packet,checked)
            payload = values
            for step in packet['mechanism']['steps']:
                payload = execute_step(step,payload,root=ROOT)
            self.assertTrue(payload['plan_drafted'])
            self.assertFalse(payload['execution_authorized'])

    def workspace(self, field):
        names = ('plans','projects','evidence','runs','exchange','claims','inbox')
        roots = {'field':'.'}
        for name in names:
            roots[name] = 'PIE_v2.0/'+name
            (field/roots[name]).mkdir(parents=True)
        (field/'WORKSPACE.json').write_text(json.dumps({
            'schema':'pie-generated-workspace-v0.1','roots':roots}))
        return roots

    def test_cli_uses_field_cwd_and_environment_not_executable_parent(self):
        from pie_runtime.operation_adapters import call_target
        with tempfile.TemporaryDirectory(prefix='PIE receiver path with spaces ') as raw:
            field = Path(raw)/'field'; field.mkdir()
            self.workspace(field)
            runtime = Path(raw)/'runtime'; runtime.mkdir()
            script = runtime/'produce.py'
            script.write_text('import os,json\nfrom pathlib import Path\n'
                'p=Path(os.environ["PIE_RUNS_ROOT"])/"actual.json"\n'
                'p.write_text(json.dumps({"cwd":str(Path.cwd())}))\n'
                'print(json.dumps({"artifact":str(p)}))\n')
            result = call_target({'kind':'cli','source':source(script)}, {'argv':[]},field)
            product = field/'PIE_v2.0/runs/actual.json'
            self.assertEqual(Path(json.loads(product.read_text())['cwd']).resolve(),field.resolve())
            self.assertEqual(Path(result['workspace_binding']['outputs']['runs']),product.parent.resolve())
            self.assertEqual(list(runtime.iterdir()),[script])

    def test_workspace_rejects_escape_and_missing_output(self):
        from pie_runtime.operation_adapters import workspace_invocation
        with tempfile.TemporaryDirectory() as raw:
            field = Path(raw)/'field'; field.mkdir()
            roots = self.workspace(field)
            for bad in ('../outside','C:/outside','PIE_v2.0/missing'):
                changed = dict(roots,runs=bad)
                (field/'WORKSPACE.json').write_text(json.dumps({
                    'schema':'pie-generated-workspace-v0.1','roots':changed}))
                with self.assertRaises(ValueError): workspace_invocation(field)


class HookInvocationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = ROOT/'PIE_v2.0/Fin/codex_plugin_pie_host_v0_1/mcp_proxy/pie_mcp_proxy_v0_1.py'
        spec = importlib.util.spec_from_file_location('hook_invocation_regression', path)
        cls.proxy = importlib.util.module_from_spec(spec); spec.loader.exec_module(cls.proxy)

    def test_reads_and_serena_queries_are_not_tests(self):
        for command in ["Get-Content 'Fin/tests/test_foo.py'", "python -c \"print('pytest test_foo')\"", "rg test_foo.py Fin/tests"]:
            self.assertFalse(self.proxy._is_test_invocation(command), command)

    def test_real_test_invocations(self):
        for command in ['python -m unittest suite', 'pytest tests/test_foo.py', "& 'C:/venv/python.exe' 'Fin/tests/test_foo.py' -v"]:
            self.assertTrue(self.proxy._is_test_invocation(command), command)

    def test_no_test_transition_without_current_cell(self):
        with patch.object(self.proxy,'_xi_checkpoint'), patch.object(self.proxy,'_hook_event_record'):
            thread=self.proxy._new_hook_thread({'session_id':'test-without-cell','prompt':'bounded work'})
            before=copy.deepcopy(thread)
            self.proxy._hook_apply_tool_result(thread,{'tool_name':'exec_command','tool_input':{'cmd':'python -m unittest fixture'},'tool_response':'OK'})
            self.assertEqual(thread,before)

    def test_proxy_retains_actual_operation_output_without_raw_trace_dump(self):
        output={'port':'RecoveredOwnerClass','owners':[{'identity':'source::owner'}]}
        receipt={'actual_consequence':{'passed':True,'actual_results':[{'port':'Intermediate'},output]},
            'lemma_cache':{'verdict':'FORCING_CACHE_HIT','qwen_faces_generated':False}}
        projected=self.proxy._project_cell('fixture',receipt)
        self.assertEqual(projected['routed_action']['actual_consequence']['output'],output)
        self.assertNotIn('actual_results',projected['routed_action']['actual_consequence'])
        self.assertFalse(projected['routed_action']['lemma_cache']['qwen_faces_generated'])


if __name__ == '__main__': unittest.main()
