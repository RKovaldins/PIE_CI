"""Actual forcing, deletions, relocation and domain reconstruction on bound files."""
from pathlib import Path
import copy
import json
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from pie_runtime import research_discovery as d


class DiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='research discovery with spaces ')
        self.root=Path(self.tmp.name)
        for p in d.DATA.iterdir():
            if p.is_file():shutil.copy2(p,self.root/p.name)

    def tearDown(self):self.tmp.cleanup()
    def ref(self,name):return {'path':str(self.root/name),'sha256':d.file_digest(self.root/name)}
    def read(self,name):return json.loads((self.root/name).read_text())
    def write(self,name,value):
        (self.root/name).write_text(json.dumps(value),encoding='utf-8')
        return self.ref(name)
    def formal_case(self,change_request=None,change_case=None):
        c=self.read('k_phys_case.json');c.pop('observation_adapter',None)
        if change_request:
            r=self.read('request.json');change_request(r);c['request_source']=self.write('request.json',r)
        if change_case:change_case(c)
        return self.write('custom_case.json',c)
    def run_case(self,binding=None):
        x=d.recover_discovery_input({'case_source':binding or self.ref('k_phys_case.json')},root=self.root)
        x=d.abstract_research_owner(x,root=self.root)
        x=d.invert_research_owner(x,root=self.root)
        return d.discriminate_research_owner(x,root=self.root)

    def test_actual_kphys_reconstruction_and_owner_recovery(self):
        r=self.run_case()
        self.assertEqual(r['status'],'DISCOVERY_CANDIDATE_SEATED')
        self.assertEqual(r['owner_recovery']['survivors'],['coupled_K_phys'])
        actual=r['actual_observations']['actual_constructions']
        self.assertEqual(len(actual),11)
        self.assertEqual(sum(x['joint_admission'] is True for x in actual),3)
        self.assertEqual(sum(x['joint_admission'] is False for x in actual),7)
        self.assertEqual(sum(x['joint_admission'] is None for x in actual),1)

    def test_inverse_requirements_and_actual_deletion_counterexamples(self):
        r=self.run_case()
        self.assertEqual(r['inversions'][0]['minimal_sufficient_term_bases'],[['support','residue','physical','provenance']])
        for item in r['breaks']:
            self.assertTrue(item['discriminating'])
            counterexample=item['readout']['excluded'][0]['counterexample']
            self.assertEqual(counterexample['admitted'],'True')
            self.assertEqual(counterexample[item['deleted_term']],'False')
        self.assertTrue(r['preserved_controls'][0]['preserved'])
        self.assertEqual(len(r['update_demands']),4)
        self.assertFalse(any(x['automatic_execution_authorized'] for x in r['update_demands']))

    def test_ambiguity_is_not_hidden_by_equal_labels(self):
        owner=self.read('coupled_K_phys.json');owner['identity']='alternative_coupled'
        ref=self.write('alternative.json',owner)
        source=self.formal_case(lambda r:r['alternative_ids'].append('alternative_coupled'),lambda c:c['owner_sources'].append(ref))
        r=self.run_case(source)
        self.assertEqual(r['status'],'OWNER_SET_MULTIVALUED')
        self.assertEqual(len(r['owner_recovery']['survivor_classes']),2)

    def test_absent_supported_owner_stays_open(self):
        source=self.formal_case(lambda r:r.update(alternative_ids=['internal_closure_only','physical_scalars_only']),
            lambda c:c.update(owner_sources=c['owner_sources'][:2]))
        r=self.run_case(source)
        self.assertEqual(r['status'],'OWNER_NOT_RECOVERED')
        self.assertTrue(r['research_processed'])

    def test_stale_member_is_refused_between_stages(self):
        x=d.recover_discovery_input({'case_source':self.ref('k_phys_case.json')},root=self.root)
        (self.root/'request.json').write_text('{}')
        with self.assertRaisesRegex(ValueError,'BIND_CURRENT_SOURCE'):d.abstract_research_owner(x,root=self.root)

    def test_forged_staged_request_is_refused(self):
        x=d.recover_discovery_input({'case_source':self.ref('k_phys_case.json')},root=self.root)
        x['request']['goal']=True
        with self.assertRaisesRegex(ValueError,'SOURCE_PAYLOAD_MISMATCH'):d.abstract_research_owner(x,root=self.root)

    def test_adapter_cannot_execute_caller_selected_code(self):
        c=self.read('k_phys_case.json');c['observation_adapter']='arbitrary_python'
        with self.assertRaisesRegex(ValueError,'BIND_DECLARED_OBSERVATION_ADAPTER'):
            d.recover_discovery_input({'case_source':self.write('custom_case.json',c)},root=self.root)

    def test_invented_resident_is_refused(self):
        source=self.formal_case(change_case=lambda c:c['term_residents'].update(support=['imaginary_resident']))
        with self.assertRaisesRegex(ValueError,'invented resident'):self.run_case(source)

    def test_relative_source_cannot_escape_case_directory(self):
        c=self.read('k_phys_case.json');c['request_source']['path']='./../escape.json'
        with self.assertRaisesRegex(ValueError,'escapes case directory'):self.run_case(self.write('escape_case.json',c))

    def test_no_false_certification_or_temporal_witness(self):
        r=self.run_case()
        self.assertFalse(r['physical_agreement_certified'])
        self.assertEqual(r['inversions'][0]['temporal_face']['status'],'NOT_SUPPLIED')
        self.assertGreater(abs(r['actual_observations']['baseline_mismatch']),1e-7)

    def test_solver_unknown_cannot_seat_owner(self):
        x=d.recover_discovery_input({'case_source':self.ref('k_phys_case.json')},root=self.root)
        x=d.abstract_research_owner(x,root=self.root)
        with patch.object(d,'_compare_variant',return_value={'verdict':'UNKNOWN','survivors':[]}):
            x=d.invert_research_owner(x,root=self.root)
            r=d.discriminate_research_owner(x,root=self.root)
        self.assertEqual(r['status'],'OWNER_RECOVERED_NOT_SEATED')

    def test_unknown_domain_readout_remains_unknown(self):
        r=self.run_case();row=next(x for x in r['actual_observations']['actual_constructions'] if x['identity']=='missing_mass_bridge')
        self.assertIsNone(row['groups']['physical'])
        self.assertIsNone(row['joint_admission'])

    def test_reject_everything_cannot_masquerade_as_discovery(self):
        expression={'op':'eq','args':[{'var':'support'},False]}
        bound=self.write('domain_limit.json',{'expression':expression})
        source=self.formal_case(lambda r:r.update(field=[{'expression':expression,'source':bound}],alternative_ids=['coupled_K_phys']),
            lambda c:c.update(owner_sources=c['owner_sources'][2:]))
        r=self.run_case(source)
        self.assertEqual(r['status'],'NO_ADMISSIBLE_CONSTRUCTION')
        self.assertFalse(r['admissible_owner_classes'])


if __name__=='__main__':unittest.main()
