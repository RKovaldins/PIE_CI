"""Actual finite reads/forcing on real bound files; no caller verdict fixtures."""
import copy
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from pie_runtime import calibration as c


class CalibrationContracts(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='calibration with spaces ')
        self.root=Path(self.tmp.name)
        for name in c.EXAMPLE_FILES:
            shutil.copyfile(c.DATA/name,self.root/name)

    def tearDown(self): self.tmp.cleanup()

    def save(self,name,value):
        path=self.root/name; path.write_text(json.dumps(value,allow_nan=False),encoding='utf-8')
        return self.ref(name)

    def ref(self,name):
        p=self.root/name
        return {'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}

    def read(self,name): return json.loads((self.root/name).read_text())

    def run_case(self,name):
        a=c.recover_calibration_input({'case_source':self.ref(name)},root=self.root)
        b=c.evaluate_calibration(a,root=self.root)
        return c.summarize_calibration(b,root=self.root)

    def change_case(self,name,change):
        case=self.read(name); change(case); self.save(name,case)

    def change_request(self,change):
        value=self.read('premise_request.json');change(value);self.save('premise_request.json',value)
        self.change_case('premise_case.json',lambda o:o.update(request_source=self.ref('premise_request.json')))

    def test_real_music_reads(self):
        r=self.run_case('music_case.json')['comparison']
        self.assertEqual(r['classification'],'LOCALLY_NULL_GLOBALLY_READABLE')
        self.assertEqual(r['aperture_reads'],{'recurrence':0,'boundary':1,'interface_gain':'7/10'})
        self.assertEqual(r['delete_response']['direct_return']['common_count'],0)
        self.assertEqual([e['common_count'] for e in r['delete_response']['inserted_return']],[2,1])

    def test_music_identity_and_closure(self):
        r=self.run_case('music_case.json')['comparison']
        self.assertTrue(r['delete_response']['recurrence_preserved'])
        self.assertTrue(r['delete_response']['boundary_path_changed'])
        self.assertFalse(r['global_identity_claimed'])

    def test_actual_cyclic_transport(self):
        t=self.run_case('music_case.json')['comparison']['transport']
        self.assertEqual(t['offset'],2)
        self.assertTrue(t['all_pairwise_intersections_preserved'])
        self.assertTrue(t['boundary_overlap_counts_preserved'])

    def test_unread_performance_carried(self):
        r=self.run_case('music_case.json')['comparison']
        self.assertEqual(r['unread'],self.read('music_observation.json')['residue'])
        self.assertNotIn('perceptual_closure_measured',r)

    def test_prior_human_expectation_does_not_determine_classification(self):
        self.change_case('music_case.json',lambda o:o.update(expected_classification='ABSENT',expected_same=False))
        r=self.run_case('music_case.json')
        self.assertEqual(r['comparison']['classification'],'LOCALLY_NULL_GLOBALLY_READABLE')
        self.assertFalse(r['human_expected_classification_is_authority'])

    def test_missing_source_is_construction_not_refutation(self):
        r=c.recover_calibration_input({},root=self.root)
        self.assertFalse(r['supported_input'])
        self.assertFalse(r['construction']['object_refuted'])
        self.assertIn('required_inputs',r['construction'])

    def test_stale_top_source(self):
        binding=self.ref('music_case.json');(self.root/'music_case.json').write_text('{}')
        r=c.recover_calibration_input({'case_source':binding},root=self.root)
        self.assertFalse(r['supported_input'])

    def test_stale_nested_source(self):
        (self.root/'music_observation.json').write_text('{}')
        r=self.run_case('music_case.json')['comparison']
        self.assertEqual(r['status'],'NEEDS_BINDINGS')
        self.assertFalse(r['object_refuted'])

    def test_between_stage_drift(self):
        a=c.recover_calibration_input({'case_source':self.ref('music_case.json')},root=self.root)
        (self.root/'music_case.json').write_text('{}')
        r=c.evaluate_calibration(a,root=self.root)
        self.assertFalse(r['supported_input'])

    def test_supplied_intermediate_case_cannot_change_read(self):
        a=c.recover_calibration_input({'case_source':self.ref('music_case.json')},root=self.root)
        a['case']['adapter']='fabricated_adapter'
        self.assertEqual(c.evaluate_calibration(a,root=self.root)['comparison']['aperture_reads']['interface_gain'],'7/10')

    def test_unknown_face_not_absence(self):
        self.change_case('music_case.json',lambda o:o.update(kind='unrecognized_research'))
        r=self.run_case('music_case.json')
        self.assertFalse(r['supported_input']);self.assertFalse(r['construction']['object_refuted'])

    def test_case_relative_escape_refused(self):
        self.change_case('music_case.json',lambda o:o['model_source'].update(path='./../outside.json'))
        self.assertFalse(self.run_case('music_case.json')['supported_input'])

    def test_no_question_does_not_invent_investigation(self):
        self.change_case('music_case.json',lambda o:o.pop('question'))
        self.assertFalse(self.run_case('music_case.json')['supported_input'])

    def test_wrong_port_refused(self):
        with self.assertRaises(ValueError):c.evaluate_calibration({'port':'SomethingElse'},root=self.root)

    def finite(self,components,recurrence,boundary,element,**other):
        model={'components':components,'recurrent_cycle':recurrence,'boundary_cycle':boundary,'element':element,**other}
        ref=self.save('model.json',model)
        self.save('finite.json',{'schema':c.SCHEMA,'kind':'finite_components','question':'What changes on this finite face?','model_source':ref})
        return self.run_case('finite.json')['comparison']

    def test_generic_finite_components(self):
        r=self.finite({'x':['a'],'y':['b'],'z':['c'],'w':['a','c']},['x','y','z','x'],['x','y','z','w','x'],'w')
        self.assertEqual(r['aperture_reads']['interface_gain'],'1')

    def test_changed_recurrence_refused(self):
        r=self.finite({'x':['a'],'y':['b'],'z':['c'],'w':['a','c']},['x','y','z','x'],['x','z','y','w','x'],'w')
        self.assertEqual(r['status'],'NEEDS_BINDINGS')

    def test_duplicate_components_not_novelty(self):
        r=self.finite({'x':['a','a'],'y':['b'],'z':['c'],'w':['a','c']},['x','y','z','x'],['x','y','z','w','x'],'w')
        self.assertEqual(r['status'],'NEEDS_BINDINGS')

    def charts(self,left=52,right=156,transport=True):
        def chart(value,gauge):
            return {'axes':[{'id':'pulse','label':'pulse','type':'Real','unit':gauge,'value_convention':'declared counting unit per minute'}],
                'values':[value],'gauge':gauge,'invariant':'same declared periodic event'}
        self.save('charts.json',{'a':chart(left,'dotted'),'b':chart(right,'subdivision')})
        ref=self.ref('charts.json')
        case={'schema':c.SCHEMA,'kind':'chart_transport','question':'Do these declared clocks match after transport?',
            'left':{'source':ref,'pointer':'/a'},'right':{'source':ref,'pointer':'/b'}}
        if transport:
            t={'source_axes':['pulse'],'target_axes':chart(right,'subdivision')['axes'],'matrix':[[3]],
                'source_invariant_covector':[3],'target_invariant_covector':[1],'target_gauge':'subdivision'}
            case['left_transport']={'source':self.save('transport.json',t)}
        self.save('chart_case.json',case)
        return self.run_case('chart_case.json')['comparison']

    def test_existing_chart_transport(self):
        r=self.charts();self.assertEqual(r['verdict'],'EQUAL_ON_BOUND_COMMON_FACE')
        self.assertFalse(r['global_identity_claimed'])

    def test_chart_difference_is_not_failure(self):
        r=self.charts(right=157);self.assertEqual(r['verdict'],'DIFFERENT_ON_BOUND_COMMON_FACE')

    def test_chart_without_transport_is_noncomparable(self):
        r=self.charts(transport=False);self.assertEqual(r['status'],'NONCOMPARABLE')
        self.assertFalse(r['construction']['object_refuted'])

    def test_relevant_and_irrelevant_premise_discriminated_by_real_solver(self):
        r=self.run_case('premise_case.json')['comparison']
        self.assertEqual(r['status'],'PREMISE_VARIATIONS_COMPARED')
        self.assertIn('recognizable_follows',r['baseline']['survivors'])
        relevant,irrelevant=r['variations']
        self.assertTrue(relevant['dependence_recovered']);self.assertFalse(irrelevant['dependence_recovered'])
        self.assertEqual(relevant['dependency_witnesses'][0]['counterexample']['works'],'True')
        self.assertEqual(relevant['dependency_witnesses'][0]['counterexample']['recognizable'],'False')
        self.assertFalse(r['scientific_claim_refuted'])

    def test_evidence_cannot_be_removed(self):
        self.change_case('premise_case.json',lambda o:o.update(variations=[{'id':'bad','remove_premise_ids':['observed_working']}]))
        self.assertEqual(self.run_case('premise_case.json')['comparison']['status'],'NEEDS_BINDINGS')

    def test_premise_role_relabel_does_not_change_source(self):
        self.change_request(lambda o:o['field'][0].update(role='descriptive_choice'))
        self.assertEqual(self.run_case('premise_case.json')['comparison']['status'],'NEEDS_BINDINGS')

    def test_premise_expression_must_match_selected_source(self):
        self.change_request(lambda o:o['formal'][0].update(expression=True))
        self.assertEqual(self.run_case('premise_case.json')['comparison']['status'],'NEEDS_BINDINGS')

    def test_premise_source_pointer_is_checked(self):
        self.change_request(lambda o:o['formal'][0]['source'].update(pointer='/missing'))
        self.assertEqual(self.run_case('premise_case.json')['comparison']['status'],'NEEDS_BINDINGS')

    def test_observed_goal_cannot_lock_conclusion(self):
        self.change_request(lambda o:o.update(observed_return={'recognizable':True}))
        self.assertEqual(self.run_case('premise_case.json')['comparison']['status'],'NEEDS_BINDINGS')

    def test_unknown_premise_cannot_be_silently_removed(self):
        self.change_case('premise_case.json',lambda o:o.update(variations=[{'id':'bad','remove_premise_ids':['imaginary']}]))
        self.assertEqual(self.run_case('premise_case.json')['comparison']['status'],'NEEDS_BINDINGS')

    def test_solver_miss_is_located_not_a_fake_negative(self):
        with patch.object(c,'recover',return_value={'verdict':'SOLVER_UNAVAILABLE','survivors':[]}):
            r=self.run_case('premise_case.json')['comparison']
        self.assertEqual(r['status'],'COMPARISON_UNRESOLVED');self.assertFalse(r['object_refuted'])

    def test_actual_inputs_and_evidence_unchanged(self):
        before={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in self.root.iterdir()}
        self.run_case('music_case.json');self.run_case('premise_case.json')
        self.assertEqual(before,{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in self.root.iterdir()})

    def test_examples_recover_receiver_local_bindings_after_relocation(self):
        with patch.object(c,'DATA',self.root):
            result=c.calibration_examples({},root=self.root)
        self.assertEqual(len(result['cases']),2)
        self.assertTrue(all(Path(r['case_source']['path']).parent==self.root for r in result['cases']))
        self.assertIn('premise_dependence',result['case_forms'])

    def test_no_new_investigation_authority(self):
        r=self.run_case('music_case.json')
        self.assertFalse(r['new_investigation_authorized'])
        self.assertTrue(r['calibration_processed'])


if __name__=='__main__': unittest.main(verbosity=2)
