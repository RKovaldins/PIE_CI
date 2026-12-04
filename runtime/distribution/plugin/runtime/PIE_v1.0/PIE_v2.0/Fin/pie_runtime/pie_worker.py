"""PIE mechanisms inside CodingController: construct, execute, recover, recurse.

All component bodies, formal premises, interfaces and readouts come from PIE's
existing source-bound compiler. This module owns transport and durable returns.
It supplies no resident model and performs no implicit source promotion.
"""
from __future__ import annotations
import argparse
from contextlib import contextmanager
import copy
import hashlib
import json
import os
from pathlib import Path
import sys
import time

from .runtime_contracts import (content_digest, file_digest, source_current,
    runtime_contract_packets, contract_residue, json_pointer)
from .modular_operations import declarations, execute_step
from .obligation_intake import compile_intake
from .forcing_map import construct_composition, recover, bind_constructed_contract


def encoded(value):
    return (json.dumps(value,sort_keys=True,ensure_ascii=False,allow_nan=False,indent=2)+'\n').encode()


def source(path):
    path=Path(path).resolve(strict=True)
    return {'path':str(path),'sha256':file_digest(path)}


def read_source(binding):
    path=Path(binding['path']).resolve(strict=True)
    if file_digest(path)!=binding['sha256']:raise ValueError('STALE_WORKER_SOURCE: '+str(path))
    return json_pointer(json.loads(path.read_text(encoding='utf-8-sig')),binding.get('pointer',''))


def put(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    data=encoded(value)
    if path.exists():
        if path.read_bytes()!=data:raise ValueError('IMMUTABLE_WORKER_RETURN_CONFLICT: '+str(path))
    else:
        with path.open('xb') as stream:stream.write(data);stream.flush();os.fsync(stream.fileno())
    return source(path)


def check_request(request,root):
    if request.get('schema')!='pie-worker-request-v0.1' or request.get('execution_authorized') is not True:
        raise ValueError('BIND_AUTHORIZED_PIE_WORKER_REQUEST')
    if request.get('LLM') is not False:raise ValueError('NON_LLM_WORKER_REQUIRED')
    allowed=request.get('allowed_operations',[])
    if request.get('operation') not in allowed:raise ValueError('OPERATION_OUTSIDE_WORKER_GRANT')
    if type(request.get('max_depth',2)) is not int or not 0<=request.get('max_depth',2)<=8:
        raise ValueError('BOUNDED_RECURSION_REQUIRED')
    if type(request.get('depth',0)) is not int or not 0<=request.get('depth',0)<=request.get('max_depth',2):
        raise ValueError('RECURSION_BOUNDARY_REACHED')
    if type(request.get('max_operations',100)) is not int or not 1<=request.get('max_operations',100)<=100:
        raise ValueError('BOUNDED_WORKER_OPERATIONS_REQUIRED')
    if type(request.get('observer_seconds',480)) not in (int,float) or not 0<request.get('observer_seconds',480)<=480:
        raise ValueError('BOUNDED_WORKER_OBSERVATION_REQUIRED')
    if len(encoded(request))>128*1024:raise ValueError('WORKER_REQUEST_EXCEEDS_APERTURE')
    for ref in request.get('sources',[]):read_source(ref)
    runtime=request['runtime']
    for key in ('python','executor_binding','evaluator'):_check_bytes(runtime[key])
    if Path(runtime['source_root']).resolve()!=Path(root).resolve():raise ValueError('WORKER_SOURCE_ROOT_CHANGED')


def _check_bytes(binding):
    if file_digest(Path(binding['path']).resolve(strict=True))!=binding['sha256']:
        raise ValueError('STALE_WORKER_EXECUTION_BINDING')


def prepare(request,workspace):
    root=Path(request['runtime']['source_root']).resolve(strict=True)
    workspace=Path(workspace).resolve(strict=True)
    check_request(request,root)
    context=copy.deepcopy(request.get('context',{}))
    context['derive_on_miss']=False
    rows=[row for row in declarations(context,field_root=root) if row['identity']==request['operation']]
    if len(rows)!=1:raise ValueError('BIND_ONE_NATIVE_PIE_OPERATION')
    row=rows[0]
    if row.get('kind','composition') not in {'composition','selector'}:raise ValueError('BIND_EXECUTABLE_REALIZATION')
    # No model service is injected, including into a recursive invocation.
    for component in row.get('components',[]):
        if set(component.get('service_ports',[]))-{'run_root','worker_context'}:
            raise ValueError('WORKER_SERVICE_BINDING_WITHHELD: '+component['identity'])
    context['intake']={'schema_id':row['intake']['identity'],'values':copy.deepcopy(request['values'])}
    face,compiled=compile_intake(request['operation'],context,request.get('scope','PIE_WORKER'),
                                  root=root,storage=workspace/'intake')
    if compiled is None:
        put(workspace/'INTAKE_OBSTRUCTION.json',face)
        raise ValueError('NATIVE_INTAKE_NEEDS_BINDINGS: '+json.dumps(face))
    parts=runtime_contract_packets(compiled,root=root)
    for part in parts:
        for step in part['mechanism']['steps']:
            if set(step.get('service_ports',[]))-{'run_root','worker_context'}:
                raise ValueError('WORKER_SERVICE_BINDING_WITHHELD: '+step['identity'])
    packet,check=construct_composition(compiled['obligation'],compiled['construction'],parts,
                                      root=root,runtime_python=Path(request['runtime']['python']['path']))
    put(workspace/'CONSTRUCTION_CHECK.json',check)
    if packet is None:raise ValueError('NATIVE_CONSTRUCTION_OPEN: '+check.get('verdict','NILL'))
    if contract_residue(packet,root):raise ValueError('CONSTRUCTED_WORKER_CONTRACT_UNBOUND')
    state={'schema':'pie-worker-compiled-program-v0.1','request':request,
           'obligation':compiled['obligation'],'values':compiled['operation_values'],
           'packet':packet,'intake':face,'construction_check':source(workspace/'CONSTRUCTION_CHECK.json')}
    plan=put(workspace/'PROGRAM.json',state)
    execution_request=put(workspace/'EXECUTION_REQUEST.json',request)
    program=('from pathlib import Path\n'
             'from pie_runtime.pie_worker import run_request, read_source\n'
             'from pie_runtime.runtime_contracts import contract_residue\n\n'
             'PROGRAM_SOURCE = '+repr(plan)+'\n'
             'REQUEST_SOURCE = '+repr(execution_request)+'\n\n'
             'def execute(workspace):\n'
             '    model = read_source(PROGRAM_SOURCE)\n'
             '    if contract_residue(model["packet"], Path(model["request"]["runtime"]["source_root"])):\n'
             '        raise ValueError("WORKER_MODEL_CHANGED")\n'
             '    return run_request(REQUEST_SOURCE, workspace)\n')
    return {'port':'PIEWorkerPrepared','plan_source':plan,'step_count':len(packet['mechanism']['steps']),
            'contract_identity':packet['identity'],'program':{'source':program,
            'id':hashlib.sha256(program.encode()).hexdigest()},'model_tokens':0}


def component_input(state,index,workspace):
    if index==0:return copy.deepcopy(state['values'])
    edge=state['packet']['mechanism']['interfaces'][index-1]
    binding=edge.get('runtime_binding') or {}
    if binding.get('target')!='input':raise ValueError('BIND_NATIVE_INTERMEDIATE_INPUT_TRANSPORT')
    previous=json.loads((Path(workspace)/('STEP_%03d.json'%(index-1))).read_text(encoding='utf-8'))
    value=json_pointer(previous['result'],binding.get('pointer',''))
    if not isinstance(value,dict):raise ValueError('INTERMEDIATE_PORT_IS_NOT_A_PACKET')
    return value


def component(plan_source,index,workspace):
    state=read_source(plan_source);root=Path(state['request']['runtime']['source_root'])
    packet=state['packet']
    if contract_residue(packet,root):raise ValueError('NATIVE_PROGRAM_SOURCE_CHANGED')
    steps=packet['mechanism']['steps']
    if type(index) is not int or not 0<=index<len(steps):raise ValueError('NATIVE_COMPONENT_INDEX_OUTSIDE_PROGRAM')
    destination=Path(workspace)/('STEP_%03d.json'%index)
    if destination.exists():return json.loads(destination.read_text(encoding='utf-8'))
    intent=Path(workspace)/('STEP_%03d.intent.json'%index)
    if intent.exists():raise ValueError('UNCERTAIN_NATIVE_EFFECT_NOT_REPEATED')
    payload=component_input(state,index,workspace)
    put(intent,{'step':steps[index],'payload_sha256':content_digest(payload)})
    runtime=copy.deepcopy(state['request']['runtime'])
    worker_context={'runtime':runtime,'allowed_operations':state['request']['allowed_operations'],
        'depth':state['request'].get('depth',0),'max_depth':state['request'].get('max_depth',2),
        'ancestors':state['request'].get('ancestors',[])}
    actual=execute_step(steps[index],payload,root=root,runtime_python=Path(runtime['python']['path']),
                        services={'run_root':Path(workspace)/'native','worker_context':worker_context})
    returned={'port':'PIEWorkerComponent','index':index,'result':actual,
              'implementation':steps[index]['implementation'],'capability_source':steps[index]['capability_source'],
              'model_tokens':0}
    put(destination,returned)
    return returned


def finish(plan_source,workspace):
    state=read_source(plan_source);packet=state['packet'];root=Path(state['request']['runtime']['source_root'])
    actual=[json.loads((Path(workspace)/('STEP_%03d.json'%i)).read_text(encoding='utf-8'))['result']
            for i in range(len(packet['mechanism']['steps']))]
    consequence={'contract_identity':packet['identity'],'actual_results':actual,'executed_step_count':len(actual),
                 'model_tokens':0,'scope':'ACTUAL_NATIVE_PIE_COMPONENT_RETURNS'}
    values={}
    for name,binding in packet.get('readout',{}).items():
        value=json_pointer(consequence,binding['pointer'])
        values[name]=len(value) if binding.get('measure')=='length' else value
    checked=recover(dict(state['obligation'],observed_return=values),[packet],source_root=root,
                     runtime_python=Path(state['request']['runtime']['python']['path']))
    passed=bool(checked.get('requested_goal_observed') and packet['identity'] in checked.get('survivors',[]))
    consequence.update(passed=passed,readout_verdict=checked['verdict'],observed_values=values)
    witness=put(Path(workspace)/'ACTUAL_RETURN.json',consequence)
    consequence['execution_witness']=witness
    binding=bind_constructed_contract(packet,consequence,root=root)
    return {'port':'PIEWorkerFinished','passed':passed,'consequence':consequence,
            'ratio_return':binding,'model_tokens':0}


def run_compiled(plan_source,workspace):
    state=read_source(plan_source)
    for index in range(len(state['packet']['mechanism']['steps'])):component(plan_source,index,workspace)
    return finish(plan_source,workspace)


def worker_recurse(payload,*,root,runtime_python=None,runtime_services=None):
    """The worker is itself an executable native PIE operation."""
    services=runtime_services or {};parent=services['worker_context']
    request=read_source(payload['request_source'])
    if request.get('operation') not in parent['allowed_operations']:
        raise ValueError('CHILD_OPERATION_EXCEEDS_PARENT_GRANT')
    depth=parent['depth']+1
    if depth>parent['max_depth']:raise ValueError('RECURSION_BOUNDARY_REACHED')
    key=content_digest({'operation':request['operation'],'values':request['values']})
    if key in parent['ancestors']:raise ValueError('RECURSIVE_OPERATION_CYCLE_CARRIED')
    child=copy.deepcopy(request)
    child.update(runtime=copy.deepcopy(parent['runtime']),depth=depth,max_depth=parent['max_depth'],
        ancestors=[*parent['ancestors'],key],allowed_operations=[x for x in request['allowed_operations']
                                                          if x in parent['allowed_operations']])
    directory=Path(services['run_root']).parent/('recursive_'+key[:20]);directory.mkdir(parents=True,exist_ok=True)
    child_source=put(directory/'REQUEST.json',child)
    result=run_request(child_source,directory)
    return {'port':'PIEWorkerResult','worker_processed':True,'worker_passed':result.get('passed') is True,
            'child_return':result,'depth':depth,'model_tokens':0}


@contextmanager
def workspace_owner(workspace):
    handle=(Path(workspace)/'worker.owner').open('a+b')
    try:
        if os.name=='nt':
            import msvcrt
            handle.seek(0)
            if not handle.read(1):handle.write(b'0');handle.flush()
            handle.seek(0);msvcrt.locking(handle.fileno(),msvcrt.LK_NBLCK,1)
        else:
            import fcntl
            fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
        yield
    finally:handle.close()


def run_request(request_source,workspace):
    with workspace_owner(workspace):
        return _run_request(request_source,workspace)


def _run_request(request_source,workspace):
    from .thought_gremlin.coding import CodingController
    request=read_source(request_source);runtime=request['runtime'];root=Path(runtime['source_root']).resolve()
    workspace=Path(workspace).resolve(strict=True);check_request(request,root)
    model_paths=[Path(__file__),Path(__file__).with_name('thought_gremlin')/'pie_domain.py',
                 Path(__file__).with_name('thought_gremlin')/'coding.py',
                 *[Path(__file__).with_name(name+'.py') for name in
                   ('modular_operations','obligation_intake','forcing_map','runtime_contracts')]]
    final=workspace/'RESULT.json'
    if final.exists():
        result=json.loads(final.read_text(encoding='utf-8'))
        if result['request_source']!=request_source:raise ValueError('CACHED_WORKER_REQUEST_DIFFERS')
        if not result.get('worker_implementation'):raise ValueError('LEGACY_WORKER_RETURN_NEEDS_BINDINGS')
        for binding in result['worker_implementation']:_check_bytes(binding)
        state=read_source(result['solution']['plan_source'])
        if contract_residue(state['packet'],root):raise ValueError('CACHED_NATIVE_WORKER_SOURCE_CHANGED')
        actual=result['solution']['native_return']['consequence']['execution_witness']
        if read_source(actual).get('passed') is not True:raise ValueError('CACHED_WORKER_RETURN_NOT_PASSED')
        artifact=workspace/result['solution']['path']
        if file_digest(artifact)!=result['solution']['id']:raise ValueError('CACHED_WORKER_PROGRAM_CHANGED')
        return result
    controller=CodingController(workspace/'controller',root)
    try:
        intent=workspace/'TASK.json'
        if intent.exists():
            saved=json.loads(intent.read_text(encoding='utf-8'))
            if saved['request_source']!=request_source:raise ValueError('WORKER_REQUEST_CHANGED')
            task_id=saved['task_id']
        else:
            grant={'grant_id':request['grant_id'],'execution_authorized':True,'epoch':request.get('epoch','PIE_WORKER'),
                'domain':'pie_mechanism_program_v0_1','directory':str(workspace),'request_source':request_source,
                'python':runtime['python'],'executor_binding':runtime['executor_binding'],
                'evaluator':runtime['evaluator'],'model_sources':[source(p) for p in model_paths],
                'max_operations':request.get('max_operations',100),'timeout_ms':60000}
            task_id=controller.start(grant)
            put(intent,{'task_id':task_id,'request_source':request_source})
        task=controller.data['tasks'][task_id]
        deadline=time.monotonic()+request.get('observer_seconds',480)
        while task['status']=='running' and time.monotonic()<deadline:
            controller.step([0.0]*8)
            time.sleep(.05)
        if task['status']!='completed':
            return {'status':task['status'],'fault':task.get('fault'),'passed':False,'task_id':task_id,
                    'pending_preserved':task.get('pending'),'model_tokens':0}
        result={'schema':'pie-worker-return-v0.1','status':'EXECUTED','passed':True,'task_id':task_id,
                'worker':'CodingController','request_source':request_source,'solution':task['solution'],
                'operations':task['operations'],'returns':controller.data['returns'],'journal':controller.head(),
                'worker_implementation':[source(p) for p in model_paths],
                'model_tokens':0,'canonical_source_promoted':False}
        put(workspace/'RESULT.json',result)
        return result
    finally:controller.close()
