from pathlib import Path
import copy
import hashlib
import json
import tempfile
import unittest

from pie_runtime.inquiry_context import read_bound, resolve_context, recover_inquiry_context, bind_return


class InquiryContextTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.source = self.save('sources.json', {'demand':'continue the corrected inquiry','a':{'project_id':'old'},
                                               'b':{'project_id':'current'},'edge':'the current demand targets the corrected project',
                                               'null':None,'false':False,'zero':0})
        self.case = {'schema':'pie-inquiry-context-case-v0.1','roots':['d'],
                     'nodes':[{'id':'old','kind':'project','role':'observation','source':dict(self.source,pointer='/a')},
                              {'id':'new','kind':'project','role':'observation','source':dict(self.source,pointer='/b')},
                              {'id':'d','role':'current_demand','source':dict(self.source,pointer='/demand')}],
                     'edges':[{'from':'d','to':'new','relation':'targets','role':'design_commitment',
                               'source':dict(self.source,pointer='/edge')}], 'open_residue':['agent experiment']}

    def tearDown(self):
        self.temp.cleanup()

    def save(self, name, value):
        path = self.root/name
        path.write_text(json.dumps(value),encoding='utf-8')
        return {'path':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}

    def test_same_inventory_distinct_routes_and_no_narrative_authority_promotion(self):
        ref = self.save('case.json',self.case)
        result = recover_inquiry_context({'case_source':ref},root=self.root)
        self.assertEqual(result['readout']['selected_project'],'current')
        self.assertEqual(result['receipt_order_replay']['selected_project'],'old')
        self.assertEqual(result['readout']['inventory_digest'],result['receipt_order_replay']['inventory_digest'])
        self.assertFalse(result['readout']['semantic_edge_entailment_verified'])
        self.assertFalse(result['agent_performance_experiment_run'])

    def test_no_edges_keeps_ambiguity_and_two_targets_do_not_pick_a_favorite(self):
        case=copy.deepcopy(self.case);case['edges']=[]
        self.assertEqual(resolve_context(case,self.root)['status'],'NEEDS_CONTEXT_BINDING')
        case['edges']=self.case['edges']+[dict(self.case['edges'][0],to='old')]
        result=resolve_context(case,self.root)
        self.assertEqual(result['status'],'AMBIGUOUS');self.assertIsNone(result['selected_project'])

    def test_cycles_are_traversable_and_do_not_certify_a_return(self):
        case=copy.deepcopy(self.case)
        case['edges'].append(dict(case['edges'][0],**{'from':'new','to':'d','relation':'returns_to'}))
        self.assertEqual(resolve_context(case,self.root)['selected_project'],'current')

    def test_changed_or_missing_edge_support_cannot_select_a_target(self):
        for binding in [dict(self.source,sha256='0'*64),dict(self.source,pointer='/absent')]:
            case=copy.deepcopy(self.case);case['edges'][0]['source']=binding
            result=resolve_context(case,self.root)
            self.assertIsNone(result['selected_project']);self.assertTrue(result['sidecars'])

    def test_null_zero_false_missing_and_malformed_are_distinct(self):
        outcomes=[read_bound(dict(self.source,pointer=p),self.root) for p in ['/null','/zero','/false','/absent','bad']]
        self.assertEqual([x['status'] for x in outcomes],['NULL','VALUE','VALUE','MISSING','ERROR'])
        self.assertEqual(outcomes[1]['value'],0);self.assertIs(outcomes[2]['value'],False)

    def test_only_actual_matching_read_builds_successor(self):
        current=resolve_context(self.case,self.root)
        receipt={'passed':True,'contract_identity':'reader::read_json::abc',
                 'actual_results':[{'invocation_returned':True,'symbol':'read_json','output':{'project_id':'current'}}]}
        ref=self.save('receipt.json',receipt)
        case=dict(self.case,return_source=ref)
        result=recover_inquiry_context({'case_source':self.save('case.json',case)},root=self.root)
        self.assertTrue(result['return_binding']['matched'])
        self.assertEqual(result['successor']['open_residue'],['agent experiment'])
        self.assertFalse(result['successor']['universal_inquiry_closure_proven'])
        receipt['actual_results'][0]['output']={'project_id':'other'}
        case['return_source']=self.save('wrong.json',receipt)
        self.assertEqual(bind_return(case,current,self.root)['status'],'RETURN_TARGET_MISMATCH')


if __name__=='__main__':unittest.main()
