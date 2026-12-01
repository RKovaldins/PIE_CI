"""Explicit finite reference decisions; expanded faces are not model decodes."""
import json

SCHEMA = 'pie-admitted-construction-reference-v0.1'


def reference_language(cell, role):
    if cell.payload.get('construction_reference_language') != SCHEMA:
        return None
    if cell.kind != 'PIE_DERIVATION_CONTINUATION' or cell.model_dimension != 2 or cell.world_discriminable_keys:
        raise ValueError('compact construction references require a two-role, non-world continuation')
    sources=cell.payload.get('admitted_construction_sources')
    edges=cell.payload.get('structural_context',{}).get('witnessed_edges',[])
    if not isinstance(sources,list) or not 1<=len(sources)<=16:
        raise ValueError('bind one to sixteen explicit construction coordinates')
    targets=[s['path'] for s in sources]
    if len(set(targets))!=len(targets) or any(not isinstance(t,str) or len(t)>128 for t in targets):
        raise ValueError('construction coordinates must be distinct and compact')
    if any(not any(e.get('relation')=='EXPLICIT_REFERENCE' and e.get('source_ref')=='CURRENT_ARTIFACT' and e.get('target_path')==t for e in edges) for t in targets):
        raise ValueError('construction coordinate lacks its witnessed reference')
    if role=='Q_sys':
        choices=[{'constraint':'preserve'},{'withhold':True}]
        instruction='Choose preserve for the declared witnessed-reference constraints, or withhold. This is an advisory reference decision, not an execution or truth claim.'
    elif role=='Q_dom':
        choices=[{'source':i} for i in range(len(targets))]+[{'withhold':True}]
        instruction='Choose one admitted source index to propose, or withhold. The deterministic constructor checks the source; selection does not execute it.'
    else:
        raise ValueError('unsupported construction reference role')
    responses=[json.dumps(v,separators=(',',':')) for v in choices]
    messages=[{'role':'system','content':instruction+' Return exactly one JSON response from the declared language. Do not emit a full guard face.'},
        {'role':'user','content':json.dumps({'schema':SCHEMA,'role':role,'cell_id':cell.cell_id,
            'admitted_sources':sources,'witnessed_edges':edges,'responses':choices},sort_keys=True)}]
    return {'responses':responses,'choices':choices,'targets':targets,'messages':messages}


def expand_reference(value, cell, role, language):
    if json.dumps(value,separators=(',',':')) not in language['responses']:
        raise ValueError('decode escaped declared construction reference language')
    withheld=value=={'withhold':True}
    residue=['rho_'+role.lower()+'_withheld_construction'] if withheld else []
    if role=='Q_sys':
        proposal={'kind':'SYSTEM_CONSTRAINT','constraint':'WITHHOLD' if withheld else 'PRESERVE_WITNESSED_EDGES'}
    elif withheld:
        proposal={'kind':'YIELD','reason':'WITHHELD_CONSTRUCTION_REFERENCE'}
    else:
        target=language['targets'][value['source']]
        proposal={'kind':'OBSERVE','continuation':{'source_ref':'CURRENT_ARTIFACT','target_path':target}}
    return {'guard_role':role,'cell_id':cell.cell_id,'gauge':'g_W',
        'hypothesis':[1.0,0.0] if role=='Q_sys' else [0.0,1.0],
        'proposal':proposal,'predicted_world':{},'internal_face':value,'emitted_face':value,
        'claimed_evidence':[],'intrinsic_interest':0.0,'residue':residue}
