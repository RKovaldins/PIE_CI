"""Construct archived clean response matrices from exact bound parameters."""
import copy
from pathlib import Path
from .calibration import _read
from .construction_preparation import _write
from .readout_transport import load_case, axes, matrix, number, encoded, sp
from .runtime_contracts import file_digest

RULE='R_clean=diag(Lambda/zeta,Lambda/zeta,Lambda)'
CASE_FORM={
    'schema':'pie-response-producer-case-v0.1',
    'required':['scope','sources','rule','rule_source_index','frame_axes','coordinate_axes','internal_axes','index_bridge','frame_metric','variants','readouts'],
    'rule':'ARCHIVED_CLEAN_DIAGONAL; sources[rule_source_index] must contain the actual archived equation in source_equations.',
    'sources':'1-15 current rule/model sources; the generated case also retains its parameter-source binding.',
    'variants':'1-16 distinct {id,Lambda,zeta,orientation}; exact scalar grammar, Lambda nonzero, zeta positive, orientation +1 or -1. No supplied matrix.',
    'frame':'Explicit 3D axes, Pi and eta. No identity bridge or metric is supplied by the constructor.',
    'readouts':'ResponseGeometry component/ratio grammar; transported unchanged.',
    'boundary':'Instantiates a supplied archived rule. Does not solve the action selecting it or infer physical observer data.'}


def construct_case(case,source,root):
    if len(case['sources'])>15:
        raise ValueError('BIND_AT_MOST_FIFTEEN_RULE_SOURCES')
    if case.get('rule')!='ARCHIVED_CLEAN_DIAGONAL':
        raise ValueError('BIND_ARCHIVED_CLEAN_PRODUCER_RULE')
    index=case.get('rule_source_index')
    if type(index) is not int or not 0<=index<len(case['sources']):
        raise ValueError('BIND_RULE_SOURCE_INDEX')
    rule_source=case['sources'][index]
    if RULE not in _read(rule_source,root).get('source_equations',[]):
        raise ValueError('BIND_SOURCE_WITH_ARCHIVED_PRODUCER_EQUATION')
    for key in ['frame_axes','coordinate_axes','internal_axes']:
        if len(axes(case[key]))!=3:
            raise ValueError('BIND_THREE_DIMENSIONAL_CLEAN_CHART')
    matrix(case['index_bridge'],3,3);matrix(case['frame_metric'],3,3)
    variants=case['variants']
    if not isinstance(variants,list) or not 1<=len(variants)<=16:
        raise ValueError('BIND_BOUNDED_PRODUCER_VARIANTS')
    producers=[];seen=set();parameter_reads=[]
    for item in variants:
        if not isinstance(item,dict) or set(item)!={'id','Lambda','zeta','orientation'}:
            raise ValueError('BIND_PARAMETERS_NOT_A_SUPPLIED_RESPONSE_MATRIX')
        identity=item['id']
        if not isinstance(identity,str) or not identity or identity in seen:
            raise ValueError('BIND_DISTINCT_PRODUCER_VARIANTS')
        seen.add(identity)
        lam,zeta=number(item['Lambda']),number(item['zeta'])
        sign=item['orientation']
        if type(sign) is not int or sign not in (-1,1):
            raise ValueError('BIND_ORIENTATION_SIGN')
        if lam.is_real is not True or lam==0 or zeta.is_positive is not True:
            raise ValueError('BIND_NONZERO_SCALE_AND_POSITIVE_ANISOTROPY')
        R=sign*sp.diag(lam/zeta,lam/zeta,lam)
        producers.append({'id':identity,'matrix':encoded(R)})
        parameter_reads.append(copy.deepcopy(item))
    output={k:copy.deepcopy(case[k]) for k in ('scope','sources','frame_axes','coordinate_axes','internal_axes','index_bridge','frame_metric','readouts')}
    output.update(schema='pie-response-geometry-case-v0.1',producers=producers,
        production={'rule':RULE,'rule_source':rule_source,'parameter_source':source,'parameters':parameter_reads},
        carried_residue=[*case.get('carried_residue',[]),'Archived clean producer rule instantiated from parameters; action selection and derivative data remain open.'])
    output['sources']=[*output['sources'],source]
    return output


def construct_response_producer(payload,*,root,runtime_python=None,runtime_services=None):
    try:
        case,source=load_case(payload,root,'pie-response-producer-case-v0.1')
        built=construct_case(case,source,root)
        service=(runtime_services or {}).get('run_root')
        if service is None:raise ValueError('BIND_RUNTIME_RUN_ROOT')
        folder=Path(service).resolve()/'response-producers';folder.mkdir(parents=True,exist_ok=True)
        bound=_write(folder,built)
        return {'port':'BoundObserverCase','producer_constructed':True,'status':'RESPONSE_PRODUCER_CONSTRUCTED',
            'case_source':bound,'produced_artifacts':[bound],'parameter_source':source,'rule':RULE,
            'certificate_scope':'ARCHIVED_RULE_INSTANTIATION_NOT_ACTION_SELECTED_PHYSICS'}
    except (ValueError,KeyError,TypeError,OSError,IndexError,ZeroDivisionError) as exc:
        return {'port':'BoundObserverCase','producer_constructed':False,'status':'NEEDS_BINDINGS',
            'required_relation':str(exc),'produced_artifacts':[],'construction_inputs':CASE_FORM}


def operation_rows(root):
    root=Path(root)
    paths=['Fin/pie_runtime/response_producer.py','Fin/pie_runtime/response_geometry.py',
        'Fin/pie_runtime/readout_transport.py','Fin/pie_runtime/construction_preparation.py',
        'Fin/spec/observer_mechanisms/FORMALISM.json','architecture/RESPONSE_PRODUCER_CONSTRUCTION_v0_1.md']
    ancestry=[{'path':'PIE_v2.0/'+p,'sha256':file_digest(root/'PIE_v2.0'/p)} for p in paths if (root/'PIE_v2.0'/p).is_file()]
    start={'op':'eq','args':[{'var':'inputs'},1]}
    produced={'op':'eq','args':[{'var':'producer_constructed'},True]}
    geometry={'op':'eq','args':[{'var':'geometry_processed'},True]}
    builder={'identity':'ConstructResponseProducer.construct','description':'Construct R from the bound archived rule and exact Lambda/zeta/orientation parameters; write the immutable geometry case.',
        'implementation':'PIE_v2.0/Fin/pie_runtime/response_producer.py','symbol':'construct_response_producer',
        'service_ports':['run_root'],'input_port':'ResponseProducerRequest','output_port':'BoundObserverCase',
        'precondition':start,'transition':produced,'consequence':produced}
    read={'identity':'ConstructResponseGeometry.read','description':'Consume the actual generated case through the existing R=e*Pi and metric readout executor.',
        'implementation':'PIE_v2.0/Fin/pie_runtime/response_geometry.py','symbol':'response_geometry',
        'input_port':'BoundObserverCase','output_port':'ResponseGeometryResult',
        'precondition':produced,'transition':geometry,'consequence':geometry}
    rows=[]
    for identity,joined in [('ConstructResponseProducer',False),('ConstructResponseGeometry',True)]:
        description='Construct archived clean R from bound parameters'+(' and execute the generated geometry/readout case.' if joined else ' and return its immutable case_source.')
        variables={'inputs':'Int','producer_constructed':'Bool'}
        if joined:variables['geometry_processed']='Bool'
        goal={'op':'and','args':[produced,geometry]} if joined else produced
        rows.append({'identity':identity,'aliases':[identity],'ancestry':ancestry,
            'intake':{'schema':'pie-obligation-intake-schema-v0.1','identity':'pie.intake.'+identity.lower(),
                'description':description,'domain':'source_bound_response_producer_construction','gauge':'declared_coordinates_and_apertures',
                'invariant':'Preserve archived rule, explicit chart/metric, parameters, actual generated source and residue.',
                'fields':{'case_source':{'type':'object','source_bound':True,'source_closure':'BOUND_OBJECT_ONLY','required':['path','sha256'],
                    'properties':{'path':{'type':'string'},'sha256':{'type':'string'},'pointer':{'type':'string'}}}},
                'case_form':CASE_FORM,'variables':variables,'formal':[start],'goal':goal},
            'components':[copy.deepcopy(builder)]+([read] if joined else []),
            'interfaces':[{'output_port':'BoundObserverCase','input_port':'BoundObserverCase','relation':True,
                'runtime_binding':{'pointer':'','target':'input'}}] if joined else [],
            'readout':{'producer_constructed':{'pointer':'/actual_results/0/producer_constructed'},
                       **({'geometry_processed':{'pointer':'/actual_results/1/geometry_processed'}} if joined else {})}})
    return rows
