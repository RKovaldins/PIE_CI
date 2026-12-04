"""Boundary controls for the native PIE worker, without mock success receipts."""
import copy
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

SOURCE=Path(os.environ.get('PIE_SOURCE_ROOT',Path(__file__).resolve().parents[1]/'runtime/distribution/plugin/runtime/PIE_v1.0'))
AVAILABLE=(SOURCE/'PIE_v2.0/Fin/pie_runtime/pie_worker.py').is_file()
if AVAILABLE:
    sys.path.insert(0,str(SOURCE/'PIE_v2.0/Fin'))
    from pie_runtime import pie_worker as native
    from pie_runtime.modular_operations import input_sources


@unittest.skipUnless(AVAILABLE,'PIE_SOURCE_ROOT must bind the native backend source dependency')
class WorkerControls(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.directory=Path(self.tmp.name)
        self.fixture=self.directory/'fixture.json';native.put(self.fixture,{'fixture':True})
        self.request={'schema':'pie-worker-request-v0.1','execution_authorized':True,
            'grant_id':'unittest-boundary-control','LLM':False,'operation':'ReadoutTransport',
            'values':{'case_source':native.source(SOURCE/'PIE_v2.0/Fin/spec/observer_mechanisms/shell_lossless.json')},
            'runtime':{'source_root':str(SOURCE),'python':native.source(sys.executable),
                       'evaluator':native.source(self.fixture),'executor_binding':native.source(self.fixture)},
            'allowed_operations':['ReadoutTransport','PIEWorker'],'max_depth':3}

    def prepared(self):
        return native.prepare(self.request,self.directory)

    def invalid(self,key,value,error):
        self.request[key]=value
        with self.assertRaisesRegex(ValueError,error):native.check_request(self.request,SOURCE)

    def test_requires_execution_authority(self):self.invalid('execution_authorized',False,'AUTHORIZED')
    def test_refuses_llm_execution(self):self.invalid('LLM',True,'NON_LLM')
    def test_operation_cannot_exceed_grant(self):self.invalid('operation','ProposeConstruction','OUTSIDE_WORKER_GRANT')
    def test_depth_is_bounded(self):self.invalid('max_depth',9,'BOUNDED_RECURSION')
    def test_child_cannot_start_beyond_depth(self):self.invalid('depth',4,'RECURSION_BOUNDARY')
    def test_effect_budget_is_bounded(self):self.invalid('max_operations',101,'BOUNDED_WORKER_OPERATIONS')
    def test_observation_budget_is_bounded(self):self.invalid('observer_seconds',481,'BOUNDED_WORKER_OBSERVATION')

    def test_stale_evaluator_stops_before_controller(self):
        self.fixture.write_text('{}',encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'STALE_WORKER_EXECUTION_BINDING'):
            native.check_request(self.request,SOURCE)

    def test_mutated_source_is_detected(self):
        binding=native.source(self.fixture);self.fixture.write_text('{}',encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'STALE_WORKER_SOURCE'):native.read_source(binding)

    def test_immutable_return_cannot_be_overwritten(self):
        with self.assertRaisesRegex(ValueError,'IMMUTABLE_WORKER_RETURN_CONFLICT'):
            native.put(self.fixture,{'different':True})

    def test_one_workspace_has_one_owner(self):
        with native.workspace_owner(self.directory):
            with self.assertRaises(OSError):
                with native.workspace_owner(self.directory):self.fail('second owner entered')

    def test_relative_ancestry_uses_containing_source(self):
        folder=self.directory/'nested';folder.mkdir()
        local=folder/'child.json';native.put(local,{'v':1})
        parent=folder/'parent.json';native.put(parent,{'source':dict(native.source(local),path='./child.json')})
        result=input_sources({'source':native.source(parent)},{'source':{'source_bound':True}},self.directory)
        self.assertIn(str(local.resolve()),[r['path'] for r in result])

    def test_repository_relative_ancestry_keeps_field_root(self):
        folder=self.directory/'nested';folder.mkdir()
        parent=folder/'parent.json';native.put(parent,{'source':dict(native.source(self.fixture),path='fixture.json')})
        result=input_sources({'source':native.source(parent)},{'source':{'source_bound':True}},self.directory)
        self.assertIn(str(self.fixture.resolve()),[r['path'] for r in result])

    def test_wrong_relative_ancestry_remains_stale(self):
        parent=self.directory/'parent.json'
        native.put(parent,{'source':{'path':'./missing.json','sha256':'0'*64}})
        with self.assertRaisesRegex(ValueError,'stale input/ancestry source'):
            input_sources({'source':native.source(parent)},{'source':{'source_bound':True}},self.directory)

    def test_source_pointer_does_not_execute_unselected_examples(self):
        parent=self.directory/'document.json'
        native.put(parent,{'selected':{'source':native.source(self.fixture)},
                           'documentation':{'path':'owner contract JSON','sha256':'example'}})
        binding=dict(native.source(parent),pointer='/selected')
        result=input_sources({'source':binding},{'source':{'source_bound':True}},self.directory)
        self.assertIn(str(self.fixture.resolve()),[r['path'] for r in result])

    def test_two_views_of_one_source_retain_both_dependencies(self):
        other=self.directory/'other.json';native.put(other,{'independent':True})
        document=self.directory/'views.json'
        native.put(document,{'left':{'source':native.source(self.fixture)},'right':{'source':native.source(other)}})
        values={key:dict(native.source(document),pointer='/'+key) for key in ['left','right']}
        result=input_sources(values,{key:{'source_bound':True} for key in values},self.directory)
        self.assertIn(str(other.resolve()),[r['path'] for r in result])

    def test_model_service_is_withheld_before_execution(self):
        self.request.update(operation='ProposeConstruction',allowed_operations=['ProposeConstruction'],values={})
        with self.assertRaisesRegex(ValueError,'WORKER_SERVICE_BINDING_WITHHELD'):
            native.prepare(self.request,self.directory)

    def test_missing_native_values_require_bindings(self):
        self.request.update(operation='ReadoutTransport',allowed_operations=['ReadoutTransport'],values={})
        with self.assertRaisesRegex(ValueError,'NATIVE_INTAKE_NEEDS_BINDINGS'):
            native.prepare(self.request,self.directory)

    def test_uncertain_component_is_not_replayed(self):
        prepared=self.prepared();native.put(self.directory/'STEP_000.intent.json',{'uncertain':True})
        with patch.object(native,'execute_step',side_effect=AssertionError('effect replayed')):
            with self.assertRaisesRegex(ValueError,'UNCERTAIN_NATIVE_EFFECT_NOT_REPEATED'):
                native.component(prepared['plan_source'],0,self.directory)

    def test_missing_component_cannot_close(self):
        prepared=self.prepared()
        with self.assertRaises(FileNotFoundError):native.finish(prepared['plan_source'],self.directory)

    def test_component_index_cannot_skip_declared_program(self):
        prepared=self.prepared()
        with self.assertRaisesRegex(ValueError,'NATIVE_COMPONENT_INDEX_OUTSIDE_PROGRAM'):
            native.component(prepared['plan_source'],1,self.directory)

    def test_modified_program_is_not_executed(self):
        prepared=self.prepared();path=Path(prepared['plan_source']['path']);path.write_text('{}')
        with self.assertRaisesRegex(ValueError,'STALE_WORKER_SOURCE'):
            native.component(prepared['plan_source'],0,self.directory)

    def test_false_observed_goal_is_not_certified(self):
        prepared=self.prepared()
        native.put(self.directory/'STEP_000.json',{'result':{'transport_processed':False}})
        result=native.finish(prepared['plan_source'],self.directory)
        self.assertIs(result['passed'],False)
        self.assertNotEqual(result['ratio_return'].get('closure'),'CONSTRUCTION_WITNESS_BOUND')
        self.assertIs(json.loads((self.directory/'ACTUAL_RETURN.json').read_text())['passed'],False)

    def test_child_operation_cannot_expand_parent_authority(self):
        child=copy.deepcopy(self.request);child['operation']='ProposeConstruction'
        binding=native.put(self.directory/'child.json',child)
        with patch.object(native,'run_request',side_effect=AssertionError('child dispatched')):
            with self.assertRaisesRegex(ValueError,'CHILD_OPERATION_EXCEEDS_PARENT_GRANT'):
                native.worker_recurse({'request_source':binding},root=SOURCE,runtime_services={
                    'worker_context':{'allowed_operations':['ReadoutTransport']}})

    def test_recursive_depth_stops_before_child_dispatch(self):
        binding=native.put(self.directory/'child.json',self.request)
        with patch.object(native,'run_request',side_effect=AssertionError('child dispatched')):
            with self.assertRaisesRegex(ValueError,'RECURSION_BOUNDARY_REACHED'):
                native.worker_recurse({'request_source':binding},root=SOURCE,runtime_services={
                    'worker_context':{'allowed_operations':['ReadoutTransport'],'depth':3,'max_depth':3}})

    def test_recursive_cycle_is_carried_before_child_dispatch(self):
        binding=native.put(self.directory/'child.json',self.request)
        key=native.content_digest({'operation':self.request['operation'],'values':self.request['values']})
        with patch.object(native,'run_request',side_effect=AssertionError('child dispatched')):
            with self.assertRaisesRegex(ValueError,'RECURSIVE_OPERATION_CYCLE_CARRIED'):
                native.worker_recurse({'request_source':binding},root=SOURCE,runtime_services={
                    'worker_context':{'allowed_operations':['ReadoutTransport'],'depth':0,'max_depth':3,'ancestors':[key]}})


if __name__=='__main__':unittest.main()
