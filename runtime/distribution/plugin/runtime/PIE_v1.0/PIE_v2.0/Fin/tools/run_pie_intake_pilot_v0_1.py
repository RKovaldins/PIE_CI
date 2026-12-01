"""Fresh MCP front-door witness: forms -> compilation -> real tool -> return.

No context.obligation, precondition, goal or runtime contract is supplied by
this caller. Uses the existing pilot's MCP wire client from an unrelated cwd.
"""
import argparse
import json
import os
from pathlib import Path
import tempfile
import run_pie_forcing_pilot_v0_1 as wire

EVIDENCE=Path(__file__).resolve().parents[2]/'piles/same_same_coordinate_grid_v0_1/evidence/intake_transport_v0_1'

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin-root',type=Path,required=True)
    parser.add_argument('--phase',choices=['cold','recover'],default='cold')
    args=parser.parse_args(); wire.PLUGIN=args.plugin_root.resolve()
    EVIDENCE.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as cwd:
        wire.WORKSPACE=Path(cwd)
        os.environ['PIE_HOST_XI_ROOT']=str(Path(cwd)/'xi')
        os.environ['PLUGIN_ROOT']=str(wire.PLUGIN)
        client=wire.Client()
        try:
            names={row['name'] for row in client.rpc('tools/list',{})['tools']}
            assert {'pie_prepare_request','pie_derive_gap','pie_execute_contract'} <= names
            question='Refresh this explicitly bound ancestry source and retain unaffected history.'
            context_path=EVIDENCE/'filled-intake.json'
            if args.phase=='cold':
                form=client.call('pie_prepare_request',{'question':question,'scope':'intake_frontdoor_demo'})
                assert form['intake']['status']=='NEEDS_BINDINGS',form
                schema=next(row for row in form['intake']['form']['schemas'] if row['domain']=='repository_ancestry')
                target=EVIDENCE/'interface.json'; wire.save(target,{'version':1,'kind':'bounded pilot interface'})
                context={'intake':{'schema_id':schema['identity'],'values':{'changed_artifacts':[str(target)],
                    'ancestry_bindings':[{'child':wire.ref(target),'parents':[wire.ref(Path(__file__))]}]}},'execution_authorized':True}
                prepared=client.call('pie_prepare_request',{'question':question,'scope':'intake_frontdoor_demo','context':context})
                assert prepared['intake']['status']=='COMPILED',prepared
                assert prepared['next_action']['tool']=='pie_route_task'
                wire.save(EVIDENCE/'preparation.json',prepared)
            else:
                context=json.loads(context_path.read_text(encoding='utf-8'))
            assert not any(key in context for key in ('obligation','runtime_contracts'))
            request={'question':question,'scope':'intake_frontdoor_demo','context':context}
            route=client.call('pie_route_task',request)
            assert route['intake']['status']=='COMPILED',route
            assert route['next_action']['tool']=='pie_execute_contract',route
            if args.phase=='recover':
                assert route['carried_residue']['lemma_cache_verdict']=='FORCING_CACHE_HIT',route
                wire.save(EVIDENCE/'restart-recovery.json',route)
                print(json.dumps({'phase':'restart','cache':'FORCING_CACHE_HIT','intake':route['intake']['status'],'caller_obligation_supplied':False}))
                return
            wire.save(EVIDENCE/'cold-route.json',route)
            execution=client.call(route['next_action']['tool'],route['next_action']['arguments'])
            actual=execution['routed_action']['actual_consequence']
            assert actual and actual['passed'],execution
            assert actual['observed_values']['affected']>0,execution
            hook=client.call('pie_hook_dispatch',{'event':'UserPromptSubmit','session_id':'intake-pilot','prompt':question})
            assert hook['hookSpecificOutput']['hookEventName']=='UserPromptSubmit'
            returned=client.rpc('tools/call',{'name':'pie_hook_dispatch','arguments':{
                'event':'PostToolUse','session_id':'intake-pilot','tool_name':'pie_execute_contract','tool_response':execution}})
            bare=json.loads(returned['content'][0]['text'])
            assert bare['hookSpecificOutput']['hookEventName']=='PostToolUse'
            action=json.loads(bare['hookSpecificOutput']['additionalContext'].split('Next: ',1)[1].rstrip('.'))
            assert action['tool']=='pie_return_result',action
            assert client.call(action['tool'],action['arguments'])=='CLOSE_CURRENT'
            wire.save(EVIDENCE/'execution-and-return.json',{'execution':execution,'returned_action':action,'return':'CLOSE_CURRENT'})
            warm=client.call('pie_route_task',request)
            assert warm['carried_residue']['lemma_cache_verdict']=='FORCING_CACHE_HIT',warm
            wire.save(EVIDENCE/'warm-route.json',warm)
            wire.save(target,{'version':2,'kind':'bounded pilot interface','change':'new current bytes'})
            context['intake']['values']['ancestry_bindings'][0]['child']=wire.ref(target)
            changed=client.call('pie_route_task',request)
            assert changed['carried_residue']['lemma_cache_verdict']!='FORCING_CACHE_HIT',changed
            wire.save(EVIDENCE/'changed-interface.json',changed)
            renewed=client.call(changed['next_action']['tool'],changed['next_action']['arguments'])
            consequence=renewed['routed_action']['actual_consequence']; assert consequence['passed'],renewed
            outcome=client.call('pie_return_result',{'active_cell_identity':renewed['current_scope']['active_cell_identity'],
                'files_changed':[],'result':consequence,'unexpected_residue':[]})
            assert outcome=='CLOSE_CURRENT',outcome
            wire.save(context_path,context)
            print(json.dumps({'phase':'cold/warm/changed','intake':'COMPILED','caller_obligation_supplied':False,
                'actual_executor':'PIEDerivationAtlas.refresh_changed','actual_passed':actual['passed'],
                'return':'CLOSE_CURRENT','warm':'FORCING_CACHE_HIT','changed':changed['carried_residue']['lemma_cache_verdict'],
                'evidence':str(EVIDENCE)}))
        finally: client.close()

if __name__=='__main__': main()
