"""Native compilation and real execution; synthetic face only tests checking."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from dataclasses import dataclass
from types import SimpleNamespace

V2=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(V2/'Fin'))
from pie_runtime.construction_preparation import prepare_construction
from pie_runtime.modular_operations import bind_generated_proposals, execute_step
from pie_runtime.workflow_runtime import materialize_generated_proposals, propose_construction


class PreparationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='PIE native construction ')
        self.run=Path(self.tmp.name)
        p=V2/'Fin/spec/observer_mechanisms/clean_producer.json'
        self.values={'case_source':{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}}

    def tearDown(self):
        self.tmp.cleanup()

    def call(self,operation='ResponseGeometry',values=None,services=True):
        return prepare_construction({'target_operation':operation,'target_values':self.values if values is None else values},
            root=V2.parent,runtime_services={'run_root':self.run} if services else {})

    def test_real_declared_parts_and_current_outputs(self):
        r=self.call()
        self.assertEqual(r['status'],'CONSTRUCTION_TEMPLATE_PREPARED',r)
        self.assertFalse(r['qwen_faces_generated'])
        self.assertFalse(r['execution_authorized'])
        self.assertEqual(r['target_intake']['values'],self.values)
        for ref in r['produced_artifacts']:
            self.assertTrue(Path(ref['path']).is_relative_to(self.run.resolve()))
            self.assertEqual(hashlib.sha256(Path(ref['path']).read_bytes()).hexdigest(),ref['sha256'])

    def test_prepared_template_is_consumed_by_real_binder_and_executor(self):
        r=self.call()
        template=r['construction_sources'][0]
        # Explicit synthetic decode for deterministic seam testing, not model evidence.
        face={'proposal':{'continuation':{'source_ref':'CURRENT_ARTIFACT','target_path':template['path']}}}
        materialized,residue=materialize_generated_proposals([face],admitted_sources=[template],root=V2.parent,output_root=self.run/'checked')
        self.assertEqual(residue,[])
        bindings,residue=bind_generated_proposals(materialized,root=V2.parent)
        self.assertEqual(residue,[])
        step=bindings[0]['runtime_contracts'][0]['mechanism']['steps'][0]
        observed=execute_step(step,self.values,root=V2.parent)
        self.assertEqual(observed['status'],'GEOMETRY_EXECUTED')
        self.assertEqual(observed['producers'][0]['readouts']['longitudinal_over_transverse']['value'],'2')

    def test_missing_target_values_retain_original_form(self):
        r=self.call(values={})
        self.assertEqual(r['status'],'NEEDS_BINDINGS')
        self.assertIn('context.intake.values.case_source',r['intake']['form']['required'])
        self.assertNotIn('construction_sources',r)

    def test_stale_target_source_cannot_be_prepared(self):
        values=copy.deepcopy(self.values)
        values['case_source']['sha256']='0'*64
        r=self.call(values=values)
        self.assertEqual(r['status'],'NEEDS_BINDINGS')
        self.assertNotIn('construction_sources',r)

    def test_unknown_identity_does_not_become_a_template(self):
        self.assertEqual(self.call('made.up')['required_relation'],'BIND_ONE_DECLARED_COMPOSITION')

    def test_alias_does_not_silently_select_operation(self):
        self.assertEqual(self.call('recover workflow lineage')['required_relation'],'BIND_ONE_DECLARED_COMPOSITION')

    def test_recursive_preparation_is_explicitly_unsupported(self):
        self.assertEqual(self.call('PrepareConstruction')['required_relation'],'RECURSIVE_PREPARATION_NOT_SUPPORTED')

    def test_run_root_required(self):
        self.assertEqual(self.call(services=False)['required_relation'],'BIND_RUNTIME_RUN_ROOT')

    def test_idempotent_output_bytes(self):
        a=self.call(); b=self.call()
        self.assertEqual(a['construction_sources'],b['construction_sources'])
        self.assertEqual(a['part_sources'],b['part_sources'])

    def test_immutable_output_drift_is_not_repaired(self):
        a=self.call(); p=Path(a['part_sources'][0]['path']); p.write_text('{}\n')
        b=self.call()
        self.assertEqual(b['status'],'NEEDS_BINDINGS')
        self.assertEqual(b['required_relation'],'IMMUTABLE_CONSTRUCTION_OUTPUT_CONFLICT')
        self.assertEqual(p.read_text(),'{}\n')

    def test_empty_native_form_is_supported(self):
        r=self.call('ObserverMechanismExamples',{})
        self.assertEqual(r['status'],'CONSTRUCTION_TEMPLATE_PREPARED',r)

    def test_values_aperture_is_bounded(self):
        r=self.call(values={'oversize':'x'*24577})
        self.assertEqual(r['required_relation'],'TARGET_VALUES_EXCEED_APERTURE')

    def test_nonobject_values_are_refused(self):
        r=prepare_construction({'target_operation':'ResponseGeometry','target_values':[]},root=V2.parent)
        self.assertEqual(r['required_relation'],'FILL_TARGET_NATIVE_VALUES')

    def test_short_coordinates_retain_actual_checked_sources(self):
        prepared=self.call()
        template=prepared['construction_sources'][0]
        @dataclass
        class SyntheticFace:
            guard_role:str
            proposal:dict
        cells=[]
        def synthetic_run(cell):
            cells.append(cell)
            target=cell.payload['structural_context']['witnessed_edges'][0]['target_path']
            return {'faces':[SyntheticFace('Q_dom',{'continuation':{'target_path':target}})],'residue':[]}
        r=propose_construction({'construction_sources':[template]},root=V2.parent,
            runtime_services={'resident_qwen':SimpleNamespace(run=synthetic_run),'run_root':self.run})
        self.assertEqual(r['construction_binding_count'],1,r)
        target=cells[0].payload['current_artifact']['path']
        self.assertLess(len(target),32)
        self.assertNotIn(str(self.run),json.dumps(cells[0].payload))
        self.assertEqual(r['admitted_source_coordinates'][target],template)
        bound=r['construction_bindings'][0]['source']
        record=json.loads(Path(bound['path']).read_text())
        self.assertEqual(record['origin']['admitted_source'],template)

    def test_coordinate_cannot_admit_another_source(self):
        prepared=self.call(); source=prepared['construction_sources'][0]
        other=dict(source,sha256='0'*64)
        face={'proposal':{'continuation':{'target_path':'construction-source-0.json'}}}
        output,residue=materialize_generated_proposals([face],admitted_sources=[source],root=V2.parent,
            output_root=self.run/'bad',source_coordinates={'construction-source-0.json':other})
        self.assertEqual(output,[])
        self.assertTrue(any('ADMISSION' in r for r in residue))

    def test_system_withholding_does_not_materialize_domain_selection(self):
        prepared=self.call();template=prepared['construction_sources'][0]
        @dataclass
        class SyntheticFace:
            guard_role:str
            proposal:dict
        def synthetic_run(cell):
            target=cell.payload['structural_context']['witnessed_edges'][0]['target_path']
            return {'faces':[SyntheticFace('Q_sys',{'kind':'SYSTEM_CONSTRAINT','constraint':'WITHHOLD'}),
                SyntheticFace('Q_dom',{'continuation':{'target_path':target}})],'residue':[]}
        r=propose_construction({'construction_sources':[template]},root=V2.parent,
            runtime_services={'resident_qwen':SimpleNamespace(run=synthetic_run),'run_root':self.run})
        self.assertEqual(r['execution_candidates'],[])
        self.assertIn('rho_qsys_withheld_construction',r['residue'])


if __name__=='__main__':
    unittest.main()
