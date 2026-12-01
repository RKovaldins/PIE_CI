"""Exercise discovery and checked execution through a fresh installed MCP client."""
import argparse
import asyncio
from datetime import timedelta
import hashlib
import json
import os
from pathlib import Path
import sys

def save(path,value):
    path.write_text(json.dumps(value,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')

def decode(result):
    if result.structuredContent:return result.structuredContent
    text='\n'.join(c.text for c in result.content if c.type=='text')
    try:return json.loads(text)
    except ValueError:raise RuntimeError(text[:2500])

def find(value,key):
    if isinstance(value,dict):
        if key in value:return value
        for child in value.values():
            result=find(child,key)
            if result is not None:return result
    if isinstance(value,list):
        for child in value:
            result=find(child,key)
            if result is not None:return result

def reference(path):
    return {'path':str(path.resolve()),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}

async def main(args):
    from mcp import ClientSession,StdioServerParameters
    from mcp.client.stdio import stdio_client
    plugin=args.plugin.resolve();work=args.work.resolve();work.mkdir(parents=True,exist_ok=True)
    config=json.loads((plugin/'.mcp.json').read_text(encoding='utf-8'))['mcpServers']['pie-host-runtime']
    env={**os.environ,**config.get('env',{}),'PYTHONDONTWRITEBYTECODE':'1','PYTHONUTF8':'1'}
    command=config['command'];argv=config['args']
    if args.tunnel_launcher:command=sys.executable;argv=['-u',str(args.tunnel_launcher.resolve())]
    params=StdioServerParameters(command=command,args=argv,env=env,cwd=str(plugin))
    async with stdio_client(params) as (reader,writer):
      async with ClientSession(reader,writer,read_timeout_seconds=timedelta(seconds=180)) as session:
        await session.initialize()
        async def call(name,arguments,label):
            value=decode(await session.call_tool(name,arguments));save(work/(label+'.json'),value);return value
        status=await call('pie_status',{},'STATUS');assert status['state']=='READY'
        identity='tools.run_cross_lane_hessian_upgrade_v0_1::REBIND'
        desc=await call('pie_tools',{'action':'describe','identity':identity,'offset':0,'limit':12},'DESCRIPTION')
        form=desc['rebinding_contract']
        while 'global:SECTOR_MAP' not in form['ports']:
            offset=form['port_page']['next_offset'];assert offset is not None
            desc=await call('pie_tools',{'action':'describe','identity':identity,'offset':offset,'limit':12},'DESCRIPTION_'+str(offset))
            form=desc['rebinding_contract']
        assert desc['rebinding_input_schema']
        full=await call('pie_tools',{'action':'describe','identity':'CrossLaneRecoverableHessian'},'FULL_CHAIN_FORM')
        assert full['rebinding_contract']['required_stages']==['freeze','transport','comparator','hessian']
        sources={}
        examples=full['rebinding_contract']['lane_examples']
        for side,example in zip(('left','right'),examples):
            p=Path(example['path'])
            if not p.is_absolute():p=plugin/'runtime/PIE_v1.0'/p
            obj=json.loads(p.read_text(encoding='utf-8'));obj['lane']='fresh_MCP_'+side
            out=work/(side+'.json');save(out,obj);sources[side]=reference(out)
        assert set(sources)=={'left','right'}
        requests=[('REBIND',identity,{'arguments':{'entrypoint':'sector_indices','parameters':{'basis':['fresh-axis']}},
            'bindings':{'modules':[{'source':form['source'],'values':{'global:SECTOR_MAP':{'value':{'fresh-sector':['fresh-axis']}}}}]}}),
            ('FULL_CHAIN','CrossLaneRecoverableHessian',{'lane_sources':sources,'parameters':{'hessian':{'STEP':{'value':0.02}}}})]
        actuals=[]
        for label,question,values in requests:
            reply=await call('pie_execute_contract',{'question':question,'scope':'all_tool_rebinding_live_'+label.lower(),
                'context':{'execution_authorized':True,'intake':{'values':values}}},label+'_REPLY')
            actual=find(reply,'actual_results')
            if actual is None:
                witness=find(reply,'execution_witness')
                assert witness,reply
                ref=witness['execution_witness'];path=Path(ref['path'])
                assert hashlib.sha256(path.read_bytes()).hexdigest()==ref['sha256']
                actual=find(json.loads(path.read_text(encoding='utf-8')),'actual_results')
            assert actual and actual['passed'],reply
            save(work/(label+'_ACTUAL.json'),actual);actuals.append(actual)
        assert actuals[0]['actual_results'][0]['output']=={'fresh-sector':[0]}
        hessian=actuals[1]['actual_results'][-1]
        assert actuals[1]['executed_step_count']==4
        assert [r['stage'] for r in hessian['stage_receipts']]==['freeze','transport','comparator','hessian']
        assert hessian['cross_lane_hessian_built']
        result={'schema':'pie-tool-rebinding-live-witness-v0.1','verdict':'PASS','backend_state':status['state'],
            'gateway':'TUNNEL_MCP_LAUNCHER' if args.tunnel_launcher else 'INSTALLED_NATIVE_MCP',
            'backend_bindings':status.get('path_bindings'),'rebinding_output':actuals[0]['actual_results'][0]['output'],
            'collision_steps':actuals[1]['executed_step_count'],'collision_stages':[r['stage'] for r in hessian['stage_receipts']],
            'binding_mode':hessian['binding_mode'],'hessian_verdict':hessian['hessian']['verdict'],
            'scope':hessian['scope'],'agent_or_model_worker_invoked':False}
        save(work/'WITNESS.json',result);print(json.dumps(result))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--plugin',type=Path,required=True)
    parser.add_argument('--work',type=Path,required=True);parser.add_argument('--tunnel-launcher',type=Path)
    asyncio.run(main(parser.parse_args()))
