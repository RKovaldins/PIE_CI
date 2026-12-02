import copy
import concurrent.futures
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

BASE = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).resolve().parent/'fixtures'
spec = importlib.util.spec_from_file_location('adapter', BASE/'PIE/adapter.py')
a = importlib.util.module_from_spec(spec); spec.loader.exec_module(a)

def fixture(name): return (FIXTURES/(name+'.json')).read_bytes()

def ctx(name='issues', **kw):
    v = dict(repository='owner/pie-dev', repository_id=12345, ref='refs/heads/main', sha='a'*40,
        event_name=name, actor='maintainer', triggering_actor='maintainer', run_id=9876,
        enabled=True, dream_enabled=True, agent_logins=[], budget={})
    v.update(kw); return v

class FakeGitHub:
    repo = 'owner/pie-dev'
    def __init__(self, permission='write'):
        self.role=permission; self.asked=[]; self.calls=[]; self.comments=[]
    def permission(self, actor): self.asked.append(actor); return self.role
    def authority(self):
        return {'schema':'pie-original-repo-authority-v0.1','repository':self.repo,
                'repository_id':12345,'branch':'main','revision':'a'*40,'source':'CONTROLLED_LOCAL_FIXTURE'}
    def target(self, kind, number):
        data=json.loads(fixture('pr' if kind=='pr' else 'issue'))
        return data['pull_request' if kind=='pr' else 'issue']
    def api(self, path, method='GET', body=None):
        self.calls.append((path,method,body))
        if method=='GET':return self.comments
        return {'id':765}

class EventTests(unittest.TestCase):
    def auth(self, name, event='issues', **kw): return a.authorize_event(fixture(name),ctx(event,**kw),FakeGitHub())
    def refused(self, raw, context, reason, github=None):
        with self.assertRaises(a.Refusal) as e: a.authorize_event(raw,context,github or FakeGitHub())
        self.assertEqual(e.exception.reason,reason)
    def test_issue(self):
        r=self.auth('issue'); self.assertEqual((r['kind'],r['operation'],r['number']),('issue','run',7)); self.assertFalse(r['publish_authorized'])
        self.assertEqual(r['event_sha256'],a.sha(fixture('issue')))
    def test_pr_fork_is_bound_as_data(self):
        r=self.auth('pr','pull_request_target'); self.assertEqual(r['source']['head_repository'],'contributor/fork');self.assertEqual(r['source']['head_sha'],'b'*40); self.assertEqual(r['trusted_sha'],'a'*40)
    def test_comment_identity(self):
        r=self.auth('comment','issue_comment');self.assertEqual(r['operation'],'run');self.assertIn('$(not a shell command)',r['comment_body'])
        self.assertEqual(r['event_key'],self.auth('duplicate','issue_comment',run_id=9877)['event_key'])
    def test_label_explicit(self):
        p=json.loads(fixture('issue'));p.update(action='labeled',label={'name':'pie:run'});p['issue']['body']='No command here'
        self.assertEqual(a.authorize_event(a.encoded(p),ctx(),FakeGitHub())['operation'],'run')
    def test_unauthorized(self):
        self.refused(fixture('unauthorized'),ctx('issue_comment',actor='visitor',triggering_actor='visitor'),'INSUFFICIENT_REPOSITORY_PERMISSION',FakeGitHub('read'))
    def test_bot(self):self.refused(fixture('bot'),ctx('issue_comment',actor='github-actions[bot]'),'BOT_OR_SENDER_MISMATCH')
    def test_service_identity(self):self.refused(fixture('comment'),ctx('issue_comment',agent_logins=['maintainer']),'BOT_OR_AGENT_REFUSED')
    def test_retrigger_actor_checked(self):
        gh=FakeGitHub();self.auth('comment','issue_comment')
        a.authorize_event(fixture('comment'),ctx('issue_comment',triggering_actor='reviewer'),gh);self.assertEqual(gh.asked,['maintainer','reviewer'])
    def test_report_marker_not_trigger(self):
        p=json.loads(fixture('comment'));p['comment']['body']='/pie run\n'+a.MARKER+'event=x -->'; self.refused(a.encoded(p),ctx('issue_comment'),'NO_EXPLICIT_COMMAND')
    def test_mention_not_trigger(self):
        p=json.loads(fixture('comment'));p['comment']['body']='Mention /pie run in prose'; self.refused(a.encoded(p),ctx('issue_comment'),'NO_EXPLICIT_COMMAND')
    def test_repo_mismatch(self):self.refused(fixture('issue'),ctx(repository_id=999),'REPOSITORY_ID_MISMATCH')
    def test_untrusted_control_ref(self):self.refused(fixture('issue'),ctx(ref='refs/pull/8/merge'),'UNTRUSTED_CONTROL_REF')
    def test_manual(self):self.assertEqual(self.auth('manual','workflow_dispatch')['source']['head_sha'],'b'*40)
    def test_schedule_opt_in(self):
        r=self.auth('schedule','schedule');self.assertTrue(r['proposal_only']);self.assertEqual(r['kind'],'repository')
        self.refused(fixture('schedule'),ctx('schedule',dream_enabled=False),'DREAMING_DISABLED')
    def test_automation_off(self):self.refused(fixture('issue'),ctx(enabled=False),'AUTOMATION_DISABLED')
    def test_budget_limit(self):self.refused(fixture('issue'),ctx(budget={'seconds':901}),'BUDGET_EXCEEDS_ADAPTER_CAP')
    def test_pr_comment_fetch(self):
        p=json.loads(fixture('comment'));p['issue'].update(number=8,pull_request={'url':'ignored'});p['comment']['body']='/pie review'
        r=a.authorize_event(a.encoded(p),ctx('issue_comment'),FakeGitHub()); self.assertEqual((r['kind'],r['source']['head_sha']),('pr','b'*40))
    def test_cancel_requires_exact_key(self):
        p=json.loads(fixture('comment'));p['comment']['body']='/pie cancel';self.refused(a.encoded(p),ctx('issue_comment'),'NO_EXPLICIT_COMMAND')

class ExecutionTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name).resolve();self.checkout=self.root/'checkout';self.checkout.mkdir()
        self.ledger=a.Ledger(self.root/'ledger');self.binding=self.root/'binding.json';self.workspace=self.root/'WORKSPACE.json';self.workspace.write_text('{}')
        self.script=self.root/'runtime.py';shutil.copyfile(FIXTURES/'runtime_fixture.py',self.script)
        self.req=a.authorize_event(fixture('issue'),ctx(),FakeGitHub());self.raw=fixture('issue')
    def tearDown(self): self.tmp.cleanup()
    def config(self,mode='ok',**kw):
        def ref(p):return {'path':str(p.resolve()),'sha256':a.sha(p.read_bytes())}
        p=Path(sys.executable).resolve()
        c={'schema':'pie-github-runtime-binding-v0.1','bound':True,'allow_review_artifacts':True,'project_id':a.PROJECT,'repository_id':12345,'workspace_file':str(self.workspace),'session_id':'fixture-only','lease_interface':'fixture-only','isolation_interface':'fixture-only','argv':[str(p),str(self.script),mode,'{request}','{result}'],'sources':[ref(p),ref(self.script)],'receipt_roots':[str(self.ledger.root)],'budget_caps':{k:v[1] for k,v in a.BUDGETS.items()}}
        c.update(kw);a.write_json(self.binding,c);return c
    def run_req(self, req=None, raw=None, mode='ok', configure=True, digest=None):
        req=self.req if req is None else req;raw=self.raw if raw is None else raw
        if configure:self.config(mode)
        return a.run_event(req,raw,digest or a.sha(a.encoded(req)),self.ledger,self.binding,self.checkout,self.root/'exports'/req['event_key'])
    def control(self,op, prior=None, number=7):
        p=json.loads(fixture('comment'));p['comment']['id']=501 if op=='cancel' else 502;p['comment']['body']='/pie '+op+' '+(prior or self.req['event_key']);p['issue']['number']=number
        raw=a.encoded(p);return a.authorize_event(raw,ctx('issue_comment'),FakeGitHub()),raw
    def test_actual_child_execution_and_patch(self):
        with patch.dict(os.environ,GH_TOKEN='do-not-forward',GITHUB_TOKEN='do-not-forward'):
            r=self.run_req()
        self.assertEqual(r['status'],'EXECUTED');self.assertEqual(r['steps'],1);self.assertTrue(a.effective_success(r));self.assertEqual(len(r['patches']),1)
        self.assertEqual(self.ledger.get(self.req['event_key'])['raw_event'],self.raw)
        self.assertTrue((self.ledger.root/'runs'/self.req['event_key']/'result.json').is_file())
        self.assertEqual(a.sha((self.root/'exports'/self.req['event_key']/'patch-00.diff').read_bytes()),r['patches'][0]['sha256'])
    def test_duplicate_no_second_child(self):
        self.run_req();r=self.run_req(mode='crash');self.assertEqual(r['status'],'DUPLICATE');self.assertEqual(r['original_status'],'EXECUTED');self.assertTrue(a.effective_success(r));self.assertEqual(len(list((self.ledger.root/'runs').iterdir())),1)
    def test_exclusive_event_reservation(self):
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex: results=list(ex.map(lambda _: self.ledger.reserve(self.req,self.raw),range(4)))
        self.assertEqual(sum(r[0] for r in results),1)
    def test_failed_runtime(self):
        r=self.run_req(mode='failed');self.assertEqual(r['status'],'FAILED');self.assertFalse(a.effective_success(r));self.assertEqual(r['runtime_exit'],1);self.assertEqual(len(r['patches']),1)
    def test_prepared_not_execution(self):
        r=self.run_req(mode='ready');self.assertEqual(r['status'],'INTERRUPTED');self.assertEqual(r['reason'],'RUNTIME_RESULT_NOT_ACTUAL')
    def test_nonzero_success(self):self.assertEqual(self.run_req(mode='nonzero-success')['reason'],'NONZERO_EXIT_WITH_SUCCESS_CLAIM')
    def test_wrong_event(self):self.assertEqual(self.run_req(mode='wrong-event')['reason'],'RUNTIME_RESULT_IDENTITY_MISMATCH')
    def test_receipt_digest(self):self.assertEqual(self.run_req(mode='bad-hash')['reason'],'RECEIPT_HASH_MISMATCH')
    def test_missing_isolation(self):self.assertEqual(self.run_req(mode='bad-isolation')['reason'],'RECEIPT_REFERENCE_UNBOUND')
    def test_budget_result(self):self.assertEqual(self.run_req(mode='over-budget')['reason'],'ACTUAL_BUDGET_USAGE_UNBOUND_OR_EXCEEDED')
    def test_missing_entrypoint(self):self.assertEqual(self.run_req(configure=False)['status'],'BLOCKED')
    def test_unbound_example(self):self.config(bound=False);self.assertEqual(self.run_req(configure=False)['reason'],'RUNTIME_ENTRYPOINT_UNBOUND')
    def test_stale_entrypoint(self):
        self.config();self.script.write_text('# changed');self.assertEqual(self.run_req(configure=False)['reason'],'RUNTIME_SOURCE_STALE')
    def test_changed_gate_artifact(self):
        with self.assertRaises(a.Refusal) as e:self.run_req(digest='f'*64)
        self.assertEqual(e.exception.reason,'GATE_ARTIFACT_HASH_MISMATCH');self.assertIsNone(self.ledger.get(self.req['event_key']))
    def test_interrupted_no_automatic_replay(self):
        self.assertTrue(self.ledger.reserve(self.req,self.raw,now=1)[0]);r=self.ledger.reserve(self.req,self.raw,now=10000)[1];self.assertEqual(r['original_status'],'INTERRUPTED')
        r=self.run_req();self.assertEqual(r['status'],'DUPLICATE');self.assertFalse(a.effective_success(r));self.assertFalse((self.ledger.root/'runs').exists())
    def test_recovery(self):
        self.run_req(mode='crash');q,raw=self.control('recover');r=self.run_req(q,raw);self.assertEqual(r['status'],'RECOVERED_EXECUTED');self.assertEqual(self.ledger.get(self.req['event_key'])['state'],'EXECUTED')
    def test_recovery_binds_original_receipt(self):
        self.run_req(mode='crash');q,raw=self.control('recover');r=self.run_req(q,raw,mode='bad-recovery');self.assertEqual(r['reason'],'RECOVERED_ORIGINAL_BINDING_MISMATCH');self.assertEqual(self.ledger.get(self.req['event_key'])['state'],'INTERRUPTED')
    def test_recovery_receipt_not_lookup(self):
        self.run_req(mode='crash');q,raw=self.control('recover');r=self.run_req(q,raw);old=json.loads(self.ledger.get(self.req['event_key'])['result']);self.assertNotEqual(old['witness_sha256'],r['witness_sha256'])
    def test_patch_export_failure_keeps_actual_execution(self):
        r=self.run_req(mode='bad-patch');self.assertEqual(r['status'],'EXECUTED');self.assertEqual(r['export_failures'][0]['reason'],'RECEIPT_HASH_MISMATCH');self.assertFalse(a.effective_success(r));self.assertTrue((self.ledger.root/'runs'/self.req['event_key']/'result.json').is_file())
    def test_no_patch_export_authority(self):
        self.config(allow_review_artifacts=False);r=self.run_req(configure=False);self.assertEqual(r['status'],'EXECUTED');self.assertEqual(r['patches'],[]);self.assertTrue(r['export_failures']);self.assertFalse(a.effective_success(r))
    def test_cancel_does_not_claim_stopped(self):
        self.ledger.reserve(self.req,self.raw);q,raw=self.control('cancel');r=self.run_req(q,raw);self.assertEqual(r['status'],'CANCEL_REQUESTED');self.assertEqual(self.ledger.get(self.req['event_key'])['state'],'RUNNING');self.assertEqual(self.ledger.get(self.req['event_key'])['cancel_requested'],1)
    def test_control_other_target_refused(self):
        self.ledger.reserve(self.req,self.raw);q,raw=self.control('recover',number=99);self.assertEqual(self.run_req(q,raw)['reason'],'PRIOR_EVENT_NOT_BOUND_TO_TARGET')
    def test_same_target_busy(self):
        self.ledger.reserve(self.req,self.raw);q=a.authorize_event(fixture('comment'),ctx('issue_comment'),FakeGitHub());r=self.run_req(q,fixture('comment'));self.assertEqual(r['status'],'BUSY');self.assertEqual(r['active_event_key'],self.req['event_key'])
    def test_timeout(self):
        self.req['budget']['seconds']=1;r=self.run_req(mode='timeout');self.assertEqual(r['status'],'INTERRUPTED');self.assertEqual(r['reason'],'RUNTIME_INTERRUPTED_RECOVER_NATIVE_RECEIPT')
    def test_schedule_quota(self):
        raw=fixture('schedule');r=a.authorize_event(raw,ctx('schedule'),FakeGitHub());self.assertEqual(self.run_req(r,raw)['status'],'EXECUTED')
        q=a.authorize_event(raw,ctx('schedule',run_id=9877),FakeGitHub());self.assertEqual(self.run_req(q,raw)['status'],'BUDGET_EXHAUSTED')

class PublicationTests(unittest.TestCase):
    def test_failed_job_missing_report(self):
        f=json.loads(fixture('failed-job'));body=a.publication_body(f['report'],'a'*64,f['job_result'],'owner/pie-dev',123)
        self.assertIn('JOB_INCOMPLETE',body);self.assertIn('Runtime job: `failure`',body);self.assertIn('No replay is authorized',body)
    def test_report_model_text_not_forwarded(self):
        r={'schema':a.REPORT,'event_key':'a'*64,'status':'FAILED','reason':'@everyone $(shell)','steps':0}
        body=a.publication_body(r,'a'*64,'failure','owner/pie-dev',123);self.assertNotIn('@everyone',body);self.assertNotIn('$(shell)',body);self.assertIn('FAILED',body)
    def test_own_comment_update_only(self):
        gh=FakeGitHub();key='a'*64;body=a.publication_body(None,key,'failure','owner/pie-dev',123)
        gh.comments=[{'id':1,'user':{'type':'User','login':'spoof','id':123},'body':body},{'id':2,'user':{'type':'Bot','login':'github-actions[bot]','id':41898282},'body':body}]
        a.upsert_comment(gh,7,key,body);self.assertEqual(gh.calls[-1][1],'PATCH');self.assertTrue(gh.calls[-1][0].endswith('/2'))
    def test_new_status_comment(self):
        gh=FakeGitHub();key='a'*64;body=a.publication_body(None,key,'failure','owner/pie-dev',123);a.upsert_comment(gh,7,key,body);self.assertEqual(gh.calls[-1][1],'POST')

if __name__=='__main__':unittest.main()
