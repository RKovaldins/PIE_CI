"""CodingController's executable PIE domain; all native stages are preserved."""
from .opencode import bound


def reset_epoch(task):
    bound(task['grant']['request_source'])
    task['pie']={'plan':None,'components':[],'finished':False}


def candidates(task):
    if task['status']!='running':return []
    state=task['pie']
    if state['plan'] is None:return [{'kind':'pie','phase':'prepare','gain':1.,'reason':'native construction required'}]
    h=state['plan']['program'];known=task['artifacts'].get(h['id'],{})
    for kind,predecessor,done in [('write',None,'written'),('read','written','read'),('compile','read','compiled')]:
        if not known.get(done) and (predecessor is None or known.get(predecessor)):
            return [{'kind':kind,'hypothesis':h,'gain':1.,'reason':'actual '+done+' witness required'}]
    index=len(state['components'])
    if index<state['plan']['step_count']:
        return [{'kind':'pie','phase':'component','index':index,'gain':1.,'reason':'next declared native component'}]
    if not state['finished']:return [{'kind':'pie','phase':'finish','gain':1.,'reason':'native observed-goal recovery and Ratio return'}]
    return []


def argv(task,action):
    g=task['grant']
    args=[str(bound(g['python'])),str(bound(g['evaluator'])),'--phase',action['phase'],
          '--workspace',g['directory'],'--request',str(bound(g['request_source'])),'--epoch',task['epoch']]
    if 'index' in action:args+=['--index',str(action['index'])]
    return args


def absorb(task,action,result):
    state=task['pie'];kind=action['kind']
    if kind=='pie':
        if result['exit']!=0:raise ValueError('NATIVE_PIE_OPERATION_FAILED: '+result.get('output','')[-1600:])
        value=result['value']
        if value.get('epoch')!=task['epoch'] or value.get('phase')!=action['phase']:
            raise ValueError('NATIVE_PIE_RETURN_CROSSED_TASK_BOUNDARY')
        output=value['result']
        if action['phase']=='prepare':state['plan']=output
        elif action['phase']=='component':
            if output['index']!=len(state['components']):raise ValueError('NATIVE_COMPONENT_ORDER_CHANGED')
            state['components'].append({'index':output['index'],'job_id':result['job_id'],
                                       'implementation':output['implementation']})
        else:
            if output.get('passed') is not True:raise ValueError('NATIVE_OBSERVED_GOAL_NOT_RECOVERED')
            state['finished']=True;task['status']='completed'
            task['solution']={'id':state['plan']['program']['id'],'path':'candidate_'+state['plan']['program']['id']+'.py',
                'plan_source':state['plan']['plan_source'],'native_return':output,
                'scope':'native PIE construction, all declared stages, forcing readout and actual Ratio return'}
        return 'actual_native_'+action['phase']
    h=action['hypothesis'];artifact=task['artifacts'].setdefault(h['id'],{'path':action['path'],'returns':[]})
    artifact['returns'].append(result)
    if kind=='write':artifact['written']=True
    elif kind=='read':
        if result['sha256']!=h['id']:raise ValueError('GENERATED_WORKER_PROGRAM_DIFFERS')
        artifact['read']=True
    elif kind=='compile':
        if result['exit']!=0:raise ValueError('GENERATED_WORKER_PROGRAM_DID_NOT_COMPILE')
        artifact['compiled']=True
    return 'actual_'+kind+'_witness'


def distinctions(task):
    state=task.get('pie',{})
    return {'status':task['status'],'prepared':state.get('plan') is not None,
            'native_components_returned':len(state.get('components',[])),
            'native_components_required':(state.get('plan') or {}).get('step_count'),
            'finished':state.get('finished',False),'domain':'source_bound_native_PIE_compositions'}


def progress(before,after):
    return float(int(after['prepared'])-int(before['prepared'])+
                 after['native_components_returned']-before['native_components_returned']+
                 int(after['finished'])-int(before['finished']))
