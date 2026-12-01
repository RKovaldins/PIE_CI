"""Actual roots, discovery operators, finite comparison and survivor construction."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

V2=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(V2/'Fin'))
from pie_runtime.calibration import _read
from pie_runtime.response_selection import DATA,recover_response_producer
from pie_runtime.response_producer import construct_response_producer
from pie_runtime.response_producer import construct_case
from pie_runtime.response_geometry import response_geometry
from pie_runtime.construction_preparation import prepare_construction
from pie_runtime.modular_operations import bind_generated_proposals,execute_step
from pie_runtime.workflow_runtime import materialize_generated_proposals


def ref(p):return {'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}


class SelectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(prefix='PIE response selection ');cls.folder=Path(cls.tmp.name)
        cls.results={name:recover_response_producer({'case_source':ref(DATA/(name+'.json'))},root=V2.parent,
            runtime_services={'run_root':cls.folder/name}) for name in ['broad','clean_branch','orientation_bound','empty']}

    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()

    def altered(self,case):
        p=self.folder/'altered.json';p.write_text(json.dumps(case))
        return recover_response_producer({'case_source':ref(p)},root=V2.parent,runtime_services={'run_root':self.folder/'altered'})

    def base(self):return _read(ref(DATA/'broad.json'),V2.parent)

    def test_positive_root_is_recovered_from_source_polynomial(self):
        r=self.results['broad'];self.assertEqual(r['status'],'PRODUCER_SET_MULTIVALUED',r)
        rec=next(p for p in r['parameter_recovery'] if p['parameter']=='zeta')
        self.assertEqual(rec['recovered_roots'],[{'sqrt':2}])
        self.assertEqual(len(r['survivors']),4)

    def test_scale_and_orientation_not_silently_selected(self):
        r=self.results['broad']
        self.assertEqual({p['Lambda'] for p in r['survivors']},{'11/4','11/5'})
        self.assertEqual({p['orientation'] for p in r['survivors']},{-1,1})
        self.assertEqual({d['parameter'] for d in r['missing_distinctions']},{'Lambda','orientation'})
        self.assertFalse(r['global_uniqueness_claimed'])

    def test_explicit_clean_branch_narrows_family(self):
        r=self.results['clean_branch'];self.assertEqual(r['status'],'PRODUCER_SET_MULTIVALUED',r)
        self.assertEqual(len(r['survivors']),2)
        self.assertEqual({p['Lambda'] for p in r['survivors']},{'11/4'})
        rec=next(p for p in r['parameter_recovery'] if p['parameter']=='Lambda')
        self.assertEqual(rec['recovered_roots'],['11/4'])

    def test_one_result_is_relative_to_declared_orientation_domain(self):
        r=self.results['orientation_bound'];self.assertEqual(r['status'],'PRODUCER_SELECTED_WITHIN_DECLARED_FIBER',r)
        self.assertEqual(len(r['survivors']),1)
        self.assertFalse(r['global_uniqueness_claimed'])

    def test_empty_fiber_does_not_invent_missing_producer(self):
        r=self.results['empty'];self.assertEqual(r['status'],'NO_ADMISSIBLE_PRODUCER',r)
        self.assertEqual(r['survivors'],[]);self.assertIsNone(r['case_source'])

    def test_existing_abstraction_inversion_and_deletions_ran(self):
        d=self.results['clean_branch']['discovery']
        self.assertEqual(d['status'],'DISCOVERY_CANDIDATE_SEATED')
        self.assertTrue(d['inversions'])
        self.assertEqual({b['deleted_term'] for b in d['breaks'] if b['discriminating']},{'clean_anisotropy','clean_scale'})
        self.assertTrue(all(c['preserved'] for c in d['preserved_controls']))

    def test_all_survivors_construct_and_read(self):
        r=self.results['broad'];built=construct_response_producer(r,root=V2.parent,runtime_services={'run_root':self.folder/'build'})
        self.assertTrue(built['producer_constructed'],built)
        result=response_geometry(built,V2.parent)
        self.assertEqual(result['status'],'GEOMETRY_EXECUTED')
        self.assertEqual(len(result['producers']),4)
        self.assertTrue(all(p['readouts']['longitudinal_over_transverse']['value']=='2' for p in result['producers']))

    def test_full_action_gap_is_preserved_without_blocking_clean_face(self):
        r=self.results['broad']
        self.assertEqual(r['action_boundary']['status'],'FUNCTIONAL_ACTION_LOCATED_NUMERICAL_PULLBACK_OPEN')
        self.assertFalse(r['action_boundary']['construction_blocked'])

    def test_unknown_constraint_returns_exact_obligation(self):
        case=self.base();case['active_constraints']=['invented']
        r=self.altered(case);self.assertEqual(r['status'],'NEEDS_BINDINGS')
        self.assertEqual(r['required_relation'],'BIND_ACTIVE_SOURCE_CONSTRAINTS')

    def test_stale_authority_is_refused(self):
        case=self.base();case['authority_source']['sha256']='0'*64
        r=self.altered(case);self.assertEqual(r['status'],'NEEDS_BINDINGS')

    def test_large_fiber_is_refused_before_construction(self):
        case=self.base();case['parameter_domains']['Lambda']={'values':list(range(1,17))}
        case['parameter_domains']['zeta']={'values':list(range(1,17))}
        r=self.altered(case);self.assertEqual(r['required_relation'],'PARAMETER_FIBER_EXCEEDS_64')

    def test_labelled_synthetic_constraint_control_is_not_hardcoded_two(self):
        case=self.base();authority=_read(case['authority_source'],V2.parent)
        authority['translation_role']='LABELLED_SYNTHETIC_CONTROL_NOT_AN_ARCHIVE_RESULT'
        authority['constraints'][0]['polynomial'][1]['coefficient']=-9
        p=self.folder/'synthetic_constraint.json';p.write_text(json.dumps(authority))
        case['authority_source']=ref(p);case['sources']=[ref(p)]
        r=self.altered(case);self.assertEqual(r['status'],'PRODUCER_SET_MULTIVALUED',r)
        self.assertTrue(all(p['zeta']=='3' for p in r['survivors']))
        built=construct_response_producer(r,root=V2.parent,runtime_services={'run_root':self.folder/'control'})
        result=response_geometry(built,V2.parent)
        self.assertTrue(all(p['readouts']['longitudinal_over_transverse']['value']=='9' for p in result['producers']))

    def test_wrong_actual_response_cannot_pass_by_echoing_requested_parameters(self):
        def wrong_case(*args,**kwargs):
            result=construct_case(*args,**kwargs)
            result['producers'][0]['matrix']=[[1,0,0],[0,1,0],[0,0,1]]
            return result
        with patch('pie_runtime.response_selection.construct_case',wrong_case):
            r=self.altered(self.base())
        self.assertEqual(r['status'],'NO_ADMISSIBLE_PRODUCER',r)
        self.assertTrue(all(not o['construction_matches_parameters'] for o in r['actual_candidate_observations']))

    def test_prepared_three_step_family_uses_declared_transports(self):
        values={'case_source':ref(DATA/'broad.json')}
        prepared=prepare_construction({'target_operation':'RecoverResponseGeometry','target_values':values},
            root=V2.parent,runtime_services={'run_root':self.folder/'preparation'})
        self.assertEqual(prepared['status'],'CONSTRUCTION_TEMPLATE_PREPARED',prepared)
        self.assertEqual(len(prepared['part_sources']),3)
        template=prepared['construction_sources'][0];record=_read(template,V2.parent)
        self.assertTrue(all(e['runtime_binding']=={'pointer':'','target':'input'} for e in record['construction']['interfaces']))
        # Synthetic decode covers deterministic binding only; live generation is separate.
        faces,residue=materialize_generated_proposals([{'proposal':{'continuation':{'target_path':template['path']}}}],
            admitted_sources=[template],root=V2.parent,output_root=self.folder/'checked')
        self.assertEqual(residue,[])
        bindings,residue=bind_generated_proposals(faces,root=V2.parent);self.assertEqual(residue,[])
        outputs=[];result=values
        for part in bindings[0]['runtime_contracts']:
            result=execute_step(part['mechanism']['steps'][0],result,root=V2.parent,services={'run_root':self.folder/'executed'})
            outputs.append(result)
        self.assertEqual(outputs[0]['status'],'PRODUCER_SET_MULTIVALUED')
        self.assertEqual(len(outputs[0]['survivors']),4)
        self.assertEqual(outputs[1]['case_source'],outputs[2]['case_source'])
        self.assertEqual(outputs[2]['status'],'GEOMETRY_EXECUTED')
        self.assertEqual(len(outputs[2]['producers']),4)


if __name__=='__main__':unittest.main()
