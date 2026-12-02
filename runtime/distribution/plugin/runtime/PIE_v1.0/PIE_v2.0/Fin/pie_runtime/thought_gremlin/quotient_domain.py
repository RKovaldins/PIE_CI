"""Construct executable task coordinates from actual opaque source observations.

The frame and reduced action maps are derived from the returned action contract.
The full hidden source can remain unidentified. All measurements and validations
are actual OpenCode shell returns, not results supplied by the coordinator.
"""
import copy
import hashlib
import json
from . import recovery_kernel as kernel
from .opencode import bound

class ConstructionBindingRequired(ValueError):
    def __init__(self,relation,detail):
        self.required_relation=relation
        super().__init__(detail)

def require_contract(task,value):
    if task['grant']['domain']!='quotient_transition_program_v0_2':return
    if value.get('algebra')!='rational_linear':
        raise ConstructionBindingRequired('BIND_COMPATIBLE_ALGEBRA_CONSTRUCTOR',
            'This constructor realizes rational-linear operations; the returned algebra requires its own bound constructor.')
    if value.get('coordinate_units')!=['dimensionless']*value['dimension']:
        raise ConstructionBindingRequired('BIND_COMPARABLE_COORDINATE_UNITS',
            'Bind a declared dimensionless comparison carrier; physical or missing units need an explicit transport.')
    if value.get('query_units')!={name:'dimensionless' for name in value['queries']}:
        raise ConstructionBindingRequired('BIND_COMPARABLE_QUERY_UNITS',
            'The output query units do not match this declared comparison face.')
    expected=task['grant'].get('model_sources',[])
    if sorted(expected,key=digest)!=sorted(value.get('source_bindings',[]),key=digest):
        raise ConstructionBindingRequired('BIND_CURRENT_MODEL_SOURCES',
            'The returned model sources differ from the current execution grant.')
    for source in expected:bound(source)

def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()

def frame(task):
    contract = task.get('contract')
    if contract is None:
        return None
    return kernel.construct_frame(contract['dimension'],contract['queries'],contract['actions'])

def observation(task,row,value,origin):
    row=[str(kernel.sp.Rational(v)) for v in row]
    value=str(kernel.sp.Rational(value))
    if len(row)!=task['contract']['dimension']:
        raise ValueError('observed row carrier mismatch')
    proposed=task['observations']+[{'row':row,'value':value,'origin':origin}]
    # Keep an inconsistent actual return in the durable fault/pending record;
    # never overwrite older evidence to fabricate a consistent source.
    if not kernel.affine_model(len(row),proposed).snapshot()['consistent']:
        raise ValueError('actual observations conflict within the current epoch')
    if not any(old['row']==row and old['value']==value for old in task['observations']):
        task['observations']=proposed

def hypothesis(task):
    recovered=frame(task)
    if recovered is None:
        return None
    supported=kernel.recover_coordinates(recovered,task['observations'])
    if not supported['admitted']:
        return None
    payload={'frame':recovered,'coordinates':supported['coordinates'],
             'contract_digest':digest(task['contract'])}
    source=("from fractions import Fraction\n"
            "DATA = "+repr(payload)+"\n"
            "_state = []\n"
            "def reset():\n"
            "    global _state\n"
            "    _state = [Fraction(v) for v in DATA['coordinates']]\n"
            "def apply(action):\n"
            "    global _state\n"
            "    a = DATA['frame']['actions'][action]\n"
            "    _state = [sum(Fraction(v)*x for v,x in zip(row,_state)) for row in a]\n"
            "def read(query):\n"
            "    return sum(Fraction(v)*x for v,x in zip(DATA['frame']['queries'][query],_state))\n"
            "reset()\n")
    return {'id':hashlib.sha256(source.encode()).hexdigest(),'source':source,
            'degree':None,'coefficients':None,'frame':recovered,'coordinates':supported['coordinates'],
            'source_fibre':supported['snapshot'],'contract_digest':payload['contract_digest']}

def candidates(task):
    if task['status']!='running':return []
    if task.get('contract') is None:
        return [{'kind':'describe','gain':1.,'reason':'actual source action/query contract not yet returned'}]
    if task.get('parent_candidate') and not task.get('parent_challenge_done'):
        return [{'kind':'challenge_parent','path':task['parent_candidate']['path'],'gain':1.,
                 'reason':'test retained construction against changed actual operating contract'}]
    recovered=frame(task)
    supported=kernel.recover_coordinates(recovered,task['observations'])
    if not supported['admitted']:
        return [{'kind':'probe','row':row,'gain':1.,'reason':'derived frame query crosses a retained source-fibre direction'}
                for row,result in zip(recovered['frame'],supported['queries']) if not result['admitted']]
    h=hypothesis(task);known=task['artifacts'].get(h['id'],{})
    for kind,previous in [('write',None),('read','written'),('compile','read'),('validate','compiled')]:
        done={'write':'written','read':'read','compile':'compiled','validate':'validated'}[kind]
        if not known.get(done) and (previous is None or known.get(previous)):
            return [{'kind':kind,'hypothesis':h,'gain':1.,'reason':'missing actual '+done+' witness for derived quotient program'}]
    return []

def absorb(task,action,result):
    kind=action['kind']
    if kind=='describe':
        value=result['value']
        if result['exit']!=0 or str(value['epoch'])!=task['epoch']:
            raise ValueError('source contract return is not current')
        if not 0<=value.get('test_depth',0)<=4:
            raise ValueError('source test action-word budget is outside admitted bounds')
        if len(value['actions'])>8 or not 1<=len(value['queries'])<=8:
            raise ValueError('source contract exceeds admitted finite operation/query vocabulary')
        require_contract(task,value)
        kernel.construct_frame(value['dimension'],value['queries'],value['actions'])
        task['contract']=copy.deepcopy(value)
        return 'actual_action_contract_frame_recovered'
    if kind=='probe':
        value=result['value']
        if result['exit']!=0 or str(value['epoch'])!=task['epoch'] or value['row']!=action['row']:
            raise ValueError('source probe does not match the admitted query')
        observation(task,value['row'],value['value'],result['job_id'])
        return 'actual_separating_observation'
    if kind in ('validate','challenge_parent'):
        value=result['value']
        if str(value['epoch'])!=task['epoch']:
            raise ValueError('source validation crossed an epoch boundary')
        if kind=='challenge_parent':
            task['parent_challenge_done']=True
            task.setdefault('parent_contrasts',[]).append(result)
            if value.get('passed') is False:
                if result['exit']!=1:raise ValueError('parent refutation needs the declared validator exit')
                ce=value['counterexample']
                observation(task,ce['row'],ce['expected'],result['job_id'])
                task['refutations'].append({'path':action['path'],'counterexample':ce,'job_id':result['job_id']})
                return 'retained_parent_refuted_new_constraint'
            if result['exit']!=0:raise ValueError('parent challenge failed without a typed consequence')
            return 'retained_parent_still_supports_declared_tests'
    h=action['hypothesis']
    record=task['artifacts'].setdefault(h['id'],{'degree':None,'coefficients':None,'path':action['path'],
        'frame':h['frame'],'epoch':task['epoch'],'returns':[]})
    record['returns'].append(result)
    if kind=='write':record['written']=True
    elif kind=='read':
        if result['sha256']!=h['id']:raise ValueError('actual source recovery differs from constructed quotient program')
        record['read']=True
    elif kind=='compile':
        if result['exit']!=0:raise ValueError('constructed quotient program failed compilation')
        record['compiled']=True
    elif kind=='validate':
        record['validated']=True
        value=result['value']
        if result['exit']==0 and value.get('passed') is True:
            record['passed']=True;task['status']='completed'
            task['solution']={'id':h['id'],'path':action['path'],'degree':None,'coefficients':None,
                'frame':h['frame'],'coordinates':h['coordinates'],'source_fibre':h['source_fibre'],
                'contract_digest':h['contract_digest'],'witness':result['job_id'],'scope':value['scope']}
            return 'validated_action_closed_quotient_program'
        if result['exit']!=1 or value.get('passed') is not False:
            raise ValueError('validator returned no typed contradiction')
        ce=value['counterexample'];observation(task,ce['row'],ce['expected'],result['job_id'])
        task['refutations'].append({'path':action['path'],'counterexample':ce,'job_id':result['job_id']})
        return 'quotient_program_refuted'
    return 'actual_'+kind+'_witness'

def distinctions(task):
    recovered=frame(task)
    dimension=task['contract']['dimension'] if task.get('contract') else None
    supported=kernel.recover_coordinates(recovered,task['observations']) if recovered else None
    snapshot=supported['snapshot'] if supported else {}
    return {'empirical_constraints':len(task['observations']),'carrier_dimension':dimension,
            'rank':snapshot.get('rank',0),'nullity':snapshot.get('remaining_dimension',dimension),
            'frame_rank':recovered['rank'] if recovered else None,
            'frame_hidden_dimension':recovered['hidden_dimension'] if recovered else None,
            'frame_supported':bool(supported and supported['admitted']),
            'contract_digest':digest(task['contract']) if task.get('contract') else None,
            'provisional_degree':None,'refutations':len(task['refutations']),
            'epoch':task['epoch'],'status':task['status']}

def reset_epoch(task):
    task['parent_candidate']=copy.deepcopy(task['epochs'][-1].get('solution')) if task['epochs'] else None
    task['contract']=None
    task['parent_challenge_done']=False
