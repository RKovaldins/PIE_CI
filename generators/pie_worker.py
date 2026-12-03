"""Executable CI entry for PIE inside the manuscript CodingController."""
import argparse
import json
from pathlib import Path
import sys


def load_runtime(root):
    target=Path(root).resolve(strict=True)/'PIE_v2.0/Fin'
    sys.path.insert(0,str(target))
    from pie_runtime import pie_worker
    return pie_worker


def tick(policy,trigger):
    if policy.get('worker')!='CodingController' or policy.get('pipeline')!='PIE_WORKER' or policy.get('LLM') is not False:
        raise ValueError('BIND_NON_LLM_PIE_WORKER_POLICY')
    if trigger not in policy['enabled_triggers']:raise ValueError('TRIGGER_NOT_ADMITTED')
    runtime=load_runtime(policy['source_root'])
    request=runtime.read_source(policy['request_source'])
    workspace=Path(policy['directory']).resolve(strict=True)
    existed=(workspace/'RESULT.json').exists()
    result=runtime.run_request(policy['request_source'],workspace)
    return dict(result,status='REUSED' if existed and result.get('passed') else result['status'],
                actual_new_dispatches=0 if existed else result.get('operations'),pipeline='PIE_WORKER')


def main():
    p=argparse.ArgumentParser();p.add_argument('--phase',choices=['prepare','component','finish'])
    p.add_argument('--workspace',type=Path);p.add_argument('--request',type=Path);p.add_argument('--epoch')
    p.add_argument('--index',type=int);p.add_argument('--policy',type=Path);p.add_argument('--once',action='store_true')
    args=p.parse_args()
    if args.policy:
        policy=json.loads(args.policy.read_text(encoding='utf-8-sig'))
        print(json.dumps(tick(policy,'manual')));return
    request=json.loads(args.request.read_text(encoding='utf-8-sig'))
    runtime=load_runtime(request['runtime']['source_root'])
    try:
        if args.phase=='prepare':result=runtime.prepare(request,args.workspace)
        else:
            plan=runtime.source(args.workspace/'PROGRAM.json')
            result=(runtime.component(plan,args.index,args.workspace) if args.phase=='component'
                    else runtime.finish(plan,args.workspace))
        print(json.dumps({'phase':args.phase,'epoch':args.epoch,'result':result}))
    except Exception as error:
        print(json.dumps({'phase':args.phase,'epoch':args.epoch,'error':type(error).__name__+': '+str(error)}))
        raise SystemExit(1)


if __name__=='__main__':main()
