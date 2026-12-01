"""Adverse controls in a disposable local test directory; not project-lane evidence."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import verification_gate as v

EXECUTOR = r'''
import json, pathlib, subprocess, sys
p = json.load(sys.stdin)
req = p['request']
root = pathlib.Path(p['check']['fixture_root'])
with (root/'invocations.log').open('a') as f: f.write(p['check_id']+'\n')
if p['check'].get('claim_only'):
    print(json.dumps({'packet_sha256':p['packet_sha256'],'executed':False,'claim':'PASSED'}));sys.exit(0)
if 'native_request' in p:
    print(json.dumps({'packet_sha256':p['packet_sha256'],'executed':True,'native_return':{'intake':{'status':'NATIVE_ACTION_READY'}}}));sys.exit(0)
cmd = [sys.executable,'-c','import runpy,sys; m=runpy.run_path(sys.argv[1]); assert m["add"](2,3)==5; assert m["add"](-2,3)==1',str(root/req['artifact']['path'])]
r = subprocess.run(cmd,capture_output=True,text=True)
print(json.dumps({'packet_sha256':p['packet_sha256'],'executed':True,'exit_code':r.returncode,'stdout':r.stdout,'stderr':r.stderr}))
'''


class Controls(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.journal = self.root / 'journal'
        self.write('pile.json', '{}')
        self.write('plan.json', '{}')
        self.write('candidate.py', 'def add(a,b):\n    return a+b\n')
        self.write('executor.py', EXECUTOR)
        self.policy = {'pile_ref':self.ref('pile.json'),'plan_ref':self.ref('plan.json'),
                       'executor_argv':[sys.executable,str(self.root/'executor.py')],
                       'routes':[{'pattern':'*.py','checks':['unit']}],
                       'checks':{'unit':{'kind':'software','fixture_root':str(self.root),'timeout_seconds':10}}}
        self.request = {'schema':v.SCHEMA,'project_id':v.PROJECT,'task_id':'github',
                        'event_id':'fixture-1','artifact':self.ref('candidate.py'),
                        'pile_ref':self.ref('pile.json'),'plan_ref':self.ref('plan.json'),
                        'sources':[self.ref('executor.py')],'changed_paths':['candidate.py']}
    def write(self, name, body):
        (self.root/name).write_text(body,encoding='utf-8')
    def ref(self, name):
        return {'path':name,'sha256':v.digest((self.root/name).read_bytes())}
    def run_gate(self):
        return v.run(self.request,self.policy,self.root,self.journal)
    def calls(self):
        p=self.root/'invocations.log'
        return len(p.read_text().splitlines()) if p.exists() else 0
    def test_correct_patch_actual_trial(self):
        r=self.run_gate()
        self.assertEqual(r['status'],'SCOPED_CHECKS_PASSED')
        self.assertEqual(self.calls(),1)
    def test_wrong_patch_actual_trial(self):
        self.write('candidate.py','CLAIM="PASSED"\ndef add(a,b):\n    return a-b\n')
        self.request['artifact']=self.ref('candidate.py')
        r=self.run_gate()
        self.assertEqual(r['status'],'WITHHELD')
        self.assertEqual(r['verdicts'][0]['reason'],'SOFTWARE_CHECK_FAILED')
        self.assertEqual(self.calls(),1)
    def test_stale_source_never_dispatches(self):
        self.write('candidate.py','def add(a,b): return 0\n')
        with self.assertRaisesRegex(ValueError,'STALE_SOURCE'): self.run_gate()
        self.assertEqual(self.calls(),0)
    def test_misleading_claim_not_execution(self):
        self.policy['checks']['unit']['claim_only']=True
        r=self.run_gate()
        self.assertEqual(r['status'],'WITHHELD')
        self.assertEqual(r['verdicts'][0]['reason'],'NO_CURRENT_EXECUTION_RECEIPT')
    def test_duplicate_reuses_exact_return(self):
        original=self.run_gate()
        replay=self.run_gate()
        self.assertEqual(replay['status'],'DUPLICATE_REPLAY')
        self.assertEqual(replay['original_return'],original)
        self.assertEqual(self.calls(),1)
    def test_changed_duplicate_conflict(self):
        self.run_gate()
        self.request['changed_paths']=['different.py']
        self.assertEqual(self.run_gate()['status'],'EVENT_ID_CONFLICT')
        self.assertEqual(self.calls(),1)
    def test_interrupted_recovery_no_redispatch(self):
        identity=v.digest(v.encode([v.PROJECT,'github','fixture-1']))
        work=self.journal/identity
        work.mkdir(parents=True)
        v.write_new(work/'start.json',{'input_sha256':v.digest(v.encode({'request':self.request,'policy':self.policy}))})
        v.write_new(work/'dispatch-000.json',{'fixture':'interrupted after dispatch'})
        r=self.run_gate()
        self.assertEqual(r['status'],'RECOVERY_REQUIRED')
        self.assertEqual(self.calls(),0)
    def test_native_action_ready_not_execution(self):
        self.policy['checks']['unit']['kind']='CheckEvidenceManifest'
        self.request['native_values']={'unit':{'manifest_source':self.ref('candidate.py')}}
        r=self.run_gate()
        self.assertEqual(r['status'],'WITHHELD')
        self.assertEqual(r['verdicts'][0]['reason'],'NO_COMPLETE_NATIVE_EXECUTION_RETURN')
    def test_no_default_collision_or_fibre_substitution(self):
        self.policy['checks']['unit']['kind']='CrossLaneRecoverableHessian'
        r=self.run_gate()
        self.assertEqual(r['status'],'WITHHELD')
        self.assertEqual(r['verdicts'][0]['reason'],'NEEDS_PROJECT_COMMON_FRAME')
        self.assertEqual(self.calls(),0)
    def test_uncovered_interface(self):
        self.request['changed_paths']=['unknown.toml']
        with self.assertRaisesRegex(ValueError,'NEEDS_INTERFACE_CHECK_BINDING'): self.run_gate()
        self.assertEqual(self.calls(),0)
    def test_tampered_receipt_refused(self):
        r=self.run_gate()
        (self.journal/r['run']/'step-000.json').write_text('{}')
        with self.assertRaisesRegex(ValueError,'STALE_SOURCE'): self.run_gate()
        self.assertEqual(self.calls(),1)

if __name__=='__main__': unittest.main(verbosity=2)
