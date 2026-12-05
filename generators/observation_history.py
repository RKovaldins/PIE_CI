"""Retain source-bound observations for the existing native recovery operation.

An inquiry identifies one recovery problem. Within it the complete declared
model, not an operation name or scalar readout, binds comparison context.
Recovery still belongs to PIE: this module preserves its inputs, not its answers.
"""
import copy
import hashlib
from pathlib import Path

from runtime.source_admission import canonical, file_ref


def key(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def freeze(value, directory):
    data = canonical(value)
    path = Path(directory) / (hashlib.sha256(data).hexdigest() + '.json')
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if path.read_bytes() != data:
            raise ValueError('RETAINED_OBSERVATION_BYTES_CHANGED')
    else:
        path.write_bytes(data)
    return file_ref(path)


def accumulate(case, inquiry, previous, directory, roots, resolve):
    """Append every supplied view, including redundant and conflicting evidence.

    Frozen JSON views preserve old evidence when its source file is revised.
    JSON pointers remain in provenance. A changed model opens a transport seat;
    this adapter cannot declare that old observations changed their meaning.
    """
    objects = Path(directory) / 'observations'
    history = {'schema': 'pie-observation-history-v0.1', 'inquiry_id': inquiry,
               'contexts': {}, 'inputs': []}
    if previous:
        if previous.get('observation_history'):
            history = copy.deepcopy(resolve(previous['observation_history'], roots))
            if history.get('schema') != 'pie-observation-history-v0.1' or history.get('inquiry_id') != inquiry:
                raise ValueError('RECOVERY_HISTORY_OWNERSHIP_MISMATCH')
        else:
            # A pre-history return is not permission to forget its input.
            legacy = resolve(previous['input']['case_source'], roots)
            if legacy.get('schema') != 'pie-projection-recovery-case-v0.1':
                raise ValueError('BIND_PRIOR_RECOVERY_CONTEXT')
            _append(history, legacy, objects, roots, resolve)
    context = _append(history, case, objects, roots, resolve)
    history_ref = freeze(history, objects)
    active = history['contexts'][context]
    other = sorted(identity for identity, value in history['contexts'].items()
                   if identity != context and value['observations'])
    requirements = []
    if other:
        requirements.append({'relation': 'BIND_PRIOR_OBSERVATION_TRANSPORT', 'state': 'OPEN',
                             'owner': inquiry, 'from_contexts': other, 'to_context': context,
                             'history_source': history_ref})
    effective = dict(case, model_source=active['model_snapshot'],
                     observation_sources=[active['observations'][identity]['snapshot']
                                          for identity in sorted(active['observations'])])
    return {'case_source': freeze(effective, objects), 'history_source': history_ref,
            'context': context, 'observation_count': len(active['observations']),
            'requirements': requirements}


def _append(history, case, objects, roots, resolve):
    model = resolve(case['model_source'], roots)
    context = key(model)
    entry = history['contexts'].setdefault(context, {'model_snapshot': freeze(model, objects),
                                                    'model_origins': [], 'observations': {}})
    if case['model_source'] not in entry['model_origins']:
        entry['model_origins'].append(case['model_source'])
    for source in case['observation_sources']:
        value = resolve(source, roots)
        identity = key(source)
        snapshot = freeze(value, objects)
        if identity in entry['observations'] and entry['observations'][identity]['snapshot'] != snapshot:
            raise ValueError('OBSERVATION_SOURCE_CHANGED_WITHOUT_REVISION')
        entry['observations'][identity] = {'origin': source, 'snapshot': snapshot}
    input_ref = freeze(case, objects)
    if input_ref not in history['inputs']:
        history['inputs'].append(input_ref)
    return context
