"""Real source binding, preserved research roles and actual local TeX outcomes."""
import copy
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

V2=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(V2/'Fin'))
from pie_runtime.calibration import _read
from pie_runtime.manuscript import DATA,prepare_manuscript,compile_manuscript,manuscript_examples,operation_rows

def ref(p):return {'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}

class ManuscriptTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='PIE manuscript ');self.folder=Path(self.tmp.name)
        self.services={'run_root':self.folder/'runs'}
        self.case=_read(ref(DATA/'example.json'),V2.parent)

    def tearDown(self):self.tmp.cleanup()

    def prepare(self,case=None):
        p=self.folder/'case.json';p.write_text(json.dumps(self.case if case is None else case))
        return prepare_manuscript({'case_source':ref(p)},root=V2.parent,runtime_services=self.services)

    def compile(self,prepared,text):
        p=self.folder/'draft.tex';p.write_text(text,encoding='utf-8')
        return compile_manuscript({'input_source':prepared['input_source'],'draft_source':ref(p)},root=V2.parent,runtime_services=self.services)

    def test_real_packet_preserves_roles_proof_sources_and_residue(self):
        r=self.prepare();self.assertTrue(r['manuscript_prepared'],r)
        row=next(r for r in operation_rows(V2.parent) if r['identity']=='PrepareManuscript')
        self.assertEqual(row['components'][0]['output_port'],r['port'])
        packet=_read(r['input_source'],V2.parent)
        self.assertEqual(packet['case']['claims'],self.case['claims'])
        self.assertEqual(packet['case']['residue'],self.case['residue'])
        self.assertEqual(packet['proof_closure'],'NOT_ASSESSED_BY_AUTHORING_ADAPTER')

    def test_example_native_contract_matches_actual_return(self):
        r=manuscript_examples({},root=V2.parent)
        row=next(r for r in operation_rows(V2.parent) if r['identity']=='ManuscriptExamples')
        self.assertEqual(row['components'][0]['output_port'],r['port'])

    def test_missing_boundary_is_located(self):
        self.case['claims'][0]['boundary']='';r=self.prepare()
        self.assertFalse(r['manuscript_prepared']);self.assertIn('BOUNDARY',r['required_relation'])

    def test_missing_observation_evidence_is_located(self):
        self.case['claims'][0]['evidence']=[];r=self.prepare()
        self.assertFalse(r['manuscript_prepared']);self.assertIn('EVIDENCE',r['required_relation'])

    def test_stale_evidence_refused(self):
        self.case['claims'][0]['evidence'][0]['source']['sha256']='0'*64
        self.assertFalse(self.prepare()['manuscript_prepared'])

    def test_wrong_json_selector_refused(self):
        self.case['claims'][0]['evidence'][0]['source']['pointer']='/not_a_readout'
        self.assertFalse(self.prepare()['manuscript_prepared'])

    def test_caller_truth_flag_cannot_seat_a_theorem(self):
        self.case['theorem_certified']=True
        r=self.prepare();self.assertTrue(r['manuscript_prepared'])
        self.assertEqual(r['proof_closure'],'NOT_ASSESSED_BY_AUTHORING_ADAPTER')

    def test_changed_case_cannot_reuse_old_preparation(self):
        p=self.prepare();(self.folder/'case.json').write_text('{}')
        r=self.compile(p,'\\documentclass{article}\\begin{document}Body.\\end{document}')
        self.assertFalse(r['pdf_compiled']);self.assertEqual(r['produced_artifacts'],[])

    def test_unsafe_asset_name_refused(self):
        self.case['assets']=[{'name':'../paper.tex','source':self.case['law_sources'][0]}]
        self.assertFalse(self.prepare()['manuscript_prepared'])

    @unittest.skipUnless(shutil.which('pdflatex'),'Local compiler not available; not a pass witness')
    def test_actual_compiler_retains_pdf_and_input_lineage(self):
        r=self.compile(self.prepare(),'\\documentclass{article}\n\\begin{document}Actual PIE manuscript witness.\\end{document}')
        self.assertTrue(r['pdf_compiled'],r)
        row=next(r for r in operation_rows(V2.parent) if r['identity']=='CompileManuscript')
        self.assertEqual(row['components'][0]['output_port'],r['port'])
        self.assertTrue(Path(r['pdf_source']['path']).read_bytes().startswith(b'%PDF-'))
        self.assertTrue(all(ref(Path(p['path']))==p for p in r['produced_artifacts']))
        self.assertEqual(r['proof_closure'],'NOT_ASSESSED_BY_AUTHORING_ADAPTER')

    @unittest.skipUnless(shutil.which('pdflatex'),'Local compiler not available; not a pass witness')
    def test_actual_bad_tex_returns_failure_and_logs(self):
        r=self.compile(self.prepare(),'\\documentclass{article}\n\\begin{document}\\UndefinedPIEMacro\\end{document}')
        self.assertFalse(r['pdf_compiled']);self.assertEqual(r['status'],'TEX_BUILD_FAILED')
        self.assertTrue(any(Path(p['path']).name=='compile-1.log' for p in r['produced_artifacts']))

if __name__=='__main__':unittest.main()
