"""Recover declared causal context without turning narrative into evidentiary authority."""
from collections import deque
from pathlib import Path
import copy
import hashlib
import json
import re

SCHEMA = 'pie-inquiry-context-case-v0.1'
ROLES = {'current_demand', 'observation', 'hypothesis', 'design_commitment',
         'formal_result', 'historical_context', 'execution_return'}
RELATIONS = {'targets', 'continues', 'corrects', 'depends_on', 'supports', 'excludes', 'returns_to'}


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                    ensure_ascii=False).encode()).hexdigest()


def read_bound(ref, root):
    """Keep a real null, missing selection, changed bytes and a read error distinct."""
    result = {'source': copy.deepcopy(ref)}
    if not isinstance(ref, dict) or not isinstance(ref.get('path'), str) or not re.fullmatch(r'[0-9a-f]{64}', str(ref.get('sha256', ''))):
        return dict(result, status='ERROR', reason='MALFORMED_SOURCE_BINDING')
    path = Path(ref['path'])
    if not path.is_absolute():
        path = Path(root) / path
    try:
        raw = path.read_bytes()
        if len(raw) > 4 * 1024 * 1024:
            return dict(result, status='ERROR', reason='SOURCE_APERTURE_EXCEEDED')
        if hashlib.sha256(raw).hexdigest() != ref['sha256']:
            return dict(result, status='STALE', reason='SOURCE_BYTES_CHANGED')
        value = json.loads(raw.decode('utf-8-sig'))
        pointer = ref.get('pointer', '')
        if not isinstance(pointer, str) or (pointer and not pointer.startswith('/')):
            return dict(result, status='ERROR', reason='MALFORMED_POINTER')
        for token in pointer.split('/')[1:]:
            if re.search(r'~(?![01])', token):
                return dict(result, status='ERROR', reason='MALFORMED_POINTER')
            key = token.replace('~1', '/').replace('~0', '~')
            try:
                if isinstance(value, list):
                    if not re.fullmatch(r'0|[1-9][0-9]*', key):
                        return dict(result, status='ERROR', reason='MALFORMED_ARRAY_INDEX')
                    value = value[int(key)]
                elif isinstance(value, dict):
                    value = value[key]
                else:
                    return dict(result, status='MISSING', reason='POINTER_NOT_PRESENT')
            except (KeyError, IndexError):
                return dict(result, status='MISSING', reason='POINTER_NOT_PRESENT')
        return dict(result, status='NULL' if value is None else 'VALUE', value=value)
    except FileNotFoundError:
        return dict(result, status='MISSING', reason='SOURCE_NOT_PRESENT')
    except (OSError, UnicodeError, ValueError) as error:
        return dict(result, status='ERROR', reason=type(error).__name__)


def resolve_context(case, root, *, narrative=True):
    nodes, edges = case.get('nodes', []), case.get('edges', [])
    if not isinstance(nodes, list) or not 1 <= len(nodes) <= 128 or not isinstance(edges, list) or len(edges) > 256:
        raise ValueError('Bind 1-128 nodes and at most 256 causal edges')
    if any(not isinstance(n, dict) or not isinstance(n.get('id'), str) or not n['id'] for n in nodes):
        raise ValueError('Nodes need nonempty string identities')
    by_id = {n['id']: n for n in nodes}
    if len(by_id) != len(nodes) or any(n.get('role') not in ROLES for n in nodes):
        raise ValueError('Keep distinct node identities and declared statement roles')
    observations = {n['id']: read_bound(n.get('source'), root) for n in nodes}
    edge_observations = []
    for edge in edges:
        if not isinstance(edge, dict) or edge.get('from') not in by_id or edge.get('to') not in by_id or edge.get('relation') not in RELATIONS:
            raise ValueError('Causal edge endpoints and relation must be declared')
        if edge.get('role') not in ROLES:
            raise ValueError('Causal synthesis needs an explicit statement role')
        edge_observations.append(dict(edge, support=read_bound(edge.get('source'), root)))
    inventory = [{'id': n['id'], 'source': n.get('source'), 'status': observations[n['id']]['status']} for n in nodes]
    projects = {}
    for node in nodes:
        row = observations[node['id']]
        value = row.get('value')
        if node.get('kind') == 'project' and row['status'] == 'VALUE':
            if not isinstance(value, dict) or not isinstance(value.get('project_id'), str):
                raise ValueError('A project node must select an actual project object')
            projects[node['id']] = value['project_id']
    roots = case.get('roots', [])
    if not isinstance(roots, list) or len(roots) > 16 or any(x not in by_id or by_id[x]['role'] != 'current_demand' for x in roots):
        raise ValueError('Bind current-demand roots explicitly')
    paths, targets, excluded = {}, set(), set()
    if narrative:
        queue = deque()
        for identity in roots:
            if observations[identity]['status'] == 'VALUE':
                paths[identity] = []
                queue.append(identity)
        while queue:
            identity = queue.popleft()
            for index, edge in enumerate(edge_observations):
                if edge['from'] != identity or edge['support']['status'] != 'VALUE':
                    continue
                target = edge['to']
                if edge['relation'] == 'excludes':
                    excluded.add(target)
                    continue
                if observations[target]['status'] != 'VALUE':
                    continue
                if edge['relation'] == 'targets' and target in projects:
                    targets.add(target)
                if target not in paths:
                    paths[target] = paths[identity] + [index]
                    queue.append(target)
        candidates = [n['id'] for n in nodes if n['id'] in targets - excluded]
    else:
        # Explicit replay baseline, not a claim about an LLM's behavior.
        candidates = list(projects)
    selected = candidates[0] if len(candidates) == 1 or (not narrative and candidates) else None
    selected_project = projects.get(selected)
    sidecars = []
    for n in nodes:
        identity, row = n['id'], observations[n['id']]
        reason = row['status'] if row['status'] != 'VALUE' else 'EXCLUDED_BY_DECLARED_EDGE' if identity in excluded else 'NO_LIVE_CAUSAL_PATH' if identity not in paths else None
        if reason:
            sidecars.append({'id': identity, 'role': n['role'], 'reason': reason, 'source': n.get('source')})
    sidecars.extend({'edge': index, 'role': edge['role'], 'reason': edge['support']['status'], 'source': edge['source']}
                    for index, edge in enumerate(edge_observations) if edge['support']['status'] != 'VALUE')
    recovered = [{'id': n['id'], 'role': n['role'], 'source': n.get('source'),
                  'status': observations[n['id']]['status'], 'value': observations[n['id']].get('value'),
                  'causal_path': paths[n['id']]} for n in nodes if n['id'] in paths]
    result = {'status': 'RECOVERED' if selected else 'AMBIGUOUS' if len(candidates) > 1 else 'NEEDS_CONTEXT_BINDING',
              'selected_node': selected, 'selected_project': selected_project,
              'candidates': [projects[x] for x in candidates], 'inventory': inventory,
              'inventory_digest': digest(inventory), 'recovered': recovered,
              'edges': edge_observations, 'sidecars': sidecars,
              'selection_basis': 'DECLARED_SOURCE_BOUND_CAUSAL_EDGES' if narrative else 'DECLARED_RECEIPT_ORDER_REPLAY',
              'semantic_edge_entailment_verified': False, 'action_executed': False}
    if selected:
        result['next_action'] = {'tool': 'pie_project_state', 'arguments': {'project_id': selected_project},
                                 'role': 'READ_ONLY_PROJECT_RECOVERY_NOT_TASK_EXECUTION'}
        result['selected_source'] = by_id[selected]['source']
    return result


def bind_return(case, recovered, root):
    """Bind an actual read receipt to the exact selected project bytes, not a success label."""
    observed = read_bound(case['return_source'], root)
    result = {'source': copy.deepcopy(case['return_source']), 'status': observed['status'], 'matched': False}
    if observed['status'] != 'VALUE' or not recovered.get('selected_source'):
        return result
    receipt = observed['value']
    if not isinstance(receipt, dict) or receipt.get('passed') is not True:
        return dict(result, status='UNCONFIRMED_RETURN')
    rows = receipt.get('actual_results')
    if not isinstance(rows, list) or len(rows) != 1 or rows[0].get('invocation_returned') is not True:
        return dict(result, status='RETURN_NOT_DECLARED_READ')
    row = rows[0]
    # This version admits only the actual source-declared read_json return.
    if row.get('symbol') != 'read_json' or not isinstance(receipt.get('contract_identity'), str) or '::read_json::' not in receipt['contract_identity']:
        return dict(result, status='RETURN_NOT_DECLARED_READ')
    target = read_bound(recovered['selected_source'], root)
    matched = target['status'] == 'VALUE' and digest(row.get('output')) == digest(target['value'])
    return dict(result, status='MATCHED_RECORDED_RETURN' if matched else 'RETURN_TARGET_MISMATCH',
                matched=matched, contract_identity=receipt['contract_identity'],
                scope='RECORDED_EXECUTION_MATCH_NOT_NEW_AUTHORIZATION')


def recover_inquiry_context(payload, *, root, runtime_python=None):
    loaded = read_bound(payload['case_source'], root)
    if loaded['status'] != 'VALUE':
        return {'port': 'InquiryContextResult', 'inquiry_context_processed': True,
                'status': loaded['status'], 'case_source': payload['case_source'], 'readout': loaded}
    case = loaded['value']
    if not isinstance(case, dict) or case.get('schema') != SCHEMA:
        raise ValueError('Unsupported inquiry-context case')
    anchored = resolve_context(case, root)
    baseline = resolve_context(case, root, narrative=False)
    from .recoverable_understanding import audit_fibre
    fibre = audit_fibre(baseline, anchored, lambda value: value['inventory_digest'],
                        [lambda value: value['selected_project']])
    result = {'port': 'InquiryContextResult', 'inquiry_context_processed': True,
              'status': anchored['status'], 'case_source': copy.deepcopy(payload['case_source']),
              'readout': anchored, 'receipt_order_replay': baseline,
              'fibre': fibre, 'comparison_scope': 'SAME_RECEIPT_INVENTORY_DIFFERENT_DECLARED_CONTEXT',
              'agent_performance_experiment_run': False, 'hessian': {'status': 'NOT_MEASURED'},
              'scope': 'RECOVERED_DECLARED_CONTEXT_NOT_SEMANTIC_OR_SCIENTIFIC_CERTIFICATION'}
    if 'return_source' in case:
        result['return_binding'] = bind_return(case, anchored, root)
        if result['return_binding']['matched']:
            result['successor'] = {'schema': 'pie-inquiry-context-successor-v0.1',
                                   'parent_case_source': copy.deepcopy(payload['case_source']),
                                   'parent_sources': [copy.deepcopy(n['source']) for n in case['nodes']],
                                   'selected_project': anchored['selected_project'],
                                   'actual_return': result['return_binding'],
                                   'causal_edges': copy.deepcopy(case['edges']),
                                   'sidecars': anchored['sidecars'],
                                   'open_residue': copy.deepcopy(case.get('open_residue', [])),
                                   'closure_scope': 'SELECTED_PROJECT_RECOVERED_BY_ACTUAL_RECORDED_READ',
                                   'universal_inquiry_closure_proven': False}
    return result


def operation_rows(root):
    root = Path(root)
    names = ['PIE_v2.0/Fin/pie_runtime/inquiry_context.py',
             'PIE_v2.0/Fin/pie_runtime/recoverable_understanding.py',
             'operators/pie_main_operator_v1_2.py']
    start = {'op': 'eq', 'args': [{'var': 'inputs'}, 1]}
    done = {'op': 'eq', 'args': [{'var': 'inquiry_context_processed'}, True]}
    description = ('Recover a live inquiry through source-bound narrative edges; keep statement roles and unreadable sidecars. '
                   'Compare receipt-order and narrative-anchored finite replays using the existing fibre operator. '
                   'Optionally bind an actual read_json receipt into a successor. Replays do not establish fresh-agent performance.')
    return [{'identity': 'RecoverInquiryContext', 'aliases': ['RecoverInquiryContext', 'recover inquiry context', 'narrative context'],
             'ancestry': [{'path': p, 'sha256': hashlib.sha256((root/p).read_bytes()).hexdigest()} for p in names],
             'intake': {'schema': 'pie-obligation-intake-schema-v0.1', 'identity': 'pie.intake.recoverinquirycontext',
                        'description': description, 'domain': 'source_bound_inquiry_context', 'gauge': 'declared_causal_paths',
                        'invariant': 'Narrative relevance, source evidence, current authority and actual return remain distinct.',
                        'fields': {'case_source': {'type': 'object', 'source_bound': True, 'source_closure': 'BOUND_OBJECT_ONLY',
                                                   'required': ['path', 'sha256'], 'properties': {k: {'type': 'string'} for k in ('path','sha256','pointer')}}},
                        'variables': {'inputs': 'Int', 'inquiry_context_processed': 'Bool'}, 'formal': [start], 'goal': done},
             'components': [{'identity': 'RecoverInquiryContext.recover', 'description': description,
                             'implementation': names[0], 'symbol': 'recover_inquiry_context',
                             'input_port': 'InquiryContextRequest', 'output_port': 'InquiryContextResult',
                             'precondition': start, 'transition': done, 'consequence': done}],
             'interfaces': [], 'readout': {'inquiry_context_processed': {'pointer': '/actual_results/0/inquiry_context_processed'}},
             'case_form': {'schema': SCHEMA, 'roots': ['current_demand_node'],
                           'nodes': [{'id': 'current_demand_node', 'role': 'current_demand', 'source': {'path':'<json>','sha256':'<sha256>','pointer':'<pointer>'}},
                                     {'id': 'project_node', 'kind': 'project', 'role': 'observation', 'source': {'path':'<PROJECT.json>','sha256':'<sha256>'}}],
                           'edges': [{'from':'current_demand_node','to':'project_node','relation':'targets','role':'design_commitment',
                                      'source':{'path':'<supporting-json>','sha256':'<sha256>','pointer':'<pointer>'}}],
                           'return_source': 'optional exact native read_json execution receipt', 'open_residue': []},
             'skill': {'name':'pie-inquiry','path':'skills/pie-inquiry/SKILL.md'}}]
