"""Executable rebinding, stage preservation and complete shipped-script coverage."""
import ast
import copy
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import warnings

FIN=Path(__file__).resolve().parents[1]
ROOT=FIN.parents[1]
sys.path.insert(0,str(FIN))
from pie_runtime.script_rebinding import BindingRuntime,describe_script,source_ref
from pie_runtime.operation_adapters import invoke_declared
from pie_runtime import research_compositions as chain


class ScriptBindingTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='PIE rebound Ričards ')
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)

    def write(self,name,text):
        path=self.root/name; path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(text,encoding='utf-8'); return path

    def binding(self,path,values,**extra):
        return {'modules':[{'source':source_ref(path,self.root),'values':values}],**extra}

    def invoke(self,path,binding,arguments=None,others=()):
        target={'kind':'script','source':source_ref(path,self.root),'symbol':'__main__',
            'binding_sources':[source_ref(p,self.root) for p in (path,*others)]}
        with patch.dict(os.environ,{'PIE_REPOSITORY_ROOT':str(self.root)}):
            return invoke_declared({'_declared_target':target,'arguments':arguments or {},'bindings':binding},root=self.root)

    def test_discovery_never_imports_or_executes_the_script(self):
        path=self.write('discovery.py',"from pathlib import Path\nOUT=Path('old.json')\nraise RuntimeError('must not execute')\n")
        contract=describe_script(path,self.root)
        self.assertIn('global:OUT',contract['ports'])
        self.assertEqual(contract['ports']['global:OUT']['python_type'],'Path')
        self.assertFalse((self.root/'old.json').exists())

    def test_rebound_cli_uses_new_sources_and_preserves_all_fixture_stages(self):
        path=self.write('program.py',"""from pathlib import Path
import json
LEFT=Path('old-left.json')
RIGHT=Path('old-right.json')
OUT=Path('old-output.json')
STAGES=('read','calculate','write')
def main():
    a=json.loads(LEFT.read_text());b=json.loads(RIGHT.read_text())
    value={'sum':a['n']+b['n'],'stages':list(STAGES)}
    OUT.write_text(json.dumps(value))
    print(json.dumps(value))
if __name__=='__main__':main()
""")
        left=self.write('new-left.json','{"n":7}');right=self.write('new-right.json','{"n":11}')
        original=self.write('old-output.json','frozen parent')
        binding=self.binding(path,{'global:LEFT':{'source':source_ref(left,self.root)},
            'global:RIGHT':{'source':source_ref(right,self.root)},'global:OUT':{'value':'new-output.json'}})
        result=self.invoke(path,binding)
        self.assertEqual(result['output'],{'sum':18,'stages':['read','calculate','write']})
        self.assertEqual(original.read_text(),'frozen parent')
        self.assertEqual(json.loads((self.root/'new-output.json').read_text())['sum'],18)
        self.assertEqual(len(result['rebinding']['used_ports']),3)

    def test_literal_path_inside_function_can_be_rebound(self):
        path=self.write('literal.py',"from pathlib import Path\ndef main():\n    print(Path('old.txt').read_text())\nif __name__=='__main__':main()\n")
        self.write('new.txt','new source')
        contract=describe_script(path,self.root)
        port=next(k for k,v in contract['ports'].items() if v.get('default')=='old.txt')
        result=self.invoke(path,self.binding(path,{port:{'value':'new.txt'}}))
        self.assertIn('new source',result['output']['stdout'])

    def test_local_shadow_is_not_replaced_by_global_binding(self):
        path=self.write('shadow.py',"VALUE=1\ndef result():\n    VALUE=2\n    return VALUE\n")
        result=self.invoke(path,self.binding(path,{'global:VALUE':{'value':9}}),{'entrypoint':'result'})
        self.assertEqual(result['output'],2)

    def test_installed_module_is_bound_when_field_has_identical_source_copy(self):
        field=self.root/'field';runtime=self.root/'installed';field.mkdir();runtime.mkdir()
        body='VALUE=1\ndef result():return VALUE\n'
        (field/'same.py').write_text(body,encoding='utf-8')
        path=runtime/'same.py';path.write_text(body,encoding='utf-8')
        declared=source_ref(path,runtime)
        target={'kind':'script','source':dict(declared,path=str(path)),
            'binding_sources':[declared],'symbol':'__main__'}
        payload={'_declared_target':target,'_declared_target_root':str(runtime),
            'arguments':{'entrypoint':'result'},'bindings':self.binding(path,
                {'global:VALUE':{'value':41}})}
        payload['bindings']['modules'][0]['source']=declared
        with patch.dict(os.environ,{'PIE_REPOSITORY_ROOT':str(field)}):
            result=invoke_declared(payload,root=field)
        self.assertEqual(result['output'],41)
        self.assertEqual(Path(result['rebinding']['used_ports'][0]['module']).resolve(),path.resolve())
        self.assertEqual(Path(result['rebinding']['working_directory']).resolve(),field.resolve())
        self.assertEqual((field/'same.py').read_text(encoding='utf-8'),body)

    def test_dynamic_import_dependency_is_bound_only_inside_its_worker(self):
        helper=self.write('helper.py','VALUE=1\n')
        path=self.write('caller.py',"""import importlib.util
from pathlib import Path
def result():
    spec=importlib.util.spec_from_file_location('helper_case',Path(__file__).with_name('helper.py'))
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module.VALUE
""")
        binding=self.binding(helper,{'global:VALUE':{'value':23}})
        result=self.invoke(path,binding,{'entrypoint':'result'},others=[helper])
        self.assertEqual(result['output'],23)
        again=self.invoke(path,{'use_defaults':True},{'entrypoint':'result'},others=[helper])
        self.assertEqual(again['output'],1)

    def test_async_and_variadic_entrypoint_is_callable(self):
        path=self.write('async_case.py','async def result(*values,offset=0):\n    return sum(values)+offset\n')
        result=self.invoke(path,{'use_defaults':True},{'entrypoint':'result','positional':[2,3],'parameters':{'offset':7}})
        self.assertEqual(result['output'],12)

    def test_readout_map_uses_current_public_source_callables(self):
        callback=self.write('readout.py','def measurement(state):return state["new"]\n')
        source=dict(source_ref(callback,self.root),symbol='measurement')
        path=self.write('observations.py','PROBES={"axis":lambda state:state["old"]}\ndef result():return PROBES["axis"]({"new":31})\n')
        binding=self.binding(path,{'global:PROBES':{'callables':{'axis':source}}})
        result=self.invoke(path,binding,{'entrypoint':'result'})
        self.assertEqual(result['output'],31)
        self.assertEqual(result['rebinding']['input_sources'][0]['role'],'EXECUTABLE_INPUT')

    def test_rebinding_strings_does_not_evaluate_python(self):
        path=self.write('text.py','TEXT="original"\ndef result():return TEXT\n')
        text="__import__('os').system('must-not-run')"
        result=self.invoke(path,self.binding(path,{'global:TEXT':{'value':text}}),{'entrypoint':'result'})
        self.assertEqual(result['output'],text)

    def test_unknown_ports_and_stage_replacement_are_rejected(self):
        path=self.write('protected.py','STAGES=("one","two")\nVALUE=1\n')
        for name in ('global:unknown','global:STAGES'):
            with self.subTest(name=name),self.assertRaisesRegex(ValueError,'SELECT_DECLARED_DATA_PORT'):
                BindingRuntime(self.binding(path,{name:{'value':[]}}),self.root,[source_ref(path,self.root)])

    def test_stale_module_and_stale_input_do_not_execute(self):
        path=self.write('current.py','VALUE=1\n');source=source_ref(path,self.root)
        binding={'modules':[{'source':source,'values':{'global:VALUE':{'value':2}}}]}
        path.write_text('VALUE=3\n')
        with self.assertRaisesRegex(ValueError,'BIND_CURRENT_DECLARED_MODULE'):
            BindingRuntime(binding,self.root,[source])
        data=self.write('input.json','{"n":1}')
        binding=self.binding(path,{'global:VALUE':{'source':source_ref(data,self.root),'read':'json'}})
        data.write_text('{"n":2}')
        with self.assertRaisesRegex(ValueError,'RECOVER_CURRENT_INPUT_SOURCE'):
            BindingRuntime(binding,self.root,[source_ref(path,self.root)])

    def test_overlapping_bindings_are_explicitly_refused(self):
        path=self.write('overlap.py',"from pathlib import Path\nROOT=Path('old.json')\n")
        ports=describe_script(path,self.root)['ports']
        literal=next(k for k,v in ports.items() if v.get('default')=='old.json')
        with self.assertRaisesRegex(ValueError,'BINDING_PORTS_OVERLAP'):
            BindingRuntime(self.binding(path,{'global:ROOT':{'value':'other'},literal:{'value':'different'}}),self.root,[source_ref(path,self.root)])

    def test_undeclared_defaults_are_not_silent_rebinding(self):
        path=self.write('defaults.py','print("original")\n')
        with self.assertRaisesRegex(ValueError,'BIND_VALUES_OR_EXPLICIT_SOURCE_DEFAULTS'):
            BindingRuntime({},self.root,[source_ref(path,self.root)])


class FullChainTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='PIE fresh lane pair ');self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.sources={}
        for key,filename,cycle in [('left','sigma_user_lane_v0_1.json',17),('right','sigma_no_user_lane_v0_1.json',29)]:
            data=json.loads((ROOT/'runs/cross_lane_freeze_probe_compare_v0_1'/filename).read_text(encoding='utf-8'))
            data['lane']='new_'+key;data['compare_state']='new_source_bound_trial';data['state_diagnostics']['cycle']=cycle
            path=self.root/(key+'.json');path.write_text(json.dumps(data),encoding='utf-8')
            self.sources[key]=source_ref(path,self.root)

    def prefix(self):
        value=chain.freeze_lanes({'lane_sources':self.sources},root=self.root)
        value=chain.transport_lanes(value,root=self.root)
        return chain.compare_lanes(value,root=self.root)

    def test_simultaneous_stage_bindings_keep_their_own_values(self):
        from concurrent.futures import ThreadPoolExecutor
        import threading
        barrier=threading.Barrier(2)
        original=BindingRuntime.load
        def synchronized(runtime,*args,**kwargs):
            barrier.wait(timeout=10)
            return original(runtime,*args,**kwargs)
        def run(step):
            return chain.tool('run_cross_lane_hessian_upgrade_v0_1.py','hessian',
                {'hessian':{'STEP':{'value':step}}}).STEP
        with patch.object(BindingRuntime,'load',synchronized),ThreadPoolExecutor(max_workers=2) as pool:
            left,right=[pool.submit(run,step) for step in (0.0123,0.0456)]
            self.assertEqual((left.result(),right.result()),(0.0123,0.0456))

    def test_new_pair_executes_every_original_stage_and_real_hessian(self):
        value=self.prefix();result=chain.hessian_lanes(value,root=self.root)
        self.assertEqual([r['stage'] for r in result['stage_receipts']],['freeze','transport','comparator','hessian'])
        self.assertTrue(result['cross_lane_hessian_built'])
        self.assertEqual(result['hessian']['verdict'],'D_AB_ORDER2_FACE_BUILT')
        self.assertEqual(result['binding_mode'],'SOURCE_BOUND_LANE_PAIR')

    def test_fibre_and_missing_stage_cannot_complete_full_chain(self):
        for value in ({'port':'FibreComparison'}, {'port':'AuditedLaneComparator','stage_receipts':[]}):
            with self.assertRaisesRegex(ValueError,'NEEDS_STAGE_RETURNS'):
                chain.hessian_lanes(value,root=self.root)

    def test_changed_intermediate_is_not_the_prior_stage_return(self):
        value=self.prefix();value['comparator']['tampered']=True
        with self.assertRaisesRegex(ValueError,'RECOVER_CURRENT_STAGE_OUTPUT'):
            chain.hessian_lanes(value,root=self.root)

    def test_parameters_change_data_not_the_required_stage_set(self):
        request={'lane_sources':self.sources,'parameters':{'hessian':{'STEP':{'value':0.02}}}}
        value=chain.freeze_lanes(request,root=self.root)
        value=chain.transport_lanes(value,root=self.root);value=chain.compare_lanes(value,root=self.root)
        result=chain.hessian_lanes(value,root=self.root)
        self.assertIn('global:STEP',next(iter(result['stage_receipts'][-1]['parameter_binding']['bound_ports'].values())))
        bad=chain.freeze_lanes({'lane_sources':self.sources,'parameters':{'hessian':{'STAGES':{'value':[]}}}},root=self.root)
        bad=chain.transport_lanes(bad,root=self.root);bad=chain.compare_lanes(bad,root=self.root)
        with self.assertRaisesRegex(ValueError,'stage/dependency replacement'):
            chain.hessian_lanes(bad,root=self.root)


class NativeBindingTests(unittest.TestCase):
    """The public intake and checked executor carry bindings, not just adapters."""
    def setUp(self):
        from test_operation_catalogue_v0_1 import OperationCatalogueTests
        self.temp=tempfile.TemporaryDirectory(dir=ROOT/'runs')
        self.addCleanup(self.temp.cleanup)
        self.work=Path(self.temp.name)
        self.assistant=OperationCatalogueTests.assistant.__get__(self)

    def test_native_rebind_intake_executes_current_script_with_bound_map(self):
        path=ROOT/'tools/run_cross_lane_hessian_upgrade_v0_1.py'
        values={'arguments':{'entrypoint':'sector_indices','parameters':{'basis':['new-axis']}},
            'bindings':{'modules':[{'source':source_ref(path,ROOT),
                'values':{'global:SECTOR_MAP':{'value':{'new-sector':['new-axis']}}}}]}}
        result=self.assistant().query('tools.run_cross_lane_hessian_upgrade_v0_1::REBIND',
            context={'execution_authorized':True,'intake':{'values':values}},
            scope='native_rebinding_test',execute_tools=True)
        actual=result['actual_consequence']
        self.assertTrue(actual['passed'],actual)
        returned=actual['actual_results'][0]
        self.assertEqual(returned['output'],{'new-sector':[0]})
        self.assertTrue(returned['rebinding']['control_flow_preserved'])

    def test_native_composition_accepts_new_sources_and_executes_all_four_stages(self):
        sources={}
        for side,name in [('left','sigma_user_lane_v0_1.json'),('right','sigma_no_user_lane_v0_1.json')]:
            data=json.loads((ROOT/'runs/cross_lane_freeze_probe_compare_v0_1'/name).read_text(encoding='utf-8'))
            data['lane']='native_new_'+side
            path=self.work/(side+'.json');path.write_text(json.dumps(data),encoding='utf-8')
            sources[side]=source_ref(path,ROOT)
        result=self.assistant().query('CrossLaneRecoverableHessian',context={'execution_authorized':True,
            'intake':{'values':{'lane_sources':sources,'parameters':{'hessian':{'STEP':{'value':0.02}}}}}},
            scope='native_full_collision_test',execute_tools=True)
        actual=result['actual_consequence']
        self.assertTrue(actual['passed'],actual)
        self.assertEqual(actual['executed_step_count'],4)
        returned=actual['actual_results'][-1]
        self.assertEqual([r['stage'] for r in returned['stage_receipts']],list(chain.STAGES))
        self.assertEqual(returned['binding_mode'],'SOURCE_BOUND_LANE_PAIR')
        self.assertTrue(returned['cross_lane_hessian_built'])


if __name__=='__main__': unittest.main()
