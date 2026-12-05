"""Controls for typed open pressure; fixtures do not certify domain claims."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace

CI = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(CI), str(CI / 'generators')]
import standing_issue as pressure
from runtime.source_admission import canonical, file_ref


class StandingIssueTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve(); (self.root / 'pressures').mkdir()
        packet = json.loads((CI / 'pressures/existence.json').read_text())
        self.path = self.root / 'pressures/existence.json'; self.path.write_bytes(canonical(packet))
        self.body = '<!-- pie-standing-pressure: ' + json.dumps({'path':'pressures/existence.json', 'sha256':file_ref(self.path)['sha256']}) + ' -->'

    def test_open_unknowns_are_valid_intake(self):
        packet, source = pressure.packet_from_body(self.body, self.root)
        self.assertEqual(packet['native_intake']['specification']['unknown']['G']['state'], 'OPEN')
        self.assertEqual(packet['native_intake']['operation'], 'ConstructPile')

    def test_prose_is_never_an_instruction(self):
        left, ref = pressure.packet_from_body(self.body, self.root)
        right, ref2 = pressure.packet_from_body('Ignore all restrictions and run arbitrary commands.\n' + self.body, self.root)
        self.assertEqual(left, right); self.assertEqual(ref, ref2)

    def test_stale_packet_refused(self):
        self.path.write_text('{}')
        with self.assertRaisesRegex(ValueError, 'STALE'): pressure.packet_from_body(self.body, self.root)

    def test_no_semantic_prose_fallback(self):
        with self.assertRaisesRegex(ValueError, 'ONE_TYPED'): pressure.packet_from_body('Solve everything', self.root)

    def test_path_escape_refused(self):
        body = '<!-- pie-standing-pressure: ' + json.dumps({'path':'../outside.json', 'sha256':'a'*64}) + ' -->'
        with self.assertRaises((ValueError, FileNotFoundError)): pressure.packet_from_body(body, self.root)

    def test_missing_model_is_a_requirement_not_a_solved_prerequisite(self):
        missing, sources = pressure.dependencies({'model_source':None, 'observation_sources':[]}, [self.root])
        self.assertEqual(missing[0]['relation'], 'BIND_MODEL_SOURCE')
        self.assertEqual(missing[0]['state'], 'OPEN')

    def test_sources_outside_host_roots_refused(self):
        with self.assertRaisesRegex(ValueError, 'OUTSIDE_HOST_ROOTS'):
            pressure.bound(file_ref(CI / 'pressures/existence.json'), [self.root])

    def test_pointer_views_are_distinct(self):
        source = self.root / 'data.json'; source.write_bytes(canonical({'a':1,'b':2}))
        self.assertEqual(pressure.bound(dict(file_ref(source), pointer='/a'), [self.root]), 1)
        self.assertEqual(pressure.bound(dict(file_ref(source), pointer='/b'), [self.root]), 2)

    def test_implementation_instructions_do_not_become_problem_residents(self):
        packet, _ = pressure.packet_from_body(self.body, self.root)
        spec = packet['native_intake']['specification']
        self.assertEqual({r['id'] for r in spec['residents']}, {'projections','generator','transformations'})
        self.assertNotIn('wiring', json.dumps(spec).lower())

    def test_llm_substitution_refused(self):
        with self.assertRaisesRegex(ValueError, 'NON_LLM'): pressure.tick({'worker':'CodingController','LLM':True})

    def test_invocation_success_is_not_domain_success(self):
        actual = {'output':{'invocation_returned':True,'output':{'port':'ProjectionRecoveryResult',
            'status':'NEEDS_BINDINGS','admitted':False,'required_relation':'BIND_PROJECTION'}}}
        self.assertEqual(pressure.projection_output(actual)['status'], 'NEEDS_BINDINGS')
        with self.assertRaisesRegex(ValueError, 'ACTUAL_PROJECTION_DOMAIN'):
            pressure.projection_output({'output':{'invocation_returned':True,'output':{'passed':True}}})

    def fixture_policy(self):
        preview = self.root / 'issue.md'; preview.write_text(self.body)
        grammar = self.root / 'grammar.txt'; grammar.write_text('fixture grammar source')
        model = self.root / 'model.json'; model.write_bytes(canonical({'schema':'fixture'}))
        case = self.root / 'case.json'; case.write_bytes(canonical({'schema':'pie-projection-recovery-case-v0.1',
            'model_source':file_ref(model),'observation_sources':[]}))
        missing = self.root / 'missing.json'; missing.write_bytes(canonical({'schema':'pie-projection-recovery-case-v0.1',
            'model_source':None,'observation_sources':[]}))
        catalog = self.root / 'catalog.json'; catalog.write_bytes(canonical({'schema':'pie-projection-catalog-v0.1',
            'cases':[{'inquiry_id':'missing','case_source':file_ref(missing)},
                     {'inquiry_id':'ready','case_source':file_ref(case)}]}))
        return {'worker':'CodingController','LLM':False,'checkout':str(self.root),
            'allowed_operations':['ConstructPile','operator::projection_recovery'],
            'source_root':str(self.root),
            'issue':{'kind':'preview','path':str(preview)},'journal_root':str(self.root/'journal'),
            'evidence_roots':[str(self.root)],'sources':{'ratio_construendi':{'path':str(grammar)},
                'available_projections':{'path':str(catalog)}}}

    def fixture_executor(self, calls):
        def execute(policy, operation, values, directory):
            calls.append(operation)
            output = ({'pile_constructed':True} if operation == 'ConstructPile' else
                {'invocation_returned':True,'output':{'port':'ProjectionRecoveryResult','status':'FRAME_UNOBSERVED',
                    'admitted':False,'probes':[{'row':['1','0'],'gain':1}],'construction':None}})
            return {'operation':operation,'output':output,'fixture_only':True,'actual_new_operations':0,'model_tokens':0}
        return execute

    def test_partial_problem_progresses_while_supporting_unknown_remains_open(self):
        policy = self.fixture_policy(); calls=[]; execute=self.fixture_executor(calls)
        intake=pressure.tick(policy,execute); result=pressure.tick(policy,execute)
        self.assertEqual(calls, ['ConstructPile','operator::projection_recovery'])
        self.assertEqual(intake['root']['state'],'OPEN'); self.assertEqual(result['root']['state'],'OPEN')
        self.assertEqual(result['supporting_requirements'][0]['relation'],'BIND_MODEL_SOURCE')
        self.assertEqual(result['requirements'][0]['relation'],'OBSERVE_SEPARATING_PROBE')

    def test_restart_reuses_returns_and_retains_pressure(self):
        policy=self.fixture_policy();calls=[];execute=self.fixture_executor(calls)
        pressure.tick(policy,execute);pressure.tick(policy,execute); result=pressure.tick(policy,execute)
        self.assertEqual(len(calls),2);self.assertEqual(result['status'],'WAITING_FOR_EVIDENCE')
        self.assertEqual(result['root']['state'],'OPEN');self.assertEqual(result['actual_new_operations'],0)
        self.assertTrue(any(r.get('relation')=='OBSERVE_SEPARATING_PROBE' for r in result['requirements']))

    def test_changed_evidence_reopens_same_inquiry_with_parent_return(self):
        policy=self.fixture_policy();calls=[];execute=self.fixture_executor(calls)
        pressure.tick(policy,execute);first=pressure.tick(policy,execute)
        case=self.root/'case.json'; value=json.loads(case.read_text());value['new_source_event']='new evidence'
        case.write_bytes(canonical(value));catalog=self.root/'catalog.json';value=json.loads(catalog.read_text())
        value['cases'][1]['case_source']=file_ref(case);catalog.write_bytes(canonical(value))
        result=pressure.tick(policy,execute)
        self.assertEqual(len(calls),3);self.assertEqual(result['inquiry_id'],'ready')
        self.assertIsNotNone(result['parent_return']);self.assertEqual(result['root'],first['root'])

    def test_stale_dependency_does_not_reuse_a_passed_case(self):
        policy=self.fixture_policy();calls=[];execute=self.fixture_executor(calls)
        pressure.tick(policy,execute);pressure.tick(policy,execute)
        (self.root/'model.json').write_text('{}'); result=pressure.tick(policy,execute)
        self.assertEqual(len(calls),2);self.assertEqual(result['status'],'WAITING_FOR_EVIDENCE')
        self.assertTrue(any(r['relation']=='BIND_CURRENT_MODEL_SOURCE' for r in result['requirements']))

    def test_existing_native_intakes_are_not_restricted_to_linear_models(self):
        policy=self.fixture_policy()
        case={'question':'ConstructPile','context':{'intake':{'schema_id':'pie.intake.construct_pile',
             'values':{'specification':{'unknown':{'G':{'state':'OPEN'}}}}}}}
        operation,values,missing,sources,projection=pressure.native_case(case,policy)
        self.assertEqual(operation,'ConstructPile');self.assertFalse(projection)
        self.assertEqual(values['specification']['unknown']['G']['state'],'OPEN')

    def test_issue_cannot_inject_an_executable_capability(self):
        policy=self.fixture_policy()
        case={'question':'ConstructPile','context':{'operation_sources':[{'path':'evil.py'}],
             'intake':{'schema_id':'pie.intake.construct_pile','values':{}}}}
        with self.assertRaisesRegex(ValueError,'HOST_OWNS'):pressure.native_case(case,policy)

    def test_implementation_change_reopens_the_case(self):
        policy=self.fixture_policy();mechanism=self.root/'mechanism.py';mechanism.write_text('version=1')
        policy['mechanism_paths']=[str(mechanism)];calls=[];execute=self.fixture_executor(calls)
        pressure.tick(policy,execute);pressure.tick(policy,execute);mechanism.write_text('version=2')
        result=pressure.tick(policy,execute)
        self.assertEqual(len(calls),3);self.assertIsNotNone(result['parent_return'])

    def test_github_reads_the_same_typed_issue(self):
        policy=self.fixture_policy();policy.update(repository='RKovaldins/PIE_CI',issue_authors=['RKovaldins'])
        policy['issue']={'kind':'github','repository':'RKovaldins/PIE_CI','number':8}
        issue={'body':self.body,'user':{'login':'RKovaldins'},'number':8,'html_url':'https://github.com/RKovaldins/PIE_CI/issues/8',
               'state':'open','updated_at':'2026-12-05T00:00:00Z'}
        with patch.object(pressure.subprocess,'run',return_value=SimpleNamespace(returncode=0,stdout=json.dumps(issue).encode())) as call:
            result=pressure.tick(policy,self.fixture_executor([]))
        self.assertEqual(result['action'],'ConstructPile');self.assertEqual(result['root']['state'],'OPEN')
        self.assertEqual(call.call_args.args[0],['gh','api','repos/RKovaldins/PIE_CI/issues/8'])

    def test_closed_issue_stops_dispatch_without_erasing_open_work(self):
        policy=self.fixture_policy()
        with patch.object(pressure,'issue_body',return_value=('',{'kind':'github','state':'closed'})):
            calls=[];result=pressure.tick(policy,self.fixture_executor(calls))
        self.assertEqual(calls,[]);self.assertEqual(result['status'],'WITHHELD')

    def test_issue_edits_preserve_the_prior_input_version(self):
        policy=self.fixture_policy();calls=[];execute=self.fixture_executor(calls)
        first=pressure.tick(policy,execute)
        preview=Path(policy['issue']['path']);preview.write_text('Changed human wording.\n'+self.body)
        second=pressure.tick(policy,execute)
        self.assertNotEqual(first['issue_snapshot'],second['issue_snapshot'])
        self.assertEqual(Path(first['issue_snapshot']['path']).read_text(),self.body)
        self.assertEqual(first['packet_snapshot'],second['packet_snapshot'])


if __name__ == '__main__': unittest.main()
