"""Prepare admitted construction templates through the native intake compiler."""
from __future__ import annotations
import json
from pathlib import Path
from .runtime_contracts import content_digest, contract_residue, file_digest, runtime_contract_packets

SCOPE = 'CHECKED_CONSTRUCTION_TEMPLATE_NOT_GENERATION_OR_EXECUTION'


def _ref(path):
    return {'path': str(path.resolve()), 'sha256': file_digest(path)}


def _write(folder, value):
    data = (json.dumps(value, sort_keys=True, ensure_ascii=False, indent=2) + '\n').encode('utf-8')
    path = folder / (content_digest(value) + '.json')
    try:
        with path.open('xb') as stream:
            stream.write(data)
    except FileExistsError:
        if path.read_bytes() != data:
            raise ValueError('IMMUTABLE_CONSTRUCTION_OUTPUT_CONFLICT')
    return _ref(path)


def prepare_construction(payload, *, root, runtime_python=None, runtime_services=None):
    """Compile declared parts; never invoke a model or the target operation."""
    from .modular_operations import declarations
    from .obligation_intake import compile_intake
    base = {'port':'PreparedConstruction', 'preparation_processed':True,
            'certificate_scope':SCOPE, 'qwen_faces_generated':False,
            'execution_authorized':False, 'produced_artifacts':[]}
    folder = None
    try:
        operation, values = payload.get('target_operation'), payload.get('target_values')
        if not isinstance(operation,str) or not operation or len(operation)>512:
            raise ValueError('BIND_EXACT_TARGET_OPERATION')
        if operation == 'PrepareConstruction':
            raise ValueError('RECURSIVE_PREPARATION_NOT_SUPPORTED')
        if not isinstance(values,dict):
            raise ValueError('FILL_TARGET_NATIVE_VALUES')
        if len(json.dumps(values).encode('utf-8'))>24576:
            raise ValueError('TARGET_VALUES_EXCEED_APERTURE')
        matches = [r for r in declarations({},field_root=Path(root)) if r['identity']==operation]
        if len(matches)!=1 or matches[0].get('kind','composition')!='composition':
            raise ValueError('BIND_ONE_DECLARED_COMPOSITION')
        row = matches[0]
        intake = {'schema_id':row['intake']['identity'], 'values':values}
        service = (runtime_services or {}).get('run_root')
        if service is None:
            raise ValueError('BIND_RUNTIME_RUN_ROOT')
        folder = Path(service).resolve()/'construction-templates'/content_digest({
            'target':operation, 'intake':intake, 'declaration':row['declaration_source']})
        folder.mkdir(parents=True,exist_ok=True)
        face, compiled = compile_intake(operation,{'intake':intake},
            payload.get('scope') or 'prepared_construction',root=Path(root),storage=folder/'intake')
        if compiled is None:
            return {**base,'status':'NEEDS_BINDINGS','target_operation':operation,
                'intake':face,'required_relation':'FILL_TARGET_NATIVE_INTAKE',
                'produced_artifacts':[_ref(p) for p in sorted(folder.rglob('*.json'))]}
        parts, construction = runtime_contract_packets(compiled,root=Path(root)), compiled.get('construction')
        if not parts or not construction:
            raise ValueError('TARGET_HAS_NO_TYPED_COMPOSITION')
        for part in parts:
            residue = contract_residue(part,root=Path(root))
            if residue:
                raise ValueError('TARGET_CONTRACT_RESIDUE: '+json.dumps(residue))
        part_sources = [_write(folder,part) for part in parts]
        template = _write(folder,{'schema':'pie-construction-proposal-v0.1',
            'part_sources':part_sources,'construction':construction})
        return {**base,'status':'CONSTRUCTION_TEMPLATE_PREPARED','target_operation':operation,
            'target_intake':intake,'construction_sources':[template],'part_sources':part_sources,
            'intake':face,'produced_artifacts':[_ref(p) for p in sorted(folder.rglob('*.json'))],
            'next_action':{'operation':'ProposeConstruction',
                'intake':{'schema_id':'pie.intake.propose_construction','values':{'construction_sources':[template]}},
                'requires':['exclusive shared QWEN_LEASE.json','current execution authorization']},
            'residue':['Template preparation selects no proposal and executes no target.']}
    except (ValueError,TypeError,KeyError,OSError) as exc:
        return {**base,'status':'NEEDS_BINDINGS','required_relation':str(exc),
            'produced_artifacts':[] if folder is None else [_ref(p) for p in sorted(folder.rglob('*.json'))]}


def operation_rows(root):
    root = Path(root)
    paths = ['Fin/pie_runtime/construction_preparation.py','Fin/pie_runtime/obligation_intake.py',
        'Fin/pie_runtime/modular_operations.py','Fin/pie_runtime/workflow_runtime.py',
        'architecture/CONSTRUCTION_PREPARATION_v0_1.md']
    ancestry = [{'path':'PIE_v2.0/'+p,'sha256':file_digest(root/'PIE_v2.0'/p)}
        for p in paths if (root/'PIE_v2.0'/p).is_file()]
    start = {'op':'eq','args':[{'var':'inputs'},1]}
    done = {'op':'eq','args':[{'var':'preparation_processed'},True]}
    description = ('Compile one exact installed composition and its filled native values into source-bound '
        'parts and an admitted template for ProposeConstruction. Uses the existing intake compiler; '
        'does not execute the target or invoke Qwen. Inspect status and nested intake obligations.')
    return [{'identity':'PrepareConstruction','aliases':['PrepareConstruction'],'ancestry':ancestry,
        'intake':{'schema':'pie-obligation-intake-schema-v0.1','identity':'pie.intake.prepare_construction',
            'description':description,'domain':'declared_construction_templates','gauge':'source_bound_native_intake',
            'invariant':'Preparation is neither generation nor execution.',
            'fields':{'target_operation':{'type':'string','description':'Exact pie_tools composition identity; selectors and gateways are not executable templates.'},
                'target_values':{'type':'object','description':'Filled native target values. Missing nested fields return its actual compiler form.'}},
            'variables':{'inputs':'Int','preparation_processed':'Bool'},'formal':[start],'goal':done},
        'components':[{'identity':'PrepareConstruction.compile','description':description,
            'implementation':'PIE_v2.0/Fin/pie_runtime/construction_preparation.py','symbol':'prepare_construction',
            'service_ports':['run_root'],'input_port':'ConstructionPreparationRequest','output_port':'PreparedConstruction',
            'precondition':start,'transition':done,'consequence':done}],
        'interfaces':[],'readout':{'preparation_processed':{'pointer':'/actual_results/0/preparation_processed'}}}]
