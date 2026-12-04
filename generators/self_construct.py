"""Deterministic CodingController repository-program construction and reuse.

This drives the manuscript controller itself, not a model-backed substitute.
Only its finite generated projection program can enter this local program slot.
Canonical Git source promotion retains runtime.source_admission unchanged.
"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import time


def encoded(value):
    return (json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()


def ref(path):
    path=Path(path).resolve(strict=True)
    return {'path':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}


def bound(source):
    path=Path(source['path']).resolve(strict=True)
    if ref(path)!=source:raise ValueError('stale construction source: '+str(path))
    return path


def read(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def save(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    temporary=path.with_name(path.name+'.tmp')
    with temporary.open('wb') as stream:
        stream.write(encoded(value));stream.flush();os.fsync(stream.fileno())
    os.replace(temporary,path)


def module(path):
    spec=importlib.util.spec_from_file_location('generated_'+ref(path)['sha256'],path)
    value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value


def construct(config):
    root=Path(config['source_root']).resolve(strict=True)
    sys.path.insert(0,str(root/'PIE_v2.0/Fin'))
    from pie_runtime.thought_gremlin.coding import CodingController
    from pie_runtime.thought_gremlin import repository_domain
    from repository_evaluator import contract,validate
    directory=Path(config['directory']).resolve(strict=True)
    grant=config['grant']
    if Path(grant['directory']).resolve()!=directory:raise ValueError('construction workspace differs')
    bound(grant['contract'])
    for source in grant['model_sources']:bound(source)
    # This process owns a separate durable CodingController journal. The live
    # host's tasks, singleton Serena and backend are not replaced or reset.
    owner=directory/'constructor.owner'
    handle=owner.open('a+b')
    if os.name=='nt':
        import msvcrt
        handle.seek(0)
        if not handle.read(1):handle.write(b'0');handle.flush()
        handle.seek(0);msvcrt.locking(handle.fileno(),msvcrt.LK_NBLCK,1)
    else:
        import fcntl
        fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
    controller=CodingController(directory/'controller',root)
    try:
        identity=hashlib.sha256(encoded(grant)).hexdigest()
        intent=directory/'CONSTRUCTION.json'
        if intent.exists():
            previous=read(intent)
            if previous['grant_sha256']!=identity:raise ValueError('workspace already belongs to another grant')
            task_id=previous['task_id']
        else:
            task_id=controller.start(grant)
            save(intent,{'task_id':task_id,'grant_sha256':identity})
        deadline=time.monotonic()+config.get('observer_seconds',300)
        while controller.data['tasks'][task_id]['status']=='running':
            if time.monotonic()>deadline:
                save(directory/'LATEST.json',{'status':'OBSERVER_TIMEOUT','task_id':task_id,
                     'pending':controller.data['tasks'][task_id]['pending']})
                return {'status':'OBSERVER_TIMEOUT','task_id':task_id}
            event=controller.step([0.0]*8)
            task=controller.data['tasks'][task_id]
            save(directory/'LATEST.json',{'status':task['status'],'task_id':task_id,
                 'operations':task['operations'],'returns':controller.data['returns'],
                 'distinctions':repository_domain.distinctions(task),'event':event})
            time.sleep(.05)
        task=controller.data['tasks'][task_id]
        if task['status']!='completed':
            result={'status':task['status'],'fault':task.get('fault'),'task_id':task_id}
        else:
            candidate=directory/task['solution']['path']
            # Reconstruct the program from the observed constraints; no
            # executable bytes outside this finite grammar are admitted.
            expected=repository_domain.hypothesis(task)
            if candidate.read_bytes()!=expected['source'].encode():raise ValueError('program escaped grammar')
            value,oracle=contract(bound(grant['contract']))
            trial=validate(value,oracle,module(candidate))
            if not trial['passed']:raise ValueError('independent revalidation failed')
            result={'schema':'pie-ci-self-construction-result-v0.1','status':'CONSTRUCTED',
                    'worker_kind':'CodingController','task_id':task_id,'program':ref(candidate),
                    'contract':grant['contract'],'fields':task['solution']['fields'],
                    'operations':task['operations'],'returns':controller.data['returns'],
                    'refutations':task['refutations'],'trial':trial,'journal':controller.head(),
                    'budget_usage':{'model_tokens':0},'canonical_source_promoted':False,
                    'scope':'finite executable repository projection; canonical Git promotion uses existing source-admission gate'}
        save(directory/'RESULT.json',result)
        return result
    finally:
        controller.close();handle.close()


def ensure_program(policy):
    if policy.get('source_program'):
        # A published constructor can now be consumed by the ordinary worker.
        # Source identity and independent carrier adequacy are both required.
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
        from runtime.source_admission import git
        checkout=Path(policy['source_program']['checkout']).resolve(strict=True)
        relative=policy['source_program']['relative_path']
        candidate=(checkout/relative).resolve(strict=True)
        if not candidate.is_relative_to(checkout) or '.git' in candidate.relative_to(checkout).parts:
            raise ValueError('published frame outside repository')
        if candidate.read_bytes()!=git(checkout,'show','HEAD:'+relative,binary=True):
            raise ValueError('published frame differs from source tree')
        from repository_evaluator import contract,validate
        result=read(bound(policy['source_program']['construction_result']))
        data,oracle=contract(bound(result['contract']))
        program=module(candidate)
        if not validate(data,oracle,program)['passed']:
            raise ValueError('published frame lost its declared adequacy')
        return program,dict(result,program=ref(candidate))
    active=Path(policy['journal_root'])/'ACTIVE_PROGRAM.json'
    if active.exists():
        value=read(active)
        if value['initial_construction']!=policy['construction']:raise ValueError('active construction lineage differs')
        result=read(bound(value['result']))
        from repository_evaluator import contract,validate
        data,oracle=contract(bound(result['contract']))
        program=module(bound(result['program']))
        if not validate(data,oracle,program)['passed']:raise ValueError('active program lost its declared adequacy')
        return program,result
    config=read(bound(policy['construction']))
    result=construct(config)
    if result['status']!='CONSTRUCTED':raise ValueError('repository construction incomplete: '+result['status'])
    save(active,{'initial_construction':policy['construction'],'result':ref(Path(config['directory'])/'RESULT.json')})
    return module(bound(result['program'])),result


def expand(policy,previous,record,construction):
    """Use a real reuse collision to expand the program carrier, then rebuild."""
    old=read(bound(construction['contract']))
    base=read(bound(policy['construction']))
    fields=list(old['fields']);values=dict(old['values'])
    changed=[key for key in set(previous['record'])|set(record)
             if previous['record'].get(key)!=record.get(key)]
    for key in sorted(changed):
        if not key.isidentifier():raise ValueError('new pressure field is outside admitted grammar')
        if key not in fields:fields.append(key)
        options=list(values.get(key,[]))
        for value in (previous['record'].get(key),record.get(key)):
            if value not in options:options.append(value)
        values[key]=options
    size=1
    for options in values.values():size*=len(options)
    if len(fields)>10 or size>4096:raise ValueError('NEEDS_BINDINGS: finite carrier budget exhausted')
    identity=hashlib.sha256(encoded({'fields':fields,'values':values,'oracle':old['oracle']})).hexdigest()
    workspace=Path(base['directory']).parent/('successor_'+identity[:16]);workspace.mkdir(exist_ok=True)
    sample={key:values[key][0] for key in fields}
    pairs=[{'left':sample,'right':dict(sample,**{key:value})}
           for key in fields for value in values[key][1:]]
    target=workspace/'CONTRACT.json'
    successor={**old,'fields':fields,'values':values,'probe_pairs':pairs}
    if target.exists() and read(target)!=successor:raise ValueError('immutable successor contract differs')
    save(target,successor)
    config=json.loads(json.dumps(base));config['directory']=str(workspace)
    config['grant'].update(directory=str(workspace),epoch='successor_'+identity,contract=ref(target))
    save(workspace/'CONFIG.json',config)
    result=construct(config)
    if result['status']!='CONSTRUCTED':return None,result
    save(Path(policy['journal_root'])/'ACTIVE_PROGRAM.json',
         {'initial_construction':policy['construction'],'result':ref(workspace/'RESULT.json'),
          'parent_program':construction['program'],'actual_counterexample':ref(Path(policy['journal_root'])/
            previous['pressure_id']/'OBSTRUCTION.json')})
    return module(bound(result['program'])),result


def tick(policy,trigger):
    if policy.get('worker')!='CodingController' or policy.get('LLM') is not False:
        raise ValueError('explicit non-LLM CodingController worker required')
    if trigger not in policy.get('enabled_triggers',[]):raise ValueError('trigger not admitted')
    journal=Path(policy['journal_root']);journal.mkdir(parents=True,exist_ok=True)
    handle=(journal/'worker.owner').open('a+b')
    try:
        if os.name=='nt':
            import msvcrt
            handle.seek(0)
            if not handle.read(1):handle.write(b'0');handle.flush()
            handle.seek(0);msvcrt.locking(handle.fileno(),msvcrt.LK_NBLCK,1)
        else:
            import fcntl
            fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
        return _tick(policy,trigger)
    finally:handle.close()


def _tick(policy,trigger):
    # The operation plan is the execution authority. The learned program only
    # recovers an adequate reuse key; it cannot invent or authorize operations.
    from pressure import operation_plan
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'integration'))
    from controller import coding_call
    record={**policy,'trigger':trigger}
    plan=operation_plan(record)
    for source in plan['sources']:bound(source)
    bound(plan['controller_config'])
    for operation in plan['operations']:bound(operation.get('request',operation.get('verification')))
    program,construction=ensure_program(policy)
    pressure_id=hashlib.sha256(program.project(record).encode()).hexdigest()
    work=Path(policy['journal_root'])/pressure_id
    work.mkdir(parents=True,exist_ok=True)
    final=work/'RESULT.json'
    plan_sha=hashlib.sha256(encoded(plan)).hexdigest()
    if final.exists():
        previous=read(final)
        # A learned frame is sufficient only in its declared carrier. New
        # distinctions outside that carrier reopen construction, never REUSED.
        if previous.get('plan_sha256')!=plan_sha:
            obstruction={'status':'NEEDS_BINDINGS','reason':'new operation distinction outside learned frame',
                         'left':previous['plan'],'right':plan,'program':construction['program']}
            save(work/'OBSTRUCTION.json',obstruction)
            program,construction=expand(policy,previous,record,construction)
            if program is None:return construction
            pressure_id=hashlib.sha256(program.project(record).encode()).hexdigest()
            work=Path(policy['journal_root'])/pressure_id;work.mkdir(parents=True,exist_ok=True)
            final=work/'RESULT.json'
            if final.exists():
                result=read(final)
                if result['plan_sha256']!=plan_sha:raise ValueError('successor frame is still inadequate')
                return {'status':'REUSED','prior':ref(final),'executor_calls':0}
        else:
            return {'status':'REUSED','prior':ref(final),'executor_calls':0}
    config=read(bound(plan['controller_config']))
    returns=[]
    for i,operation in enumerate(plan['operations']):
        request=read(bound(operation.get('request',operation.get('verification'))))
        if request.get('schema')!='pie-ci-coding-controller-request-v0.1':
            raise ValueError('no-model worker accepts actual CodingController requests only')
        destination=work/('operation-%03d'%i);destination.mkdir(exist_ok=True)
        actual=coding_call(config,request,destination,operation['seconds'])
        returns.append(actual)
    result={'schema':'pie-ci-self-constructing-worker-v0.1','status':'EXECUTED',
            'worker_kind':'CodingController','pressure_id':pressure_id,'record':record,'plan':plan,'plan_sha256':plan_sha,
            'construction':construction,'returns':returns,'executor_calls':len(returns),
            'budget_usage':{'model_tokens':0},'canonical_source_promoted':False}
    save(final,result);return result


def main():
    p=argparse.ArgumentParser();p.add_argument('--config',type=Path);p.add_argument('--policy',type=Path)
    p.add_argument('--trigger',default='manual');p.add_argument('--once',action='store_true')
    a=p.parse_args()
    if a.config:result=construct(read(a.config));print(json.dumps(result));return
    policy=read(a.policy)
    while True:
        result=tick(policy,a.trigger);print(json.dumps(result),flush=True)
        if a.once:break
        time.sleep(max(1,policy.get('interval_seconds',60)))


if __name__=='__main__':main()
