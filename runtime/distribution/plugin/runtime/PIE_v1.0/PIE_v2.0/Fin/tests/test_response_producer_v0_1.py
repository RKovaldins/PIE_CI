"""Real parameter construction, source currentness and downstream geometry."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

V2=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(V2/'Fin'))
from pie_runtime.response_producer import construct_response_producer
from pie_runtime.response_geometry import response_geometry
from pie_runtime.construction_preparation import prepare_construction
from pie_runtime.modular_operations import bind_generated_proposals,execute_step
from pie_runtime.workflow_runtime import materialize_generated_proposals


class ProducerTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='PIE response producer ');self.folder=Path(self.tmp.name)
        self.source=V2/'Fin/spec/observer_mechanisms/construct_clean_producer.json'
        self.case=json.loads(self.source.read_text())
        self.case['sources'][0]['path']=str(V2/'Fin/spec/observer_mechanisms/FORMALISM.json')

    def tearDown(self):self.tmp.cleanup()

    def build(self,case=None):
        path=self.folder/'input.json';path.write_text(json.dumps(self.case if case is None else case))
        source={'path':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
        return construct_response_producer({'case_source':source},root=V2.parent,runtime_services={'run_root':self.folder})

    def test_constructs_current_immutable_geometry_case(self):
        result=self.build();self.assertTrue(result['producer_constructed'],result)
        source=result['case_source'];p=Path(source['path'])
        self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),source['sha256'])
        built=json.loads(p.read_text())
        self.assertNotIn('producers',self.case)
        self.assertEqual(len(built['producers']),3)
        self.assertEqual(built['production']['parameters'],self.case['variants'])
        self.assertEqual(self.build()['case_source'],source)

    def test_actual_geometry_consumes_generated_case(self):
        built=self.build();g=response_geometry(built,V2.parent)
        self.assertEqual(g['status'],'GEOMETRY_EXECUTED')
        self.assertTrue(all(p['readouts']['longitudinal_over_transverse']['value']=='2' for p in g['producers']))
        self.assertTrue(any(not c['producer_equal'] and c['metric_equal'] for c in g['comparisons']))

    def test_anisotropy_is_not_a_hardcoded_two(self):
        case=copy.deepcopy(self.case)
        for item in case['variants']:item['zeta']='3/2'
        g=response_geometry(self.build(case),V2.parent)
        self.assertTrue(all(p['readouts']['longitudinal_over_transverse']['value']=='9/4' for p in g['producers']))

    def test_zero_or_negative_anisotropy_and_zero_scale_refused(self):
        for key,value in [('zeta',0),('zeta',-1),('Lambda',0)]:
            case=copy.deepcopy(self.case);case['variants'][0][key]=value
            self.assertFalse(self.build(case)['producer_constructed'])

    def test_matrix_input_does_not_replace_parameters(self):
        case=copy.deepcopy(self.case);case['variants'][0]['matrix']=[[1]]
        self.assertFalse(self.build(case)['producer_constructed'])

    def test_missing_explicit_bridge_refused(self):
        case=copy.deepcopy(self.case);case.pop('index_bridge')
        self.assertFalse(self.build(case)['producer_constructed'])

    def test_stale_archive_binding_refused(self):
        case=copy.deepcopy(self.case);case['sources'][0]['sha256']='0'*64
        self.assertFalse(self.build(case)['producer_constructed'])

    def test_unknown_rule_and_bad_orientation_refused(self):
        case=copy.deepcopy(self.case);case['rule']='invented'
        self.assertFalse(self.build(case)['producer_constructed'])

    def test_prepared_two_step_composition_transports_actual_generated_source(self):
        bound=self.build()['parameter_source']
        prepared=prepare_construction({'target_operation':'ConstructResponseGeometry','target_values':{'case_source':bound}},
            root=V2.parent,runtime_services={'run_root':self.folder/'preparation'})
        self.assertEqual(prepared['status'],'CONSTRUCTION_TEMPLATE_PREPARED',prepared)
        template=prepared['construction_sources'][0]
        declaration=json.loads(Path(template['path']).read_text())
        self.assertEqual(declaration['construction']['interfaces'][0]['runtime_binding'],{'pointer':'','target':'input'})
        # Synthetic face is only deterministic seam coverage, not model evidence.
        face={'proposal':{'continuation':{'target_path':template['path']}}}
        materialized,residue=materialize_generated_proposals([face],admitted_sources=[template],root=V2.parent,output_root=self.folder/'checked')
        self.assertEqual(residue,[])
        bindings,residue=bind_generated_proposals(materialized,root=V2.parent)
        self.assertEqual(residue,[])
        result={'case_source':bound};outputs=[]
        for part in bindings[0]['runtime_contracts']:
            for step in part['mechanism']['steps']:
                result=execute_step(step,result,root=V2.parent,services={'run_root':self.folder/'execution'})
                outputs.append(result)
        self.assertTrue(outputs[0]['producer_constructed'])
        self.assertEqual(result['case_source'],outputs[0]['case_source'])
        self.assertEqual(result['status'],'GEOMETRY_EXECUTED')
        self.assertEqual(len(outputs),2)
        case=copy.deepcopy(self.case);case['variants'][0]['orientation']=True
        self.assertFalse(self.build(case)['producer_constructed'])


if __name__=='__main__':unittest.main()
