"""Finite executable observation-frame synthesis for repository operations.

Gen enumerates a declared projection grammar. Sort retains observational fibres;
Compare asks a real evaluator for separators. No expected frame enters the learner.
"""
import hashlib
import itertools
import json
import math
from .opencode import bound


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)


def reset_epoch(task):
    value = json.loads(bound(task['grant']['contract']).read_text(encoding='utf-8-sig'))
    fields = value['fields']
    if (value.get('schema') != 'pie-repository-projection-contract-v0.1'
            or not 1 <= len(fields) <= 10 or len(set(fields)) != len(fields)
            or any(not isinstance(x,str) or not x.isidentifier() for x in fields)):
        raise ValueError('finite unique field grammar required')
    task['contract'] = {'fields':fields, 'probe_count':len(value['probe_pairs'])}


def gen(task):
    fields = task['contract']['fields']
    for size in range(len(fields)+1):
        for selected in itertools.combinations(fields,size):
            yield selected


def projects(selected, record):
    return canonical({key:record.get(key) for key in selected})


def agrees(selected, row):
    return (projects(selected,row['left']) == projects(selected,row['right'])) == row['equivalent']


def sort(task):
    # Intersection of source-bound observation fibres; alternative generators
    # remain distinct even when their present readout is equal.
    return [keys for keys in gen(task) if all(agrees(keys,r) for r in task['observations'])]


def hypothesis(task):
    survivors = sort(task)
    if not survivors:
        raise ValueError('NEEDS_BINDINGS: no program in the admitted projection grammar')
    keys = survivors[0]
    source = ('"""Constructed by CodingController from returned operation distinctions."""\n'
              'import json\n\nFIELDS = '+repr(tuple(keys))+'\n\n'
              'def project(record):\n'
              '    return json.dumps({key: record.get(key) for key in FIELDS},\n'
              '                      sort_keys=True, separators=(",", ":"), allow_nan=False)\n')
    return {'id':hashlib.sha256(source.encode()).hexdigest(),'source':source,
            'fields':list(keys),'survivors':len(survivors)}


def candidates(task):
    if task['status'] != 'running':return []
    h = hypothesis(task)
    # A failed real candidate supplies the first pressure. Subsequent probes
    # maximize separation of surviving programs, independently of their answer.
    if task['refutations'] and h['survivors'] > 1:
        contract = json.loads(bound(task['grant']['contract']).read_text(encoding='utf-8-sig'))
        survivors = sort(task)
        options=[]
        for index,pair in enumerate(contract['probe_pairs']):
            ones=sum(projects(k,pair['left']) == projects(k,pair['right']) for k in survivors)
            zeros=len(survivors)-ones
            if ones and zeros:
                gain=-sum(p*math.log2(p) for p in (ones/len(survivors),zeros/len(survivors)))
                options.append({'kind':'probe','row':{'index':index},'gain':gain,
                                'reason':'surviving generators predict different equivalence'})
        if options:return options
    known=task['artifacts'].get(h['id'],{})
    for kind,predecessor,done in [('write',None,'written'),('read','written','read'),
                                 ('compile','read','compiled'),('validate','compiled','validated')]:
        if not known.get(done) and (predecessor is None or known.get(predecessor)):
            return [{'kind':kind,'hypothesis':h,'gain':1.,'reason':'actual '+done+' witness required'}]
    return []


def observe(task,row,witness):
    if not isinstance(row.get('equivalent'),bool) or not isinstance(row.get('left'),dict) or not isinstance(row.get('right'),dict):
        raise ValueError('typed operation-equivalence counterexample required')
    evidence={**row,'witness':witness}
    previous=[r for r in task['observations'] if r['left']==row['left'] and r['right']==row['right']]
    if previous and previous[0]['equivalent'] != row['equivalent']:
        raise ValueError('conflicting operation observations in one epoch')
    if not previous:task['observations'].append(evidence)


def absorb(task,action,result):
    kind=action['kind']
    if kind=='probe':
        value=result['value']
        if result['exit']!=0 or str(value['epoch'])!=task['epoch'] or value['index']!=action['row']['index']:
            raise ValueError('stale or failed repository probe')
        observe(task,value['observation'],result['job_id'])
        return 'actual_separator_incorporated'
    h=action['hypothesis']
    artifact=task['artifacts'].setdefault(h['id'],{'path':action['path'],'fields':h['fields'],'returns':[]})
    artifact['returns'].append(result)
    if kind=='write':artifact['written']=True
    elif kind=='read':
        if result['sha256']!=h['id']:raise ValueError('OpenCode read differs from generated source')
        artifact['read']=True
    elif kind=='compile':
        if result['exit']!=0:raise ValueError('generated source does not compile')
        artifact['compiled']=True
    elif kind=='validate':
        value=result['value']
        if str(value['epoch'])!=task['epoch']:raise ValueError('stale validation epoch')
        artifact['validated']=True
        if result['exit']==0 and value.get('passed') is True:
            task['status']='completed'
            task['solution']={'id':h['id'],'path':action['path'],'fields':h['fields'],
                              'witness':result['job_id'],'scope':value['scope']}
            return 'validated_repository_program'
        if result['exit']!=1 or value.get('passed') is not False:raise ValueError('typed refutation required')
        observe(task,value['counterexample'],result['job_id'])
        task['refutations'].append({'hypothesis':h['id'],'counterexample':value['counterexample'],
                                    'witness':result['job_id']})
        return 'refuted_program_new_distinction'
    return 'actual_'+kind+'_witness'


def distinctions(task):
    survivors=sort(task) if task.get('contract') else []
    return {'status':task['status'],'epoch':task['epoch'],'survivors':len(survivors),
            'empirical_constraints':len(task['observations']),'refutations':len(task['refutations']),
            'residue':'finite field-projection grammar; unseen operation semantics require a new trial'}


def progress(before,after):
    return float(before['survivors']-after['survivors']+(after['status']=='completed'))
