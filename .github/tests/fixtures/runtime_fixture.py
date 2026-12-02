"""TEST-ONLY fake runtime. Its outputs are not native PIE receipts."""
import hashlib
import json
import os
from pathlib import Path
import sys
import time

mode, request_file, result_file = sys.argv[1:]
assert 'GH_TOKEN' not in os.environ and 'GITHUB_TOKEN' not in os.environ
req = json.loads(Path(request_file).read_text(encoding='utf-8'))
result_path = Path(result_file)
root = result_path.parent
if mode == 'timeout':
    time.sleep(20)
if mode == 'crash':
    sys.exit(6)
status = {'run':'EXECUTED','review':'EXECUTED','dream':'EXECUTED','recover':'RECOVERED_EXECUTED','cancel':'CANCEL_REQUESTED'}[req['operation']]
if mode == 'ready': status = 'NATIVE_ACTION_READY'
if mode == 'failed': status = 'FAILED'
if mode == 'recovery-open': status = 'RECOVERY_OPEN'
if mode == 'recovered-cancelled': status = 'RECOVERED_CANCELLED'

def receipt(name, data):
    p = root/name
    p.write_bytes(data)
    return {'path':str(p.resolve()),'sha256':hashlib.sha256(data).hexdigest()}

witness = receipt('fixture-execution.json', b'{"fixture_only":true,"executed":true}')
lease = receipt('fixture-lease.json', b'{"fixture_only":true,"leased":true}')
isolation = receipt('fixture-isolation.json', b'{"fixture_only":true,"isolated":true}')
patch = receipt('fixture.patch', b'diff --git a/example b/example\n--- a/example\n+++ b/example\n@@ -1 +1 @@\n-bug\n+repair\n')
if mode == 'bad-hash': witness['sha256'] = '0'*64
if mode == 'bad-isolation': isolation = None
usage = {k: min(1,v) for k,v in req['budget'].items()}
if mode == 'over-budget': usage['model_tokens'] = req['budget']['model_tokens'] + 1
result = {'schema':'pie-github-runtime-result-v0.1','event_key':req['event_key'],'status':status,
          'prior_event_key':req.get('prior_event_key'),'proposal_only':req['proposal_only'],
          'actual_consequence':{'passed': mode!='failed','executed_step_count':1,'contract_identity':'FIXTURE_ONLY','execution_witness':witness},
          'lease_witness':lease,'isolation_witness':isolation,'budget_usage':usage,'artifacts':[dict(patch,role='review_patch',export_safe=True)],
          'alternatives':[{'fixture_only':True,'id':'candidate-a'}]}
# Unit-test-only paired receipt. Complete live probes are tested separately.
seat = {'disposition':'UNCHANGED','observations':[{'id':'fixture','expected':True,'before':True,'after':True,'before_holds':True,'after_holds':True}],
        'improved':[], 'regressions':[], 'unresolved':[],
        'executions':[{'phase':phase,'returncode':0,'stdout':'{"fixture":true}'} for phase in ('before','after')]}
paired = {'schema':'pie-coupled-review-result-v0.1','status':'COUPLED_REVIEW_CLOSED',
          'seats':{k:seat for k in ('candidate','core','examiner')},'fixture_only':True}
result['coupled_review'] = receipt('fixture-paired.json',json.dumps(paired).encode())
result['method_uptake'] = receipt('fixture-uptake.json',b'{"fixture_only":true}')
if req['operation'] == 'recover' and status in {'RECOVERED_EXECUTED','RECOVERED_CANCELLED'}:
    # Distinct fixture receipts for the old work and the lookup.
    previous_witness = receipt('fixture-previous-execution.json', b'{"fixture_only":true,"previous_execution":true}')
    result['recovered'] = {'event_key':req['prior_event_key'], 'request_sha256':req['prior_request_sha256'],
        'status':'EXECUTED' if status=='RECOVERED_EXECUTED' else 'CANCELLED',
        'actual_consequence':dict(result['actual_consequence'], execution_witness=previous_witness),
        'lease_witness':lease,'isolation_witness':isolation,'budget_usage':usage,
        'proposal_only':req['prior_request']['proposal_only']}
    if mode=='bad-recovery': result['recovered']['event_key']='0'*64
    result['recovered'].update(coupled_review=result['coupled_review'],method_uptake=result['method_uptake'])
if mode=='bad-patch': result['artifacts'][0]['sha256']='0'*64
if mode == 'wrong-event': result['event_key'] = 'f'*64
result_path.write_text(json.dumps(result),encoding='utf-8')
sys.exit(1 if mode in {'failed','nonzero-success'} else 0)
