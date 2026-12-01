"""Source-bound finite producer recovery through existing discovery/checking."""
import copy
import itertools
from pathlib import Path

from .calibration import _read
from .construction_preparation import _write
from .forcing_map import recover
from .readout_transport import load_case,number,scalar,polynomial,matrix,sp
from .response_producer import construct_case
from .response_geometry import geometry_case
from .research_discovery import (recover_discovery_input,abstract_research_owner,
    invert_research_owner,discriminate_research_owner)
from .runtime_contracts import content_digest,file_digest

DATA=Path(__file__).resolve().parents[1]/'spec/response_selection'
VARIABLES={'scale':'Real','anisotropy_sq':'Real','orientation':'Int','admitted':'Bool'}
COORDINATES={'Lambda':'scale','zeta':'anisotropy_sq','orientation':'orientation'}
SCOPE='FINITE_SOURCE_BOUND_PRODUCER_RECOVERY_NOT_FULL_ACTION_SOLUTION'
CASE_FORM={'schema':'pie-response-selection-case-v0.1',
    'required':['scope','sources','authority_source','producer_template_source','active_constraints','parameter_domains'],
    'authority_source':'Current pie-response-constraint-face-v0.1: source excerpts, action boundary, and 1-6 {id,parameter,polynomial} equality constraints. Polynomial grammar is coefficient/powers, degree <=4. zeta constraints must use even powers to live on the squared readout face.',
    'producer_template_source':'Current parameter-only pie-response-producer-case-v0.1; chart, metric and readouts retained. Template variants are replaced, never used as candidate answers.',
    'active_constraints':'1-6 explicit IDs from the authority face; choosing the archived clean-scale branch is a premise.',
    'parameter_domains':'Lambda, zeta, orientation: either {values:[exact scalars]} or {derive_from:constraint_id,controls:[exact scalars]}. Positive scale/anisotropy roots recovered from the source polynomial; orientation is -1 or +1. At most 16 values/parameter and 64 combinations. More than 16 survivors require explicit family batching.',
    'returns':'Selected producer, all surviving variants, no admissible candidate, or exact missing binding. No default winner. A generated case_source exists only for a nonempty supported family.',
    'boundary':'Finite candidate-domain selection; no global uniqueness or numerical solution of the full functional action.'}


def _var(name):return {'var':name}
def _op(name,*args):return {'op':name,'args':list(args)}


def admission_readout(payload):
    """AND on explicitly computed constraint readouts, not an execution grant."""
    return {'admitted':all(payload['constraint_readouts'])}


def measured_readout(payload):
    """Transport the recorded actual numeric face and construction-fidelity flag."""
    return {**payload['measured_response_face'],'admitted':payload['construction_matches_parameters']}


def _equality(variable,value):
    value=sp.simplify(value)
    if value.is_Rational is not True:raise ValueError('BIND_RATIONAL_MEASURED_PARAMETER_FACE')
    n,d=value.as_numer_denom()
    return _op('eq',_op('mul',int(d),_var(variable)),int(n))


def _constraint_expression(row):
    parameter=row['parameter'];variable=COORDINATES[parameter]
    x=sp.Symbol('x');p=sp.Poly(polynomial(row['polynomial'],[x]),x)
    if parameter=='zeta' and any(degree[0]%2 for degree,_ in p.terms()):
        raise ValueError('BIND_SQUARED_PARAMETER_CONSTRAINT')
    denom=sp.ilcm(*[int(c.q) for c in p.all_coeffs()],1)
    terms=[]
    for degree,coefficient in p.terms():
        power=degree[0]//2 if parameter=='zeta' else degree[0]
        terms.append(_op('mul',int(coefficient*denom),*[_var(variable) for _ in range(power)]))
    return _op('eq',_op('add',*terms),0)


def _domain(name,form,constraints):
    if not isinstance(form,dict) or ('values' in form)==('derive_from' in form):raise ValueError('BIND_PARAMETER_DOMAIN')
    origin={'parameter':name,'mode':'EXPLICIT_FINITE_DOMAIN'}
    if 'values' in form:
        values=form['values']
    else:
        identity=form['derive_from']
        if identity not in constraints or constraints[identity]['parameter']!=name:raise ValueError('BIND_MATCHED_PARAMETER_CONSTRAINT')
        row=constraints[identity];x=sp.Symbol('x',real=True)
        p=polynomial(row['polynomial'],[x])
        if p==0:raise ValueError('BIND_FINITE_PARAMETER_ROOTS')
        roots=sp.solve(p,x)
        roots=[r for r in roots if r.is_real is True and (r.is_positive is True if name in ('zeta','Lambda') else True)]
        values=[scalar(r) for r in roots]+list(form.get('controls',[]))
        origin.update(mode='SOURCE_POLYNOMIAL_ROOTS_WITH_DECLARED_CONTROLS',constraint=identity,
            polynomial=str(p),recovered_roots=[scalar(r) for r in roots],controls=form.get('controls',[]))
    if not isinstance(values,list) or not 1<=len(values)<=16:raise ValueError('BIND_BOUNDED_NONEMPTY_PARAMETER_DOMAIN')
    result=[]
    for raw in values:
        value=number(raw)
        if name=='orientation':
            if value not in (-1,1):raise ValueError('BIND_ORIENTATION_SIGN')
            encoded=int(value)
        else:
            if value.is_real is not True or value.is_positive is not True:raise ValueError('BIND_POSITIVE_SCALE_AND_ANISOTROPY_DOMAIN')
            encoded=scalar(value)
        if encoded not in result:result.append(encoded)
    return result,origin


def _packet(identity,request,transition,sources):
    return {'schema':'pie-runtime-contract-v0.1','identity':identity,'description':'Source-bound finite comparison face, not an executable construction capability.',
        **{k:request[k] for k in ('scope','gauge','invariant','variables')},'parents':sources,'dependencies':sources,
        'precondition':True,'transition':transition,'consequence':True,
        'trace':{'construction':'Computed parameter/geometry face or explicit admission-rule variation; no model/prose inference.','premises':[]},
            'mechanism':{'steps':[{'identity':identity+'.face','implementation':sources[-1],
            'symbol':'admission_readout' if identity.startswith('response_admission_') else 'measured_readout',
            'input_port':'ComputedParameters','output_port':'ComparisonFace','precondition':True,'transition':transition,'consequence':True}],'interfaces':[]},'residue':[]}


def recover_response_producer(payload,*,root,runtime_python=None,runtime_services=None):
    folder=None
    try:
        case,source=load_case(payload,root,'pie-response-selection-case-v0.1')
        authority=_read(case['authority_source'],root)
        if authority.get('schema')!='pie-response-constraint-face-v0.1':raise ValueError('BIND_RESPONSE_CONSTRAINT_FACE')
        rows=authority.get('constraints',[])
        if not 1<=len(rows)<=6 or len({r['id'] for r in rows})!=len(rows):raise ValueError('BIND_DISTINCT_BOUNDED_CONSTRAINTS')
        byid={r['id']:r for r in rows};active=case['active_constraints']
        if not isinstance(active,list) or not 1<=len(active)<=6 or len(set(active))!=len(active) or any(i not in byid for i in active):raise ValueError('BIND_ACTIVE_SOURCE_CONSTRAINTS')
        terms=[{'id':i,'expression':_constraint_expression(byid[i])} for i in active]
        domains={};recovery=[]
        for name in ('Lambda','zeta','orientation'):
            domains[name],rec=_domain(name,case['parameter_domains'][name],byid);recovery.append(rec)
        if sp.prod(len(v) for v in domains.values())>64:raise ValueError('PARAMETER_FIBER_EXCEEDS_64')
        service=(runtime_services or {}).get('run_root')
        if service is None:raise ValueError('BIND_RUNTIME_RUN_ROOT')
        folder=Path(service).resolve()/'response-selections'/content_digest({'case':source,'module':file_digest(Path(__file__))})
        folder.mkdir(parents=True,exist_ok=True)
        template,template_source=load_case({'case_source':case['producer_template_source']},root,'pie-response-producer-case-v0.1')
        module={'path':str(Path(__file__).resolve()),'sha256':file_digest(Path(__file__))}
        sources=[source,case['authority_source'],template_source,module]
        request={'variables':VARIABLES,'scope':'finite_response_selection','gauge':'computed_exact_parameter_face',
            'invariant':'Same archived restriction, declared chart and actual candidate construction.',
            'field':[],'formal':[],'context':[],'goal':_op('implies',_var('admitted'),_op('and',*[t['expression'] for t in terms])),
            'coverage':{'complete':True,'boundary':'Only the declared finite parameter grid; not all response fields.','source':source}}
        # Existing abstraction/inversion/law-breaking discriminates admission rules.
        owners=[]
        for indices in [tuple(range(len(terms))),*[tuple(j for j in range(len(terms)) if j!=i) for i in range(len(terms))]]:
            transition=_op('eq',_var('admitted'),_op('and',*[terms[i]['expression'] for i in indices]))
            owner=_packet('response_admission_'+('_'.join(map(str,indices)) or 'empty'),request,transition,sources)
            owners.append(_write(folder,owner))
        req_ref=_write(folder,dict(request,alternative_ids=[_read(s,root)['identity'] for s in owners]))
        discovery_ref=_write(folder,{'schema':'pie-research-discovery-case-v0.1','request_source':req_ref,'owner_sources':owners,
            'decision_face':{'decision_variable':'admitted','terms':terms},'carried_residue':[]})
        stage=recover_discovery_input({'case_source':discovery_ref},root=root,runtime_python=runtime_python)
        stage=abstract_research_owner(stage,root=root,runtime_python=runtime_python)
        stage=invert_research_owner(stage,root=root,runtime_python=runtime_python)
        discovery=discriminate_research_owner(stage,root=root,runtime_python=runtime_python)
        _write(folder,discovery)
        if discovery['status']!='DISCOVERY_CANDIDATE_SEATED':
            raise ValueError('BIND_DISCRIMINATED_ADMISSION_RULE: '+discovery['status'])
        observations=[];packets=[]
        for index,(lam,zeta,sign) in enumerate(itertools.product(domains['Lambda'],domains['zeta'],domains['orientation'])):
            variant={'id':'producer_'+str(index),'Lambda':lam,'zeta':zeta,'orientation':sign}
            one=copy.deepcopy(template);one['variants']=[variant]
            generated=construct_case(one,source,root);geometry=geometry_case(generated)
            if geometry['status']!='GEOMETRY_EXECUTED':raise ValueError('BIND_DEFINED_CANDIDATE_GEOMETRY')
            R=matrix(geometry['producers'][0]['response'],3,3)
            if R[0,0]==0 or any(R[i,j]!=0 for i in range(3) for j in range(3) if i!=j) or R[0,0]!=R[1,1]:
                raise ValueError('BIND_CLEAN_DIAGONAL_RESPONSE_FACE')
            measured={'scale':sp.Abs(R[2,2]),'anisotropy_sq':sp.simplify((R[2,2]/R[0,0])**2),'orientation':sp.sign(R.det())}
            consistent=(measured['scale']==number(lam) and measured['anisotropy_sq']==sp.simplify(number(zeta)**2) and measured['orientation']==sign)
            observed={'id':variant['id'],'parameters':variant,'geometry':geometry,
                'measured_response_face':{k:scalar(v) for k,v in measured.items()},'construction_matches_parameters':bool(consistent)}
            x=sp.Symbol('x')
            actual_parameters={'Lambda':measured['scale'],'zeta':sp.sqrt(measured['anisotropy_sq']),'orientation':measured['orientation']}
            observed['constraint_readouts']=[bool(sp.simplify(polynomial(byid[t]['polynomial'],[x]).subs(x,actual_parameters[byid[t]['parameter']]))==0) for t in active]
            observed['active_rule_readout']=admission_readout(observed)
            actual_face=measured_readout(observed)
            observed_ref=_write(folder,observed);observations.append(observed)
            assignments=[*[_equality(k,number(v)) for k,v in actual_face.items() if k!='admitted'],_op('eq',_var('admitted'),actual_face['admitted'])]
            packets.append(_packet(variant['id'],request,_op('and',*assignments),[source,case['authority_source'],observed_ref,module]))
        compared=recover(dict(request,goal=_op('and',_var('admitted'),*[t['expression'] for t in terms]),
            alternative_ids=[p['identity'] for p in packets],recover_minimal_bases=False),packets,source_root=Path(root),runtime_python=runtime_python)
        unresolved=compared.get('verdict') in {'UNKNOWN','SOLVER_UNAVAILABLE','UNSUPPORTED_TYPED_DEMAND','MISSING_TRACE_OR_INTERFACE','UNENCODED_OR_UNBOUND_DEMAND'} or any(e['reason'] in {'MISSING_INTERFACE','UNKNOWN','MISSING_TRACE'} for e in compared.get('excluded',[]))
        if unresolved:raise ValueError('BIND_RESOLVED_CANDIDATE_COMMON_FACE: '+str(compared.get('verdict')))
        survivors=[o for o in observations if o['id'] in compared['survivors']]
        missing=[]
        for name in ('Lambda','zeta','orientation'):
            values=list({content_digest(o['parameters'][name]):o['parameters'][name] for o in survivors}.values())
            if len(values)>1:missing.append({'parameter':name,'remaining_values':values,
                'required_relation':'BIND_ORIENTATION_SENSITIVE_READOUT_OR_DECLARE_SIGN_GAUGE' if name=='orientation' else 'BIND_'+name.upper()+'_SELECTING_CONSTRAINT_OR_RETAIN_FAMILY'})
        bound=None
        if survivors:
            selected=copy.deepcopy(template);selected['variants']=[o['parameters'] for o in survivors]
            if len(survivors)>16:raise ValueError('BIND_FAMILY_BATCHES_AT_MOST_16')
            selected['sources']=[*selected['sources'],source,case['authority_source']]
            bound=_write(folder,selected)
        return {'port':'ResponseProducerRequest','selection_processed':True,'status':'PRODUCER_SELECTED_WITHIN_DECLARED_FIBER' if len(survivors)==1 else 'PRODUCER_SET_MULTIVALUED' if survivors else 'NO_ADMISSIBLE_PRODUCER',
            'case_source':bound,'selection_case_source':source,'parameter_recovery':recovery,'discovery':discovery,
            'candidate_recovery':compared,'survivors':[o['parameters'] for o in survivors],
            'actual_candidate_observations':observations,'missing_distinctions':missing,
            'action_boundary':authority.get('action_boundary'),
            'produced_artifacts':[{'path':str(p),'sha256':file_digest(p)} for p in sorted(folder.glob('*.json'))],
            'scope':SCOPE,'global_uniqueness_claimed':False,'next_construction':{'requirements':missing,'execution_authorized':False}}
    except (ValueError,KeyError,TypeError,OSError,IndexError,ZeroDivisionError) as exc:
        return {'port':'ResponseProducerRequest','selection_processed':True,'status':'NEEDS_BINDINGS','case_source':None,
            'required_relation':str(exc),'case_form':CASE_FORM,'produced_artifacts':[] if folder is None else [{'path':str(p),'sha256':file_digest(p)} for p in sorted(folder.glob('*.json'))],'scope':SCOPE}


def response_selection_examples(payload,*,root,runtime_python=None):
    return {'port':'ResponseSelectionExamples','selection_examples_recovered':True,'case_form':CASE_FORM,
        'cases':[{'identity':p.stem,'operation':'RecoverResponseProducer' if p.stem=='empty' else 'RecoverResponseGeometry',
            'case_source':{'path':str(p),'sha256':file_digest(p)}} for p in [DATA/(n+'.json') for n in ('broad','clean_branch','orientation_bound','empty')]],'scope':SCOPE}


def operation_rows(root):
    root=Path(root)
    files=['Fin/pie_runtime/response_selection.py','Fin/pie_runtime/research_discovery.py','Fin/pie_runtime/forcing_map.py',
        'Fin/pie_runtime/response_producer.py','Fin/pie_runtime/response_geometry.py','architecture/RESPONSE_SELECTION_v0_1.md']
    paths=[root/'PIE_v2.0'/p for p in files]+sorted((root/'PIE_v2.0/Fin/spec/response_selection').glob('*.json'))
    ancestry=[{'path':p.relative_to(root).as_posix(),'sha256':file_digest(p)} for p in paths if p.is_file()]
    start=_op('eq',_var('inputs'),1);done=_op('eq',_var('selection_processed'),True)
    produced=_op('eq',_var('producer_constructed'),True);read=_op('eq',_var('geometry_processed'),True)
    rows=[]
    for identity,joined,examples in [('ResponseSelectionExamples',False,True),('RecoverResponseProducer',False,False),('RecoverResponseGeometry',True,False)]:
        flag='selection_examples_recovered' if examples else 'selection_processed'
        final=_op('eq',_var(flag),True)
        description='Recover source-bound response selection examples, complete case grammar and action/clean-constraint origins.' if examples else 'Recover positive parameter roots, generate the finite producer family, run existing abstraction/inversion/law-breaking and compare actual candidate faces. Preserve all alternatives and exact missing distinctions.'
        if joined:description+=' Construct and read every surviving variant through the actual generated case; never substitute a default winner.'
        fields={} if examples else {'case_source':{'type':'object','source_bound':True,'source_closure':'BOUND_OBJECT_ONLY',
            'required':['path','sha256'],'properties':{'path':{'type':'string'},'sha256':{'type':'string'},'pointer':{'type':'string'}}}}
        variables={'inputs':'Int',flag:'Bool'}
        first={'identity':identity+'.recover','description':description,'implementation':'PIE_v2.0/Fin/pie_runtime/response_selection.py',
            'symbol':'response_selection_examples' if examples else 'recover_response_producer',
            'input_port':'ResponseSelectionRequest','output_port':'ResponseSelectionExamples' if examples else 'ResponseProducerRequest',
            'precondition':start,'transition':final,'consequence':final}
        if not examples:first['service_ports']=['run_root']
        steps=[first];edges=[];readout={flag:{'pointer':'/actual_results/0/'+flag}}
        if joined:
            from .response_producer import operation_rows as producer_rows
            chain=producer_rows(root)[1]['components']
            chain=copy.deepcopy(chain);chain[0]['precondition']=done
            steps+=chain
            variables.update(producer_constructed='Bool',geometry_processed='Bool')
            final=_op('and',done,produced,read)
            edges=[{'output_port':steps[i]['output_port'],'input_port':steps[i+1]['input_port'],
                'relation':True,'runtime_binding':{'pointer':'','target':'input'}} for i in range(2)]
            readout.update(producer_constructed={'pointer':'/actual_results/1/producer_constructed'},geometry_processed={'pointer':'/actual_results/2/geometry_processed'})
        rows.append({'identity':identity,'aliases':[identity],'ancestry':ancestry,
            'intake':{'schema':'pie-obligation-intake-schema-v0.1','identity':'pie.intake.'+identity.lower(),
                'description':description,'domain':'source_bound_response_selection','gauge':'declared_common_face',
                'invariant':'Source premise, recovered root, finite comparison, surviving family and full-action residue remain distinct.',
                'fields':fields,'case_form':CASE_FORM,'variables':variables,'formal':[start],'goal':final},
            'components':steps,'interfaces':edges,'readout':readout})
    return rows
