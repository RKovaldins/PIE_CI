"""Port adapters for the existing four-tool cross-lane research composition.

The original mathematical builders are reused with explicit source-bound lanes
and readout/parameter bindings. All four stages remain required. Applicability
of a bound frame to its scientific domain remains a separate obligation.
"""
from pathlib import Path
from .operation_adapters import load
from .script_rebinding import BindingRuntime, bound_object, canonical, sha, source_ref

RUNTIME = Path(__file__).resolve().parents[3]
STAGES = ('freeze', 'transport', 'comparator', 'hessian')
PARAMETERS = {'freeze': {'PROBE_BASIS', 'GROUPS'}, 'transport': {'GROUPS', 'QUOTIENT_FEATURES'},
              'comparator': set(), 'hessian': {'STEP', 'SECTOR_MAP'}}


def tool(name, stage=None, parameters=None):
    path=RUNTIME/'tools'/name
    selected=(parameters or {}).get(stage,{})
    if set(selected)-PARAMETERS.get(stage,set()):
        raise ValueError('Bind source-declared frame parameters; stage/dependency replacement is not admitted')
    if not selected: return load(path)
    binding={'modules':[{'source':source_ref(path,RUNTIME),
        'values':{'global:'+key:value for key,value in selected.items()}}]}
    # Composition stages share the backend process. Bind this module directly;
    # global import/cwd hooks are reserved for isolated invocation workers.
    runtime=BindingRuntime(binding,RUNTIME,[source_ref(path,RUNTIME)])
    module=runtime.load(path)
    module._pie_binding=runtime.receipt()
    return module


def stage_input(payload, port, prefix):
    if payload.get('port')!=port or [r.get('stage') for r in payload.get('stage_receipts',[])]!=list(prefix):
        raise ValueError('NEEDS_STAGE_RETURNS: '+port+' after '+', '.join(prefix))
    observed={key:value for key,value in payload.items() if key!='stage_receipts'}
    if payload['stage_receipts'][-1]['output_sha256']!=sha(canonical(observed)):
        raise ValueError('RECOVER_CURRENT_STAGE_OUTPUT')


def mark(payload, prior, stage, module):
    receipt={'stage':stage,'source':source_ref(Path(module.__file__),RUNTIME),
        'output_sha256':sha(canonical(payload)),'parameter_binding':getattr(module,'_pie_binding',None)}
    return dict(payload,stage_receipts=[*prior,receipt])


def freeze_lanes(payload, *, root, runtime_python=None):
    sources=payload.get('lane_sources')
    parameters=payload.get('parameters') or {}
    if set(parameters)-set(STAGES): raise ValueError('SELECT_DECLARED_STAGE_PARAMETERS')
    module = tool('run_cross_lane_freeze_probe_compare_v0_1.py','freeze',parameters)
    if sources:
        if set(sources)!={'left','right'}: raise ValueError('BIND_BOTH_LANE_SOURCES')
        a,b=(bound_object(sources[key],root) for key in ('left','right'))
        if not isinstance(a,dict) or not isinstance(b,dict): raise ValueError('BIND_LANE_STATE_OBJECTS')
        mode='SOURCE_BOUND_LANE_PAIR'
    elif payload.get('run_original_workflow') is True:
        operator = module.load_operator_module(module.OPERATOR_PATH)
        a = module.build_user_sigma(operator)
        b = module.build_nouser_sigma(operator)
        mode='EXPLICIT_ORIGINAL_DEFAULTS'
    else:
        raise ValueError('NEEDS_BINDINGS: lane_sources.left/right or explicit original defaults')
    return mark({'port': 'FrozenLaneComparison', 'a': a, 'b': b,
        'compare': module.build_receipt(a, b), 'frozen_lanes': True,
        'lane_sources':sources,'parameters':parameters,'binding_mode':mode},[], 'freeze',module)


def transport_lanes(payload, *, root, runtime_python=None):
    stage_input(payload,'FrozenLaneComparison',STAGES[:1])
    module = tool('run_cross_lane_transfer_package_v0_1.py','transport',payload.get('parameters'))
    compare = payload['compare']
    transfer = {'schema': 'cross_lane_transfer_package_v0_1', 'current_carrier': 'Delta_Z_transported',
        'weak': module.build_weak(compare), 'medium': module.build_medium(compare),
        'strong': module.build_strong(compare, payload['a'], payload['b']),
        'alignment_quotient': module.build_alignment_view(compare['transport_compare']),
        'package_paths': {name + '_json': 'memory://retained-cross-lane/' + name for name in ('weak', 'medium', 'strong')}}
    value=dict(payload, port='TransportedLanes', transfer=transfer, lanes_transported=True)
    value.pop('stage_receipts')
    return mark(value,payload['stage_receipts'],'transport',module)


def compare_lanes(payload, *, root, runtime_python=None):
    stage_input(payload,'TransportedLanes',STAGES[:2])
    module = tool('run_cross_lane_comparator_apparatus_v0_1.py','comparator',payload.get('parameters'))
    comparator = module.build_comparator(payload['compare'], payload['transfer'], payload['a'], payload['b'])
    debt = module.build_debt(comparator)
    audit = module.build_audit(comparator, debt)
    if audit.get('verdict') != 'COMPARATOR_OBJECT_LAWFUL':
        raise ValueError('Existing comparator audit did not pass')
    value=dict(payload, port='AuditedLaneComparator', comparator=comparator, debt=debt, audit=audit, comparator_audited=True)
    value.pop('stage_receipts')
    return mark(value,payload['stage_receipts'],'comparator',module)


def hessian_lanes(payload, *, root, runtime_python=None):
    stage_input(payload,'AuditedLaneComparator',STAGES[:3])
    module = tool('run_cross_lane_hessian_upgrade_v0_1.py','hessian',payload.get('parameters'))
    value = module.build_receipt(payload['compare'], payload['comparator'], payload['debt'], payload['a'], payload['b'])
    if value.get('verdict') != 'D_AB_ORDER2_FACE_BUILT':
        raise ValueError('Existing Hessian construction did not return its order-2 face')
    return mark({'port': 'CrossLaneHessianReturn', 'cross_lane_hessian_built': True,
        'comparator_audit': payload['audit'], 'hessian': value,
        'scope': 'SOURCE_BOUND_FOUR_STAGE_COMPOSITION; DOMAIN_FRAME_APPLICABILITY_REMAINS_EXPLICIT',
        'binding_mode':payload['binding_mode'],'lane_sources':payload.get('lane_sources'),
        'original_tool_outputs_overwritten': False},payload['stage_receipts'],'hessian',module)
