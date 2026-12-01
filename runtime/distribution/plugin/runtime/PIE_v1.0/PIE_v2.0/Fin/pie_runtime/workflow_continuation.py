"""Durable, scope-owned pending work. Recovery is not execution authority."""
from __future__ import annotations

import copy
import json
import os
from pathlib import Path

from .runtime_contracts import content_digest, source_current, resolve_path


def _write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + '.' + str(os.getpid()) + '.tmp')
    temporary.write_text(json.dumps(value, sort_keys=True, indent=2), encoding='utf-8')
    os.replace(temporary, path)


def cursor_path(storage, scope):
    return Path(storage) / 'construction-continuations' / (content_digest(scope) + '.json')


def recover(storage, scope, identity=None):
    path = cursor_path(storage, scope)
    if not path.is_file():
        return {'status': 'ABSENT', 'scope': scope}
    value = json.loads(path.read_text(encoding='utf-8'))
    if value['scope'] != scope or (identity and value['identity'] != identity):
        raise ValueError('continuation identity/scope mismatch')
    return value


def retain(storage, scope, *, request, pending=None, error=None, consequence=None):
    """One selection per scope; actual returns stay distinct from pending inputs."""
    prior = recover(storage, scope)
    selected = copy.deepcopy(request)
    selected.pop('continuation', None)
    # Authorization is always supplied again, never recovered from history.
    selected.pop('execution_authorized', None)
    for key in ('prepare_only', 'compile_intake', 'derive_on_miss', '_pie_operational_translation', '_pie_request_aperture'):
        selected.pop(key, None)
    identity = 'pie-continuation::' + content_digest({'scope': scope, 'request': selected})[:24]
    value = {'schema': 'pie-construction-continuation-v0.1', 'scope': scope,
             'identity': identity, 'request': selected, 'status': 'PENDING_INPUT',
             'pending': copy.deepcopy(pending), 'execution_authorized': False,
             'qwen_generation_evidenced': False,
             'recovery': {'tool': 'pie_prepare_request', 'arguments': {
                 'question': 'Recover pending construction', 'scope': scope, 'context': {
                 'continuation': {'action': 'recover', 'identity': identity}}}}}
    if prior.get('identity') == identity:
        value.update({k: copy.deepcopy(prior[k]) for k in ('actual_return', 'failure') if k in prior})
    if error is not None:
        value['failure'] = {'observed_by_pie': True, 'message': str(error), 'kind': type(error).__name__}
        value['status'] = 'INTERRUPTED'
    if consequence:
        value['actual_return'] = copy.deepcopy(consequence.get('execution_witness'))
        value['status'] = 'INPUT_STEP_RETURNED' if consequence.get('passed') is True else 'RETURN_OPEN'
    _write(Path(storage) / 'construction-continuations' / 'events' / (content_digest(value) + '.json'), value)
    _write(cursor_path(storage, scope), value)
    return value


def verification_selection(context, *, storage, scope, root):
    """Lock a prepared custom Verify request across schema-only follow-ups."""
    intake = context.get('intake') or {}
    if intake.get('schema_id') != 'pie.intake.verify':
        return context, None
    path = Path(storage) / 'verification-targets' / (content_digest(scope) + '.json')
    values = copy.deepcopy(intake.get('values') or {})
    prior = json.loads(path.read_text(encoding='utf-8')) if path.is_file() else None
    keys = ('authority', 'contestant', 'parameters_source', 'parameters_pointer',
            'claim_target', 'claim_scope', 'certification_dependencies', 'parent_verification', 'parent_transport')
    if prior:
        # A different target gets a different scope. Never silently replace a lock.
        for key in keys:
            if key in values and values[key] != prior['values'].get(key):
                return context, {'status': 'NEEDS_BINDINGS', 'operational_role': 'construction_obligation',
                    'required_relation': 'PRESERVE_PREPARED_VERIFICATION_TARGET',
                    'field': key, 'scope': scope, 'instruction': 'Recover the prepared target or use a new scope for a different trial.'}
        values = copy.deepcopy(prior['values'])
    custom = bool(values.get('authority') or values.get('contestant'))
    if custom and (not values.get('claim_target') or not values.get('claim_scope')):
        return context, {'status': 'NEEDS_BINDINGS', 'operational_role': 'construction_obligation',
            'required_relation': 'BIND_REQUESTED_VERIFICATION_TARGET',
            'required_inputs': ['claim_target', 'claim_scope'], 'scope': scope}
    if custom:
        target = values['claim_target']
        if target.get('kind') == 'artifact' and not source_current(target.get('source') or {}, root):
            raise ValueError('stale requested verification target')
        _write(path, {'scope': scope, 'values': values})
    result = copy.deepcopy(context)
    result['intake'] = dict(intake, values=values)
    return result, None


def bind_saved_plan_effects(packet, consequence, *, root, storage):
    """Only the actual installed SavePlan executor may seat these three effects."""
    from . import assisted_planning
    steps = packet.get('mechanism', {}).get('steps') or []
    if not steps or steps[-1].get('symbol') != 'materialize_authored_plan':
        return None
    producer = steps[-1]['implementation']
    if (resolve_path(producer['path'], root) != Path(assisted_planning.__file__).resolve()
            or not source_current(producer, root)):
        raise ValueError('SavePlan producer is not the current installed executor')
    if consequence.get('passed') is not True:
        return None
    result = consequence['actual_results'][-1]
    if result.get('port') != 'SavedAssistedPlan' or result.get('plan_saved') is not True:
        raise ValueError('SavePlan requires its actual materialization return')
    folder = resolve_path(result['output'], root)
    expected = {str((folder / name).resolve()) for name in ('context.json', 'PLAN.md', 'RECEIPT.json')}
    products = consequence.get('produced_artifacts') or []
    if (len(products) != 3 or {str(resolve_path(p['path'], root)) for p in products} != expected
            or not all(source_current(p, root) for p in products)
            or any(not Path(p).is_relative_to(Path(root).resolve()) for p in expected)):
        raise ValueError('SavePlan outputs differ from its exact current materialization')
    contract = {'schema': 'pie-generated-effect-contract-v0.1', 'producer': producer,
                'outputs': [p['path'] for p in products], 'output_bindings': products,
                'execution_witness': consequence['execution_witness']}
    path = Path(storage) / 'producer-effects' / (content_digest(contract) + '.json')
    _write(path, contract)
    from .runtime_contracts import file_digest
    return {'producer': producer, 'contract': {'path': str(path), 'sha256': file_digest(path)},
            'outputs': contract['outputs']}
