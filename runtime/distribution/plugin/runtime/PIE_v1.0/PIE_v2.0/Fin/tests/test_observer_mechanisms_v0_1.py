"""Behavioral and negative tests of actual observer-map constructions."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

from pie_runtime.readout_transport import (DATA, encoded, number, observer_examples,
    readout_transport, scalar, sp, transport_case)
from pie_runtime.response_geometry import response_geometry
from pie_runtime.runtime_contracts import file_digest

ROOT=Path(__file__).resolve().parents[3]


class ObserverMechanisms(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)

    def case(self,name):
        d=json.loads((DATA/name).read_text())
        for s in d['sources']:
            s['path']=str((DATA/s['path'][2:]).resolve())
        return d

    def run_case(self,d,geometry=False):
        p=self.path/'case.json';p.write_text(json.dumps(d),encoding='utf-8')
        f=response_geometry if geometry else readout_transport
        return f({'case_source':{'path':str(p),'sha256':file_digest(p)}},ROOT)

    def test_lossless_null_is_recovered(self):
        r=self.run_case(self.case('shell_lossless.json'))
        self.assertEqual(r['status'],'TRANSPORT_EXECUTED')
        self.assertTrue(r['joint_recoverable'])
        self.assertEqual(r['visible_rank'],1)
        self.assertEqual(r['joint_rank'],2)
        self.assertEqual(r['comparisons'][0]['status'],'LOCALLY_NULL_RECOVERABLE')
        total=sp.Matrix([[number(x) for x in row] for row in r['composite']])
        recover=sp.Matrix([[number(x) for x in row] for row in r['joint_recovery_map']])
        self.assertEqual(recover*total,sp.eye(2))

    def test_erasure_is_not_recovery(self):
        r=self.run_case(self.case('shell_erasure.json'))
        self.assertFalse(r['joint_recoverable'])
        self.assertEqual(r['comparisons'][0]['status'],'LOCALLY_NULL_JOINTLY_LOST')
        self.assertTrue(r['next_construction']['requirements'])

    def test_source_and_downstream_order_differ(self):
        r=self.run_case(self.case('shell_lossless.json'))
        self.assertFalse(r['order_test']['given_factorization_holds'])
        self.assertEqual(r['order_test']['counterexample']['difference'],'36')
        self.assertEqual(r['probes'][0]['values']['redistributed'],'36')
        self.assertEqual(r['probes'][1]['values']['redistributed'],'0')
        self.assertEqual(r['probes'][0]['availability'],'REQUIRES_SOURCE_OR_RESIDUE_ACCESS')

    def test_even_beacon_remains_visible(self):
        r=self.run_case(self.case('shell_lossless.json'))
        self.assertEqual(r['comparisons'][1]['status'],'DISTINGUISHED')

    def test_odd_leakage_reveals_difference(self):
        d=self.case('shell_lossless.json');d['stages'][0]['matrix'][0]=['3/5','2/5']
        r=self.run_case(d)
        self.assertFalse(r['comparisons'][0]['visible_equal'])

    def test_composed_transfer_preserves_inherited_residue(self):
        d=self.case('shell_lossless.json');out=d['stages'][0]['output_axes']
        d['stages'].append({'id':'scale_both_channels','input_axes':out,'output_axes':out,'matrix':[[2 if i==j else 0 for j in range(4)] for i in range(4)]})
        r=self.run_case(d)
        self.assertTrue(r['joint_recoverable'])
        self.assertEqual(r['states'][1]['residue'],[['6'],['-6']])

    def test_duplicate_channel_partition_refused(self):
        d=self.case('shell_lossless.json');d['residue_rows']=[1,2,3]
        self.assertEqual(self.run_case(d)['required_relation'],'BIND_DISJOINT_COMPLETE_CHANNEL_PARTITION')

    def test_dropped_channel_refused(self):
        d=self.case('shell_lossless.json');d['residue_rows']=[2]
        self.assertEqual(self.run_case(d)['status'],'NEEDS_BINDINGS')

    def test_axes_mismatch_refused(self):
        d=self.case('shell_lossless.json');d['stages'][0]['input_axes'].reverse()
        self.assertEqual(self.run_case(d)['required_relation'],'BIND_MATCHED_STAGE_AXES')

    def test_missing_units_is_obligation(self):
        d=self.case('shell_lossless.json');del d['scope']['units']
        self.assertEqual(self.run_case(d)['required_relation'],'BIND_DOMAIN_BASIS_AND_UNITS')

    def test_stale_case_refused(self):
        p=self.path/'case.json';p.write_text('{}')
        r=readout_transport({'case_source':{'path':str(p),'sha256':'0'*64}},ROOT)
        self.assertEqual(r['required_relation'],'BIND_CURRENT_SOURCE')

    def test_stale_formalism_refused(self):
        d=self.case('shell_lossless.json');d['sources'][0]['sha256']='0'*64
        self.assertEqual(self.run_case(d)['required_relation'],'BIND_CURRENT_MODEL_SOURCES')

    def test_schema_refused(self):
        d=self.case('shell_lossless.json');d['schema']='not-this-grammar'
        self.assertEqual(self.run_case(d)['required_relation'],'BIND_SUPPORTED_CASE_SCHEMA')

    def test_float_and_expression_strings_refused(self):
        for x in [0.5,True,'sqrt(2)','__import__("os")','1/0']:
            with self.subTest(x=x),self.assertRaises(ValueError):
                number(x)

    def test_exact_algebraic_values_round_trip(self):
        for x in [{'sqrt':2},{'div':['11/4',{'sqrt':2}]},{'add':[1,{'sqrt':3}]}]:
            self.assertEqual(sp.simplify(number(scalar(number(x)))-number(x)),0)

    def test_archived_clean_metric_ratio(self):
        r=self.run_case(self.case('clean_producer.json'),True)
        self.assertEqual(r['status'],'GEOMETRY_EXECUTED')
        self.assertEqual(r['producers'][0]['metric'][0][0],'121/32')
        self.assertEqual(r['producers'][0]['metric'][2][2],'121/16')
        self.assertTrue(all(x['readouts']['longitudinal_over_transverse']['value']=='2' for x in r['producers']))

    def test_scale_changes_metric_but_preserves_ratio(self):
        r=self.run_case(self.case('clean_producer.json'),True)
        c=r['comparisons'][0]
        self.assertFalse(c['metric_equal'])
        self.assertTrue(c['readout_equal']['longitudinal_over_transverse'])
        self.assertFalse(c['readout_equal']['transverse_magnitude'])

    def test_frame_reversal_preserves_metric(self):
        r=self.run_case(self.case('clean_producer.json'),True)
        c=r['comparisons'][1]
        self.assertFalse(c['producer_equal'])
        self.assertTrue(c['metric_equal'])

    def test_nonidentity_bridge_is_solved_not_assumed(self):
        d=self.case('clean_producer.json');d['index_bridge']=[[2,0,0],[0,2,0],[0,0,2]]
        r=self.run_case(d,True)
        self.assertEqual(r['producers'][0]['metric'][0][0],'121/128')
        self.assertTrue(r['producers'][0]['bridge_reconstruction'])

    def test_underdetermined_bridge_is_open(self):
        r=self.run_case(self.case('bridge_gap.json'),True)
        self.assertEqual(r['producers'][0]['required_relation'],'BIND_UNIQUE_RESPONSE_FRAME')
        self.assertEqual(r['producers'][0]['free_parameter_count'],2)
        self.assertTrue(r['next_construction']['requirements'])

    def test_inconsistent_bridge_is_not_repaired(self):
        d=self.case('bridge_gap.json');d['index_bridge']=[[0],[0]]
        r=self.run_case(d,True)
        self.assertEqual(r['producers'][0]['status'],'INCONSISTENT_INDEX_BRIDGE')

    def test_singular_frame_remains_degenerate(self):
        d=self.case('clean_producer.json');d['producers']=[{'id':'degenerate','matrix':[[1,0,0],[0,1,0],[0,0,0]]}]
        r=self.run_case(d,True)
        self.assertEqual(r['producers'][0]['status'],'DEGENERATE_METRIC')

    def test_bad_eta_refused(self):
        d=self.case('clean_producer.json');d['frame_metric'][0][1]=1
        self.assertEqual(self.run_case(d,True)['required_relation'],'BIND_SYMMETRIC_NONDEGENERATE_FRAME_METRIC')

    def test_zero_ratio_denominator_stays_unread(self):
        d=self.case('clean_producer.json');d['readouts']=[{'id':'bad','ratio':[[0,0],[0,1]]}]
        r=self.run_case(d,True)
        self.assertEqual(r['producers'][0]['readouts']['bad']['status'],'UNREAD_ZERO_DENOMINATOR')

    def test_examples_current_and_forms_available(self):
        r=observer_examples({},ROOT)
        self.assertEqual(len(r['cases']),5)
        self.assertEqual(next(c['operation'] for c in r['cases'] if c['identity']=='construct_clean_producer'),'ConstructResponseGeometry')
        self.assertIn('index_bridge',r['case_forms']['geometry']['required'])
        for c in r['cases']:
            self.assertEqual(file_digest(Path(c['case_source']['path'])),c['case_source']['sha256'])

    def test_multiple_quadratic_fields_locates_limit(self):
        d=self.case('clean_producer.json');d['producers'][0]['matrix'][0][0]={'sqrt':3}
        self.assertEqual(self.run_case(d,True)['required_relation'],'BIND_SINGLE_QUADRATIC_NUMBER_FIELD')

    def test_current_exact_case_relocates(self):
        import shutil
        target=self.path/'receiver folder with spaces';shutil.copytree(DATA,target)
        p=target/'shell_lossless.json'
        r=readout_transport({'case_source':{'path':str(p),'sha256':file_digest(p)}},ROOT)
        self.assertTrue(r['joint_recoverable'])

    def test_relative_source_escape_is_refused(self):
        d=self.case('shell_lossless.json');s=Path(d['sources'][0]['path'])
        d['sources'][0]={'path':'./../FORMALISM.json','sha256':file_digest(s)}
        (self.path/'FORMALISM.json').write_bytes(s.read_bytes())
        inner=self.path/'inner';inner.mkdir();p=inner/'case.json';p.write_text(json.dumps(d),encoding='utf-8')
        r=readout_transport({'case_source':{'path':str(p),'sha256':file_digest(p)}},ROOT)
        self.assertEqual(r['status'],'NEEDS_BINDINGS')


if __name__=='__main__':
    unittest.main()
