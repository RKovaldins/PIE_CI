"""Source-bound research discovery: abstraction, inverse requirements and law trials.

The working view is a design choice, not a theorem this workflow must prove.
Only explicit formal/common faces enter the checker. No predicates from prose.
"""
from __future__ import annotations
import copy
import importlib.util
import itertools
import json
from pathlib import Path
import sys
import time

from .runtime_contracts import file_digest, json_pointer, source_current, expression_valid
from .forcing_map import recover

DATA = Path(__file__).resolve().parents[1]/'spec/research_discovery'
SCOPE = 'SOURCE_BOUND_RESEARCH_CANDIDATE_NOT_TRUTH_OR_PHYSICAL_CERTIFICATION'


def _normalize(value, base):
    if isinstance(value,list): return [_normalize(v,base) for v in value]
    if not isinstance(value,dict): return value
    result={k:_normalize(v,base) for k,v in value.items()}
    if isinstance(result.get('path'),str) and result['path'].startswith('./'):
        p=(base/result['path'][2:]).resolve()
        if not p.is_relative_to(base.resolve()): raise ValueError('source escapes case directory')
        result['path']=str(p)
    return result


def _read(binding,root):
    if not isinstance(binding,dict) or not source_current(binding,root):
        raise ValueError('BIND_CURRENT_SOURCE: missing or stale discovery source')
    path=Path(binding['path']);path=path if path.is_absolute() else Path(root)/path
    if path.stat().st_size>2_000_000: raise ValueError('discovery source exceeds bounded aperture')
    data=json.loads(path.read_text(encoding='utf-8'),parse_constant=lambda x: (_ for _ in ()).throw(ValueError('nonfinite JSON')))
    return _normalize(json_pointer(data,binding.get('pointer','')),path.parent)


def _fresh(payload,root):
    # Every stage rebinds the original case and members; do not trust a prior flag.
    case=_read(payload['case_source'],root)
    request=_read(case['request_source'],root)
    owners=[_read(b,root) for b in case['owner_sources']]
    if payload.get('case')!=case or payload.get('request')!=request or payload.get('owners')!=owners:
        raise ValueError('SOURCE_PAYLOAD_MISMATCH: staged input differs from bound sources')
    return case


def discovery_examples(payload,*,root,runtime_python=None):
    p=DATA/'k_phys_case.json'
    return {'port':'ResearchDiscoveryExamples','examples_recovered':True,
        'cases':[{'identity':'k_phys_em_gravity','case_source':{'path':str(p),'sha256':file_digest(p)},
            'meaning':'Reexecute the packaged K_phys construction, then recover and discriminate its admission-rule candidates.'}],
        'case_form':{'schema':'pie-research-discovery-case-v0.1',
            'required':['request_source','owner_sources','decision_face'],
            'decision_face':{'required':['decision_variable','terms'],
                'terms':'1-6 {id,expression} terms; each owner must use a single-step decision equation for inverse subset recovery.'},
            'authority_source':'optional bound pile with resident IDs for declared update attachments',
            'observation_adapter':'optional bundled_k_phys; only the byte-identical packaged case can select this fixed adapter'},
        'scope':SCOPE}


def _observations(case,case_binding,root):
    adapter=case.get('observation_adapter')
    if adapter is None: return None
    if adapter!='bundled_k_phys' or case_binding['sha256']!=file_digest(DATA/'k_phys_case.json'):
        raise ValueError('BIND_DECLARED_OBSERVATION_ADAPTER: arbitrary source execution is not admitted')
    seed=_read(case['observation_inputs'],root)
    producer=case['observation_producer']
    if not source_current(producer,root) or producer['sha256']!=file_digest(DATA/'k_phys_producer.py'):
        raise ValueError('BIND_CURRENT_OBSERVATION_PRODUCER')
    spec=importlib.util.spec_from_file_location('_pie_packaged_kphys',DATA/'k_phys_producer.py')
    module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
    baseline=module.construct(seed)
    actual=[]
    for item in module.transformations(seed):
        built=module.construct(item['input']);tested=module.evaluate(baseline,built)
        groups={}
        for term,checks in case['observation_groups'].items():
            reads=[tested['checks'][key] for key in checks]
            groups[term]=False if False in reads else None if None in reads else True
        actual.append({'identity':item['identity'],'groups':groups,'actual_checks':tested['checks'],
            'consequences':tested['consequences'],'producer_verdict':tested['status']})
    return {'producer':producer,'inputs':case['observation_inputs'],'actual_constructions':actual,
        'baseline_mismatch':baseline['log_residual'],
        'authority':'ACTUAL_REEXECUTED_PACKAGED_CONSTRUCTION_NOT_INDEPENDENT_PHYSICAL_WITNESS'}


def recover_discovery_input(payload,*,root,runtime_python=None):
    case=_read(payload['case_source'],root)
    if case.get('schema')!='pie-research-discovery-case-v0.1': raise ValueError('unsupported discovery case schema')
    owners=case.get('owner_sources') or []
    if not 1<=len(owners)<=8: raise ValueError('bind 1-8 owner candidates')
    request=_read(case['request_source'],root)
    face=case.get('decision_face') or {};terms=face.get('terms') or []
    if not 1<=len(terms)<=6 or len({t['id'] for t in terms})!=len(terms):
        raise ValueError('bind 1-6 distinct decision terms')
    if face.get('decision_variable') not in request['variables'] or request['variables'][face['decision_variable']]!='Bool':
        raise ValueError('bind a declared Boolean decision variable')
    for term in terms:
        if not expression_valid(term['expression'],request['variables']): raise ValueError('unsupported decision term')
    packets=[_read(b,root) for b in owners]
    if len({p['identity'] for p in packets})!=len(packets): raise ValueError('owner identities must be distinct')
    if case.get('authority_source'):
        authority=_read(case['authority_source'],root)
        ids={r['id'] for r in authority['residents']}
        if any(not set(v)<=ids for v in case.get('term_residents',{}).values()):
            raise ValueError('invented resident attachment')
    return {'port':'ResearchInput','research_input_recovered':True,'case_source':payload['case_source'],
        'case':case,'request':request,'owners':packets,
        'observations':_observations(case,payload['case_source'],root),'scope':SCOPE}


def abstract_research_owner(payload,*,root,runtime_python=None):
    _fresh(payload,root)
    compared=recover(dict(payload['request'],recover_minimal_bases=False),payload['owners'],
                     source_root=Path(root),runtime_python=runtime_python)
    liveness=[]
    decision=payload['case']['decision_face']['decision_variable']
    for owner in payload['owners']:
        if owner['identity'] not in compared.get('survivors',[]):continue
        # A source-attributed constructive trial, not an observed fact: require
        # some admitted state under this same domain and mechanism. Otherwise
        # "reject everything" would satisfy implication-shaped goals vacuously.
        positive=dict(payload['request'],field=[*(payload['request'].get('field') or []),
            {'expression':{'op':'eq','args':[{'var':decision},True]},
             'role':'CONSTRUCTED_POSITIVE_TRIAL','source':payload['case_source']}])
        observed=_compare_variant(positive,owner,root,runtime_python)
        if owner['identity'] in observed.get('survivors',[]):status='INHABITED'
        elif observed.get('verdict') in {'UNKNOWN','SOLVER_UNAVAILABLE','UNSUPPORTED_TYPED_DEMAND','MISSING_TRACE_OR_INTERFACE'}:status='UNRESOLVED'
        else:status='EMPTY_ADMISSIBLE_DOMAIN'
        liveness.append({'owner':owner['identity'],'status':status,'trial':'Require decision=True; original evidence and mechanism retained.','readout':observed})
    return dict(payload,port='ResearchOwnerCandidates',owner_recovery_processed=True,
                owner_recovery=compared,admission_liveness=liveness)


def _rule(variable,terms):
    return {'op':'eq','args':[{'var':variable},{'op':'and','args':[t['expression'] for t in terms]}]}


def _derived(owner,binding,variable,terms,tag):
    if len(owner['mechanism']['steps'])!=1 or owner['mechanism'].get('interfaces'):
        raise ValueError('BIND_SINGLE_STEP_DECISION_FACE: multi-step inversion remains a separate face')
    result=copy.deepcopy(owner);result['identity']=owner['identity']+'::'+tag
    rule=_rule(variable,terms)
    result['transition']=rule;result['mechanism']['steps'][0]['transition']=rule
    result['parents'].append(binding);result['dependencies'].append(binding)
    result['trace']['construction']+='; source-bound decision-term variation '+tag
    return result


def _compare_variant(request,variant,root,runtime_python):
    # Coverage applies only to this explicit test fiber, not all possible owners.
    req=dict(request,alternative_ids=[variant['identity']],recover_minimal_bases=False)
    return recover(req,[variant],source_root=Path(root),runtime_python=runtime_python)


def invert_research_owner(payload,*,root,runtime_python=None):
    case=_fresh(payload,root)
    terms=case['decision_face']['terms'];var=case['decision_face']['decision_variable']
    recovered=payload['owner_recovery'];survivors=set(recovered.get('survivors') or [])
    survivors.intersection_update(r['owner'] for r in payload['admission_liveness'] if r['status']=='INHABITED')
    inversions=[];queries=0;deadline=time.monotonic()+15
    for owner,binding in zip(payload['owners'],case['owner_sources']):
        if owner['identity'] not in survivors: continue
        if owner['transition']!=_rule(var,terms):
            inversions.append({'owner':owner['identity'],'status':'NEEDS_BINDINGS',
                'required_relation':'BIND_OWNER_TO_DECLARED_DECISION_TERMS'});continue
        bases=[];trials=[]
        try:
            for size in range(len(terms)+1):
                for indices in itertools.combinations(range(len(terms)),size):
                    if any(set(b)<=set(indices) for b in bases): continue
                    if queries>=64 or time.monotonic()>deadline:
                        raise ValueError('BASIS_SEARCH_BUDGET: partial search; no minimality claim')
                    variant=_derived(owner,binding,var,[terms[i] for i in indices],
                                     'basis_'+('_'.join(map(str,indices)) or 'empty'))
                    result=_compare_variant(payload['request'],variant,root,runtime_python)
                    queries+=1
                    if result.get('verdict') in {'UNKNOWN','SOLVER_UNAVAILABLE','UNSUPPORTED_TYPED_DEMAND','MISSING_TRACE_OR_INTERFACE','UNENCODED_OR_UNBOUND_DEMAND'}:
                        raise ValueError('BASIS_SEARCH_UNRESOLVED: '+result['verdict'])
                    valid=variant['identity'] in result.get('survivors',[])
                    trials.append({'term_indices':list(indices),'survives':valid,'readout':result})
                    if valid: bases.append(list(indices))
            inversions.append({'owner':owner['identity'],'status':'RECOVERED',
                'positive_admissible_domain':{'op':'and','args':[t['expression'] for t in terms]},
                'minimal_sufficient_term_bases':[[terms[i]['id'] for i in b] for b in bases],
                'trials':trials,'owner_source':binding,
                'temporal_face':{'status':'NOT_SUPPLIED','required_relation':'BIND_MATCHED_FAMILY_BRIDGE_AND_CAUSAL_HISTORY'}})
        except ValueError as error:
            inversions.append({'owner':owner['identity'],'status':'NEEDS_BINDINGS','diagnosis':str(error)})
    return dict(payload,port='InvertedResearchCandidates',inverse_requirements_processed=True,
                inversions=inversions)


def discriminate_research_owner(payload,*,root,runtime_python=None):
    case=_fresh(payload,root);terms=case['decision_face']['terms'];var=case['decision_face']['decision_variable']
    byid={o['identity']:(o,b) for o,b in zip(payload['owners'],case['owner_sources'])}
    breaks=[];controls=[];demands=[]
    for inv in payload['inversions']:
        if inv['status']!='RECOVERED': continue
        owner,binding=byid[inv['owner']]
        for i,term in enumerate(terms):
            variant=_derived(owner,binding,var,[t for j,t in enumerate(terms) if j!=i],'delete_'+term['id'])
            compared=_compare_variant(payload['request'],variant,root,runtime_python)
            exclusions=compared.get('excluded') or []
            discriminating=bool(exclusions) and all(e['reason'] not in {'MISSING_INTERFACE','UNKNOWN','MISSING_TRACE'} for e in exclusions)
            item={'owner':owner['identity'],'deleted_term':term['id'],'discriminating':discriminating,'readout':compared}
            breaks.append(item)
            if discriminating:
                demands.append({'relation':'PRESERVE_OR_CONSTRUCT_REQUIRED_FACE','term':term['id'],
                    'members':case.get('term_residents',{}).get(term['id'],[]),
                    'counterexamples':exclusions,'automatic_execution_authorized':False})
        control=_derived(owner,binding,var,list(reversed(terms)),'reorder_control')
        observed=_compare_variant(payload['request'],control,root,runtime_python)
        controls.append({'owner':owner['identity'],'preserved':control['identity'] in observed.get('survivors',[]),'readout':observed})
    recovery=payload['owner_recovery']
    live={r['owner'] for r in payload['admission_liveness'] if r['status']=='INHABITED'}
    classes=[sorted(set(c)&live) for c in recovery.get('survivor_classes') or [] if set(c)&live]
    residue=list(case.get('carried_residue') or [])+list(recovery.get('residue') or [])
    if any(r['status']=='UNRESOLVED' for r in payload['admission_liveness']): verdict='OWNER_RECOVERED_NOT_SEATED'
    elif len(classes)>1: verdict='OWNER_SET_MULTIVALUED'
    elif not classes: verdict='NO_ADMISSIBLE_CONSTRUCTION' if recovery.get('survivors') else 'OWNER_NOT_RECOVERED'
    elif any(i['status']!='RECOVERED' for i in payload['inversions']): verdict='OWNER_RECOVERED_NOT_SEATED'
    elif not any(b['discriminating'] for b in breaks): verdict='BREAK_NOT_DISCRIMINATING'
    elif not controls or not all(c['preserved'] for c in controls): verdict='CONTROL_NOT_PRESERVED'
    elif recovery['verdict'] not in {'FORCED_WITHIN_DECLARED_FIBER','APPLICABLE_FAMILY'}: verdict='OWNER_RECOVERED_NOT_SEATED'
    else: verdict='DISCOVERY_CANDIDATE_SEATED'
    observations=payload.get('observations')
    if observations:
        # Actual domain responses are retained separately from symbolic entailment.
        # Unknown observation entries remain unknown, never filled with True.
        for obs in observations['actual_constructions']:
            values=list(obs['groups'].values())
            obs['joint_admission']=False if False in values else None if None in values else True
    return {'port':'ResearchDiscoveryResult','research_processed':True,'status':verdict,
        'case_source':payload['case_source'],'owner_recovery':recovery,
        'admission_liveness':payload['admission_liveness'],'admissible_owner_classes':classes,
        'inversions':payload['inversions'],'breaks':breaks,'preserved_controls':controls,
        'actual_observations':observations,'update_demands':demands,'residue':residue,
        'scope':SCOPE,'physical_agreement_certified':False,
        'semantic_adequacy':'Explicitly supplied common face; no predicates or universal owner inferred from prose.',
        'next_construction':{'requirements':demands,'preserve_parent':True,'execution_authorized':False}}


def operation_rows(root):
    root=Path(root)
    paths=[root/'PIE_v2.0/Fin/pie_runtime/research_discovery.py',
        root/'PIE_v2.0/Fin/pie_runtime/forcing_map.py',
        root/'PIE_v2.0/architecture/RESEARCH_DISCOVERY_v0_1.md',
        *sorted((root/'PIE_v2.0/Fin/spec/research_discovery').glob('*'))]
    ancestry=[{'path':p.relative_to(root).as_posix(),'sha256':file_digest(p)} for p in paths if p.is_file()]
    flag=lambda name:{'op':'eq','args':[{'var':name},True]}
    start={'op':'eq','args':[{'var':'inputs'},1]}
    def row(identity,fields,steps,description):
        return {'identity':identity,'aliases':[identity],'ancestry':ancestry,
            'intake':{'schema':'pie-obligation-intake-schema-v0.1','identity':'pie.intake.'+identity.lower(),
                'description':description,'domain':'source_bound_research_discovery','gauge':'declared_common_face',
                'invariant':'Source, construction, comparison, inverse requirement and certification remain distinct.',
                'fields':fields,'variables':{'inputs':'Int',**{s[3]:'Bool' for s in steps}},'formal':[start],'goal':flag(steps[-1][3])},
            'components':[{'identity':identity+'.'+s,'description':s,
                'implementation':'PIE_v2.0/Fin/pie_runtime/research_discovery.py','symbol':s,
                'input_port':incoming,'output_port':outgoing,'precondition':start if i==0 else flag(steps[i-1][3]),
                'transition':flag(observed),'consequence':flag(observed)} for i,(s,incoming,outgoing,observed) in enumerate(steps)],
            'interfaces':[{'output_port':steps[i][2],'input_port':steps[i+1][1],
                'relation':flag(steps[i][3]),'runtime_binding':{'pointer':'','target':'input'}} for i in range(len(steps)-1)],
            'readout':{steps[-1][3]:{'pointer':'/actual_results/'+str(len(steps)-1)+'/'+steps[-1][3]}}}
    return [row('ResearchDiscoveryExamples',{},[('discovery_examples','DiscoveryExampleRequest','ResearchDiscoveryExamples','examples_recovered')],
            'Discover the packaged EM-gravity/K_phys construction case and full source-bound discovery form; no claim of global identity.'),
        row('ResearchDiscovery',{'case_source':{'type':'object','source_bound':True,'source_closure':'BOUND_OBJECT_ONLY',
            'required':['path','sha256'],'properties':{'path':{'type':'string'},'sha256':{'type':'string'},'pointer':{'type':'string'}}}},
            [('recover_discovery_input','ResearchRequest','ResearchInput','research_input_recovered'),
             ('abstract_research_owner','ResearchInput','ResearchOwnerCandidates','owner_recovery_processed'),
             ('invert_research_owner','ResearchOwnerCandidates','InvertedResearchCandidates','inverse_requirements_processed'),
             ('discriminate_research_owner','InvertedResearchCandidates','ResearchDiscoveryResult','research_processed')],
            'Execute abstraction -> inverse sufficient requirements -> declared deletion/control law trials -> discovery receipt and next construction demands. Supply source-bound ForcingRequest, owner contracts and 1-6 decision terms; never predicates inferred from prose. Packaged K_phys case reexecutes actual constructions. research_processed means a scoped result returned, not scientific certification or universal discovery.')]
